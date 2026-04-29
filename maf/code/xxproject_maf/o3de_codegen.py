"""Spec-driven O3DE project code generation for the XXProject MAF workflow."""

from __future__ import annotations

import json
import posixpath
import re
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath
from typing import Any, Iterable
from uuid import uuid4


PROJECT_ROOT = Path(__file__).resolve().parents[3]
GEM_ROOT = PROJECT_ROOT / "Gem"
TYPE_IDS_PATH = GEM_ROOT / "Include" / "XXProject" / "XXProjectTypeIds.h"
FILES_CMAKE_PATH = GEM_ROOT / "xxproject_files.cmake"
MODULE_PATH = GEM_ROOT / "Source" / "XXProjectModule.cpp"

AUTO_UUID_VALUES = {"", "AUTO", "AUTO_UUID", "{AUTO_UUID}", "{<AUTO_UUID>}", "<AUTO_UUID>"}
ALLOWED_GEM_ROOTS = {"Include", "Source"}
BANNED_PATH_PARTS = {".git", "build", "Cache", "user", "3rdParty"}


@dataclass(frozen=True)
class GeneratedFile:
    relative_path: str
    content: str


@dataclass
class CodegenPlan:
    task: str
    title: str
    reason: str
    source_agents: list[str] = field(default_factory=list)
    source_modules: list[str] = field(default_factory=list)
    files: list[GeneratedFile] = field(default_factory=list)
    type_ids: dict[str, str] = field(default_factory=dict)
    cmake_entries: list[str] = field(default_factory=list)
    module_includes: list[str] = field(default_factory=list)
    module_descriptors: list[str] = field(default_factory=list)
    validation_notes: list[str] = field(default_factory=list)
    validation_errors: list[str] = field(default_factory=list)

    @property
    def has_work(self) -> bool:
        return bool(self.files or self.type_ids or self.cmake_entries or self.module_includes or self.module_descriptors)

    @property
    def has_validation_errors(self) -> bool:
        return bool(self.validation_errors)


@dataclass(frozen=True)
class CodegenApplyResult:
    applied: bool
    changed_files: tuple[str, ...]
    skipped_files: tuple[str, ...]
    validation_notes: tuple[str, ...]
    report: str


def build_codegen_plan_from_result(result: Any) -> CodegenPlan:
    """Build an O3DE codegen plan only from explicit MAF agent codegen specs."""

    task = str(getattr(result, "task", "") or "")
    texts: list[tuple[str, str]] = []
    final_report = str(getattr(result, "final_report", "") or "")
    if final_report:
        texts.append(("ProducerAgent", final_report))
    for execution in getattr(result, "executions", ()) or ():
        agent_name = str(getattr(execution, "agent_name", "UnknownAgent") or "UnknownAgent")
        output = str(getattr(execution, "output", "") or "")
        texts.append((agent_name, output))
    return build_codegen_plan(task, texts)


def build_codegen_plan(task: str, source: str | Iterable[tuple[str, str]] | None = None) -> CodegenPlan:
    """Extract a codegen plan from MAF output.

    This function intentionally does not infer gameplay classes from user keywords.
    C++ is generated only when MAF agents emit an explicit ``o3de_codegen_spec`` JSON block.
    """

    texts = _normalize_sources(source)
    raw_specs: list[tuple[str, dict[str, Any]]] = []
    for agent_name, text in texts:
        for spec in _extract_codegen_specs(text):
            raw_specs.append((agent_name, spec))

    if not raw_specs:
        return CodegenPlan(
            task=task,
            title="No O3DE codegen spec found",
            reason=(
                "MAF agents did not emit an explicit o3de_codegen_spec block, so the workflow will not create "
                "or modify any C++ files."
            ),
            validation_notes=[
                "This is expected when the agent output is still a design plan only.",
                "C++ generation must come from GameplayProgrammerAgent/EngineIntegrationAgent structured output.",
            ],
        )

    plan = CodegenPlan(
        task=task,
        title="MAF agent O3DE codegen plan",
        reason="Generated strictly from explicit o3de_codegen_spec blocks emitted by the MAF workflow.",
    )
    seen_sources: set[str] = set()
    for agent_name, spec in raw_specs:
        source_agents = _as_string_list(spec.get("source_agents")) or [agent_name]
        for source_agent in source_agents:
            if source_agent not in seen_sources:
                plan.source_agents.append(source_agent)
                seen_sources.add(source_agent)
        _merge_spec_into_plan(plan, spec, agent_name=agent_name)

    if not plan.has_work:
        plan.validation_notes.append("Codegen spec blocks were found, but no valid files, TypeIds, CMake entries, or module registrations passed validation.")
    plan.validation_errors.extend(_validate_generated_include_paths(plan))
    return plan


