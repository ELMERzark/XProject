"""Prototype workflow orchestration for model-backed MAF agents."""

from __future__ import annotations

import asyncio
import json
import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Iterable

from .agent_catalog import get_agent_spec
from .client_factory import create_chat_client, ensure_agent_framework_source_path
from .memory_store import ProjectMemoryStore
from .module_router import GameSystemModule, agents_for_modules, infer_game_modules, render_module_plan


CONTROL_FLOW = (
    "ProducerAgent",
    "GameDirectorAgent",
    "CreativeDirectorAgent",
    "TechnicalDirectorAgent",
    "BuildMasterAgent",
)

STANDARD_ALWAYS = (
    "GameplayDesignerAgent",
    "SystemDesignerAgent",
    "LevelDesignerAgent",
    "UXDesignerAgent",
    "EngineIntegrationAgent",
    "GameplayProgrammerAgent",
    "EditorToolsAgent",
    "ScriptingAgent",
    "PerformanceAgent",
    "DevOpsAgent",
    "EnvironmentArtAgent",
    "QAAgent",
    "AutomationTestAgent",
    "TelemetryAgent",
)

FULL_EXTRA = (
    "CombatDesignerAgent",
    "NarrativeDesignerAgent",
    "BalanceAgent",
    "AIProgrammerAgent",
    "NetworkAgent",
    "CharacterArtAgent",
    "VFXAgent",
    "LightingAgent",
    "AudioAgent",
    "UIArtAgent",
    "ReleaseAgent",
    "LiveOpsAgent",
)

KEYWORD_ROUTES = {
    "CombatDesignerAgent": ("combat", "fight", "weapon", "enemy", "boss", "skill", "战斗", "武器", "敌人", "怪物", "技能", "boss"),
    "NarrativeDesignerAgent": ("story", "quest", "dialog", "lore", "剧情", "任务", "对话", "世界观", "叙事"),
    "BalanceAgent": ("balance", "economy", "progression", "difficulty", "数值", "平衡", "经济", "成长", "难度"),
    "AIProgrammerAgent": ("ai", "npc", "enemy", "bot", "behavior", "AI", "npc", "敌人", "怪物", "行为树"),
    "NetworkAgent": ("network", "multiplayer", "coop", "online", "server", "联机", "多人", "合作", "服务器", "同步"),
    "CharacterArtAgent": ("character", "npc", "enemy", "avatar", "角色", "人物", "敌人", "怪物", "主角"),
    "VFXAgent": ("vfx", "effect", "particle", "magic", "explosion", "特效", "粒子", "魔法", "爆炸", "打击"),
    "LightingAgent": ("light", "mood", "night", "day", "灯光", "照明", "氛围", "白天", "夜晚"),
    "AudioAgent": ("audio", "sound", "music", "voice", "音效", "音乐", "语音", "环境声"),
    "UIArtAgent": ("ui", "hud", "menu", "inventory", "界面", "菜单", "背包", "HUD", "交互"),
}

ASK_DEPTH_QUESTIONS = {
    "none": 0,
    "basic": 3,
    "deep": 8,
}

DEFAULT_MAX_AGENT_RUNS = 48

# How many dynamic game-system modules emit codegen each run by default.
# Was 2 when DeepSeek's effective output budget was ~4K tokens; now that
# DEFAULT_AGENT_MAX_TOKENS = 32768 the per-prompt cap is no longer the
# bottleneck, so we let one run cover ~half a soulslike-sized project. A
# default of 4 means a 12-13 module project completes in roughly 3 runs
# instead of 7. Subsequent runs still pick up the remaining batch via
# ``memory.get_covered_module_ids``.
DEFAULT_CODEGEN_MODULES_PER_RUN = 4

# Agents that the workflow will iterate per module instead of running once globally.
# Each run will call each of these up to len(picked_modules) times, with a prompt
# that scopes them to a single module.
PER_MODULE_CODE_AGENTS = ("GameplayProgrammerAgent", "EngineIntegrationAgent", "ScriptingAgent")

# Subset of PER_MODULE_CODE_AGENTS that must emit ``o3de_codegen_spec`` JSON.
CODEGEN_SPEC_EMITTERS = ("GameplayProgrammerAgent", "EngineIntegrationAgent")

# Agents that may emit ``design_doc_spec`` so their textual deliverables
# (balance tables, system contracts, test plans, telemetry schemas, asset
# manifests, etc.) actually land on disk under maf/design/ instead of just
# floating in agent_memory.
#
# This used to only cover design+control agents, but content / engineering-
# planning / quality / ops agents all produce markdown deliverables too:
#   - QAAgent: M1_Attack_Test_Plan.md, M1_Attack_Test_Report.md
#   - ScriptingAgent: ScriptingInterfaceMapping_M1.md, ScriptEvents_Definitions_M1.md (Lua + ScriptEvents only — no ScriptCanvas per project policy)
#   - AIProgrammerAgent: M1_Target_Behavior_Contract.md
#   - VFXAgent / AudioAgent / CharacterArtAgent / EnvironmentArtAgent: asset & event tables
#   - LightingAgent: lighting plans + preset configs
#   - PerformanceAgent: performance budgets + telemetry framework specs
#   - DevOpsAgent: build/deploy notes + CI configs
#   - AutomationTestAgent: AutoTest specs + Editor dry-run plans
#   - TelemetryAgent: telemetry frameworks + anomaly detection rules
#   - ReleaseAgent / LiveOpsAgent: release checklists + ops proposals
#
# ProducerAgent / BuildMasterAgent are deliberately excluded — Producer's
# intake/final-summary already get persisted via run records, and BuildMaster's
# outputs are consumed by the manual build gate, not as durable artifacts.
DESIGN_DOC_EMITTERS = (
    # Control
    "GameDirectorAgent",
    "CreativeDirectorAgent",
    "TechnicalDirectorAgent",
    # Design
    "GameplayDesignerAgent",
    "SystemDesignerAgent",
    "CombatDesignerAgent",
    "LevelDesignerAgent",
    "NarrativeDesignerAgent",
    "UXDesignerAgent",
    "BalanceAgent",
    # Engineering planning (NOT codegen emitters — those use o3de_codegen_spec)
    "ScriptingAgent",
    "AIProgrammerAgent",
    "NetworkAgent",
    "PerformanceAgent",
    "DevOpsAgent",
    # Content
    "EnvironmentArtAgent",
    "CharacterArtAgent",
    "VFXAgent",
    "LightingAgent",
    "AudioAgent",
    "UIArtAgent",
    # Quality / Ops
    "QAAgent",
    "AutomationTestAgent",
    "TelemetryAgent",
    "ReleaseAgent",
    "LiveOpsAgent",
)

# Agents that may emit ``o3de_runtime_script_spec`` so their non-C++ runtime
# artifacts (Python integration tests, Lua scripts, ScriptEvents assets)
# actually land on disk instead of remaining as inline code blocks in agent
# output. This is the runtime-script counterpart to ``CODEGEN_SPEC_EMITTERS``
# (which targets C++) and ``DESIGN_DOC_EMITTERS`` (which targets text/config docs).
#   - AutomationTestAgent / QAAgent: kind="test"                        -> Gem/PythonTests/*.py
#   - ScriptingAgent: kind="lua_runtime" / "scriptevents"               -> Assets/Scripts/...
#
# Project policy: ScriptCanvas (visual graph surface) is intentionally NOT
# generated. Gameplay scripting goes through Lua + ScriptEvents.
RUNTIME_SCRIPT_SPEC_EMITTERS = (
    "AutomationTestAgent",
    "QAAgent",
    "ScriptingAgent",
)

# Editor-facing agents that get re-invoked after the Editor build passes. Their
# post-build prompt is allowed to reference newly-compiled custom components, which
# is what makes the codegen actually useful (attach SoulsCharacterController etc.
# to entities) instead of staying conservative with engine built-ins only.
POST_BUILD_MCP_AGENTS = (
    "LevelDesignerAgent",
    "EditorToolsAgent",
    "EnvironmentArtAgent",
    "LightingAgent",
)

# Per-agent model output cap. Set high enough that a single-module spec with multiple
# .h/.cpp files won't truncate. Modern DeepSeek (v3.x/v4) accepts large max_tokens and
# silently clamps to the model's real ceiling, so erring on the high side is safe; the
# env var ``MAF_AGENT_MAX_TOKENS`` can lower it for cost-sensitive runs.
DEFAULT_AGENT_MAX_TOKENS = 32768


@dataclass(frozen=True)
class AgentExecution:
    agent_name: str
    phase: str
    output: str


@dataclass(frozen=True)
class PrototypeWorkflowResult:
    task: str
    selected_agents: tuple[str, ...]
    selected_modules: tuple[GameSystemModule, ...]
    executions: tuple[AgentExecution, ...]
    final_report: str
    model_summary: dict[str, str | None]
    memory_enabled: bool = True
    memory_path: str | None = None
    ask_depth: str = "basic"
    max_agent_runs: int = DEFAULT_MAX_AGENT_RUNS
    skipped_agents: tuple[str, ...] = ()
    picked_codegen_modules: tuple[str, ...] = ()
    deferred_codegen_modules: tuple[str, ...] = ()
    covered_codegen_modules: tuple[str, ...] = ()

    def to_markdown(self, *, output_mode: str = "full") -> str:
        """Render the run report.

        ``output_mode``:
        - ``"full"`` (default): complete report including all per-agent outputs.
          Useful for debugging or audit. Often hundreds of KB.
        - ``"summary"``: drop the per-agent output dump. Keeps the run header,
          module/agent selection, and the final ProducerAgent summary plan, which
          is enough for sharing with stakeholders. Typically 5-20KB.
        """

        if output_mode not in {"full", "summary"}:
            raise ValueError("output_mode must be 'full' or 'summary'.")

        lines = [
            "# MAF 原型工作流执行报告",
            "",
            "## 原型任务",
            "",
            self.task.strip(),
            "",
            "## 模型配置",
            "",
            f"- Provider: {self.model_summary.get('provider')}",
            f"- Model: {self.model_summary.get('model')}",
            f"- Client: {self.model_summary.get('client_kind')}",
            "",
            "## 执行边界",
            "",
            f"- Max agent runs: {self.max_agent_runs}",
            f"- Ask depth: {self.ask_depth}",
            f"- Skipped agents: {', '.join(self.skipped_agents) if self.skipped_agents else 'none'}",
            f"- Picked codegen modules: {', '.join(self.picked_codegen_modules) if self.picked_codegen_modules else 'none'}",
            f"- Deferred codegen modules: {', '.join(self.deferred_codegen_modules) if self.deferred_codegen_modules else 'none'}",
            f"- Already-covered codegen modules: {', '.join(self.covered_codegen_modules) if self.covered_codegen_modules else 'none'}",
            "",
            "## 记忆状态",
            "",
            f"- Enabled: {self.memory_enabled}",
            f"- Path: {self.memory_path or 'disabled'}",
            "",
            "## 自动选中的 Agent",
            "",
        ]
        lines.extend(f"- {name}" for name in self.selected_agents)
        lines.extend(["", "## Dynamic Game-System Modules", "", render_module_plan(self.selected_modules), ""])
        lines.extend(["", "## 总结计划", "", self.final_report.strip(), ""])

        if output_mode == "summary":
            lines.extend([
                "## 各 Agent 执行输出",
                "",
                f"_omitted (output_mode=summary). Re-run with --output-mode full to include all "
                f"{len(self.executions)} agent outputs._",
            ])
        else:
            lines.extend(["## 各 Agent 执行输出", ""])
            for item in self.executions:
                lines.extend([f"### {item.phase} / {item.agent_name}", "", item.output.strip(), ""])
        return "\n".join(lines).rstrip() + "\n"


