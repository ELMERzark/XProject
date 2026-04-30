"""L2 DomainLead: route a task's AttemptContext to the right Specialist.

The DomainLead is itself a :class:`Specialist` so it slots in wherever any
specialist would (TaskController takes one specialist; if you want
per-role dispatch, hand it a DomainLead). The dispatch key is
``ctx.specialist_role`` (set by L1 FeatureSupervisor decomposition;
TaskController copies it from ``Task.specialist_role`` at attempt time).

Why a separate class instead of "if/else inside MainLoop"?
  - Specialists are units of behavior we want to swap independently
    (different prompts, different LLM models, different tool whitelists).
  - Tests can register fake specialists per role to assert routing without
    touching any LLM.
  - γ.5 will populate the role registry from a prompt library on disk
    (one ``maf/code/prompts/<role>.md`` per persona); the dispatcher then
    becomes a thin file-loader pattern.

Behavior contract:
  - Empty ``specialist_role`` falls through to ``default_role``.
  - Unknown role with no default registered → ``SpecialistResult(ok=False)``
    with a clear refusal_reason. The TaskController will treat it like any
    other attempt failure and feed the message into prior_errors next round
    — so a missing-specialist mistake gets surfaced via normal channels.
  - The chosen specialist's ``produce_spec`` output is returned verbatim;
    the dispatcher does not mutate it.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

from .specialist import AttemptContext, Specialist, SpecialistResult


@dataclass
class DomainLead(Specialist):
    """Per-role specialist dispatcher.

    Construction:
      - ``specialists`` maps role string → :class:`Specialist`.
      - ``default_role`` is the fallback role when ``ctx.specialist_role``
        is empty or not in the registry. Default ``"generic"``.

    The dispatcher records every dispatch into :attr:`history` (role +
    task_id + attempt) so γ.6 supervisor reports / debugging tools can
    answer "which specialist ran for this task?".
    """

    specialists: dict[str, Specialist] = field(default_factory=dict)
    default_role: str = "generic"
    # Track every (role, task_id, attempt) tuple a dispatch fired against.
    history: list[tuple[str, str, int]] = field(default_factory=list)

    def __post_init__(self) -> None:
        # Defensive copy so callers mutating their dict afterwards don't
        # accidentally change our routing table.
        self.specialists = dict(self.specialists)

    def register(self, role: str, specialist: Specialist) -> None:
        """Add or replace a role → specialist mapping at runtime."""
        if not role:
            raise ValueError("role must not be empty")
        self.specialists[role] = specialist

    def has_role(self, role: str) -> bool:
        return role in self.specialists

    def known_roles(self) -> tuple[str, ...]:
        return tuple(sorted(self.specialists.keys()))

    def produce_spec(self, ctx: AttemptContext) -> SpecialistResult:
        chosen, used_role, fallback_to_default = self._resolve(ctx)
        self.history.append((used_role, ctx.task_id, ctx.attempt))
        if chosen is None:
            return SpecialistResult(
                ok=False,
                refusal_reason=(
                    f"DomainLead: no specialist for role {ctx.specialist_role!r} "
                    f"and no default {self.default_role!r}; "
                    f"known roles: {', '.join(self.known_roles()) or '(none)'}"
                ),
            )
        if fallback_to_default:
            # Record the fallback in the audit trail by mutating the
            # ctx surface visible to the specialist. AttemptContext is
            # frozen, so we synthesize a copy.
            from dataclasses import replace
            ctx = replace(ctx, specialist_role=used_role)
        return chosen.produce_spec(ctx)

    # --- internal ---

    def _resolve(self, ctx: AttemptContext) -> tuple[Optional[Specialist], str, bool]:
        """Pick the specialist + record what role was actually used.

        Returns ``(specialist_or_None, role_used, was_fallback)``.
        """
        wanted = (ctx.specialist_role or "").strip()
        if wanted and wanted in self.specialists:
            return self.specialists[wanted], wanted, False
        # Fall back to default if registered.
        if self.default_role in self.specialists:
            return (
                self.specialists[self.default_role],
                self.default_role,
                # ``was_fallback`` is True only when the requested role was
                # non-empty and unmet — empty role is intentional ("no
                # preference"), not a fallback.
                bool(wanted and wanted != self.default_role),
            )
        return None, wanted or self.default_role, False