def render_plan_markdown(plan: CodegenPlan) -> str:
    lines = [
        "## O3DE Codegen Plan",
        "",
        f"- Title: {plan.title}",
        f"- Reason: {plan.reason}",
        f"- Source agents: {', '.join(plan.source_agents) if plan.source_agents else 'none'}",
        f"- Source modules: {', '.join(plan.source_modules) if plan.source_modules else 'none'}",
        "",
        "### Files",
    ]
    lines.extend(f"- `{file.relative_path}`" for file in plan.files) if plan.files else lines.append("- none")
    lines.extend(["", "### TypeIds"])
    lines.extend(f"- `{name}` = `{value}`" for name, value in plan.type_ids.items()) if plan.type_ids else lines.append("- none")
    lines.extend(["", "### CMake Entries"])
    lines.extend(f"- `{entry}`" for entry in plan.cmake_entries) if plan.cmake_entries else lines.append("- none")
    lines.extend(["", "### Module Includes"])
    lines.extend(f"- `{entry}`" for entry in plan.module_includes) if plan.module_includes else lines.append("- none")
    lines.extend(["", "### Module Descriptors"])
    lines.extend(f"- `{entry}`" for entry in plan.module_descriptors) if plan.module_descriptors else lines.append("- none")
    lines.extend(["", "### Validation Errors"])
    lines.extend(f"- {error}" for error in plan.validation_errors) if plan.validation_errors else lines.append("- none")
    lines.extend(["", "### Validation Notes"])
    lines.extend(f"- {note}" for note in plan.validation_notes) if plan.validation_notes else lines.append("- none")
    return "\n".join(lines).rstrip() + "\n"


def apply_codegen_plan(plan: CodegenPlan, *, project_root: Path | None = None) -> CodegenApplyResult:
    root = project_root or PROJECT_ROOT
    changed: list[str] = []
    skipped: list[str] = []
    notes: list[str] = list(plan.validation_notes)

    if not plan.has_work:
        report = render_apply_report(plan, changed, skipped, notes, applied=False)
        return CodegenApplyResult(False, tuple(changed), tuple(skipped), tuple(notes), report)

    if plan.has_validation_errors:
        notes.extend(f"ERROR: {error}" for error in plan.validation_errors)
        skipped.extend(file.relative_path for file in plan.files)
        skipped.extend(plan.cmake_entries)
        skipped.extend(plan.module_descriptors)
        report = render_apply_report(plan, changed, skipped, notes, applied=False)
        return CodegenApplyResult(False, tuple(changed), tuple(skipped), tuple(notes), report)

    for generated in plan.files:
        path = root / generated.relative_path
        valid, note = _validate_project_path(generated.relative_path, require_file=True)
        if not valid:
            notes.append(note)
            skipped.append(generated.relative_path)
            continue
        if path.exists():
            skipped.append(_display_path(path, root))
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        _write_utf8_crlf(path, generated.content)
        changed.append(_display_path(path, root))

    if _ensure_type_ids(root / TYPE_IDS_PATH.relative_to(PROJECT_ROOT), plan.type_ids):
        changed.append(_display_path(root / TYPE_IDS_PATH.relative_to(PROJECT_ROOT), root))
    if _ensure_cmake_entries(root / FILES_CMAKE_PATH.relative_to(PROJECT_ROOT), plan.cmake_entries):
        changed.append(_display_path(root / FILES_CMAKE_PATH.relative_to(PROJECT_ROOT), root))
    if _ensure_module_registrations(root / MODULE_PATH.relative_to(PROJECT_ROOT), plan.module_includes, plan.module_descriptors):
        changed.append(_display_path(root / MODULE_PATH.relative_to(PROJECT_ROOT), root))

    notes.extend(_validate_project_codegen(root, plan))
    applied = bool(changed)
    report = render_apply_report(plan, changed, skipped, notes, applied=applied)
    return CodegenApplyResult(applied, tuple(changed), tuple(skipped), tuple(notes), report)