def validate_workflow_limits(*, ask_depth: str, max_agent_runs: int) -> None:
    if ask_depth not in ASK_DEPTH_QUESTIONS:
        raise ValueError("ask_depth must be none, basic, or deep.")
    if max_agent_runs < 3:
        raise ValueError("max_agent_runs must be at least 3: Producer intake, one specialist/control pass, and final summary.")


def select_prototype_agents(task: str, *, depth: str = "standard") -> tuple[str, ...]:
    """Select agents for a prototype task without asking the user to name agents manually."""

    selected: list[str] = list(CONTROL_FLOW)
    selected.extend(agents_for_modules(infer_game_modules(task, depth=depth)))
    if depth in {"standard", "full"}:
        selected.extend(STANDARD_ALWAYS)
    if depth == "full":
        selected.extend(FULL_EXTRA)
    else:
        lowered = task.lower()
        for agent_name, keywords in KEYWORD_ROUTES.items():
            if any(keyword.lower() in lowered for keyword in keywords):
                selected.append(agent_name)

    deduped: list[str] = []
    seen: set[str] = set()
    for agent_name in selected:
        if agent_name not in seen:
            deduped.append(agent_name)
            seen.add(agent_name)
    return tuple(deduped)


def select_codegen_modules(
    modules: tuple[GameSystemModule, ...],
    *,
    covered_module_ids: tuple[str, ...] = (),
    max_per_run: int = DEFAULT_CODEGEN_MODULES_PER_RUN,
    revisit_modules: tuple[str, ...] = (),
) -> tuple[tuple[GameSystemModule, ...], tuple[GameSystemModule, ...]]:
    """Decide which dynamic modules emit code this run, deferring the rest.

    Already-covered modules (per project memory) are skipped, **except** when their
    id appears in ``revisit_modules`` — those bypass the covered filter so the
    extending/modifying flow can revisit them. The picker still respects
    ``max_per_run``: if too many modules need attention this run, lower-phase
    revisits are preferred and the rest go to deferred. The first slots are
    reserved for revisited modules so the user's explicit iteration intent always
    wins over freshly-inferred modules.
    """

    if max_per_run <= 0:
        return (), modules
    covered = set(covered_module_ids or ())
    revisit = set(revisit_modules or ())
    phase_rank = {"M1": 1, "M2": 2, "M3": 3, "M4": 4}

    pending_revisit: list[tuple[int, int, GameSystemModule]] = []
    pending_new: list[tuple[int, int, GameSystemModule]] = []
    for index, module in enumerate(modules):
        if module.module_id in revisit:
            pending_revisit.append((phase_rank.get(module.phase, 9), index, module))
        elif module.module_id in covered:
            continue
        else:
            pending_new.append((phase_rank.get(module.phase, 9), index, module))
    pending_revisit.sort(key=lambda item: (item[0], item[1]))
    pending_new.sort(key=lambda item: (item[0], item[1]))

    # Revisit slots first (user's explicit iteration intent), then fresh modules.
    ordered = pending_revisit + pending_new
    selected = tuple(item[2] for item in ordered[:max_per_run])
    deferred = tuple(item[2] for item in ordered[max_per_run:])
    return selected, deferred


def agents_in_module_codegen_loop(
    picked_modules: tuple[GameSystemModule, ...],
    available_agents: Iterable[str],
) -> tuple[str, ...]:
    """Return distinct agents that the per-module codegen loop will invoke.

    Only agents that were already selected for this run are returned, so the
    specialist phase can deduplicate against this set.
    """

    available = set(available_agents)
    ordered: list[str] = []
    seen: set[str] = set()
    for module in picked_modules:
        for agent_name in module.code_agents:
            if agent_name not in available:
                continue
            if agent_name in seen:
                continue
            ordered.append(agent_name)
            seen.add(agent_name)
    return tuple(ordered)


def cap_selected_agents(selected_agents: tuple[str, ...], *, max_agent_runs: int) -> tuple[tuple[str, ...], tuple[str, ...]]:
    """Cap scheduled agents so total model calls stay finite.

    Total calls are selected-agent passes plus one final Producer summary call, so the
    selected-agent budget is max_agent_runs - 1.
    """

    if max_agent_runs < 3:
        raise ValueError("max_agent_runs must be at least 3.")
    selected_budget = max_agent_runs - 1
    scheduled = tuple(selected_agents[:selected_budget])
    skipped = tuple(agent for agent in selected_agents if agent not in set(scheduled))
    return scheduled, skipped


def _extract_text(response: Any) -> str:
    value = getattr(response, "text", None)
    if value:
        return str(value)
    value = getattr(response, "content", None)
    if value:
        return str(value)
    return str(response)


def _read_module_design_docs(
    memory_store: ProjectMemoryStore,
    module_id: str,
    *,
    project_root: Path | str | None = None,
    max_total_chars: int = 10000,
) -> str:
    """Build a markdown block listing this module's design docs with their content.

    Looks up paths via ``memory_store.get_design_docs_for_module(module_id)`` then
    reads each file from disk. Files are concatenated with separators; total size
    capped so a busy module doesn't blow up the prompt budget. Returns empty
    string when the module has no design docs yet (first run, no Producer
    classification, etc).
    """

    paths = memory_store.get_design_docs_for_module(module_id)
    if not paths:
        return ""
    from .o3de_codegen import PROJECT_ROOT
    root = Path(project_root) if project_root else PROJECT_ROOT
    parts: list[str] = []
    total = 0
    for rel_path in paths:
        abs_path = root / rel_path
        if not abs_path.exists():
            continue
        try:
            content = abs_path.read_text(encoding="utf-8-sig")
        except Exception as exc:
            content = f"(failed to read: {exc})"
        block = f"### {rel_path}\n```markdown\n{content}\n```\n"
        if total + len(block) > max_total_chars:
            parts.append(f"... (design doc snapshot truncated at {max_total_chars} chars; "
                         f"see file directly for full content)")
            break
        parts.append(block)
        total += len(block)
    return "\n".join(parts)


def _module_folder_name(module_id: str) -> str:
    """Convert ``module_id`` (snake_case keyword routing id) to its PascalCase
    on-disk folder name.

    e.g. ``core_loop`` -> ``CoreLoop``, ``stats_balance`` -> ``StatsBalance``.
    O3DE convention is PascalCase folders under ``Gem/Source/``; the snake_case id
    is internal-only for keyword matching and module lookup.
    """

    return "".join(part.capitalize() for part in module_id.split("_") if part)


def _get_project_source_tree_summary(project_root: Path | str | None = None, *, max_paths: int = 80) -> str:
    """List Gem/Source/**/*.{h,cpp} + Gem/Include/XXProject/**/*.h paths for Producer.

    Producer's intake reads this list (just paths, no content) to classify the user's
    task into new / extending / modifying intent per module.
    """

    from .o3de_codegen import PROJECT_ROOT
    root = Path(project_root) if project_root else PROJECT_ROOT
    paths: list[str] = []
    for sub in ("Gem/Source", "Gem/Include/XXProject"):
        base = root / sub
        if not base.exists():
            continue
        for p in sorted(base.rglob("*")):
            if p.is_file() and p.suffix in (".h", ".cpp"):
                rel = p.relative_to(root).as_posix()
                paths.append(rel)
                if len(paths) >= max_paths:
                    paths.append("... (truncated)")
                    break
        if len(paths) >= max_paths:
            break
    return "\n".join(f"- {p}" for p in paths) if paths else "(empty)"


def _get_module_source_snapshot(
    module_id: str,
    project_root: Path | str | None = None,
    *,
    full_files: tuple[str, ...] = (),
    max_total_chars: int = 12000,
) -> str:
    """Read existing source for a module, return labeled markdown blocks.

    ``full_files`` is a list of file paths whose FULL content must be included
    (used by modifying mode for the file being patched). All other module files
    contribute headers-only. The total output is capped at ``max_total_chars``.
    """

    from .o3de_codegen import PROJECT_ROOT
    root = Path(project_root) if project_root else PROJECT_ROOT
    full_set = {p.replace("\\", "/") for p in full_files}
    parts: list[str] = []
    total = 0

    def _add_block(rel_path: str, content: str) -> bool:
        nonlocal total
        block = f"### {rel_path}\n```cpp\n{content}\n```\n"
        if total + len(block) > max_total_chars:
            parts.append(f"... (snapshot truncated at {max_total_chars} chars)")
            return False
        parts.append(block)
        total += len(block)
        return True

    candidates: list[Path] = []
    # On-disk folder is PascalCase per O3DE convention; module_id is the
    # snake_case keyword routing id. Try both forms so legacy snake_case folders
    # (left over before the path-normalization rule landed) still get picked up.
    folder_name = _module_folder_name(module_id)
    for sub in (folder_name, module_id):
        module_source = root / "Gem" / "Source" / sub
        if module_source.exists():
            candidates.extend(sorted(p for p in module_source.rglob("*") if p.is_file() and p.suffix in (".h", ".cpp")))
    include_dir = root / "Gem" / "Include" / "XXProject"
    if include_dir.exists():
        candidates.extend(sorted(p for p in include_dir.rglob("*") if p.is_file() and p.suffix == ".h"))

    for path in candidates:
        rel = path.relative_to(root).as_posix()
        try:
            content = path.read_text(encoding="utf-8-sig")
        except Exception as exc:
            content = f"// (failed to read: {exc})"
        if rel in full_set:
            if not _add_block(rel, content):
                break
        else:
            # Headers only get the first 80 lines or 2000 chars, whichever's smaller.
            head = content[:2000]
            if not _add_block(rel + " (head only)", head):
                break

    return "\n".join(parts) if parts else "(no existing source for this module)"


_INTENT_BLOCK_RE = re.compile(r'```(?:json|intent_classification)?\s*(.*?)```', re.IGNORECASE | re.DOTALL)


def _parse_intent_classification(text: str) -> dict[str, Any] | None:
    """Pull the intent_classification JSON out of the Producer intake response.

    Looks for either a fenced ```json/intent_classification block containing the
    "intent_classification" marker, or the same marker inside a balanced { }
    walker. Falls back to None when the agent didn't emit one.
    """

    candidates: list[str] = []
    for match in _INTENT_BLOCK_RE.finditer(text):
        block = match.group(1).strip()
        if "intent_classification" in block:
            candidates.append(block)
    # Balanced { } walker fallback.
    marker = '"intent_classification"'
    search_from = 0
    while True:
        idx = text.find(marker, search_from)
        if idx < 0:
            break
        start = text.rfind("{", 0, idx)
        if start < 0:
            search_from = idx + len(marker)
            continue
        depth = 0
        in_string = False
        escaped = False
        for cursor in range(start, len(text)):
            ch = text[cursor]
            if in_string:
                if escaped:
                    escaped = False
                elif ch == "\\":
                    escaped = True
                elif ch == '"':
                    in_string = False
                continue
            if ch == '"':
                in_string = True
            elif ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    candidates.append(text[start: cursor + 1])
                    search_from = cursor + 1
                    break
        else:
            search_from = idx + len(marker)
    for block in candidates:
        try:
            payload = json.loads(block)
        except json.JSONDecodeError:
            continue
        if isinstance(payload, dict):
            inner = payload.get("intent_classification")
            if isinstance(inner, dict):
                return inner
    return None


