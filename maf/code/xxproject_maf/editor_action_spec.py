"""Editor MCP action spec parsing for the XXProject MAF workflow."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from typing import Any, Iterable, Mapping

from .mcp_tools import MCPToolGateway, ToolCallPlan, TOOLS_BY_NAME


@dataclass(frozen=True)
class EditorAction:
    actor: str
    tool: str
    arguments: Mapping[str, Any]
    reason: str = ""
    dry_run: bool = True


@dataclass
class EditorActionPlan:
    task: str
    title: str
    reason: str
    source_agents: list[str] = field(default_factory=list)
    actions: list[EditorAction] = field(default_factory=list)
    tool_plans: list[ToolCallPlan] = field(default_factory=list)
    validation_notes: list[str] = field(default_factory=list)

    @property
    def has_work(self) -> bool:
        return bool(self.tool_plans)


def build_editor_action_plan_from_result(result: Any, *, default_dry_run: bool = True) -> EditorActionPlan:
    task = str(getattr(result, "task", "") or "")
    texts: list[tuple[str, str]] = []
    final_report = str(getattr(result, "final_report", "") or "")
    if final_report:
        texts.append(("ProducerAgent", final_report))
    for execution in getattr(result, "executions", ()) or ():
        agent_name = str(getattr(execution, "agent_name", "UnknownAgent") or "UnknownAgent")
        output = str(getattr(execution, "output", "") or "")
        texts.append((agent_name, output))
    return build_editor_action_plan(task, texts, default_dry_run=default_dry_run)


def build_editor_action_plan(
    task: str,
    source: str | Iterable[tuple[str, str]] | None = None,
    *,
    default_dry_run: bool = True,
) -> EditorActionPlan:
    texts = _normalize_sources(source)
    gateway = MCPToolGateway(default_dry_run=default_dry_run)
    plan = EditorActionPlan(
        task=task,
        title="No Editor MCP action spec found",
        reason="MAF agents did not emit an explicit editor_action_spec block.",
    )

    seen_sources: set[str] = set()
    raw_specs: list[tuple[str, dict[str, Any]]] = []
    for agent_name, text in texts:
        for spec in _extract_editor_action_specs(text):
            raw_specs.append((agent_name, spec))

    if not raw_specs:
        plan.validation_notes.append("No Editor MCP dry-run actions will be planned.")
        return plan

    plan.title = "MAF agent Editor MCP dry-run plan"
    plan.reason = "Planned strictly from explicit editor_action_spec blocks emitted by the MAF workflow."
    for agent_name, spec in raw_specs:
        for source_agent in _as_string_list(spec.get("source_agents")) or [agent_name]:
            if source_agent not in seen_sources:
                plan.source_agents.append(source_agent)
                seen_sources.add(source_agent)
        if spec.get("summary"):
            plan.validation_notes.append(f"{agent_name}: {spec['summary']}")
        for note in _as_string_list(spec.get("validation_notes")):
            plan.validation_notes.append(f"{agent_name}: {note}")
        for action in _as_list(spec.get("actions")):
            _merge_action(plan, gateway, action, fallback_actor=agent_name)

    if not plan.has_work:
        plan.validation_notes.append("Editor action spec blocks were found, but no valid MCP tool calls passed validation.")
    return plan


def render_editor_action_plan_markdown(plan: EditorActionPlan) -> str:
    lines = [
        "## Editor MCP Action Plan",
        "",
        f"- Title: {plan.title}",
        f"- Reason: {plan.reason}",
        f"- Source agents: {', '.join(plan.source_agents) if plan.source_agents else 'none'}",
        "",
        "### Planned Tool Calls",
    ]
    if plan.tool_plans:
        for tool_plan in plan.tool_plans:
            lines.extend(
                [
                    f"- `{tool_plan.tool.name}` by `{tool_plan.actor}`",
                    f"  - dry_run: `{tool_plan.dry_run}`",
                    f"  - status: `{tool_plan.status}`",
                    f"  - risk: `{tool_plan.tool.risk.value}`",
                    f"  - approval: `{tool_plan.tool.approval.value}`",
                ]
            )
    else:
        lines.append("- none")
    lines.extend(["", "### Validation Notes"])
    lines.extend(f"- {note}" for note in plan.validation_notes) if plan.validation_notes else lines.append("- none")
    return "\n".join(lines).rstrip() + "\n"


def _merge_action(plan: EditorActionPlan, gateway: MCPToolGateway, action: Any, *, fallback_actor: str) -> None:
    if not isinstance(action, dict):
        plan.validation_notes.append(f"{fallback_actor}: skipped malformed editor action.")
        return
    tool_name = str(action.get("tool", "")).strip()
    if tool_name not in TOOLS_BY_NAME:
        plan.validation_notes.append(f"{fallback_actor}: skipped unknown MCP tool `{tool_name}`.")
        return
    actor = str(action.get("actor", "") or fallback_actor).strip()
    arguments = action.get("arguments", {})
    if not isinstance(arguments, dict):
        plan.validation_notes.append(f"{fallback_actor}: skipped `{tool_name}` because arguments must be an object.")
        return
    requested_dry_run = bool(action.get("dry_run", True))
    if not requested_dry_run:
        plan.validation_notes.append(f"{actor}: `{tool_name}` requested execution; workflow forced dry_run until human approval is implemented.")
    editor_action = EditorAction(
        actor=actor,
        tool=tool_name,
        arguments=arguments,
        reason=str(action.get("reason", "") or ""),
        dry_run=True,
    )
    plan.actions.append(editor_action)
    tool_plan = gateway.plan_call(tool_name, arguments, actor=actor, dry_run=True)
    plan.tool_plans.append(tool_plan)
    if editor_action.reason:
        plan.validation_notes.append(f"{actor}: {editor_action.reason}")


def _normalize_sources(source: str | Iterable[tuple[str, str]] | None) -> list[tuple[str, str]]:
    if source is None:
        return []
    if isinstance(source, str):
        return [("MAFOutput", source)]
    return [(str(agent_name), str(text)) for agent_name, text in source]


def _extract_editor_action_specs(text: str) -> list[dict[str, Any]]:
    specs: list[dict[str, Any]] = []
    seen_keys: set[str] = set()
    for block in _candidate_json_blocks(text):
        try:
            payload = json.loads(block)
        except json.JSONDecodeError:
            continue
        spec = _unwrap_editor_action_spec(payload)
        if spec is None:
            continue
        # Deduplicate by canonical JSON. The same spec is typically discovered twice:
        # once by the markdown ``` fence regex and once by the balanced { } walker.
        key = json.dumps(spec, sort_keys=True, ensure_ascii=False)
        if key in seen_keys:
            continue
        seen_keys.add(key)
        specs.append(spec)
    return specs


def _candidate_json_blocks(text: str) -> list[str]:
    blocks: list[str] = []
    fence_pattern = re.compile(r"```(?:json|editor_action_spec)?\s*(.*?)```", re.IGNORECASE | re.DOTALL)
    blocks.extend(match.group(1).strip() for match in fence_pattern.finditer(text) if "editor_action_spec" in match.group(1))
    blocks.extend(_balanced_json_objects(text))
    return blocks


def _balanced_json_objects(text: str) -> list[str]:
    objects: list[str] = []
    marker = '"editor_action_spec"'
    search_from = 0
    while True:
        marker_index = text.find(marker, search_from)
        if marker_index < 0:
            break
        start = text.rfind("{", 0, marker_index)
        if start < 0:
            search_from = marker_index + len(marker)
            continue
        depth = 0
        in_string = False
        escaped = False
        for index in range(start, len(text)):
            char = text[index]
            if in_string:
                if escaped:
                    escaped = False
                elif char == "\\":
                    escaped = True
                elif char == '"':
                    in_string = False
                continue
            if char == '"':
                in_string = True
            elif char == "{":
                depth += 1
            elif char == "}":
                depth -= 1
                if depth == 0:
                    objects.append(text[start : index + 1])
                    search_from = index + 1
                    break
        else:
            search_from = marker_index + len(marker)
    return objects


def _unwrap_editor_action_spec(payload: Any) -> dict[str, Any] | None:
    if not isinstance(payload, dict):
        return None
    if isinstance(payload.get("editor_action_spec"), dict):
        return payload["editor_action_spec"]
    if payload.get("version") is not None and "actions" in payload:
        return payload
    return None


def _as_list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def _as_string_list(value: Any) -> list[str]:
    return [str(item).strip() for item in value] if isinstance(value, list) else []