def render_apply_report(plan: CodegenPlan, changed: list[str], skipped: list[str], notes: list[str], *, applied: bool) -> str:
    lines = [
        "## O3DE Codegen Apply Report",
        "",
        f"- Plan: {plan.title}",
        f"- Applied: {applied}",
        "",
        "### Changed Files",
    ]
    lines.extend(f"- `{path}`" for path in changed) if changed else lines.append("- none")
    lines.extend(["", "### Skipped Files"])
    lines.extend(f"- `{path}`" for path in skipped) if skipped else lines.append("- none")
    lines.extend(["", "### Validation"])
    lines.extend(f"- {note}" for note in notes) if notes else lines.append("- none")
    return "\n".join(lines).rstrip() + "\n"


def _normalize_sources(source: str | Iterable[tuple[str, str]] | None) -> list[tuple[str, str]]:
    if source is None:
        return []
    if isinstance(source, str):
        return [("MAFOutput", source)]
    return [(str(agent_name), str(text)) for agent_name, text in source]


def _extract_codegen_specs(text: str) -> list[dict[str, Any]]:
    specs: list[dict[str, Any]] = []
    for block in _candidate_json_blocks(text):
        try:
            payload = json.loads(block)
        except json.JSONDecodeError:
            continue
        spec = _unwrap_codegen_spec(payload)
        if spec is not None:
            specs.append(spec)
    return specs


def _candidate_json_blocks(text: str) -> list[str]:
    blocks: list[str] = []
    fence_pattern = re.compile(r"```(?:json|o3de_codegen_spec)?\s*(.*?)```", re.IGNORECASE | re.DOTALL)
    blocks.extend(match.group(1).strip() for match in fence_pattern.finditer(text) if "o3de_codegen_spec" in match.group(1))
    blocks.extend(_balanced_json_objects(text))
    return blocks


def _balanced_json_objects(text: str) -> list[str]:
    objects: list[str] = []
    marker = '"o3de_codegen_spec"'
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


def _unwrap_codegen_spec(payload: Any) -> dict[str, Any] | None:
    if not isinstance(payload, dict):
        return None
    if isinstance(payload.get("o3de_codegen_spec"), dict):
        return payload["o3de_codegen_spec"]
    if payload.get("version") is not None and ("files" in payload or "type_ids" in payload):
        return payload
    return None