def _classify_modules(
    picked_modules: tuple[GameSystemModule, ...],
    *,
    covered_module_ids: tuple[str, ...],
    intent_classification: dict[str, Any] | None,
) -> dict[str, str]:
    """Per-module mode for the codegen loop.

    Priority: explicit intent_classification > covered-status fallback.
    Returns ``{module_id: "new" | "extending" | "modifying"}``.

    Sanity rule: ``extending`` and ``modifying`` only make sense for modules that
    actually have source on disk. If Producer claims a not-covered module is
    extending/modifying, we downgrade to ``new`` — those modes inject a source
    snapshot that would be empty, and ``addition_spec`` wouldn't have any old
    files to coexist with anyway.
    """

    intent_modes: dict[str, str] = {}
    if intent_classification:
        for entry in intent_classification.get("modules", []) or []:
            if not isinstance(entry, dict):
                continue
            mid = str(entry.get("module_id", "")).strip()
            mode = str(entry.get("mode", "")).strip().lower()
            if mid and mode in {"new", "extending", "modifying"}:
                intent_modes[mid] = mode
    covered = set(covered_module_ids or ())
    result: dict[str, str] = {}
    for module in picked_modules:
        intent_mode = intent_modes.get(module.module_id)
        if intent_mode is not None:
            if intent_mode in {"extending", "modifying"} and module.module_id not in covered:
                # Producer over-classified; the module has no source yet.
                result[module.module_id] = "new"
            else:
                result[module.module_id] = intent_mode
        elif module.module_id in covered:
            result[module.module_id] = "extending"
        else:
            result[module.module_id] = "new"
    return result


def _compute_revisit_modules(
    intent_classification: dict[str, Any] | None,
    covered_module_ids: tuple[str, ...],
) -> tuple[str, ...]:
    """Modules the picker should revisit despite being covered."""

    if not intent_classification:
        return ()
    covered = set(covered_module_ids or ())
    revisit: list[str] = []
    for entry in intent_classification.get("modules", []) or []:
        if not isinstance(entry, dict):
            continue
        mid = str(entry.get("module_id", "")).strip()
        mode = str(entry.get("mode", "")).strip().lower()
        if mid in covered and mode in {"extending", "modifying"} and mid not in revisit:
            revisit.append(mid)
    return tuple(revisit)


def _intent_target_components_for(module_id: str, intent_classification: dict[str, Any] | None) -> tuple[str, ...]:
    if not intent_classification:
        return ()
    for entry in intent_classification.get("modules", []) or []:
        if isinstance(entry, dict) and str(entry.get("module_id", "")).strip() == module_id:
            return tuple(str(x).strip() for x in (entry.get("target_components") or []) if str(x).strip())
    return ()


def _intent_change_summary_for(module_id: str, intent_classification: dict[str, Any] | None) -> str:
    if not intent_classification:
        return ""
    for entry in intent_classification.get("modules", []) or []:
        if isinstance(entry, dict) and str(entry.get("module_id", "")).strip() == module_id:
            return str(entry.get("change_summary", "") or "").strip()
    return ""


def _make_agent(agent_name: str, client: Any) -> Any:
    ensure_agent_framework_source_path()
    try:
        from agent_framework import Agent
    except ModuleNotFoundError as exc:
        raise RuntimeError(
            "MAF core is not importable. Install agent-framework-core, or ensure the local "
            "agent-framework source checkout is available."
        ) from exc

    spec = get_agent_spec(agent_name)
    return Agent(
        client=client,
        name=spec.name,
        description=spec.role,
        instructions=spec.instruction_block(),
    )


def _resolve_agent_timeout_seconds() -> float:
    raw_value = os.environ.get("MAF_AGENT_TIMEOUT_SECONDS", "180").strip()
    try:
        timeout_seconds = float(raw_value)
    except ValueError as exc:
        raise ValueError("MAF_AGENT_TIMEOUT_SECONDS must be a number.") from exc
    if timeout_seconds <= 0:
        raise ValueError("MAF_AGENT_TIMEOUT_SECONDS must be greater than 0.")
    return timeout_seconds


def _resolve_agent_max_tokens() -> int:
    raw_value = os.environ.get("MAF_AGENT_MAX_TOKENS", str(DEFAULT_AGENT_MAX_TOKENS)).strip()
    try:
        max_tokens = int(raw_value)
    except ValueError as exc:
        raise ValueError("MAF_AGENT_MAX_TOKENS must be an integer.") from exc
    if max_tokens <= 0:
        raise ValueError("MAF_AGENT_MAX_TOKENS must be greater than 0.")
    return max_tokens


async def _run_agent(
    agent: Any,
    prompt: str,
    *,
    agent_name: str,
    timeout_seconds: float,
    max_tokens: int,
) -> str:
    # Pass ``max_tokens`` via ``client_kwargs`` so it lands on the API request as
    # ``max_tokens`` directly. The ``options`` path goes through agent-framework's
    # OPTION_TRANSLATIONS table which rewrites ``max_tokens`` to
    # ``max_completion_tokens`` (the newer OpenAI reasoning-model convention).
    # DeepSeek's OpenAI-compatible API only honours ``max_tokens``, so the
    # translated key would be silently dropped and the model would fall back to
    # its provider default cap (~4K).
    client_kwargs = {"max_tokens": max_tokens}
    try:
        response = await asyncio.wait_for(
            agent.run(prompt, client_kwargs=client_kwargs),
            timeout=timeout_seconds,
        )
    except TypeError:
        # Older agent_framework builds may not accept ``client_kwargs``.
        # Fall back to plain ``options`` (still translated, but better than nothing
        # for OpenAI itself), then plain ``run`` if even that is unsupported.
        try:
            response = await asyncio.wait_for(
                agent.run(prompt, options={"max_tokens": max_tokens}),
                timeout=timeout_seconds,
            )
        except TypeError:
            response = await asyncio.wait_for(agent.run(prompt), timeout=timeout_seconds)
    except asyncio.TimeoutError as exc:
        raise TimeoutError(f"{agent_name} model call timed out after {timeout_seconds:g} seconds.") from exc
    return _extract_text(response)


def _emit_progress(progress_callback: Callable[[str], None] | None, message: str) -> None:
    if progress_callback is not None:
        progress_callback(message)


def _compact_context(items: Iterable[AgentExecution], *, max_chars: int = 14000) -> str:
    blocks = []
    total = 0
    for item in items:
        text = f"[{item.phase} / {item.agent_name}]\n{item.output.strip()}\n"
        if total + len(text) > max_chars:
            blocks.append("[context truncated]")
            break
        blocks.append(text)
        total += len(text)
    return "\n".join(blocks)


def _memory_prompt_block(project_memory: str) -> str:
    memory = project_memory.strip()
    if not memory:
        return "项目长期记忆：暂无。"
    return (
        "项目长期记忆：\n"
        f"{memory}\n\n"
        "续做要求：新的需求必须兼容上述记忆中的系统、数据、命名、风险和 EBus 契约。"
        "如果发现冲突，先提出兼容方案，不要把新需求当成孤立项目。"
    )


def _ask_policy_block(ask_depth: str) -> str:
    question_limit = ASK_DEPTH_QUESTIONS[ask_depth]
    if question_limit == 0:
        return (
            "询问深度：none。不要向用户提出澄清问题；在信息不足时做保守假设，"
            "把假设和风险写入输出，然后停止本轮工作流。不得启动新一轮自我追问。"
        )
    return (
        f"询问深度：{ask_depth}。最多只能提出 {question_limit} 个真正阻塞执行的澄清问题。"
        "如果问题不是阻塞项，就做保守假设并继续拆解。不得为了等待回答而递归启动新工作流，"
        "不得反复追问同一问题；本轮输出结束后必须停止。"
    )


def _execution_policy_block(max_agent_runs: int, skipped_agents: tuple[str, ...]) -> str:
    skipped = ", ".join(skipped_agents) if skipped_agents else "无"
    return (
        "执行边界：本轮工作流是有限状态执行，不允许无限循环。"
        f"最多 {max_agent_runs} 次模型 Agent 调用，超出预算的 Agent 不会在本轮执行。"
        f"本轮预算跳过的 Agent：{skipped}。"
    )


def _intake_prompt(
    task: str,
    selected_agents: tuple[str, ...],
    selected_modules: tuple[GameSystemModule, ...],
    project_memory: str,
    *,
    ask_depth: str,
    max_agent_runs: int,
    skipped_agents: tuple[str, ...],
    project_source_tree: str = "",
    covered_module_ids: tuple[str, ...] = (),
    applied_components: tuple[str, ...] = (),
) -> str:
    classification_block = (
        "\n\n# 任务意图分类（必填，给后续 module loop 用）\n"
        "请在你的输出末尾追加一个 JSON 代码块（fenced ```json），结构如下：\n"
        "```json\n"
        "{\n"
        '  "intent_classification": {\n'
        '    "task_type": "new" | "iterate",\n'
        '    "modules": [\n'
        '      {\n'
        '        "module_id": "<dynamic module id，例如 mounts/enemy_ai>",\n'
        '        "mode": "new" | "extending" | "modifying",\n'
        '        "target_components": ["<可选：本轮要新增/修改的具体 Component 名>"],\n'
        '        "change_summary": "<一句话说明这一次改什么>"\n'
        '      }\n'
        '    ]\n'
        '  }\n'
        "}\n"
        "```\n\n"
        "判断规则：\n"
        "- mode=new: 模块从未被实现过（不在 '已落地模块/组件' 清单里）。\n"
        "- mode=extending: 模块已经有代码，但用户想**加新东西**（新怪物 / 新武器 / 新组件 文件，不动老的）。"
        "agent 后续会输出 o3de_codegen_addition_spec，文件名必须是新的。\n"
        "- mode=modifying: 用户要**改老组件本身**（加字段 / 改方法 / 修 bug）。"
        "agent 后续会输出 o3de_codegen_patch_spec，需要锚点改老文件。\n"
        "- 对每个用户当前请求实际涉及的 module 都列一条。**不要列没在请求里的模块。**\n"
        "- 对纯设计/通用 specialist 阶段处理的需求（不需要 codegen），可以 modules 列空，task_type 可以仍写 iterate。\n"
        "\n"
        "下面这两块信息**用来做分类决策**：\n\n"
        "## 已落地模块（前轮 codegen apply 过）\n"
        f"{', '.join(covered_module_ids) if covered_module_ids else '（首次运行，没有历史）'}\n\n"
        "## 已编译进 Editor 的项目自定义组件（Editor 反射可见）\n"
        f"{', '.join(applied_components) if applied_components else '（无）'}\n\n"
        "## 项目当前 Gem 源文件树（仅路径，无内容）\n"
        f"{project_source_tree if project_source_tree else '（空项目）'}\n"
    )
    return f"""
你是 ProducerAgent。用户给了一个游戏原型大需求，你要启动 XXProject 的 MAF + O3DE 工作流。

{_memory_prompt_block(project_memory)}

{_ask_policy_block(ask_depth)}

{_execution_policy_block(max_agent_runs, skipped_agents)}

Execution bias:
- This workflow must move from design into implementation when the task asks for game development.
- Route GameplayProgrammerAgent and EngineIntegrationAgent to produce an explicit o3de_codegen_spec when gameplay C++ is needed.
- Missing ordinary prototype details should become conservative assumptions, not blockers.
- Blocking questions must stay within ask_depth and must not prevent a minimal M1 code slice unless code would be impossible or unsafe.
- Game-related design and game-related code must be produced by MAF agents only. The external orchestrator only routes, validates, and applies specs.
- Code specs come before Editor MCP specs. Scene/entity/prefab work is gated until codegen and build validation are complete.

Dynamic module plan:
{render_module_plan(selected_modules)}

当前原型任务：
{task}

本轮实际执行的 Agent：
{', '.join(selected_agents)}

请输出：
1. 当前任务和既有项目记忆的关系。
2. 原型目标和非目标。
3. 3 个以内的首轮里程碑。
4. Agent 分工路由表。
5. 哪些工作只产出设计/计划，哪些工作未来需要 MCP 操作 O3DE Editor。
6. 当前不能直接执行的高风险项和需要人工确认的点，问题数量必须遵守询问深度限制。

要求：中文，结构化，面向实际落地，不要泛泛而谈。
{classification_block}
""".strip()


