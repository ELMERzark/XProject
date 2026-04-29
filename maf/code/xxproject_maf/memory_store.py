"""Persistent memory store for the XXProject MAF prototype workflow."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable


DEFAULT_MEMORY_DIR = Path(__file__).resolve().parents[2] / "memory"
PROJECT_MEMORY_FILE = "project_memory.json"
AGENT_MEMORY_DIR = "agent_memory"

_REPORT_SOURCE_MODULES_RE = re.compile(r"Source modules:\s*([^\n]+)", re.IGNORECASE)


def _parse_source_modules_from_report(report: str) -> list[str]:
    """Best-effort extraction of module ids from a CodegenPlan markdown report.

    Used to backfill historical codegen events that pre-date the source_modules field.
    """

    match = _REPORT_SOURCE_MODULES_RE.search(report or "")
    if not match:
        return []
    items = []
    for raw in match.group(1).split(","):
        text = raw.strip().strip("`").strip()
        if not text or text.lower() == "none":
            continue
        items.append(text)
    return items


@dataclass(frozen=True)
class MemoryStatus:
    memory_dir: Path
    project_file: Path
    run_count: int
    agent_files: tuple[Path, ...]

    def to_lines(self) -> list[str]:
        return [
            f"Memory dir: {self.memory_dir.as_posix()}",
            f"Project memory: {self.project_file.as_posix()}",
            f"Stored workflow runs: {self.run_count}",
            f"Agent memory files: {len(self.agent_files)}",
        ]


class ProjectMemoryStore:
    """Stores project-level and per-agent workflow memory on disk."""

    def __init__(self, memory_dir: str | Path | None = None) -> None:
        self.memory_dir = Path(memory_dir) if memory_dir else DEFAULT_MEMORY_DIR
        self.project_file = self.memory_dir / PROJECT_MEMORY_FILE
        self.agent_dir = self.memory_dir / AGENT_MEMORY_DIR

    def ensure_dirs(self) -> None:
        self.memory_dir.mkdir(parents=True, exist_ok=True)
        self.agent_dir.mkdir(parents=True, exist_ok=True)

    def read_data(self) -> dict[str, Any]:
        if not self.project_file.exists():
            return {"version": 1, "runs": []}
        text = self.project_file.read_text(encoding="utf-8-sig")
        if not text.strip():
            return {"version": 1, "runs": []}
        data = json.loads(text)
        if not isinstance(data, dict):
            return {"version": 1, "runs": []}
        data.setdefault("version", 1)
        data.setdefault("runs", [])
        return data

    def write_data(self, data: dict[str, Any]) -> None:
        self.ensure_dirs()
        self.project_file.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8", newline="\r\n")

    def append_design_docs(
        self,
        *,
        task: str,
        files: Iterable[str],
        agents: Iterable[str],
        modules: Iterable[str] = (),
        modules_by_file: dict[str, list[str]] | None = None,
    ) -> None:
        """Persist a design-doc landing event.

        ``files`` is the list of ``maf/design/...`` paths that were just written.
        ``modules_by_file`` (when provided) is the precise per-file module mapping
        coming straight from ``CodegenPlan.design_doc_modules``; otherwise ``modules``
        is treated as the union for all files in this batch.
        """

        self.ensure_dirs()
        data = self.read_data()
        files_list = [str(f).strip() for f in files if str(f).strip()]
        modules_list = [str(m).strip() for m in modules if str(m).strip()]
        per_file_modules = {
            str(path): [str(m).strip() for m in mods if str(m).strip()]
            for path, mods in (modules_by_file or {}).items()
        }
        event = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "task": task,
            "files": files_list,
            "agents": list(agents),
            "modules": modules_list,
            "modules_by_file": per_file_modules,
        }
        data.setdefault("design_doc_runs", []).append(event)
        self.write_data(data)

    def get_design_docs_for_module(self, module_id: str) -> tuple[str, ...]:
        """Return all design doc paths previously associated with ``module_id``.

        Walks ``design_doc_runs[]`` events. For each event, prefers the explicit
        ``modules_by_file`` mapping; falls back to the event's union ``modules``
        list when only that's available. De-duplicates while preserving order.
        """

        if not module_id:
            return ()
        data = self.read_data()
        ordered: list[str] = []
        seen: set[str] = set()
        for event in data.get("design_doc_runs", []):
            mod_file_map = event.get("modules_by_file") or {}
            event_modules = set(event.get("modules") or [])
            for path in event.get("files") or []:
                file_modules = set(mod_file_map.get(path) or [])
                # If the file has its own per-file module list, use it; else fall back to union.
                applies = (file_modules and module_id in file_modules) or (
                    not file_modules and module_id in event_modules
                )
                if applies and path and path not in seen:
                    ordered.append(path)
                    seen.add(path)
        return tuple(ordered)

    def get_applied_components(self, *, applied_only: bool = True) -> tuple[str, ...]:
        """Return AZ_COMPONENT class names from previous applied codegen runs.

        Cumulative across the project's run history. Used by the post-build MCP pass
        to tell editor-facing agents which custom components are already compiled into
        the running Editor (and therefore safe to attach via o3de_component_add).

        Note: this trusts that the user has actually rebuilt the Editor between runs.
        The workflow has no way to verify Editor binaries match disk source.
        """

        data = self.read_data()
        ordered: list[str] = []
        seen: set[str] = set()
        for event in data.get("codegen_runs", []):
            if applied_only and not event.get("applied"):
                continue
            for name in event.get("applied_components", ()) or ():
                cleaned = str(name).strip()
                if cleaned and cleaned not in seen:
                    ordered.append(cleaned)
                    seen.add(cleaned)
        return tuple(ordered)

    def get_covered_module_ids(self, *, applied_only: bool = True) -> tuple[str, ...]:
        """Return module ids that previous codegen runs already covered.

        Reads the structured ``source_modules`` field first; falls back to parsing the
        ``report`` markdown for legacy events that pre-date the field. Skips events
        where ``applied`` is False unless ``applied_only`` is set to False.
        """

        data = self.read_data()
        ordered: list[str] = []
        seen: set[str] = set()
        for event in data.get("codegen_runs", []):
            if applied_only and not event.get("applied"):
                continue
            module_ids = event.get("source_modules") or []
            if not module_ids:
                module_ids = _parse_source_modules_from_report(event.get("report", ""))
            for module_id in module_ids:
                if module_id and module_id not in seen:
                    ordered.append(module_id)
                    seen.add(module_id)
        return tuple(ordered)

    def status(self) -> MemoryStatus:
        data = self.read_data()
        files = tuple(sorted(self.agent_dir.glob("*.md"))) if self.agent_dir.exists() else ()
        return MemoryStatus(
            memory_dir=self.memory_dir,
            project_file=self.project_file,
            run_count=len(data.get("runs", [])),
            agent_files=files,
        )

    def load_context(self, selected_agents: Iterable[str] = (), *, max_chars: int = 18000, recent_runs: int = 4) -> str:
        data = self.read_data()
        runs = list(data.get("runs", []))[-recent_runs:]
        parts: list[str] = []
        if runs:
            parts.append("# Project Persistent Memory")
            for index, run in enumerate(runs, start=1):
                parts.append(f"\n## Previous Run {index}")
                parts.append(f"Time: {run.get('timestamp', 'unknown')}")
                parts.append(f"Task: {run.get('task', '')}")
                agents = ", ".join(run.get("selected_agents", []))
                if agents:
                    parts.append(f"Agents: {agents}")
                final_report = str(run.get("final_report", "")).strip()
                if final_report:
                    parts.append("Final report:")
                    parts.append(final_report[:5000])
        else:
            parts.append("# Project Persistent Memory\nNo previous workflow memory has been stored yet.")

        selected = tuple(selected_agents)
        if selected and self.agent_dir.exists():
            parts.append("\n# Relevant Agent Memory")
            for agent_name in selected:
                path = self.agent_dir / f"{agent_name}.md"
                if not path.exists():
                    continue
                text = path.read_text(encoding="utf-8-sig").strip()
                if text:
                    parts.append(f"\n## {agent_name}")
                    parts.append(text[-3000:])

        context = "\n".join(parts).strip()
        if len(context) > max_chars:
            return context[-max_chars:]
        return context

    def append_result(self, result: Any) -> None:
        self.ensure_dirs()
        data = self.read_data()
        run = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "task": result.task,
            "selected_agents": list(result.selected_agents),
            "selected_modules": [
                {
                    "module_id": module.module_id,
                    "title": module.title,
                    "phase": module.phase,
                    "design_agents": list(module.design_agents),
                    "code_agents": list(module.code_agents),
                    "dependencies": list(module.dependencies),
                }
                for module in getattr(result, "selected_modules", ())
            ],
            "model": result.model_summary,
            "ask_depth": getattr(result, "ask_depth", None),
            "max_agent_runs": getattr(result, "max_agent_runs", None),
            "skipped_agents": list(getattr(result, "skipped_agents", ())),
            "picked_codegen_modules": list(getattr(result, "picked_codegen_modules", ())),
            "deferred_codegen_modules": list(getattr(result, "deferred_codegen_modules", ())),
            "covered_codegen_modules": list(getattr(result, "covered_codegen_modules", ())),
            "final_report": result.final_report,
            "agent_outputs": [
                {
                    "agent_name": item.agent_name,
                    "phase": item.phase,
                    "output": item.output,
                }
                for item in result.executions
            ],
        }
        data.setdefault("runs", []).append(run)
        self.write_data(data)
        self._append_agent_memory(result)

    def _append_agent_memory(self, result: Any) -> None:
        by_agent: dict[str, list[Any]] = {}
        for item in result.executions:
            by_agent.setdefault(item.agent_name, []).append(item)

        for agent_name, items in by_agent.items():
            path = self.agent_dir / f"{agent_name}.md"
            lines = [
                f"## {datetime.now(timezone.utc).isoformat()} / {result.task}",
                "",
            ]
            for item in items:
                lines.extend([
                    f"### {item.phase}",
                    "",
                    item.output.strip(),
                    "",
                ])
            with path.open("a", encoding="utf-8", newline="\r\n") as handle:
                handle.write("\r\n".join(lines).rstrip() + "\r\n")

    def append_codegen_result(
        self,
        *,
        task: str,
        report: str,
        applied: bool,
        agents: Iterable[str],
        source_modules: Iterable[str] = (),
        applied_components: Iterable[str] = (),
    ) -> None:
        self.ensure_dirs()
        data = self.read_data()
        event = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "task": task,
            "applied": applied,
            "report": report,
            "agents": list(agents),
            "source_modules": [str(item).strip() for item in source_modules if str(item).strip()],
            "applied_components": [str(item).strip() for item in applied_components if str(item).strip()],
        }
        data.setdefault("codegen_runs", []).append(event)
        self.write_data(data)

        title = f"## {event['timestamp']} / Codegen / {task}"
        for agent_name in agents:
            path = self.agent_dir / f"{agent_name}.md"
            with path.open("a", encoding="utf-8", newline="\r\n") as handle:
                handle.write(f"{title}\r\n\r\nApplied: {applied}\r\n\r\n{report.strip()}\r\n")

    def append_editor_action_plan(self, *, task: str, report: str, agents: Iterable[str]) -> None:
        self.ensure_dirs()
        data = self.read_data()
        event = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "task": task,
            "report": report,
            "agents": list(agents),
            "mode": "dry_run_plan",
        }
        data.setdefault("editor_action_plans", []).append(event)
        self.write_data(data)

        title = f"## {event['timestamp']} / Editor MCP Plan / {task}"
        for agent_name in agents:
            path = self.agent_dir / f"{agent_name}.md"
            with path.open("a", encoding="utf-8", newline="\r\n") as handle:
                handle.write(f"{title}\r\n\r\n{report.strip()}\r\n")

    def append_feature_package(self, *, task: str, report: str, agents: Iterable[str]) -> None:
        self.ensure_dirs()
        data = self.read_data()
        event = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "task": task,
            "report": report,
            "agents": list(agents),
            "mode": "staged_game_feature_package",
        }
        data.setdefault("feature_packages", []).append(event)
        self.write_data(data)

        title = f"## {event['timestamp']} / Game Feature Package / {task}"
        for agent_name in agents:
            path = self.agent_dir / f"{agent_name}.md"
            with path.open("a", encoding="utf-8", newline="\r\n") as handle:
                handle.write(f"{title}\r\n\r\n{report.strip()}\r\n")