def _merge_spec_into_plan(plan: CodegenPlan, spec: dict[str, Any], *, agent_name: str) -> None:
    if spec.get("summary"):
        plan.validation_notes.append(f"{agent_name}: {spec['summary']}")
    for module_id in _as_string_list(spec.get("modules")):
        if module_id and module_id not in plan.source_modules:
            plan.source_modules.append(module_id)
    for note in _as_string_list(spec.get("validation_notes")):
        plan.validation_notes.append(f"{agent_name}: {note}")

    for item in _as_list(spec.get("type_ids")):
        name = str(item.get("name", "")).strip() if isinstance(item, dict) else ""
        value = str(item.get("value", "")).strip() if isinstance(item, dict) else ""
        if not name:
            plan.validation_notes.append(f"{agent_name}: skipped TypeId without a name.")
            continue
        if name in plan.type_ids:
            plan.validation_notes.append(f"{agent_name}: skipped duplicate TypeId `{name}`.")
            continue
        plan.type_ids[name] = _resolve_type_id_value(value)

    for item in _as_list(spec.get("files")):
        if not isinstance(item, dict):
            plan.validation_notes.append(f"{agent_name}: skipped malformed file entry.")
            continue
        raw_path = str(item.get("path", "")).strip()
        content = item.get("content")
        valid, note = _validate_project_path(raw_path, require_file=True)
        if not valid:
            plan.validation_notes.append(f"{agent_name}: {note}")
            continue
        if not isinstance(content, str) or not content.strip():
            plan.validation_notes.append(f"{agent_name}: skipped `{raw_path}` because content is empty.")
            continue
        placeholder_reason = _placeholder_content_reason(content)
        if placeholder_reason:
            plan.validation_errors.append(f"{agent_name}: `{raw_path}` has placeholder content instead of complete C++: {placeholder_reason}")
            continue
        normalized_path = _normalize_project_path(raw_path)
        if any(existing.relative_path == normalized_path for existing in plan.files):
            plan.validation_notes.append(f"{agent_name}: skipped duplicate file `{normalized_path}`.")
            continue
        plan.files.append(GeneratedFile(normalized_path, content))

    for entry in _as_string_list(spec.get("cmake_entries")):
        normalized = _normalize_cmake_entry(entry)
        if normalized is None:
            plan.validation_notes.append(f"{agent_name}: skipped invalid CMake entry `{entry}`.")
        elif normalized not in plan.cmake_entries:
            plan.cmake_entries.append(normalized)

    for include in _as_string_list(spec.get("module_includes")):
        include = include.strip()
        if include and include not in plan.module_includes:
            plan.module_includes.append(include)

    for descriptor in _as_string_list(spec.get("module_descriptors")):
        descriptor = descriptor.strip()
        if descriptor and descriptor not in plan.module_descriptors:
            plan.module_descriptors.append(descriptor)


def _as_list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def _as_string_list(value: Any) -> list[str]:
    return [str(item).strip() for item in value] if isinstance(value, list) else []


def _placeholder_content_reason(content: str) -> str:
    stripped = content.strip()
    placeholders = {
        "full file content here",
        "完整头文件内容",
        "完整 cpp 文件内容",
        "complete file content here",
        "full cpp file content here",
        "full header file content here",
        "...",
        "…",
    }
    lowered = stripped.lower()
    if lowered in placeholders:
        return "schema placeholder text"

    prose_markers = (
        "... (",
        "…",
        "完整内容见下方",
        "完整内容如下",
        "完整代码见下方",
        "完整代码如下",
        "见下方",
        "详见下方",
        "省略",
        "略去",
        "omitted",
        "same as above",
        "see below",
    )
    marker_source = lowered if lowered.isascii() else stripped
    for marker in prose_markers:
        if marker in marker_source:
            return f"contains `{marker}` marker"

    if stripped.startswith(("...", "…")) or stripped.endswith(("...", "…")):
        return "starts or ends with ellipsis"
    return ""


def _resolve_type_id_value(value: str) -> str:
    if value.strip().upper() in AUTO_UUID_VALUES:
        return "{" + str(uuid4()).upper() + "}"
    return value


def _validate_project_path(path: str, *, require_file: bool) -> tuple[bool, str]:
    normalized = _normalize_project_path(path)
    if not normalized:
        return False, "skipped empty project path."
    pure = PurePosixPath(normalized)
    if pure.is_absolute() or ".." in pure.parts:
        return False, f"skipped unsafe path `{path}`."
    if any(part in BANNED_PATH_PARTS for part in pure.parts):
        return False, f"skipped banned path `{path}`."
    if len(pure.parts) < 3 or pure.parts[0] != "Gem" or pure.parts[1] not in ALLOWED_GEM_ROOTS:
        return False, f"skipped `{path}`; generated C++ must stay under Gem/Include or Gem/Source."
    if require_file and not pure.suffix:
        return False, f"skipped `{path}` because it does not look like a file."
    return True, "ok"