def _codegen_spec_prompt_block(agent_name: str) -> str:
    if agent_name not in {"GameplayProgrammerAgent", "EngineIntegrationAgent"}:
        return ""
    return """
O3DE C++ code generation rule:
If your delivery requires project C++ code, you MUST emit an explicit JSON block named o3de_codegen_spec.
The workflow will not create C++ from keywords, prose, or implied tasks. It only applies this spec after validation.

Execution requirement:
- This is an execution workflow, not a pure planning memo.
- If you mention any .h/.cpp file as a deliverable, you MUST include that file with complete content in files[].content in the same response.
- Do not say "I will write code after confirmation" for ordinary prototype choices.
- When details are missing, choose conservative M1 prototype defaults and record assumptions in validation_notes.
- Only skip o3de_codegen_spec when code would be impossible or unsafe to write at all, and explain the concrete blocker.
- For a gameplay prototype, prefer a minimal compilable first slice over a large perfect design.
- For large requests, output code by module. Each codegen spec should make clear which Dynamic module it implements.
- Do not let Editor MCP or prefab requirements drive code ordering; code and EBus contracts must be emitted first.

Required schema:
```json
{
  "o3de_codegen_spec": {
    "version": 1,
    "summary": "Short explanation of the C++ change.",
    "source_agents": ["GameplayProgrammerAgent", "EngineIntegrationAgent"],
    "modules": ["core_loop"],
    "type_ids": [
      {"name": "ExampleComponentTypeId", "value": "{AUTO_UUID}"}
    ],
    "files": [
      {
        "path": "Gem/Source/Gameplay/ExampleComponent.h",
        "content": "full file content here"
      }
    ],
    "cmake_entries": [
      "Source/Gameplay/ExampleComponent.h",
      "Source/Gameplay/ExampleComponent.cpp"
    ],
    "module_includes": [
      "#include \"Gameplay/ExampleComponent.h\""
    ],
    "module_descriptors": [
      "ExampleComponent::CreateDescriptor()"
    ],
    "validation_notes": [
      "Why this code matches the current project memory and EBus contracts."
    ]
  }
}
```

Spec constraints:
- modules must list the Dynamic module ids implemented by this code, for example core_loop, stats_balance, combat_skills.
- Only write under Gem/Include or Gem/Source.
- Include complete .h/.cpp content in files[].content; do not reference missing future files.
- Never put prose placeholders in files[].content, such as "...", "完整内容见下方", "完整代码如下", "see below", or "omitted".
- If the complete compilable content is too long for one response, split the feature into a smaller module spec instead of using placeholders.
- Generated C++ files are applied as UTF-8 text with CRLF line endings; do not require BOM or platform-specific encoding.
- Private headers beside a .cpp must be included by basename, for example #include "PlayerControllerComponent.h" from Gem/Source/Gameplay/PlayerControllerComponent.cpp.
- Public headers under Gem/Include/XXProject must be included as #include "XXProject/..." from other folders.
- Do not include #include "Gameplay/PlayerControllerComponent.h" from Gem/Source/Gameplay/PlayerControllerComponent.cpp unless the header is actually generated at Gem/Source/Gameplay/Gameplay/PlayerControllerComponent.h.
- Add every new .h/.cpp to cmake_entries.
- Add every new AZ::Component TypeId to type_ids. Use {AUTO_UUID} when needed.
- Add AZ::Component descriptors to module_descriptors and their includes to module_includes.
- **module_includes hard format rules** (the workflow auto-fixes common mistakes but stop relying on it):
   - For a .h under Gem/Source/<Module>/: write `#include "<Module>/Foo.h"` (quoted, no leading `Source/`, no leading `Gem/`).
   - For a public .h under Gem/Include/XXProject/: write `#include <XXProject/Foo.h>` (angle, no leading `Include/`, no leading `Gem/`).
   - **NEVER** write `#include <Source/<Module>/Foo.h>` — `Source/` is not on any include path. The workflow will strip the prefix but the agent should write it correctly first.
   - Module folder must be PascalCase (`CoreLoop`, `StatsBalance`, `LevelWorld`), not snake_case.
- **Companion-header rule**: every .cpp that you `#include "X.h"` MUST come with a matching `Gem/Source/<Module>/X.h` in the same files[] array, OR `X.h` must already exist on disk. The workflow rejects half-emitted pairs (e.g. emitting StatsComponent.cpp without StatsComponent.h) — the .cpp gets dropped to keep the build green.
- Use XXProject namespace, AZStd containers, AZ_CLASS_ALLOCATOR, and O3DE service declarations where appropriate.
- EBus public contracts are owned/reviewed by EngineIntegrationAgent before being emitted.
- If you cannot provide complete compilable files, do not emit o3de_codegen_spec; list blockers instead.
""".strip()


def _design_doc_spec_prompt_block(agent_name: str) -> str:
    """Tell design-category agents to land their markdown deliverables on disk.

    Without this, BalanceAgent / SystemDesignerAgent / GameplayDesignerAgent etc.
    only embed their docs in free-form prompt text — those get persisted to
    agent_memory but never appear at a project-level path the rest of the team
    (or git) can review. The schema mandates ``maf/`` prefix so MAF artifacts
    never pollute the project root with new top-level folders.
    """

    if agent_name not in DESIGN_DOC_EMITTERS:
        return ""
    return """
Design doc landing rule:
If your deliverable is a design / spec / tuning / contract markdown document, you MUST emit it via
an explicit ``design_doc_spec`` JSON block so the workflow lands the file on disk. Markdown only
embedded in free-form prompt text gets stored in agent_memory but is invisible to other agents
across runs and to the user during review.

Path policy: every file path **must** start with ``maf/`` (preferably ``maf/design/<subsystem>/``).
The workflow rejects any path under ``Gem/`` or at the project root. This is a hard MAF artifact
boundary — MAF-generated docs do not pollute the engine project layout.

Required schema:
```json
{
  "design_doc_spec": {
    "version": 1,
    "summary": "Short explanation of the design doc.",
    "source_agents": ["BalanceAgent"],
    "modules": ["stats_balance"],
    "files": [
      {
        "path": "maf/design/balance/M1_BalanceTable.md",
        "content": "# M1 Balance Table\\n\\n| Field | Value | Unit |\\n| ... |"
      }
    ],
    "validation_notes": [
      "Why this design doc is needed and what code agents should read from it."
    ]
  }
}
```

Spec constraints:
- ``files[].path`` must start with ``maf/`` (recommended: ``maf/design/<subsystem>/<file>.md``).
- ``files[].path`` must end with .md / .markdown / .txt.
- ``modules`` lists the dynamic module ids the doc applies to. Module-loop codegen agents will
  see the doc content auto-injected into their prompt on the next run, so numbers stay aligned.
- ``content`` is the FULL doc body. Agents may overwrite their previous design doc on a later
  iteration (apply layer detects no-op when content unchanged).
- Place numerical tables, tuning values, EBus contracts, narrative beats, level outlines here.
""".strip()


def _data_loader_spec_prompt_block(agent_name: str) -> str:
    """Tell codegen-spec emitters they may emit ``o3de_data_loader_spec`` to drive
    auto-generation of a reflect-struct config header.

    This lets BalanceAgent's table become a real C++ struct that designers can
    tune live in the Editor's Property Tree without recompiling, and that other
    components can include via ``<XXProject/<ClassName>.h>``.
    """

    if agent_name not in CODEGEN_SPEC_EMITTERS:
        return ""
    return """
Data loader rule:
When a module needs externalized tunable values (numbers a designer should be able to tweak from
the Editor without a code change), you MAY emit ``o3de_data_loader_spec`` instead of, or in
addition to, hand-writing reflect-bound members. The workflow auto-generates a complete .h with
SerializeContext + EditContext bindings; you just declare the schema.

Required schema:
```json
{
  "o3de_data_loader_spec": {
    "version": 1,
    "summary": "Tunable balance numbers for stats_balance",
    "source_agents": ["GameplayProgrammerAgent"],
    "modules": ["stats_balance"],
    "configs": [
      {
        "class_name": "BalanceConfig",
        "namespace": "XXProject",
        "header_path": "Gem/Include/XXProject/BalanceConfig.h",
        "type_id_name": "BalanceConfigTypeId",
        "type_id_value": "{AUTO_UUID}",
        "summary": "Player balance numbers",
        "fields": [
          {"name": "MaxHealth", "type": "float", "default": "100.0f", "description": "Player HP cap", "ui_label": "Max Health", "ui_min": "1.0f", "ui_max": "9999.0f"},
          {"name": "AttackHitRange", "type": "float", "default": "2.0f", "description": "Overlap range in meters", "ui_min": "0.5f", "ui_max": "10.0f"}
        ]
      }
    ]
  }
}
```

Spec constraints:
- ``header_path`` defaults to ``Gem/Include/XXProject/<class_name>.h`` if omitted.
- ``fields[].type`` accepts ``float`` / ``int`` / ``bool`` / ``AZStd::string`` etc.
- ``fields[].default`` is a literal C++ initializer (``100.0f``, ``true``, ``"player"``).
- The generated header gets auto-added to ``xxproject_files.cmake`` and to ``XXProjectModule.cpp``
  module includes; you don't need to repeat them in cmake_entries / module_includes manually.
- Use this for tuning numbers (balance, combat tuning, spawn rates). Don't use it for
  game logic or component classes — those still go through ``o3de_codegen_spec``.
- Match field defaults to whatever ``design_doc_spec`` (e.g. ``M1_BalanceTable.md``) declares.
""".strip()


def _runtime_script_spec_prompt_block(agent_name: str) -> str:
    """Tell test / scripting agents how to emit ``o3de_runtime_script_spec`` so
    their .py / .lua / .scriptevents artifacts actually land on disk under
    ``Gem/PythonTests/`` or ``Assets/Scripts/``.

    Without this, AutomationTestAgent's runnable test plans and ScriptingAgent's
    Lua / ScriptEvents proposals stay as inline code fences in agent output —
    they never reach the project tree, the Editor never picks them up, and the
    next iteration loses the work.

    Project policy: ScriptingAgent emits Lua + ScriptEvents only. ScriptCanvas
    (visual graph assets) is NOT supported — gameplay scripting goes through
    Lua and ScriptEvents.
    """

    if agent_name not in RUNTIME_SCRIPT_SPEC_EMITTERS:
        return ""
    if agent_name in ("AutomationTestAgent", "QAAgent"):
        kinds_hint = '"test" (Python integration test, .py under Gem/PythonTests/)'
        example_path = "Gem/PythonTests/test_M1_Attack_Hit.py"
        example_kind = "test"
        extra_rule = (
            "- ``kind='test'`` files MUST live under ``Gem/PythonTests/`` and end with ``.py``. "
            "Use O3DE's ``editor_test`` runner conventions (e.g. ``import azlmbr`` + helper imports). "
            "Do NOT emit C++ test components here — those still go through ``o3de_codegen_spec``."
        )
    else:  # ScriptingAgent
        kinds_hint = (
            '"lua_runtime" (.lua under Assets/Scripts/ or Gem/Source/<Module>/), '
            '"scriptevents" (.scriptevents asset XML under Assets/Scripts/)'
        )
        example_path = "Assets/Scripts/M1_AttackInput.lua"
        example_kind = "lua_runtime"
        extra_rule = (
            "- ``kind='lua_runtime'`` files live under ``Assets/Scripts/`` (preferred) or "
            "``Gem/Source/<Module>/`` and end with ``.lua``.\n"
            "- ``kind='scriptevents'`` files live under ``Assets/Scripts/`` and contain valid "
            "ScriptEvents asset XML. Use these to declare cross-script event contracts that "
            "Lua + EBus then implement.\n"
            "- **Project policy**: ScriptCanvas (visual graph assets) is FORBIDDEN. Do NOT emit "
            "``kind='scriptcanvas'`` — the validate layer rejects it and the file will not land "
            "on disk. Implement gameplay logic in Lua, declare cross-script contracts in "
            "ScriptEvents, expose C++ via BehaviorContext + EBus.\n"
            "- Do NOT use this block for C++ — code components still go through ``o3de_codegen_spec``."
        )
    return f"""
Runtime script rule:
When you produce a runnable script artifact (not C++, not a markdown doc), you MUST wrap it in an
``o3de_runtime_script_spec`` JSON block so the workflow lands the file on disk. Inline code fences
without this block will NOT be written to the project tree and will be lost on the next iteration.

Allowed ``kind`` values for {agent_name}: {kinds_hint}.

Required schema:
```json
{{
  "o3de_runtime_script_spec": {{
    "version": 1,
    "summary": "One-line description of the artifact and its purpose.",
    "source_agents": ["{agent_name}"],
    "modules": ["<module_id>"],
    "files": [
      {{
        "path": "{example_path}",
        "kind": "{example_kind}",
        "content": "<full file body — exact bytes that should be written to disk>"
      }}
    ]
  }}
}}
```

Spec constraints:
- ``content`` is the EXACT file body, not a summary. The apply layer writes it verbatim.
- One spec block can carry multiple files; reuse the same block instead of emitting many.
- Re-running the workflow OVERWRITES existing files of the same path — that is intentional so
  scripts iterate naturally, but it means renaming a file deletes nothing automatically; emit
  the new path and let the old path go stale.
{extra_rule}
""".strip()


def _editor_action_spec_prompt_block(agent_name: str) -> str:
    if agent_name not in {"LevelDesignerAgent", "EditorToolsAgent", "EnvironmentArtAgent", "LightingAgent"}:
        return ""
    return """
Editor MCP action planning rule:
If your delivery requires changing the O3DE Editor scene, entities, components, prefabs, lighting, encounters, or materials,
you may emit an explicit JSON block named editor_action_spec only after codegen/build gates are clear, or as a dry-run-only future plan when requested.
The workflow will only create dry-run MCP plans from this spec.

Required schema:
```json
{
  "editor_action_spec": {
    "version": 1,
    "summary": "Short explanation of the Editor action plan.",
    "source_agents": ["LevelDesignerAgent", "EditorToolsAgent"],
    "actions": [
      {
        "actor": "LevelDesignerAgent",
        "tool": "o3de_level_blockout_generate",
        "dry_run": true,
        "reason": "Create the first playable graybox layout.",
        "arguments": {
          "level": "Prototype_Level",
          "style": "graybox",
          "asset_path_policy": "Assets/..."
        }
      }
    ],
    "validation_notes": [
      "Why this action matches project memory and what must be confirmed before execution."
    ]
  }
}
```

Allowed tool names include:
o3de_entity_create, o3de_entity_rename, o3de_component_add, o3de_component_set_property,
o3de_prefab_create, o3de_level_save, o3de_level_blockout_generate, o3de_encounter_place,
o3de_lighting_setup, o3de_material_set_properties, o3de_asset_import_plan, o3de_scriptcanvas_generate.

Spec constraints:
- Always set dry_run to true. Saving assets or levels requires later human approval.
- Use project asset paths in the Assets/... form.
- Do not assume C++ components are attachable until the codegen plan has been applied, built, and the Editor restarted.
- If custom C++ components are required but the Editor build has not passed, output dependencies and gates instead of actionable entity/component attachment specs.
- For material changes, explain whether the old material should be reused, variantized, or edited per entity.
""".strip()


def _agent_prompt(
    agent_name: str,
    task: str,
    producer_plan: str,
    selected_modules: tuple[GameSystemModule, ...],
    prior_context: str,
    project_memory: str,
    *,
    ask_depth: str,
    max_agent_runs: int,
    skipped_agents: tuple[str, ...],
) -> str:
    spec = get_agent_spec(agent_name)
    ebus_note = ""
    if agent_name in {"GameplayProgrammerAgent", "EditorToolsAgent", "ScriptingAgent", "EngineIntegrationAgent"}:
        ebus_note = "\nEBus 要求：涉及模块解耦时，必须提出或审核 EBus 契约；统一发布责任归 EngineIntegrationAgent，重大接口提交 TechnicalDirectorAgent。"
    codegen_note = _codegen_spec_prompt_block(agent_name)
    editor_action_note = _editor_action_spec_prompt_block(agent_name)
    design_doc_note = _design_doc_spec_prompt_block(agent_name)
    data_loader_note = _data_loader_spec_prompt_block(agent_name)
    runtime_script_note = _runtime_script_spec_prompt_block(agent_name)
    return f"""
你是 {spec.name}，角色是 {spec.role}。现在 MAF 工作流已经由 ProducerAgent 启动，你需要根据自己的职责继续执行。

{_memory_prompt_block(project_memory)}

{_ask_policy_block(ask_depth)}

{_execution_policy_block(max_agent_runs, skipped_agents)}

当前原型任务：
{task}

Producer 初始拆分：
{producer_plan}

已有上游上下文：
{prior_context}

Dynamic module plan:
{render_module_plan(selected_modules)}

Workflow ordering rule:
- Design agents must output detailed module-level specs and map each module to the responsible code-output agents.
- Engineering agents must output code specs before any Editor MCP scene/entity/prefab work.
- Editor-facing agents must not assume custom C++ components exist until BuildMasterAgent reports a successful Editor build.
- The orchestrator is forbidden from writing game design or game code; all game content must come from MAF agent outputs.
{ebus_note}
{codegen_note}
{editor_action_note}
{design_doc_note}
{data_loader_note}
{runtime_script_note}

请只输出你负责的交付物：
- 你理解的目标。
- 当前需求如何兼容已有系统，特别是道具、背包、交互、数据和 EBus 契约。
- 你要交付的具体清单。
- 依赖哪些其他 Agent 或 O3DE/MCP 能力。
- 风险、验证方式、下一步执行建议。
- 如果需要 MCP 操作 Editor，请标记为 dry-run / needs approval，不要假设已经执行。
- 如需提问，必须遵守询问深度限制；不能要求开启无限追问流程。

要求：中文，结构化，具体到 O3DE/XXProject 的实现方向。
""".strip()