def _normalize_project_path(path: str) -> str:
    return path.replace("\\", "/").strip().lstrip("./")


def _normalize_cmake_entry(entry: str) -> str | None:
    normalized = _normalize_project_path(entry)
    if normalized.startswith("Gem/"):
        valid, _note = _validate_project_path(normalized, require_file=True)
        if not valid:
            return None
        normalized = normalized.removeprefix("Gem/")
    pure = PurePosixPath(normalized)
    if pure.is_absolute() or ".." in pure.parts:
        return None
    if len(pure.parts) < 2 or pure.parts[0] not in ALLOWED_GEM_ROOTS:
        return None
    return pure.as_posix()


def _display_path(path: Path, root: Path) -> str:
    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return path.as_posix()


def _ensure_type_ids(path: Path, type_ids: dict[str, str]) -> bool:
    if not type_ids:
        return False
    text = path.read_text(encoding="utf-8-sig")
    missing = [(name, value) for name, value in type_ids.items() if name not in text]
    if not missing:
        return False
    lines = [f"    inline constexpr const char* {name} = \"{value}\";" for name, value in missing]
    insert = "\n    // MAF Codegen TypeIds\n" + "\n".join(lines) + "\n"
    marker = "\n} // namespace XXProject"
    text = text.replace(marker, insert + "} // namespace XXProject") if marker in text else text.rstrip() + insert
    _write_utf8_crlf(path, text)
    return True


def _ensure_cmake_entries(path: Path, entries: list[str]) -> bool:
    if not entries:
        return False
    text = path.read_text(encoding="utf-8-sig")
    missing = [entry for entry in entries if entry not in text]
    if not missing:
        return False
    insert = "".join(f"    {entry}\n" for entry in missing)
    marker = "    Source/XXProjectSystemComponent.cpp"
    if marker in text:
        text = text.replace(marker, insert + marker)
    else:
        text = text.replace(")\n", insert + ")\n")
    _write_utf8_crlf(path, text)
    return True


def _ensure_module_registrations(path: Path, includes: list[str], descriptors: list[str]) -> bool:
    if not includes and not descriptors:
        return False
    text = path.read_text(encoding="utf-8-sig")
    changed = False
    for include in includes:
        if include not in text:
            include_marker = '#include "XXProjectSystemComponent.h"\n'
            text = text.replace(include_marker, f"{include_marker}{include}\n") if include_marker in text else f"{include}\n{text}"
            changed = True
    descriptor_marker = "                XXProjectSystemComponent::CreateDescriptor(),"
    for descriptor in descriptors:
        descriptor_line = f"                {descriptor},"
        if descriptor not in text:
            text = text.replace(descriptor_marker, f"{descriptor_line}\n{descriptor_marker}") if descriptor_marker in text else text
            changed = True
    if changed:
        _write_utf8_crlf(path, text)
    return changed


def _write_utf8_crlf(path: Path, text: str) -> None:
    path.write_text(_to_crlf(text), encoding="utf-8", newline="")


def _to_crlf(text: str) -> str:
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    return normalized.replace("\n", "\r\n")


def _validate_generated_include_paths(plan: CodegenPlan) -> list[str]:
    generated_paths = {_normalize_project_path(file.relative_path) for file in plan.files}
    errors: list[str] = []

    for file in plan.files:
        including_path = PurePosixPath(file.relative_path)
        for include_path in _quoted_includes(file.content):
            if not _should_validate_local_include(include_path, generated_paths):
                continue
            resolved = _resolve_local_include(including_path, include_path, generated_paths)
            if resolved:
                continue
            suggestion = _suggest_include_fix(including_path, include_path, generated_paths)
            if suggestion:
                errors.append(
                    f"{file.relative_path}: include `{include_path}` does not resolve from `{including_path.parent.as_posix()}`. "
                    f"Use `{suggestion}` or move the header to the matching public Include path."
                )
            else:
                errors.append(
                    f"{file.relative_path}: include `{include_path}` does not match any generated XXProject header/source path."
                )

    module_path = PurePosixPath("Gem/Source/XXProjectModule.cpp")
    for include_line in plan.module_includes:
        for include_path in _quoted_includes(include_line):
            if not _should_validate_local_include(include_path, generated_paths):
                continue
            if not _resolve_local_include(module_path, include_path, generated_paths):
                suggestion = _suggest_include_fix(module_path, include_path, generated_paths)
                errors.append(
                    f"XXProjectModule.cpp module include `{include_path}` cannot resolve against generated files."
                    + (f" Suggested include: `{suggestion}`." if suggestion else "")
                )
    return errors