def _module_focused_prompt(
    code_agent_name: str,
    module: GameSystemModule,
    task: str,
    producer_plan: str,
    prior_context: str,
    project_memory: str,
    *,
    covered_module_ids: tuple[str, ...],
    other_picked_module_ids: tuple[str, ...],
    deferred_module_ids: tuple[str, ...],
    ask_depth: str,
    max_agent_runs: int,
    skipped_agents: tuple[str, ...],
    mode: str = "new",
    module_source_snapshot: str = "",
    target_components: tuple[str, ...] = (),
    change_summary: str = "",
    module_design_docs: str = "",
) -> str:
    """A single-module focused prompt that keeps each per-module call small.

    For ``GameplayProgrammerAgent`` and ``EngineIntegrationAgent`` the prompt
    requires a strict single-module ``o3de_codegen_spec``. For other agents
    in PER_MODULE_CODE_AGENTS (currently ``ScriptingAgent``) it asks for a
    module-scoped scripting / exposure plan without forcing a JSON schema.
    """

    spec = get_agent_spec(code_agent_name)
    is_codegen_emitter = code_agent_name in CODEGEN_SPEC_EMITTERS
    # On-disk folder name follows O3DE PascalCase convention. ``module.module_id``
    # stays snake_case (it's the keyword-routing id), but anywhere a path appears
    # in the prompt — and in the spec JSON's path/cmake/include fields — agents
    # must use the PascalCase form to avoid spawning a duplicate sibling folder.
    folder = _module_folder_name(module.module_id)

    design_docs_block = ""
    if module_design_docs:
        design_docs_block = (
            "\n## 该模块已落地的设计文档（必读，写代码时数值/接口必须对齐）\n"
            f"{module_design_docs}\n"
            "**约束**：上面的数值表 / 契约 / 节奏定义是真相源。如果你写的代码默认值跟"
            "文档对不上，工作流会在 review 时报告差异。优先级：design_doc > 你的临时直觉。\n"
        )

    data_loader_hint = ""
    if is_codegen_emitter and module_design_docs:
        data_loader_hint = (
            "\n## 可选：把数值外置成 data_loader\n"
            "如果设计文档里有大量可调数值，**强烈建议**用 `o3de_data_loader_spec` 把它们抽进一个"
            "reflect-struct config，让 designer 在 Editor Property Tree 里改不用重编译。"
            "schema 见后面的 prompt block。\n"
        )

    common_include_rules = (
        "include 路径硬规则：\n"
        "   - .cpp 引用同目录 .h 用 basename：`#include \"Foo.h\"`。**不要**写 `#include \"Source/Foo.h\"`、`#include \"Module/Foo.h\"` 或 `#include \"X/Foo.h\"`。\n"
        "   - public header（在 Gem/Include/XXProject/）从任何位置引用，统一用 angle-bracket：`#include <XXProject/FooBus.h>`，与现有 XXProjectBus.h 保持一致。\n"
        "   - 系统 / 三方库用 `<AzCore/...>` / `<AzFramework/...>` 等。\n"
        f"   - **模块文件夹必须用 PascalCase**：`Gem/Source/{folder}/...`（不是 `Gem/Source/{module.module_id}/...`）。"
        "工作流会强制规范化路径，但请直接写对省一次 rewrite。\n"
        "   - **用任何 `AZ::*` / `AZStd::*` / `AzFramework::*` / `AzPhysics::*` / `Physics::*` 类型必须配对应 `<AzCore/...>` / `<AzFramework/...>` include，否则 MSVC 直接 C2039 编不过**。常见映射：\n"
        "     • `AZ::Vector2/3/4` → `<AzCore/Math/Vector{2,3,4}.h>`，`AZ::Quaternion` → `<AzCore/Math/Quaternion.h>`，`AZ::Transform` → `<AzCore/Math/Transform.h>`，`AZ::Color` → `<AzCore/Math/Color.h>`，`AZ::Aabb` → `<AzCore/Math/Aabb.h>`\n"
        "     • `AZ::Entity` → `<AzCore/Component/Entity.h>`，`AZ::EntityId` → `<AzCore/Component/EntityId.h>`，`AZ::Component` → `<AzCore/Component/Component.h>`，`AZ::TickBus` → `<AzCore/Component/TickBus.h>`，`AZ::TransformBus` → `<AzCore/Component/TransformBus.h>`\n"
        "     • `AZ::SerializeContext` → `<AzCore/Serialization/SerializeContext.h>`，`AZ::EditContext` → `<AzCore/Serialization/EditContext.h>`，`AZ::BehaviorContext` → `<AzCore/RTTI/BehaviorContext.h>`，`AZ::SystemAllocator` → `<AzCore/Memory/SystemAllocator.h>`\n"
        "     • `AZStd::string` → `<AzCore/std/string/string.h>`，`AZStd::vector` → `<AzCore/std/containers/vector.h>`，`AZStd::unordered_map` → `<AzCore/std/containers/unordered_map.h>`，`AZStd::function` → `<AzCore/std/functional.h>`\n"
        "     • `AzFramework::InputChannelEventListener` → `<AzFramework/Input/Events/InputChannelEventListener.h>`，`AzFramework::InputDeviceKeyboard` → `<AzFramework/Input/Devices/Keyboard/InputDeviceKeyboard.h>`，`Physics::CharacterRequestBus` → `<AzFramework/Physics/CharacterBus.h>`\n"
        "     工作流会自动补这一份表里漏掉的 include，但表外的类型（自定义 EBus、组件类等）还是要你自己写对。\n"
    )

    # Mode-aware override: if mode != "new", build a different scope/output block.
    if mode == "extending" and is_codegen_emitter:
        target_str = ", ".join(target_components) if target_components else "(by your choice)"
        snapshot_block = (
            "## 本模块当前已有源代码（必读后再写新文件）\n"
            f"{module_source_snapshot}\n"
        )
        scope_block = (
            "## 单模块旁补工作单 (mode=extending，本轮硬约束)\n"
            f"用户的本轮意图：**{change_summary or '在已有模块下加新组件'}**\n"
            f"目标新增组件: {target_str}\n\n"
            f"你的角色：在 `Gem/Source/{folder}/` 下产 1 对**全新名字**的 .h/.cpp，**不要改老文件**。\n"
            "**禁止做的事**：\n"
            "  - 不要改老的任何 .h/.cpp 文件（一行都不能动）。\n"
            "  - 不要使用与老文件重名的 path（agent 容易写成同名导致 apply 报错）。\n"
            "  - 不要在 Gem/Include/XXProject/ 下写文件（那是 EngineIntegrationAgent 的事）。\n"
            "**协作约定**：通过老 EBus 接口（见上面快照）跟老组件沟通；如果需要新 EBus，让 EngineIntegrationAgent 同轮发布。\n"
        )
        output_rules = (
            "输出硬限制：\n"
            f"1. 输出 **`o3de_codegen_addition_spec`**（不是 codegen_spec），modules 等于 [\"{module.module_id}\"]。\n"
            f"2. files[] 至多 4 个（即 ≤ 2 对 .h/.cpp）：全新名字的 .h/.cpp 对在 `Gem/Source/{folder}/`，**path 不能跟老文件重名**，**.cpp 必须配同名 .h**否则被 companion-header 校验拒掉。\n"
            "3. 单文件 content ≤ 400 行，复杂逻辑 stub。\n"
            "4. validation_notes ≤ 6 条。\n"
            "5. 严禁占位符。严禁 deferred / other_picked 模块。\n"
            "6. " + common_include_rules
        )
        codegen_block = _codegen_spec_prompt_block(code_agent_name).replace(
            "o3de_codegen_spec", "o3de_codegen_addition_spec"
        )
        return f"""
你是 {spec.name}，角色是 {spec.role}。

{_memory_prompt_block(project_memory)}
{_ask_policy_block(ask_depth)}
{_execution_policy_block(max_agent_runs, skipped_agents)}

当前原型任务：
{task}

Producer 初始拆分：
{producer_plan}

已有上游上下文（按 phase 截取）：
{prior_context}

{snapshot_block}
{design_docs_block}
{scope_block}

{output_rules}
{codegen_block}
{data_loader_hint}
{_data_loader_spec_prompt_block(code_agent_name)}
""".strip()

    if mode == "modifying" and is_codegen_emitter:
        target_str = ", ".join(target_components) if target_components else "(by your choice)"
        snapshot_block = (
            "## 本模块当前已有源代码（必读后再出 patch_spec）\n"
            f"{module_source_snapshot}\n"
        )
        scope_block = (
            "## 单模块改老文件工作单 (mode=modifying，本轮硬约束)\n"
            f"用户的本轮意图：**{change_summary or '在已有组件上改字段或方法'}**\n"
            f"目标修改组件: {target_str}\n\n"
            f"你的角色：通过 **`o3de_codegen_patch_spec`** 用锚点 patch 老文件，**不要重新输出整文件**。\n"
            "**禁止做的事**：\n"
            "  - 不要输出 `o3de_codegen_spec` 或 `o3de_codegen_addition_spec`。\n"
            "  - 不要重新写整个 .h/.cpp（哪怕复制原文件 99% 一字不差）。\n"
            "  - 锚点不能是无意义短句（比如 `void Activate()`）；必须是文件里**唯一出现一次**的 substring。\n"
            "**协作约定**：每条 op 的 anchor 必须在目标文件全文里**严格出现 1 次**，否则 apply 会拒绝执行。\n"
        )
        output_rules = (
            "输出硬限制：\n"
            "1. 输出 **`o3de_codegen_patch_spec`** JSON，外面用 ```json fence 包好。\n"
            f"2. patches[].target_file 必须指向上面源代码快照里**真实存在**的文件。\n"
            "3. ops[].op 只能是 `insert_after` / `insert_before` / `replace_block`。\n"
            "4. `insert_after` / `insert_before` 必须给 `anchor_unique_text`（文件中唯一出现的一段文本，建议 30-80 字符长，包含具体类名/字段名让其唯一）+ `insert` 文本。\n"
            "5. `replace_block` 必须给 `anchor_start_text` + `anchor_end_text`（标记被替换块的开始和结束）+ `replacement` 新内容。\n"
            "6. 单 patch 最多 6 个 ops；validation_notes ≤ 5 条。\n"
            "7. 不要触及 deferred / other_picked 模块。\n"
            "8. " + common_include_rules
        )
        return f"""
你是 {spec.name}，角色是 {spec.role}。

{_memory_prompt_block(project_memory)}
{_ask_policy_block(ask_depth)}
{_execution_policy_block(max_agent_runs, skipped_agents)}

当前原型任务：
{task}

Producer 初始拆分：
{producer_plan}

已有上游上下文：
{prior_context}

{snapshot_block}
{design_docs_block}
{scope_block}

{output_rules}

# Patch spec 模板

```json
{{
  "o3de_codegen_patch_spec": {{
    "version": 1,
    "summary": "Add OwnerEntityId field to MountComponent for ownership binding",
    "source_agents": ["{code_agent_name}"],
    "modules": ["{module.module_id}"],
    "patches": [
      {{
        "target_file": "Gem/Source/{folder}/MountComponent.h",
        "ops": [
          {{
            "op": "insert_after",
            "anchor_unique_text": "AZ::EntityId m_riderEntityId;",
            "insert": "        AZ::EntityId m_ownerEntityId;"
          }}
        ]
      }}
    ],
    "validation_notes": ["..."]
  }}
}}
```
""".strip()

    # Default path: mode == "new" (or non-codegen-emitter agent in extending/modifying)
    if code_agent_name == "GameplayProgrammerAgent":
        scope_block = (
            "## 单模块 Runtime Component 工作单 (本轮硬约束)\n"
            f"你的角色：在 `Gem/Source/{folder}/` 下产出 1 对 runtime Component .h/.cpp。\n"
            "**禁止做的事**：\n"
            "  - 不要在 Gem/Include/XXProject/ 下写 EBus header（那是 EngineIntegrationAgent 本轮的责任）。\n"
            "  - 不要重复 EngineIntegrationAgent 即将实现的 EBus 契约 / 接口。\n"
            "  - 不要碰 deferred / other_picked 模块。\n"
            "**协作约定**：如果你要用某个 EBus（例如 SoulsPlayerDataBus），在 `#include <XXProject/SoulsPlayerDataBus.h>` 引用并假设它在本轮由 EngineIntegrationAgent 同步落地。如果引用了一个谁都没生成的 header，本轮你的 .cpp 会被 preflight 单独 skip，但你的 .h 仍会落地。\n"
        )
        output_rules = (
            "输出硬限制（违反任何一条会被工作流拒绝）：\n"
            f"1. o3de_codegen_spec.modules 必须等于 [\"{module.module_id}\"]。\n"
            f"2. files[] 至多 6 个（即 ≤ 3 对 .h/.cpp），路径前缀必须是 `Gem/Source/{folder}/`。**每个 .cpp 必须配对应 .h**，否则那对会被 companion-header 校验整对拒掉。**不要**输出 EBus header（那是 EngineIntegrationAgent 的）。\n"
            "3. 单文件 content ≤ 400 行；复杂方法用 stub（`AZ_TracePrintf(...)` + `// TODO(next-round): expand`）兜底，但**核心数据成员、构造、Reflect、Activate/Deactivate 必须真实实现**，不能整段 stub。\n"
            f"4. 优先实现该模块最核心的 1-3 个 Component，常见组合：主 Component + 状态 / 数据 / 子系统辅助 Component。其他 Component 在 validation_notes 里列为 `deferred to next run for module={module.module_id}`。\n"
            "5. validation_notes ≤ 6 条短句；JSON 外的 markdown ≤ 300 字符。\n"
            "6. 严禁占位符（'...'、'见下方'、'omitted'、'省略' 等）。\n"
            "7. " + common_include_rules
        )
        codegen_block = _codegen_spec_prompt_block(code_agent_name)
    elif code_agent_name == "EngineIntegrationAgent":
        scope_block = (
            "## 单模块 EBus + Glue 工作单 (本轮硬约束)\n"
            f"你的角色：为该模块发布 EBus 契约 + 必要的 glue。EBus header 应该出现在 `Gem/Include/XXProject/` 下（和现有 XXProjectBus.h 同目录）。\n"
            "**禁止做的事**：\n"
            "  - 不要重复 GameplayProgrammerAgent 本轮的 runtime Component 实现。\n"
            "  - 不要把 Component .cpp 写在 `Gem/Include/`。Include 是 public header 区域，不放实现。\n"
            "  - 不要碰 deferred / other_picked 模块。\n"
            "**协作约定**：你的 EBus header 文件名要被 GameplayProgrammerAgent 的 .cpp 用 `#include <XXProject/<BusName>Bus.h>` 引用。**优先输出 EBus header**，glue cpp 可选。如果本模块不需要新 EBus（例如纯 stub Component），就在 validation_notes 里说明，不要硬塞 spec。\n"
        )
        output_rules = (
            "输出硬限制（违反任何一条会被工作流拒绝）：\n"
            f"1. o3de_codegen_spec.modules 必须等于 [\"{module.module_id}\"]。\n"
            "2. files[] 至多 4 个，组合形式之一：\n"
            "   - 单 / 多 EBus header：1-3 个 .h 在 `Gem/Include/XXProject/<BusName>Bus.h`（同模块可拆 Request / Notification / Config 三个 bus）\n"
            "   - EBus + glue：上述 .h + 1 个可选 glue .cpp 在 `Gem/Source/<module>/<Glue>.cpp`（**glue .cpp 必须配同名 .h，否则被 companion 校验拒掉**）\n"
            "   - 如本模块本轮不需要新 EBus，files[] 留空，把 spec 信息全部放 validation_notes。\n"
            "3. EBus header 必须 #pragma once、namespace XXProject、用 AZ::EBus + EBusTraits 模式，参考现有 `Gem/Include/XXProject/XXProjectBus.h` 风格。\n"
            "4. 单文件 content ≤ 400 行。\n"
            "5. validation_notes ≤ 6 条；JSON 外 markdown ≤ 300 字符。\n"
            "6. 严禁占位符；EBus event 签名必须完整。\n"
            "7. " + common_include_rules
        )
        codegen_block = _codegen_spec_prompt_block(code_agent_name)
    else:  # ScriptingAgent or other agents in PER_MODULE_CODE_AGENTS
        scope_block = (
            "## 单模块脚本/暴露工作单 (本轮硬约束)\n"
            "你的角色：BehaviorContext 暴露需求 + Lua 脚本 + ScriptEvents 资产定义（**不含 ScriptCanvas**）。\n"
            "**禁止做的事**：\n"
            "  - 不要输出 runtime C++ Component（Gameplay 负责）。\n"
            "  - 不要输出 EBus header（EngineIntegration 负责）。\n"
            "  - 不要输出 o3de_codegen_spec（你不是 spec emitter）。\n"
            "  - **不要输出 ScriptCanvas（.scriptcanvas）图形脚本资产**。本项目策略：游戏脚本面只用 Lua + ScriptEvents，不用可视化图形脚本。\n"
            "**可以落地的工件**：\n"
            "  - 可运行的 .lua 文件（kind=`lua_runtime`）→ `Assets/Scripts/`\n"
            "  - .scriptevents 资产（kind=`scriptevents`）→ `Assets/Scripts/`，用于声明跨脚本事件契约由 Lua + EBus 实现\n"
            "  这两类必须用 `o3de_runtime_script_spec` 包起来，否则代码块只是文本不会写入磁盘。\n"
        )
        output_rules = (
            "输出硬限制：\n"
            f"1. 仅围绕模块 {module.module_id} 输出脚本暴露需求；不要触及其他模块。\n"
            "2. 标注每个暴露点是 BehaviorContext / Lua / ScriptEvents 中的哪种；不要给 ScriptCanvas 留位置。\n"
            "3. 涉及 EBus 的暴露由 EngineIntegrationAgent 审核，本轮列出草案即可。\n"
            "4. 凡是真正要落到 `Assets/Scripts/` 的 .lua 或 .scriptevents 文件，必须封装在 `o3de_runtime_script_spec` JSON 块里（kind=`lua_runtime` 或 `scriptevents`）；只贴 ```lua 代码块不会被写入磁盘。`scriptcanvas` 这个 kind 已禁用，validate 层会拒绝。\n"
            "5. **设计/暴露说明 ≤ 1500 字符**，列表式短句即可；可运行脚本本体不计入此预算。\n"
        )
        codegen_block = ""

    return f"""
你是 {spec.name}，角色是 {spec.role}。

{_memory_prompt_block(project_memory)}

{_ask_policy_block(ask_depth)}

{_execution_policy_block(max_agent_runs, skipped_agents)}

当前原型任务：
{task}

Producer 初始拆分：
{producer_plan}

已有上游上下文（按 phase 截取，重要内容已压缩）：
{prior_context}
{design_docs_block}
{scope_block}
模块 ID:        {module.module_id}
模块标题:       {module.title}
所属 phase:     {module.phase}
依赖前置模块:   {', '.join(module.dependencies) or '无'}
设计责任 Agent: {', '.join(module.design_agents)}
代码责任 Agent: {', '.join(module.code_agents)}
内容责任 Agent: {', '.join(module.content_agents) or '无'}

历史已落地的代码模块（不要重复实现）:           {', '.join(covered_module_ids) or '无'}
本轮其他被挑中、不归你负责的模块:               {', '.join(other_picked_module_ids) or '无'}
本轮 deferred 模块（下一轮再做，本轮严禁触及）: {', '.join(deferred_module_ids) or '无'}

{output_rules}
{codegen_block}
{data_loader_hint}
{_data_loader_spec_prompt_block(code_agent_name)}
{_runtime_script_spec_prompt_block(code_agent_name)}
""".strip()


def _final_prompt(
    task: str,
    context: str,
    selected_modules: tuple[GameSystemModule, ...],
    project_memory: str,
    *,
    ask_depth: str,
    max_agent_runs: int,
    skipped_agents: tuple[str, ...],
) -> str:
    return f"""
你是 ProducerAgent。以下是多个 MAF Agent 对同一个 O3DE 游戏原型任务的执行输出。

{_memory_prompt_block(project_memory)}

{_ask_policy_block(ask_depth)}

{_execution_policy_block(max_agent_runs, skipped_agents)}

当前原型任务：
{task}

Agent 输出：
{context}

Dynamic module plan:
{render_module_plan(selected_modules)}

请汇总为一份首轮可执行计划：
1. 当前任务和已有项目记忆的兼容结论。
2. 原型一句话定义。
3. 工作流阶段，按顺序列出。
4. 每个阶段的责任 Agent、输入、输出、验收标准。
5. MCP/O3DE Editor 后续可执行动作清单，全部保持 needs approval。
6. 工程侧 EBus 契约治理点。
7. 首轮建议先做的 5-10 个任务。
8. 本轮需要写入长期记忆的系统决策。
9. 仍需用户回答的问题，数量必须遵守询问深度限制；不要要求继续无限循环。
10. 如果上游 Agent 输出了 o3de_codegen_spec JSON，请原样保留并汇总，不要改写成纯文字。
11. 如果上游 Agent 输出了 editor_action_spec JSON，请原样保留并汇总，不要改写成纯文字。
12. 按 Dynamic module plan 输出模块级交付矩阵：模块、设计 Agent、代码输出 Agent、依赖、当前 phase、是否已具备 codegen spec。
13. 明确写出：Editor MCP 场景/Entity 阶段必须等待代码生成和 Editor 编译成功。

要求：中文，清晰、能直接作为项目推进文档。本轮结束后必须停止。
""".strip()


def _post_build_mcp_prompt(
    agent_name: str,
    task: str,
    producer_plan: str,
    selected_modules: tuple[GameSystemModule, ...],
    project_memory: str,
    *,
    available_built_components: tuple[str, ...],
    just_built_components: tuple[str, ...],
    picked_module_ids: tuple[str, ...],
    ask_depth: str,
    max_agent_runs: int,
    skipped_agents: tuple[str, ...],
) -> str:
    spec = get_agent_spec(agent_name)
    historical = ", ".join(available_built_components) or "(none)"
    just_built = ", ".join(just_built_components) or "(none)"
    picked = ", ".join(picked_module_ids) or "(none)"
    return f"""
你是 {spec.name}。**本轮 codegen 已落地、Editor 已重新编译通过**，现在轮到你产出可执行的 Editor MCP 计划。

{_memory_prompt_block(project_memory)}

{_ask_policy_block(ask_depth)}

{_execution_policy_block(max_agent_runs, skipped_agents)}

当前原型任务：
{task}

Producer 初始拆分：
{producer_plan}

Dynamic module plan:
{render_module_plan(selected_modules)}

# 现在可挂的组件（关键信息）

历史已编译进 Editor 的项目自定义组件：
  {historical}

本轮 codegen 新增、Editor 已重新编译进去的组件：
  {just_built}

加上所有 engine 内置组件（TransformComponent / MeshComponent / PhysXCollider / Camera / Light 等）。

本轮重点 picked module: {picked}

# 你这一轮的工作

输出一个聚焦的 `editor_action_spec` JSON，**核心目标是把上面"本轮新增组件"挂到对应 Entity 上让 codegen 真正生效**。

输出限制：
1. 只输出 1 个 `editor_action_spec` JSON，包在 ```json fence 里。
2. actions 数量控制在 5-12 之间，每个 action 都要有清晰 reason。
3. 不要复述本轮已经在第一轮 specialist 阶段输出过的设计内容；本轮纯 MCP plan。
4. **所有 component_name / component_type_id 必须来自上面"可挂的组件清单"**。**严禁引用清单外的项目自定义组件**——那会让 preflight skip。
5. 如果你不是 LevelDesigner / EditorTools / EnvironmentArt / Lighting 的关注面，actions 列表可以留空、用 validation_notes 简短说明。
6. dry_run 永远写 true（workflow 强制）。
7. 总输出 ≤ 4000 字符。

{_editor_action_spec_prompt_block(agent_name)}
""".strip()


async def run_post_build_mcp_pass(
    *,
    task: str,
    producer_plan: str,
    selected_modules: tuple[GameSystemModule, ...],
    project_memory: str,
    available_built_components: tuple[str, ...],
    just_built_components: tuple[str, ...],
    picked_module_ids: tuple[str, ...],
    env_file: str | Path | None = None,
    ask_depth: str = "basic",
    max_agent_runs: int = DEFAULT_MAX_AGENT_RUNS,
    skipped_agents: tuple[str, ...] = (),
    progress_callback: Callable[[str], None] | None = None,
) -> tuple[AgentExecution, ...]:
    """Re-invoke the editor-facing agents after the Editor build passes.

    Each agent gets a focused prompt that lists the components actually compiled
    into the running Editor (historical + just-built). Their job is to emit a
    refreshed ``editor_action_spec`` that *attaches the newly built components* to
    entities — which the first specialist pass cannot do because it had to assume
    the Editor wasn't rebuilt yet. Returns the executions so the caller can feed
    them into ``build_editor_action_plan``.
    """

    client, _config = create_chat_client(env_file)
    timeout_seconds = _resolve_agent_timeout_seconds()
    max_tokens = _resolve_agent_max_tokens()

    executions: list[AgentExecution] = []
    total = len(POST_BUILD_MCP_AGENTS)
    for index, agent_name in enumerate(POST_BUILD_MCP_AGENTS, start=1):
        agent = _make_agent(agent_name, client)
        prompt = _post_build_mcp_prompt(
            agent_name,
            task,
            producer_plan,
            selected_modules,
            project_memory,
            available_built_components=available_built_components,
            just_built_components=just_built_components,
            picked_module_ids=picked_module_ids,
            ask_depth=ask_depth,
            max_agent_runs=max_agent_runs,
            skipped_agents=skipped_agents,
        )
        _emit_progress(progress_callback, f"[POST-BUILD {index}/{total}] {agent_name} started")
        output = await _run_agent(
            agent,
            prompt,
            agent_name=agent_name,
            timeout_seconds=timeout_seconds,
            max_tokens=max_tokens,
        )
        executions.append(AgentExecution(agent_name, "post-build-mcp", output))
        _emit_progress(progress_callback, f"[POST-BUILD {index}/{total}] {agent_name} finished")
    return tuple(executions)


def run_post_build_mcp_pass_sync(
    *,
    task: str,
    producer_plan: str,
    selected_modules: tuple[GameSystemModule, ...],
    project_memory: str,
    available_built_components: tuple[str, ...],
    just_built_components: tuple[str, ...],
    picked_module_ids: tuple[str, ...],
    env_file: str | Path | None = None,
    ask_depth: str = "basic",
    max_agent_runs: int = DEFAULT_MAX_AGENT_RUNS,
    skipped_agents: tuple[str, ...] = (),
    progress_callback: Callable[[str], None] | None = None,
) -> tuple[AgentExecution, ...]:
    return asyncio.run(
        run_post_build_mcp_pass(
            task=task,
            producer_plan=producer_plan,
            selected_modules=selected_modules,
            project_memory=project_memory,
            available_built_components=available_built_components,
            just_built_components=just_built_components,
            picked_module_ids=picked_module_ids,
            env_file=env_file,
            ask_depth=ask_depth,
            max_agent_runs=max_agent_runs,
            skipped_agents=skipped_agents,
            progress_callback=progress_callback,
        )
    )