def _quoted_includes(text: str) -> list[str]:
    pattern = re.compile(r'^\s*#\s*include\s+"([^"]+)"', re.MULTILINE)
    return [match.group(1).replace("\\", "/").strip() for match in pattern.finditer(text)]


def _should_validate_local_include(include_path: str, generated_paths: set[str]) -> bool:
    include = include_path.strip().replace("\\", "/")
    if not include or include.startswith(("<", "/")) or ".." in PurePosixPath(include).parts:
        return True
    generated_suffixes = {_strip_gem_root(path) for path in generated_paths}
    generated_basenames = {PurePosixPath(path).name for path in generated_paths}
    generated_first_dirs = {
        PurePosixPath(suffix).parts[1]
        for suffix in generated_suffixes
        if len(PurePosixPath(suffix).parts) > 2 and PurePosixPath(suffix).parts[0] in ALLOWED_GEM_ROOTS
    }
    first_part = PurePosixPath(include).parts[0] if PurePosixPath(include).parts else ""
    return (
        include.startswith("XXProject/")
        or include in generated_basenames
        or include in generated_suffixes
        or first_part in generated_first_dirs
    )


def _resolve_local_include(including_path: PurePosixPath, include_path: str, generated_paths: set[str]) -> str | None:
    include = PurePosixPath(include_path)
    candidates = [
        (including_path.parent / include).as_posix(),
        PurePosixPath("Gem/Include", include).as_posix(),
    ]
    for candidate in candidates:
        if candidate in generated_paths:
            return candidate
        disk_path = PROJECT_ROOT / candidate
        if disk_path.exists():
            return candidate
    return None


def _suggest_include_fix(including_path: PurePosixPath, include_path: str, generated_paths: set[str]) -> str:
    include_name = PurePosixPath(include_path).name
    matching = sorted(path for path in generated_paths if PurePosixPath(path).name == include_name)
    if not matching:
        return ""

    same_dir = (including_path.parent / include_name).as_posix()
    if same_dir in matching:
        return include_name

    for path in matching:
        if path.startswith("Gem/Include/"):
            return path.removeprefix("Gem/Include/")

    first_match = matching[0]
    relative = posixpath.relpath(first_match, including_path.parent.as_posix())
    return relative if not relative.startswith("../") else include_name


def _strip_gem_root(path: str) -> str:
    return path.removeprefix("Gem/")


def _validate_project_codegen(root: Path, plan: CodegenPlan) -> list[str]:
    notes: list[str] = []
    files_cmake_path = root / FILES_CMAKE_PATH.relative_to(PROJECT_ROOT)
    module_path = root / MODULE_PATH.relative_to(PROJECT_ROOT)
    for file in plan.files:
        path = root / file.relative_path
        if path.exists():
            notes.append(f"Verified generated file path: `{_display_path(path, root)}`.")
    for entry in plan.cmake_entries:
        if files_cmake_path.exists() and entry not in files_cmake_path.read_text(encoding="utf-8-sig"):
            notes.append(f"CMake entry `{entry}` was requested but is not visible in xxproject_files.cmake.")
    if plan.module_descriptors:
        module_text = module_path.read_text(encoding="utf-8-sig") if module_path.exists() else ""
        for descriptor in plan.module_descriptors:
            if descriptor not in module_text:
                notes.append(f"Module descriptor `{descriptor}` was requested but is not visible in XXProjectModule.cpp.")
    return notes