async def run_prototype_workflow(
    task: str,
    *,
    env_file: str | Path | None = None,
    depth: str = "standard",
    memory_dir: str | Path | None = None,
    use_memory: bool = True,
    save_memory: bool = True,
    ask_depth: str = "basic",
    max_agent_runs: int = DEFAULT_MAX_AGENT_RUNS,
    codegen_modules_per_run: int = DEFAULT_CODEGEN_MODULES_PER_RUN,
    progress_callback: Callable[[str], None] | None = None,
) -> PrototypeWorkflowResult:
    task = task.strip()
    if not task:
        raise ValueError("Prototype task is empty.")
    if depth not in {"compact", "standard", "full"}:
        raise ValueError("depth must be compact, standard, or full.")
    if codegen_modules_per_run < 0:
        raise ValueError("codegen_modules_per_run must be >= 0.")
    validate_workflow_limits(ask_depth=ask_depth, max_agent_runs=max_agent_runs)

    client, config = create_chat_client(env_file)
    timeout_seconds = _resolve_agent_timeout_seconds()
    max_tokens = _resolve_agent_max_tokens()
    selected_modules = infer_game_modules(task, depth=depth)
    requested_agents = select_prototype_agents(task, depth=depth)
    selected_agents, skipped_agents = cap_selected_agents(requested_agents, max_agent_runs=max_agent_runs)
    memory_store = ProjectMemoryStore(memory_dir)
    project_memory = memory_store.load_context(selected_agents) if use_memory else ""
    agents = {name: _make_agent(name, client) for name in selected_agents}

    covered_module_ids = memory_store.get_covered_module_ids() if use_memory else ()
    applied_components = memory_store.get_applied_components() if use_memory else ()
    project_source_tree = _get_project_source_tree_summary()

    # Pre-intake picker (no revisit yet). Used for the initial budget display only;
    # we recompute after intake parses intent_classification so revisited modules
    # actually flow through the module loop.
    picked_modules, deferred_modules = select_codegen_modules(
        selected_modules,
        covered_module_ids=covered_module_ids,
        max_per_run=codegen_modules_per_run,
    )
    module_loop_agents = agents_in_module_codegen_loop(picked_modules, agents.keys())
    module_loop_calls = sum(
        sum(1 for n in m.code_agents if n in agents) for m in picked_modules
    )

    executions: list[AgentExecution] = []
    control_flow_calls = sum(
        1 for name in ("GameDirectorAgent", "CreativeDirectorAgent", "TechnicalDirectorAgent", "BuildMasterAgent")
        if name in agents
    )
    specialist_calls = sum(
        1 for name in selected_agents
        if name not in CONTROL_FLOW and name not in module_loop_agents
    )
    total_model_calls = 1 + control_flow_calls + module_loop_calls + specialist_calls + 1
    model_call_index = 1

    _emit_progress(progress_callback, f"[{model_call_index}/{total_model_calls}] ProducerAgent intake started")
    producer_plan = await _run_agent(
        agents["ProducerAgent"],
        _intake_prompt(
            task,
            selected_agents,
            selected_modules,
            project_memory,
            ask_depth=ask_depth,
            max_agent_runs=max_agent_runs,
            skipped_agents=skipped_agents,
            project_source_tree=project_source_tree,
            covered_module_ids=covered_module_ids,
            applied_components=applied_components,
        ),
        agent_name="ProducerAgent",
        timeout_seconds=timeout_seconds,
        max_tokens=max_tokens,
    )
    executions.append(AgentExecution("ProducerAgent", "intake", producer_plan))
    _emit_progress(progress_callback, f"[{model_call_index}/{total_model_calls}] ProducerAgent intake finished")
    model_call_index += 1

    # Parse Producer's intent_classification and recompute picker with revisit.
    # If intent classification missing or empty, picker behaviour stays as before.
    intent_classification = _parse_intent_classification(producer_plan)
    revisit_modules = _compute_revisit_modules(intent_classification, covered_module_ids)
    if revisit_modules:
        picked_modules, deferred_modules = select_codegen_modules(
            selected_modules,
            covered_module_ids=covered_module_ids,
            max_per_run=codegen_modules_per_run,
            revisit_modules=revisit_modules,
        )
        module_loop_agents = agents_in_module_codegen_loop(picked_modules, agents.keys())
        # Recompute total to keep progress markers honest. Specialist count drops
        # by however many code agents got pulled into the module loop now.
        module_loop_calls = sum(
            sum(1 for n in m.code_agents if n in agents) for m in picked_modules
        )
        specialist_calls = sum(
            1 for name in selected_agents
            if name not in CONTROL_FLOW and name not in module_loop_agents
        )
        total_model_calls = 1 + control_flow_calls + module_loop_calls + specialist_calls + 1
        _emit_progress(
            progress_callback,
            f"[INTENT] revisit_modules={list(revisit_modules)}; total_model_calls updated to {total_model_calls}",
        )
    module_modes = _classify_modules(
        picked_modules,
        covered_module_ids=covered_module_ids,
        intent_classification=intent_classification,
    )

    for agent_name in ("GameDirectorAgent", "CreativeDirectorAgent", "TechnicalDirectorAgent", "BuildMasterAgent"):
        if agent_name not in agents:
            continue
        context = _compact_context(executions)
        _emit_progress(progress_callback, f"[{model_call_index}/{total_model_calls}] {agent_name} control-routing started")
        output = await _run_agent(
            agents[agent_name],
            _agent_prompt(
                agent_name,
                task,
                producer_plan,
                selected_modules,
                context,
                project_memory,
                ask_depth=ask_depth,
                max_agent_runs=max_agent_runs,
                skipped_agents=skipped_agents,
            ),
            agent_name=agent_name,
            timeout_seconds=timeout_seconds,
            max_tokens=max_tokens,
        )
        executions.append(AgentExecution(agent_name, "control-routing", output))
        _emit_progress(progress_callback, f"[{model_call_index}/{total_model_calls}] {agent_name} control-routing finished")
        model_call_index += 1

    picked_module_ids = tuple(m.module_id for m in picked_modules)
    deferred_module_ids = tuple(m.module_id for m in deferred_modules)

    for module in picked_modules:
        other_picked_ids = tuple(mid for mid in picked_module_ids if mid != module.module_id)
        mode = module_modes.get(module.module_id, "new")
        target_components = _intent_target_components_for(module.module_id, intent_classification)
        change_summary = _intent_change_summary_for(module.module_id, intent_classification)
        if mode in {"extending", "modifying"}:
            module_source_snapshot = _get_module_source_snapshot(
                module.module_id,
                full_files=tuple(),
            )
        else:
            module_source_snapshot = ""
        # Read design docs the design-category agents previously emitted for this
        # module. Inject the actual markdown content so codegen agents see real
        # numbers (BalanceTable, EBus contracts, tuning values) instead of
        # guessing — this is the chain that closes the design→code gap.
        module_design_docs = _read_module_design_docs(memory_store, module.module_id) if use_memory else ""
        for agent_name in module.code_agents:
            if agent_name not in agents:
                continue
            phase_label = f"module-codegen[{mode}]:{module.module_id}"
            context = _compact_context(executions)
            _emit_progress(
                progress_callback,
                f"[{model_call_index}/{total_model_calls}] {agent_name} {phase_label} started",
            )
            output = await _run_agent(
                agents[agent_name],
                _module_focused_prompt(
                    agent_name,
                    module,
                    task,
                    producer_plan,
                    context,
                    project_memory,
                    covered_module_ids=covered_module_ids,
                    other_picked_module_ids=other_picked_ids,
                    deferred_module_ids=deferred_module_ids,
                    ask_depth=ask_depth,
                    max_agent_runs=max_agent_runs,
                    skipped_agents=skipped_agents,
                    mode=mode,
                    module_source_snapshot=module_source_snapshot,
                    target_components=target_components,
                    change_summary=change_summary,
                    module_design_docs=module_design_docs,
                ),
                agent_name=agent_name,
                timeout_seconds=timeout_seconds,
                max_tokens=max_tokens,
            )
            executions.append(AgentExecution(agent_name, phase_label, output))
            _emit_progress(
                progress_callback,
                f"[{model_call_index}/{total_model_calls}] {agent_name} {phase_label} finished",
            )
            model_call_index += 1

    for agent_name in selected_agents:
        if agent_name in CONTROL_FLOW:
            continue
        if agent_name in module_loop_agents:
            continue
        context = _compact_context(executions)
        _emit_progress(progress_callback, f"[{model_call_index}/{total_model_calls}] {agent_name} specialist-execution started")
        output = await _run_agent(
            agents[agent_name],
            _agent_prompt(
                agent_name,
                task,
                producer_plan,
                selected_modules,
                context,
                project_memory,
                ask_depth=ask_depth,
                max_agent_runs=max_agent_runs,
                skipped_agents=skipped_agents,
            ),
            agent_name=agent_name,
            timeout_seconds=timeout_seconds,
            max_tokens=max_tokens,
        )
        executions.append(AgentExecution(agent_name, "specialist-execution", output))
        _emit_progress(progress_callback, f"[{model_call_index}/{total_model_calls}] {agent_name} specialist-execution finished")
        model_call_index += 1

    final_context = _compact_context(executions, max_chars=24000)
    _emit_progress(progress_callback, f"[{model_call_index}/{total_model_calls}] ProducerAgent final-summary started")
    final_report = await _run_agent(
        agents["ProducerAgent"],
        _final_prompt(
            task,
            final_context,
            selected_modules,
            project_memory,
            ask_depth=ask_depth,
            max_agent_runs=max_agent_runs,
            skipped_agents=skipped_agents,
        ),
        agent_name="ProducerAgent",
        timeout_seconds=timeout_seconds,
        max_tokens=max_tokens,
    )
    _emit_progress(progress_callback, f"[{model_call_index}/{total_model_calls}] ProducerAgent final-summary finished")

    result = PrototypeWorkflowResult(
        task=task,
        selected_agents=selected_agents,
        selected_modules=selected_modules,
        executions=tuple(executions),
        final_report=final_report,
        model_summary=config.public_summary(),
        memory_enabled=use_memory and save_memory,
        memory_path=memory_store.memory_dir.as_posix() if use_memory else None,
        ask_depth=ask_depth,
        max_agent_runs=max_agent_runs,
        skipped_agents=skipped_agents,
        picked_codegen_modules=picked_module_ids,
        deferred_codegen_modules=deferred_module_ids,
        covered_codegen_modules=covered_module_ids,
    )
    if use_memory and save_memory:
        memory_store.append_result(result)
    return result


def run_prototype_workflow_sync(
    task: str,
    *,
    env_file: str | Path | None = None,
    depth: str = "standard",
    memory_dir: str | Path | None = None,
    use_memory: bool = True,
    save_memory: bool = True,
    ask_depth: str = "basic",
    max_agent_runs: int = DEFAULT_MAX_AGENT_RUNS,
    codegen_modules_per_run: int = DEFAULT_CODEGEN_MODULES_PER_RUN,
    progress_callback: Callable[[str], None] | None = None,
) -> PrototypeWorkflowResult:
    return asyncio.run(
        run_prototype_workflow(
            task,
            env_file=env_file,
            depth=depth,
            memory_dir=memory_dir,
            use_memory=use_memory,
            save_memory=save_memory,
            ask_depth=ask_depth,
            max_agent_runs=max_agent_runs,
            codegen_modules_per_run=codegen_modules_per_run,
            progress_callback=progress_callback,
        )
    )
