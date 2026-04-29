"""Spec-driven O3DE project code generation for the XXProject MAF workflow."""

from __future__ import annotations

import json
import posixpath
import re
from dataclasses import dataclass, field, replace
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


@dataclass(frozen=True)
class RuntimeScriptFile:
    """A non-C++ runtime script that goes under ``Gem/PythonTests/`` or ``Assets/Scripts/``.

    Different category from ``GeneratedFile`` (which is C++ under ``Gem/Source`` or
    ``Gem/Include``) because the validation rules and on-disk locations are
    different. Apply layer ALLOWS overwrite — scripts iterate across runs.

    ``kind`` controls path validation:
      - ``"test"``: Python integration test, must live under ``Gem/PythonTests/``,
        extension ``.py``. Picked up by O3DE's ``editor_test`` runner.
      - ``"lua_runtime"``: Lua script, must live under ``Assets/Scripts/`` or
        ``Gem/Source/<Module>/``, extension ``.lua``.
      - ``"scriptevents"``: O3DE ScriptEvents asset XML, lives under
        ``Assets/Scripts/``. Apply writes the agent-emitted text verbatim —
        agents are responsible for producing valid asset XML.

    Project policy: ScriptCanvas (the visual graph surface) is deliberately
    excluded. Gameplay scripting goes through Lua + ScriptEvents only. See
    ``_RUNTIME_SCRIPT_KIND_RULES``.
    """

    relative_path: str
    content: str
    kind: str  # "test" / "lua_runtime" / "scriptevents"


@dataclass(frozen=True)
class PatchOp:
    """A single anchored edit on a target file.

    ``op`` is one of:
      - ``insert_after``: insert ``insert`` text immediately after ``anchor_unique_text``.
      - ``insert_before``: insert ``insert`` immediately before ``anchor_unique_text``.
      - ``replace_block``: replace the text from ``anchor_start_text`` (inclusive) to
        the next occurrence of ``anchor_end_text`` (inclusive) with ``replacement``.

    Anchors must appear EXACTLY ONCE in the target file. The apply layer rejects
    ambiguous or missing anchors so the agent can be told to re-emit a more
    specific patch on the next round.
    """

    op: str
    anchor_unique_text: str = ""
    anchor_start_text: str = ""
    anchor_end_text: str = ""
    insert: str = ""
    replacement: str = ""


@dataclass
class FilePatch:
    """A list of patches against a single target file."""

    target_file: str
    ops: list[PatchOp] = field(default_factory=list)


@dataclass(frozen=True)
class DataLoaderField:
    """One reflected field on a data-loader config struct."""

    name: str
    type: str  # e.g. "float", "int", "AZStd::string"
    default: str  # rendered C++ initializer literal e.g. "100.0f", "0", "\"\""
    description: str = ""
    ui_label: str = ""
    ui_min: str | None = None
    ui_max: str | None = None


@dataclass
class DataLoaderConfig:
    """Schema for a generated reflect-struct that designers tune in the Editor.

    Apply layer materializes this into a single .h (under Gem/Include/XXProject/)
    containing the POD struct + ``Reflect()`` method that registers it with both
    SerializeContext and EditContext. ``cmake_entries`` and ``module_includes``
    are auto-derived; agents only fill the schema.
    """

    class_name: str
    namespace: str
    header_path: str
    type_id_name: str
    type_id_value: str
    fields: list[DataLoaderField] = field(default_factory=list)
    summary: str = ""


@dataclass
class CodegenPlan:
    task: str
    title: str
    reason: str
    source_agents: list[str] = field(default_factory=list)
    # Union of every spec block's ``modules`` field. Includes design_doc /
    # data_loader / runtime_script modules — used for plan markdown, prompt
    # context, and design-doc-by-module indexing. NOT what should drive the
    # next run's "covered modules" picker (use ``code_source_modules`` for that).
    source_modules: list[str] = field(default_factory=list)
    # Modules that actually emitted C++ artifacts via codegen_spec / addition_spec
    # / patch_spec. This is the right input to ``memory_store.get_covered_module_ids``
    # so the next-run picker only skips modules whose code really landed; design
    # docs / data tables / runtime scripts alone don't count as "code covered".
    code_source_modules: list[str] = field(default_factory=list)
    files: list[GeneratedFile] = field(default_factory=list)
    type_ids: dict[str, str] = field(default_factory=dict)
    cmake_entries: list[str] = field(default_factory=list)
    module_includes: list[str] = field(default_factory=list)
    module_descriptors: list[str] = field(default_factory=list)
    validation_notes: list[str] = field(default_factory=list)
    validation_errors: list[str] = field(default_factory=list)
    # Per-file include validation errors. Maps relative_path -> list of error messages.
    # apply_codegen_plan uses this to skip only the offending files instead of the
    # whole plan, so a single-file include typo no longer torpedoes a multi-file slice.
    file_errors: dict[str, list[str]] = field(default_factory=dict)
    # XXProjectModule.cpp-level include errors (e.g. an angle-bracket include that
    # references a header the plan never generates). Treated as plan-wide and blocks
    # only the module_includes/module_descriptors stage, not the per-file writes.
    module_include_errors: list[str] = field(default_factory=list)
    # Includes that were auto-rewritten before validation. Maps relative_path -> list
    # of "old -> new" descriptions. Surfaced in plan/apply markdown so reviewers know
    # the on-disk file differs from the agent's emitted text.
    file_include_rewrites: dict[str, list[str]] = field(default_factory=dict)
    # New components added beside existing files in an already-covered module
    # (extending/旁补 mode). Same shape as ``files`` but apply layer ERRORS on
    # collision instead of silently skipping, since collision means the agent
    # picked a name that conflicts with something we already wrote.
    addition_files: list[GeneratedFile] = field(default_factory=list)
    # Anchored edits to existing files (modifying mode). Each FilePatch lists the
    # PatchOps to apply against one target_file. Apply layer reads target, runs ops
    # in order, writes back on success.
    patches: list[FilePatch] = field(default_factory=list)
    # Design documents emitted by design-category agents (BalanceAgent /
    # GameplayDesigner / SystemDesigner / etc). Path must live under ``maf/`` so
    # MAF-generated artifacts never pollute the project root with new top-level
    # folders. Apply layer ALLOWS overwrite (designs iterate across runs).
    design_doc_files: list[GeneratedFile] = field(default_factory=list)
    # Lists of design doc paths grouped by module_id, populated alongside
    # ``design_doc_files`` so callers can persist a module-doc index for the
    # next run's prompt-injection step.
    design_doc_modules: dict[str, list[str]] = field(default_factory=dict)
    # Declarative data-loader specs (mode=data_loader). Apply layer generates a
    # POD reflect-struct header from each entry — Designer can edit values in
    # the Editor's EditContext panel without recompiling component code.
    data_loader_configs: list["DataLoaderConfig"] = field(default_factory=list)
    # Non-C++ runtime scripts: Python tests under ``Gem/PythonTests/``, Lua and
    # ScriptEvents under ``Assets/Scripts/``. AutomationTestAgent / QAAgent /
    # ScriptingAgent emit these. Apply layer allows overwrite so scripts iterate
    # naturally across runs. (ScriptCanvas is intentionally not supported — see
    # _RUNTIME_SCRIPT_KIND_RULES.)
    runtime_scripts: list[RuntimeScriptFile] = field(default_factory=list)

    @property
    def has_work(self) -> bool:
        return bool(
            self.files
            or self.type_ids
            or self.cmake_entries
            or self.module_includes
            or self.module_descriptors
            or self.addition_files
            or self.patches
            or self.design_doc_files
            or self.data_loader_configs
            or self.runtime_scripts
        )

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
    C++ is generated only when MAF agents emit an explicit ``o3de_codegen_spec``,
    ``o3de_codegen_addition_spec`` or ``o3de_codegen_patch_spec`` JSON block.
    """

    texts = _normalize_sources(source)
    raw_specs: list[tuple[str, dict[str, Any]]] = []
    raw_addition_specs: list[tuple[str, dict[str, Any]]] = []
    raw_patch_specs: list[tuple[str, dict[str, Any]]] = []
    raw_design_doc_specs: list[tuple[str, dict[str, Any]]] = []
    raw_data_loader_specs: list[tuple[str, dict[str, Any]]] = []
    raw_runtime_script_specs: list[tuple[str, dict[str, Any]]] = []
    for agent_name, text in texts:
        for spec in _extract_codegen_specs(text):
            raw_specs.append((agent_name, spec))
        for spec in _extract_addition_specs(text):
            raw_addition_specs.append((agent_name, spec))
        for spec in _extract_patch_specs(text):
            raw_patch_specs.append((agent_name, spec))
        for spec in _extract_design_doc_specs(text):
            raw_design_doc_specs.append((agent_name, spec))
        for spec in _extract_data_loader_specs(text):
            raw_data_loader_specs.append((agent_name, spec))
        for spec in _extract_runtime_script_specs(text):
            raw_runtime_script_specs.append((agent_name, spec))

    if not (raw_specs or raw_addition_specs or raw_patch_specs or raw_design_doc_specs or raw_data_loader_specs or raw_runtime_script_specs):
        return CodegenPlan(
            task=task,
            title="No O3DE codegen spec found",
            reason=(
                "MAF agents did not emit any explicit o3de_codegen_spec / o3de_codegen_addition_spec / "
                "o3de_codegen_patch_spec / design_doc_spec / o3de_data_loader_spec / "
                "o3de_runtime_script_spec block, so the workflow will not create or modify any artifacts."
            ),
            validation_notes=[
                "This is expected when the agent output is still a design plan only.",
                "C++ generation must come from GameplayProgrammerAgent/EngineIntegrationAgent structured output.",
            ],
        )

    plan = CodegenPlan(
        task=task,
        title="MAF agent O3DE codegen plan",
        reason="Generated strictly from explicit o3de_codegen_spec / addition_spec / patch_spec blocks emitted by the MAF workflow.",
    )
    seen_sources: set[str] = set()
    for agent_name, spec in raw_specs:
        source_agents = _as_string_list(spec.get("source_agents")) or [agent_name]
        for source_agent in source_agents:
            if source_agent not in seen_sources:
                plan.source_agents.append(source_agent)
                seen_sources.add(source_agent)
        _merge_spec_into_plan(plan, spec, agent_name=agent_name)
    for agent_name, spec in raw_addition_specs:
        source_agents = _as_string_list(spec.get("source_agents")) or [agent_name]
        for source_agent in source_agents:
            if source_agent not in seen_sources:
                plan.source_agents.append(source_agent)
                seen_sources.add(source_agent)
        _merge_addition_spec_into_plan(plan, spec, agent_name=agent_name)
    for agent_name, spec in raw_patch_specs:
        source_agents = _as_string_list(spec.get("source_agents")) or [agent_name]
        for source_agent in source_agents:
            if source_agent not in seen_sources:
                plan.source_agents.append(source_agent)
                seen_sources.add(source_agent)
        _merge_patch_spec_into_plan(plan, spec, agent_name=agent_name)
    for agent_name, spec in raw_design_doc_specs:
        source_agents = _as_string_list(spec.get("source_agents")) or [agent_name]
        for source_agent in source_agents:
            if source_agent not in seen_sources:
                plan.source_agents.append(source_agent)
                seen_sources.add(source_agent)
        _merge_design_doc_spec_into_plan(plan, spec, agent_name=agent_name)
    for agent_name, spec in raw_data_loader_specs:
        source_agents = _as_string_list(spec.get("source_agents")) or [agent_name]
        for source_agent in source_agents:
            if source_agent not in seen_sources:
                plan.source_agents.append(source_agent)
                seen_sources.add(source_agent)
        _merge_data_loader_spec_into_plan(plan, spec, agent_name=agent_name)
    for agent_name, spec in raw_runtime_script_specs:
        source_agents = _as_string_list(spec.get("source_agents")) or [agent_name]
        for source_agent in source_agents:
            if source_agent not in seen_sources:
                plan.source_agents.append(source_agent)
                seen_sources.add(source_agent)
        _merge_runtime_script_spec_into_plan(plan, spec, agent_name=agent_name)

    if not plan.has_work:
        plan.validation_notes.append("Spec blocks were found, but no valid files, TypeIds, CMake entries, module registrations, additions, or patches passed validation.")
    rewrites: dict[str, list[str]] = {}
    # 1. Inject missing AZ::* / AZStd:: / AzFramework / Physics includes when
    #    the agent referenced a known type but forgot the header. This catches
    #    the most common mid-build C2039 failure mode without human intervention.
    for path, fixes in _auto_inject_az_includes(plan).items():
        rewrites.setdefault(path, []).extend(fixes)
    # 2. Rewrite #include lines whose path is wrong but where we can suggest a
    #    unique correct path inside the project's generated set.
    for path, fixes in _auto_fix_includes(plan).items():
        rewrites.setdefault(path, []).extend(fixes)
    if rewrites:
        plan.file_include_rewrites = rewrites
        for path, fixes in rewrites.items():
            plan.validation_notes.append(
                f"auto-rewrote {len(fixes)} include line(s) in {path}: {'; '.join(fixes)}"
            )
    file_errors, module_errors = _validate_generated_include_paths(plan)
    plan.file_errors = file_errors
    plan.module_include_errors = module_errors
    for path, errs in file_errors.items():
        plan.validation_errors.extend(f"{path}: {err}" for err in errs)
    plan.validation_errors.extend(module_errors)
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
    lines.extend(["", "### Addition Files (extending mode)"])
    lines.extend(f"- `{file.relative_path}`" for file in plan.addition_files) if plan.addition_files else lines.append("- none")
    lines.extend(["", "### Patches (modifying mode)"])
    if plan.patches:
        for p in plan.patches:
            lines.append(f"- `{p.target_file}` ({len(p.ops)} op{'s' if len(p.ops) != 1 else ''})")
            for op in p.ops:
                anchor = op.anchor_unique_text or op.anchor_start_text or "(none)"
                lines.append(f"  - `{op.op}` @ `{anchor[:60]}`{'...' if len(anchor) > 60 else ''}")
    else:
        lines.append("- none")
    lines.extend(["", "### Design Docs (under maf/)"])
    if plan.design_doc_files:
        for d in plan.design_doc_files:
            lines.append(f"- `{d.relative_path}`")
    else:
        lines.append("- none")
    lines.extend(["", "### Data Loader Configs"])
    if plan.data_loader_configs:
        for c in plan.data_loader_configs:
            lines.append(f"- `{c.namespace}::{c.class_name}` -> `{c.header_path}` ({len(c.fields)} field{'s' if len(c.fields) != 1 else ''})")
            for f in c.fields[:8]:
                lines.append(f"  - `{f.type} m_{f.name} = {f.default}`")
            if len(c.fields) > 8:
                lines.append(f"  - ... {len(c.fields) - 8} more field(s)")
    else:
        lines.append("- none")
    lines.extend(["", "### Runtime Scripts (Python tests / Lua / ScriptEvents)"])
    if plan.runtime_scripts:
        for s in plan.runtime_scripts:
            lines.append(f"- `[{s.kind}]` `{s.relative_path}`")
    else:
        lines.append("- none")
    lines.extend(["", "### TypeIds"])
    lines.extend(f"- `{name}` = `{value}`" for name, value in plan.type_ids.items()) if plan.type_ids else lines.append("- none")
    lines.extend(["", "### CMake Entries"])
    lines.extend(f"- `{entry}`" for entry in plan.cmake_entries) if plan.cmake_entries else lines.append("- none")
    lines.extend(["", "### Module Includes"])
    lines.extend(f"- `{entry}`" for entry in plan.module_includes) if plan.module_includes else lines.append("- none")
    lines.extend(["", "### Module Descriptors"])
    lines.extend(f"- `{entry}`" for entry in plan.module_descriptors) if plan.module_descriptors else lines.append("- none")
    lines.extend(["", "### Auto Include Rewrites"])
    if plan.file_include_rewrites:
        for path, fixes in plan.file_include_rewrites.items():
            lines.append(f"- `{path}`")
            lines.extend(f"  - `{fix}`" for fix in fixes)
    else:
        lines.append("- none")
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

    # Per-file apply for codegen_spec (mode=new). Files with their own include errors
    # are skipped individually, while clean files in the same plan still land on disk.
    # cmake entries and module includes/descriptors are then filtered to match only
    # the files that did land, which keeps the build graph consistent.
    applied_relative: set[str] = set()
    for generated in plan.files:
        relative = generated.relative_path
        path = root / relative
        valid, note = _validate_project_path(relative, require_file=True)
        if not valid:
            notes.append(note)
            skipped.append(relative)
            continue
        if relative in plan.file_errors:
            for err in plan.file_errors[relative]:
                notes.append(f"ERROR: {relative}: {err}")
            skipped.append(relative)
            continue
        if path.exists():
            skipped.append(_display_path(path, root))
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        _write_utf8_crlf(path, generated.content)
        changed.append(_display_path(path, root))
        applied_relative.add(relative)

    # Addition files (mode=extending). Same shape as plan.files but collisions are
    # treated as ERRORS instead of silent skips. The agent picked a name that
    # already exists; that means either it's not actually a new component, or its
    # name conflicts with an existing one. Either way the user needs to know.
    for generated in plan.addition_files:
        relative = generated.relative_path
        path = root / relative
        valid, note = _validate_project_path(relative, require_file=True)
        if not valid:
            notes.append(note)
            skipped.append(relative)
            continue
        if relative in plan.file_errors:
            for err in plan.file_errors[relative]:
                notes.append(f"ERROR: {relative}: {err}")
            skipped.append(relative)
            continue
        if path.exists():
            notes.append(
                f"ERROR: addition_spec target `{relative}` already exists. "
                f"Pick a different component name (旁补 means *new* file beside old) "
                f"or switch to a patch_spec if the intent is to modify the existing file."
            )
            skipped.append(relative)
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        _write_utf8_crlf(path, generated.content)
        changed.append(_display_path(path, root))
        applied_relative.add(relative)

    # Patches (mode=modifying). Each patch reads the target file, applies anchored
    # ops in order, writes back. Anchor uniqueness is verified per op.
    for patch in plan.patches:
        target_relative = patch.target_file
        target_path = root / target_relative
        valid, note = _validate_project_path(target_relative, require_file=True)
        if not valid:
            notes.append(f"ERROR: patch {note}")
            skipped.append(target_relative)
            continue
        if not target_path.exists():
            notes.append(
                f"ERROR: patch_spec target `{target_relative}` does not exist on disk. "
                f"Use codegen_spec or addition_spec for new files instead."
            )
            skipped.append(target_relative)
            continue
        try:
            original = target_path.read_text(encoding="utf-8-sig")
            patched, op_notes = _apply_patch_ops(original, patch.ops)
        except _PatchAnchorError as exc:
            notes.append(f"ERROR: patch `{target_relative}`: {exc}")
            skipped.append(target_relative)
            continue
        for op_note in op_notes:
            notes.append(f"patch `{target_relative}`: {op_note}")
        if patched == original:
            skipped.append(f"{target_relative} (no-op patch)")
            continue
        _write_utf8_crlf(target_path, patched)
        changed.append(_display_path(target_path, root))
        applied_relative.add(target_relative)

    # Design docs (mode=design_doc): write under maf/, allow overwrite (designs
    # iterate). Path validation happened at merge time; here we just write.
    for design in plan.design_doc_files:
        target = root / design.relative_path
        target.parent.mkdir(parents=True, exist_ok=True)
        already_existed = target.exists()
        previous_content = target.read_text(encoding="utf-8-sig") if already_existed else ""
        if already_existed and previous_content == design.content:
            skipped.append(f"{design.relative_path} (no design doc change)")
            continue
        _write_utf8_crlf(target, design.content)
        changed.append(_display_path(target, root))
        applied_relative.add(design.relative_path)
        if already_existed:
            notes.append(f"design doc updated: {design.relative_path}")

    # Data-loader configs (mode=data_loader): render reflect-struct .h and write.
    for config in plan.data_loader_configs:
        target = root / config.header_path
        if config.header_path in plan.file_errors:
            for err in plan.file_errors[config.header_path]:
                notes.append(f"ERROR: {config.header_path}: {err}")
            skipped.append(config.header_path)
            continue
        rendered = _render_data_loader_header(config)
        if target.exists() and target.read_text(encoding="utf-8-sig") == rendered:
            skipped.append(f"{config.header_path} (no data_loader change)")
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        _write_utf8_crlf(target, rendered)
        changed.append(_display_path(target, root))
        applied_relative.add(config.header_path)
        # Auto-derive cmake / module-include for the generated header.
        derived_cmake = config.header_path.removeprefix("Gem/")
        if derived_cmake not in plan.cmake_entries:
            plan.cmake_entries.append(derived_cmake)
        derived_include = f'#include <{config.header_path.removeprefix("Gem/Include/")}>'
        if derived_include not in plan.module_includes:
            plan.module_includes.append(derived_include)
        # TypeId for the config struct so it round-trips with TypeIds.h.
        plan.type_ids.setdefault(config.type_id_name, config.type_id_value)

    # Runtime scripts (.py tests, .lua, .scriptevents): overwrite allowed
    # because these iterate naturally across runs (test cases get tightened,
    # Lua tweaks, ScriptEvents schema evolution, etc.). Path validation already
    # happened at merge time, so here we just write. These don't feed into
    # cmake/module includes.
    for script in plan.runtime_scripts:
        target = root / script.relative_path
        target.parent.mkdir(parents=True, exist_ok=True)
        already_existed = target.exists()
        previous_content = target.read_text(encoding="utf-8-sig") if already_existed else ""
        if already_existed and previous_content == script.content:
            skipped.append(f"{script.relative_path} (no runtime_script change)")
            continue
        _write_utf8_crlf(target, script.content)
        changed.append(_display_path(target, root))
        applied_relative.add(script.relative_path)
        if already_existed:
            notes.append(f"runtime_script ({script.kind}) updated: {script.relative_path}")

    # TypeIds are independent of include validation and safe to add even when files
    # are skipped, but only if at least one file (or other artifact) succeeded.
    if applied_relative and _ensure_type_ids(root / TYPE_IDS_PATH.relative_to(PROJECT_ROOT), plan.type_ids):
        changed.append(_display_path(root / TYPE_IDS_PATH.relative_to(PROJECT_ROOT), root))

    # cmake entries: keep only those whose corresponding file actually landed.
    accepted_cmake = []
    for entry in plan.cmake_entries:
        candidate_path = f"Gem/{entry.lstrip('/')}"
        if candidate_path in applied_relative:
            accepted_cmake.append(entry)
        else:
            skipped.append(f"{entry} (file not applied)")
    if accepted_cmake and _ensure_cmake_entries(root / FILES_CMAKE_PATH.relative_to(PROJECT_ROOT), accepted_cmake):
        changed.append(_display_path(root / FILES_CMAKE_PATH.relative_to(PROJECT_ROOT), root))

    # Module includes/descriptors: skip wholesale on plan-level include errors,
    # otherwise filter to includes that point at applied generated files.
    module_includes_to_apply: list[str] = []
    module_descriptors_to_apply: list[str] = []
    if plan.module_include_errors:
        for err in plan.module_include_errors:
            notes.append(f"ERROR: {err}")
        skipped.extend(plan.module_includes)
        skipped.extend(plan.module_descriptors)
    elif not applied_relative:
        # No file landed -> module_includes/descriptors would point to nothing.
        skipped.extend(plan.module_includes)
        skipped.extend(plan.module_descriptors)
    else:
        applied_normalized = {_normalize_project_path(p) for p in applied_relative}
        module_path = PurePosixPath("Gem/Source/XXProjectModule.cpp")
        for include_line in plan.module_includes:
            includes = _quoted_includes(include_line)
            if not includes:
                # angle-bracket include such as <XXProject/EBus/Foo.h>; let it through
                # for now. Detect-and-skip handling can be added later.
                module_includes_to_apply.append(include_line)
                continue
            target = includes[0]
            if not _should_validate_local_include(target, applied_normalized):
                module_includes_to_apply.append(include_line)
                continue
            if _resolve_local_include(module_path, target, applied_normalized):
                module_includes_to_apply.append(include_line)
            else:
                skipped.append(f"{include_line.strip()} (target file not applied)")
        # Module descriptors don't carry a path; keep them as long as at least
        # one corresponding include line stayed.
        if module_includes_to_apply or not plan.module_includes:
            module_descriptors_to_apply.extend(plan.module_descriptors)
        else:
            skipped.extend(plan.module_descriptors)

    if (module_includes_to_apply or module_descriptors_to_apply) and _ensure_module_registrations(
        root / MODULE_PATH.relative_to(PROJECT_ROOT),
        module_includes_to_apply,
        module_descriptors_to_apply,
    ):
        changed.append(_display_path(root / MODULE_PATH.relative_to(PROJECT_ROOT), root))

    notes.extend(_validate_project_codegen(root, plan))
    applied = bool(changed)
    report = render_apply_report(plan, changed, skipped, notes, applied=applied)
    return CodegenApplyResult(applied, tuple(changed), tuple(skipped), tuple(notes), report)


_AZ_COMPONENT_RE = re.compile(r"\bAZ_COMPONENT\s*\(\s*(\w+)\s*,")


def extract_component_names(plan: CodegenPlan) -> list[str]:
    """Pull AZ_COMPONENT-declared class names out of the plan's file content.

    Walks both ``plan.files`` (mode=new) and ``plan.addition_files`` (mode=extending)
    so post-build prompts know everything that just got compiled. Patches don't add
    new component classes (typically), so they're not scanned here. Order is the
    order of first appearance; duplicates dropped.
    """

    seen: set[str] = set()
    names: list[str] = []
    for file in list(plan.files) + list(plan.addition_files):
        for match in _AZ_COMPONENT_RE.finditer(file.content):
            name = match.group(1).strip()
            if name and name not in seen:
                seen.add(name)
                names.append(name)
    return names


class _PatchAnchorError(Exception):
    """Raised when a patch anchor doesn't appear exactly once in the target file."""


def _apply_patch_ops(content: str, ops: list[PatchOp]) -> tuple[str, list[str]]:
    """Apply a sequence of ``PatchOp`` against file content.

    Each op's anchor must match exactly once in the *current* content (after any
    prior ops in the same patch have already been applied). Newlines are
    preserved; if the inserted text doesn't end with ``\\n``, one is added so
    the next line lands cleanly.
    """

    notes: list[str] = []
    out = content
    for index, op in enumerate(ops):
        if op.op in ("insert_after", "insert_before"):
            anchor = op.anchor_unique_text
            if not anchor:
                raise _PatchAnchorError(f"op[{index}] {op.op} has empty anchor_unique_text.")
            occurrences = out.count(anchor)
            if occurrences == 0:
                raise _PatchAnchorError(
                    f"op[{index}] {op.op}: anchor not found. anchor preview = `{anchor[:60]!s}...`"
                )
            if occurrences > 1:
                raise _PatchAnchorError(
                    f"op[{index}] {op.op}: anchor matches {occurrences} times in target file. "
                    f"Agent must pick a more specific anchor (include surrounding identifier or namespace). "
                    f"anchor preview = `{anchor[:60]!s}...`"
                )
            insert = op.insert
            if op.op == "insert_after":
                idx = out.index(anchor) + len(anchor)
                prefix = "" if out[idx:idx + 1] == "\n" else "\n"
                suffix = "" if insert.endswith("\n") else "\n"
                out = out[:idx] + prefix + insert + suffix + out[idx:]
            else:
                idx = out.index(anchor)
                suffix = "" if insert.endswith("\n") else "\n"
                out = out[:idx] + insert + suffix + out[idx:]
            notes.append(f"op[{index}] {op.op} ok")
            continue
        if op.op == "replace_block":
            start = op.anchor_start_text
            end = op.anchor_end_text
            if not start or not end:
                raise _PatchAnchorError(
                    f"op[{index}] replace_block requires both anchor_start_text and anchor_end_text."
                )
            start_count = out.count(start)
            if start_count != 1:
                raise _PatchAnchorError(
                    f"op[{index}] replace_block: anchor_start_text matches {start_count} times. "
                    f"start preview = `{start[:60]!s}...`"
                )
            start_idx = out.index(start)
            end_search_from = start_idx + len(start)
            end_pos = out.find(end, end_search_from)
            if end_pos < 0:
                raise _PatchAnchorError(
                    f"op[{index}] replace_block: anchor_end_text not found after anchor_start_text. "
                    f"end preview = `{end[:60]!s}...`"
                )
            end_idx = end_pos + len(end)
            replacement = op.replacement
            if not replacement.endswith("\n") and out[end_idx:end_idx + 1] != "\n":
                replacement = replacement + "\n"
            out = out[:start_idx] + replacement + out[end_idx:]
            notes.append(f"op[{index}] replace_block ok")
            continue
        raise _PatchAnchorError(f"op[{index}] has unsupported op `{op.op}`.")
    return out, notes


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
    if plan.file_include_rewrites:
        lines.extend(["", "### Auto Include Rewrites"])
        for path, fixes in plan.file_include_rewrites.items():
            lines.append(f"- `{path}`")
            lines.extend(f"  - `{fix}`" for fix in fixes)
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
    return _extract_specs_with_marker(text, marker_key="o3de_codegen_spec", required_field="files")


def _extract_addition_specs(text: str) -> list[dict[str, Any]]:
    return _extract_specs_with_marker(text, marker_key="o3de_codegen_addition_spec", required_field="files")


def _extract_patch_specs(text: str) -> list[dict[str, Any]]:
    return _extract_specs_with_marker(text, marker_key="o3de_codegen_patch_spec", required_field="patches")


def _extract_design_doc_specs(text: str) -> list[dict[str, Any]]:
    return _extract_specs_with_marker(text, marker_key="design_doc_spec", required_field="files")


def _extract_data_loader_specs(text: str) -> list[dict[str, Any]]:
    return _extract_specs_with_marker(text, marker_key="o3de_data_loader_spec", required_field="configs")


def _extract_runtime_script_specs(text: str) -> list[dict[str, Any]]:
    return _extract_specs_with_marker(text, marker_key="o3de_runtime_script_spec", required_field="files")


def _extract_specs_with_marker(text: str, *, marker_key: str, required_field: str) -> list[dict[str, Any]]:
    """Shared helper used by codegen / addition / patch spec extractors.

    Walks markdown fences and balanced ``{}`` blocks, parses JSON, and unwraps the
    expected top-level key. Deduplicates by canonical JSON to neutralize the double-
    discovery that happens when the same spec is matched both by the fence regex
    and the balanced-brace walker.
    """

    specs: list[dict[str, Any]] = []
    seen_keys: set[str] = set()
    for block in _candidate_json_blocks_for_marker(text, marker_key):
        try:
            payload = json.loads(block)
        except json.JSONDecodeError:
            continue
        spec = _unwrap_marker_spec(payload, marker_key=marker_key, required_field=required_field)
        if spec is None:
            continue
        key = json.dumps(spec, sort_keys=True, ensure_ascii=False)
        if key in seen_keys:
            continue
        seen_keys.add(key)
        specs.append(spec)
    return specs


def _candidate_json_blocks(text: str) -> list[str]:
    """Backwards-compat alias used by older callers; equivalent to the codegen_spec marker path."""
    return _candidate_json_blocks_for_marker(text, "o3de_codegen_spec")


def _candidate_json_blocks_for_marker(text: str, marker_key: str) -> list[str]:
    blocks: list[str] = []
    fence_pattern = re.compile(r"```(?:json|" + re.escape(marker_key) + r")?\s*(.*?)```", re.IGNORECASE | re.DOTALL)
    blocks.extend(match.group(1).strip() for match in fence_pattern.finditer(text) if marker_key in match.group(1))
    blocks.extend(_balanced_json_objects_for_marker(text, marker_key))
    return blocks


def _balanced_json_objects(text: str) -> list[str]:
    """Backwards-compat alias for the codegen_spec marker."""
    return _balanced_json_objects_for_marker(text, "o3de_codegen_spec")


def _balanced_json_objects_for_marker(text: str, marker_key: str) -> list[str]:
    objects: list[str] = []
    marker = '"' + marker_key + '"'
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
    """Backwards-compat alias for codegen_spec unwrap."""
    return _unwrap_marker_spec(payload, marker_key="o3de_codegen_spec", required_field="files")


def _unwrap_marker_spec(payload: Any, *, marker_key: str, required_field: str) -> dict[str, Any] | None:
    if not isinstance(payload, dict):
        return None
    inner = payload.get(marker_key)
    if isinstance(inner, dict):
        return inner
    # Support agents that emit the spec at the top level (no marker_key wrapping)
    # provided the required structural field is present.
    if payload.get("version") is not None and required_field in payload:
        return payload
    return None


def _merge_spec_into_plan(plan: CodegenPlan, spec: dict[str, Any], *, agent_name: str) -> None:
    """Merge a regular ``o3de_codegen_spec`` (mode=new) into ``plan.files``."""
    _merge_spec_common(plan, spec, agent_name=agent_name, target_files=plan.files, target_label="files")


def _merge_addition_spec_into_plan(plan: CodegenPlan, spec: dict[str, Any], *, agent_name: str) -> None:
    """Merge an ``o3de_codegen_addition_spec`` (mode=extending) into ``plan.addition_files``.

    Same shape as codegen_spec but apply layer ERRORS on file collision instead of
    silently skipping. Used to add new components beside existing ones in a covered
    module without touching the originals.
    """
    _merge_spec_common(plan, spec, agent_name=agent_name, target_files=plan.addition_files, target_label="addition_files")


def _merge_spec_common(
    plan: CodegenPlan,
    spec: dict[str, Any],
    *,
    agent_name: str,
    target_files: list[GeneratedFile],
    target_label: str,
) -> None:
    if spec.get("summary"):
        plan.validation_notes.append(f"{agent_name}: {spec['summary']}")
    for module_id in _as_string_list(spec.get("modules")):
        if module_id and module_id not in plan.source_modules:
            plan.source_modules.append(module_id)
        # Code-emitting spec (codegen / addition) — these modules genuinely have
        # C++ landing on disk, so they belong in code_source_modules. design_doc
        # / data_loader / runtime_script merge functions deliberately do NOT
        # touch this field.
        if module_id and module_id not in plan.code_source_modules:
            plan.code_source_modules.append(module_id)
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

    all_known_paths = {f.relative_path for f in plan.files} | {f.relative_path for f in plan.addition_files}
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
        if normalized_path in all_known_paths:
            plan.validation_notes.append(f"{agent_name}: skipped duplicate file `{normalized_path}` (already in plan).")
            continue
        target_files.append(GeneratedFile(normalized_path, content))
        all_known_paths.add(normalized_path)

    for entry in _as_string_list(spec.get("cmake_entries")):
        normalized = _normalize_cmake_entry(entry)
        if normalized is None:
            plan.validation_notes.append(f"{agent_name}: skipped invalid CMake entry `{entry}`.")
        elif normalized not in plan.cmake_entries:
            plan.cmake_entries.append(normalized)

    for include in _as_string_list(spec.get("module_includes")):
        include = _normalize_module_include_line(include.strip())
        if include and include not in plan.module_includes:
            plan.module_includes.append(include)

    for descriptor in _as_string_list(spec.get("module_descriptors")):
        descriptor = descriptor.strip()
        if descriptor and descriptor not in plan.module_descriptors:
            plan.module_descriptors.append(descriptor)


def _merge_design_doc_spec_into_plan(plan: CodegenPlan, spec: dict[str, Any], *, agent_name: str) -> None:
    """Merge a ``design_doc_spec`` into ``plan.design_doc_files``.

    Path validation: every file's path **must** start with ``maf/``. Anything
    that would land at the project root or under ``Gem/`` is rejected. Design
    docs aren't C++; we don't want them polluting the engine codebase.
    """

    if spec.get("summary"):
        plan.validation_notes.append(f"{agent_name}: {spec['summary']}")
    spec_modules = [m for m in _as_string_list(spec.get("modules")) if m]
    for module_id in spec_modules:
        if module_id not in plan.source_modules:
            plan.source_modules.append(module_id)
    for note in _as_string_list(spec.get("validation_notes")):
        plan.validation_notes.append(f"{agent_name}: {note}")

    known_paths = {f.relative_path for f in plan.design_doc_files}
    for item in _as_list(spec.get("files")):
        if not isinstance(item, dict):
            plan.validation_notes.append(f"{agent_name}: skipped malformed design doc entry.")
            continue
        raw_path = str(item.get("path", "")).strip().replace("\\", "/")
        content = item.get("content")
        if not raw_path:
            plan.validation_notes.append(f"{agent_name}: skipped design doc with empty path.")
            continue
        valid, note = _validate_maf_design_path(raw_path)
        if not valid:
            plan.validation_notes.append(f"{agent_name}: {note}")
            continue
        if not isinstance(content, str) or not content.strip():
            plan.validation_notes.append(f"{agent_name}: skipped design doc `{raw_path}` because content is empty.")
            continue
        normalized = raw_path
        if normalized in known_paths:
            plan.validation_notes.append(f"{agent_name}: skipped duplicate design doc `{normalized}`.")
            continue
        plan.design_doc_files.append(GeneratedFile(normalized, content))
        known_paths.add(normalized)
        for module_id in spec_modules:
            plan.design_doc_modules.setdefault(module_id, []).append(normalized)


def _validate_maf_design_path(path: str) -> tuple[bool, str]:
    """Design doc paths must live under ``maf/``. Project root pollution is rejected."""

    normalized = path.replace("\\", "/").strip().lstrip("./")
    if not normalized:
        return False, "design doc path is empty."
    pure = PurePosixPath(normalized)
    if pure.is_absolute() or ".." in pure.parts:
        return False, f"design doc path `{path}` cannot be absolute or contain `..`."
    if pure.parts[0] != "maf":
        return False, (
            f"design doc path `{path}` is not under maf/. MAF-generated docs must live under "
            f"the project's maf/ folder (e.g. maf/design/<subsystem>/<file>.md), not at the "
            f"project root."
        )
    if len(pure.parts) < 3:
        return False, (
            f"design doc path `{path}` must include at least a subdirectory under maf/ "
            f"(e.g. maf/design/balance/<file>.md). Top-level files directly under maf/ are reserved."
        )
    allowed_suffixes = {
        ".md", ".markdown", ".txt",  # docs
        ".json", ".yaml", ".yml",    # configs / data tables (BalanceAgent / Lighting / Perf / DevOps / Telemetry)
    }
    if pure.suffix.lower() not in allowed_suffixes:
        return False, (
            f"design doc path `{path}` must end with one of: "
            f"{', '.join(sorted(allowed_suffixes))}. Use codegen_spec for source code (.h/.cpp), "
            f"editor_action_spec for Editor scene operations, and design_doc_spec for these "
            f"text/config artifacts only."
        )
    return True, "ok"


def _merge_data_loader_spec_into_plan(plan: CodegenPlan, spec: dict[str, Any], *, agent_name: str) -> None:
    """Merge an ``o3de_data_loader_spec`` into ``plan.data_loader_configs``.

    The apply layer renders each config into a .h under ``Gem/Include/XXProject/``
    with reflection bindings. ``cmake_entries`` and ``module_includes`` are
    auto-derived; agents only declare the schema.
    """

    if spec.get("summary"):
        plan.validation_notes.append(f"{agent_name}: {spec['summary']}")
    for module_id in _as_string_list(spec.get("modules")):
        if module_id and module_id not in plan.source_modules:
            plan.source_modules.append(module_id)
    for note in _as_string_list(spec.get("validation_notes")):
        plan.validation_notes.append(f"{agent_name}: {note}")

    known_classes = {cfg.class_name for cfg in plan.data_loader_configs}
    for item in _as_list(spec.get("configs")):
        if not isinstance(item, dict):
            plan.validation_notes.append(f"{agent_name}: skipped malformed data_loader config entry.")
            continue
        class_name = str(item.get("class_name", "")).strip()
        if not class_name:
            plan.validation_notes.append(f"{agent_name}: skipped data_loader entry with empty class_name.")
            continue
        if class_name in known_classes:
            plan.validation_notes.append(f"{agent_name}: skipped duplicate data_loader class `{class_name}`.")
            continue
        namespace = str(item.get("namespace", "") or "XXProject").strip() or "XXProject"
        header_path = str(item.get("header_path", "")).strip().replace("\\", "/")
        if not header_path:
            header_path = f"Gem/Include/XXProject/{class_name}.h"
        valid, note = _validate_project_path(header_path, require_file=True)
        if not valid:
            plan.validation_notes.append(f"{agent_name}: data_loader `{class_name}` {note}")
            continue
        type_id_name = str(item.get("type_id_name", f"{class_name}TypeId")).strip()
        type_id_value = _resolve_type_id_value(str(item.get("type_id_value", "")).strip())
        fields: list[DataLoaderField] = []
        for raw_field in _as_list(item.get("fields")):
            if not isinstance(raw_field, dict):
                continue
            fname = str(raw_field.get("name", "")).strip()
            ftype = str(raw_field.get("type", "")).strip()
            fdefault = str(raw_field.get("default", "")).strip()
            if not (fname and ftype):
                continue
            fields.append(
                DataLoaderField(
                    name=fname,
                    type=ftype,
                    default=fdefault or _default_for_type(ftype),
                    description=str(raw_field.get("description", "") or "").strip(),
                    ui_label=str(raw_field.get("ui_label", "") or "").strip(),
                    ui_min=(str(raw_field.get("ui_min")).strip() if raw_field.get("ui_min") is not None else None),
                    ui_max=(str(raw_field.get("ui_max")).strip() if raw_field.get("ui_max") is not None else None),
                )
            )
        if not fields:
            plan.validation_notes.append(f"{agent_name}: data_loader `{class_name}` has no fields; skipped.")
            continue
        plan.data_loader_configs.append(
            DataLoaderConfig(
                class_name=class_name,
                namespace=namespace,
                header_path=_normalize_project_path(header_path),
                type_id_name=type_id_name,
                type_id_value=type_id_value,
                fields=fields,
                summary=str(item.get("summary", "") or "").strip(),
            )
        )
        known_classes.add(class_name)


_RUNTIME_SCRIPT_KIND_RULES: dict[str, dict[str, Any]] = {
    "test": {
        "roots": ("Gem/PythonTests/",),
        "suffixes": (".py",),
        "label": "Python integration test",
    },
    "lua_runtime": {
        "roots": ("Assets/Scripts/", "Gem/Source/"),
        "suffixes": (".lua",),
        "label": "Lua runtime script",
    },
    "scriptevents": {
        "roots": ("Assets/Scripts/",),
        "suffixes": (".scriptevents",),
        "label": "ScriptEvents asset",
    },
    # NOTE: "scriptcanvas" is intentionally NOT supported. Project policy
    # excludes the visual ScriptCanvas surface — gameplay scripting goes
    # through Lua and ScriptEvents only. If a future task needs ScriptCanvas,
    # add the kind back and re-enable the corresponding prompt guidance.
}


def _validate_runtime_script_path(path: str, kind: str) -> tuple[bool, str]:
    """Path validator for o3de_runtime_script_spec entries, dispatched by ``kind``.

    Each kind pins the allowed top-level roots and file extensions. We deliberately
    keep this stricter than the C++ validator because runtime scripts land outside
    Gem/Source — a misrouted .py or .lua won't show up in the build, so we'd rather
    reject up-front than write a file the engine never picks up.
    """

    rules = _RUNTIME_SCRIPT_KIND_RULES.get(kind)
    if rules is None:
        return False, (
            f"runtime_script kind `{kind}` is not recognized. Use one of: "
            f"{', '.join(sorted(_RUNTIME_SCRIPT_KIND_RULES))}."
        )
    normalized = path.replace("\\", "/").strip().lstrip("./")
    if not normalized:
        return False, "runtime_script path is empty."
    pure = PurePosixPath(normalized)
    if pure.is_absolute() or ".." in pure.parts:
        return False, f"runtime_script path `{path}` cannot be absolute or contain `..`."
    suffix = pure.suffix.lower()
    if suffix not in rules["suffixes"]:
        return False, (
            f"runtime_script path `{path}` for kind `{kind}` ({rules['label']}) "
            f"must end with one of: {', '.join(rules['suffixes'])}."
        )
    if not any(normalized.startswith(root) for root in rules["roots"]):
        return False, (
            f"runtime_script path `{path}` for kind `{kind}` must live under one of: "
            f"{', '.join(rules['roots'])}. Got `{normalized}`."
        )
    if any(part in BANNED_PATH_PARTS for part in pure.parts):
        return False, f"runtime_script path `{path}` traverses banned directory."
    return True, "ok"


def _merge_runtime_script_spec_into_plan(plan: CodegenPlan, spec: dict[str, Any], *, agent_name: str) -> None:
    """Merge an ``o3de_runtime_script_spec`` into ``plan.runtime_scripts``.

    Runtime scripts are non-C++ artifacts: AutomationTestAgent / QAAgent emit
    ``kind="test"`` Python files under ``Gem/PythonTests/``; ScriptingAgent
    emits ``kind="lua_runtime"`` and ``kind="scriptevents"`` under
    ``Assets/Scripts/``. The apply layer allows overwrite — these scripts
    iterate naturally across runs. Project policy excludes ScriptCanvas (the
    visual graph surface).
    """

    if spec.get("summary"):
        plan.validation_notes.append(f"{agent_name}: {spec['summary']}")
    for module_id in _as_string_list(spec.get("modules")):
        if module_id and module_id not in plan.source_modules:
            plan.source_modules.append(module_id)
    for note in _as_string_list(spec.get("validation_notes")):
        plan.validation_notes.append(f"{agent_name}: {note}")

    known_paths = {f.relative_path for f in plan.runtime_scripts}
    default_kind = str(spec.get("kind", "") or "").strip().lower()
    for item in _as_list(spec.get("files")):
        if not isinstance(item, dict):
            plan.validation_notes.append(f"{agent_name}: skipped malformed runtime_script entry.")
            continue
        raw_path = str(item.get("path", "")).strip().replace("\\", "/")
        content = item.get("content")
        kind = str(item.get("kind", "") or default_kind).strip().lower()
        if not raw_path:
            plan.validation_notes.append(f"{agent_name}: skipped runtime_script with empty path.")
            continue
        if not kind:
            plan.validation_notes.append(
                f"{agent_name}: runtime_script `{raw_path}` missing `kind`; expected one of "
                f"{', '.join(sorted(_RUNTIME_SCRIPT_KIND_RULES))}."
            )
            continue
        valid, note = _validate_runtime_script_path(raw_path, kind)
        if not valid:
            plan.validation_notes.append(f"{agent_name}: {note}")
            continue
        if not isinstance(content, str) or not content.strip():
            plan.validation_notes.append(f"{agent_name}: skipped runtime_script `{raw_path}` because content is empty.")
            continue
        normalized = raw_path.lstrip("./")
        if normalized in known_paths:
            plan.validation_notes.append(f"{agent_name}: skipped duplicate runtime_script `{normalized}`.")
            continue
        plan.runtime_scripts.append(RuntimeScriptFile(normalized, content, kind))
        known_paths.add(normalized)


def _render_data_loader_header(config: DataLoaderConfig) -> str:
    """Render a complete .h for a data-loader config struct.

    Output is a self-contained reflect struct: SerializeContext binding for
    persistence + EditContext binding so designers can tune values from the
    Editor's Property Tree without recompiling component code. Member names use
    the field's declared name verbatim.
    """

    member_lines: list[str] = []
    serialize_lines: list[str] = []
    edit_lines: list[str] = []
    for f in config.fields:
        comment = f"  ///< {f.description}" if f.description else ""
        member_lines.append(f"        {f.type} m_{f.name} = {f.default};{comment}")
        serialize_lines.append(f'                    ->Field("{f.name}", &{config.class_name}::m_{f.name})')
        ui_label = f.ui_label or f.name
        ui_help = f.description or f.ui_label or f"{f.name} value"
        edit_pieces = [
            f'                        ->DataElement(AZ::Edit::UIHandlers::Default, &{config.class_name}::m_{f.name}, "{ui_label}", "{ui_help}")',
        ]
        if f.ui_min is not None:
            edit_pieces.append(f"                            ->Attribute(AZ::Edit::Attributes::Min, {f.ui_min})")
        if f.ui_max is not None:
            edit_pieces.append(f"                            ->Attribute(AZ::Edit::Attributes::Max, {f.ui_max})")
        edit_lines.extend(edit_pieces)

    members_block = "\n".join(member_lines) if member_lines else "        // (no fields)"
    serialize_block = "\n".join(serialize_lines)
    edit_block = "\n".join(edit_lines)

    summary = config.summary or f"Auto-generated data-loader struct for {config.class_name}."
    parts = [
        "#pragma once",
        "",
        "// Generated by MAF data_loader_spec; DO NOT manually edit unless you migrate the spec too.",
        f"// {summary}",
        "",
        "#include <AzCore/RTTI/RTTI.h>",
        "#include <AzCore/RTTI/TypeInfo.h>",
        "#include <AzCore/Memory/SystemAllocator.h>",
        "#include <AzCore/Serialization/SerializeContext.h>",
        "#include <AzCore/Serialization/EditContext.h>",
        "#include <AzCore/std/string/string.h>",
        "",
        f"namespace {config.namespace}",
        "{",
        f"    class {config.class_name}",
        "    {",
        "    public:",
        f'        AZ_TYPE_INFO({config.class_name}, "{config.type_id_value}");',
        f"        AZ_CLASS_ALLOCATOR({config.class_name}, AZ::SystemAllocator);",
        "",
        members_block,
        "",
        "        static void Reflect(AZ::ReflectContext* context)",
        "        {",
        "            if (auto* serializeContext = azrtti_cast<AZ::SerializeContext*>(context))",
        "            {",
        f"                serializeContext->Class<{config.class_name}>()",
        "                    ->Version(1)",
        serialize_block + ";" if serialize_block else "                    ;",
        "",
        "                if (auto* editContext = serializeContext->GetEditContext())",
        "                {",
        f'                    editContext->Class<{config.class_name}>("{config.class_name}", "{summary}")',
        '                        ->ClassElement(AZ::Edit::ClassElements::EditorData, "")',
        '                            ->Attribute(AZ::Edit::Attributes::AutoExpand, true)',
        edit_block + ";" if edit_block else '                        ;',
        "                }",
        "            }",
        "        }",
        "    };",
        f"}}  // namespace {config.namespace}",
        "",
    ]
    return "\n".join(parts)


def _default_for_type(ctype: str) -> str:
    """Sensible default literal for common O3DE C++ types when agent didn't specify."""

    lower = ctype.replace(" ", "").lower()
    if lower in ("float", "double"):
        return "0.0f" if lower == "float" else "0.0"
    if lower in ("int", "int32_t", "int64_t", "az::s32", "az::s64", "size_t"):
        return "0"
    if lower in ("uint", "uint32_t", "uint64_t", "az::u32", "az::u64"):
        return "0u"
    if lower == "bool":
        return "false"
    if "string" in lower:
        return ""
    return "{}"


def _merge_patch_spec_into_plan(plan: CodegenPlan, spec: dict[str, Any], *, agent_name: str) -> None:
    """Merge an ``o3de_codegen_patch_spec`` into ``plan.patches``.

    Each ``patches[]`` entry produces one ``FilePatch`` against a target file. The
    apply layer reads target file content, runs ``ops`` in order with anchored
    insert / replace, and writes back. Anchors must be globally unique in the file
    to avoid context drift.
    """

    if spec.get("summary"):
        plan.validation_notes.append(f"{agent_name}: {spec['summary']}")
    for module_id in _as_string_list(spec.get("modules")):
        if module_id and module_id not in plan.source_modules:
            plan.source_modules.append(module_id)
        # patch_spec edits real C++ on disk, so it counts as "this module has
        # C++ coverage" for next-run picker purposes. (Same rationale as in
        # _merge_spec_common — see the longer comment there.)
        if module_id and module_id not in plan.code_source_modules:
            plan.code_source_modules.append(module_id)
    for note in _as_string_list(spec.get("validation_notes")):
        plan.validation_notes.append(f"{agent_name}: {note}")

    for raw_patch in _as_list(spec.get("patches")):
        if not isinstance(raw_patch, dict):
            plan.validation_notes.append(f"{agent_name}: skipped malformed patch entry.")
            continue
        target_path = str(raw_patch.get("target_file", "")).strip()
        valid, note = _validate_project_path(target_path, require_file=True)
        if not valid:
            plan.validation_notes.append(f"{agent_name}: patch {note}")
            continue
        normalized_target = _normalize_project_path(target_path)
        ops: list[PatchOp] = []
        for raw_op in _as_list(raw_patch.get("ops")):
            if not isinstance(raw_op, dict):
                plan.validation_notes.append(f"{agent_name}: skipped malformed op in patch for `{normalized_target}`.")
                continue
            op_name = str(raw_op.get("op", "")).strip()
            if op_name not in {"insert_after", "insert_before", "replace_block"}:
                plan.validation_notes.append(f"{agent_name}: patch for `{normalized_target}` has unsupported op `{op_name}`.")
                continue
            ops.append(
                PatchOp(
                    op=op_name,
                    anchor_unique_text=str(raw_op.get("anchor_unique_text", "") or ""),
                    anchor_start_text=str(raw_op.get("anchor_start_text", "") or ""),
                    anchor_end_text=str(raw_op.get("anchor_end_text", "") or ""),
                    insert=str(raw_op.get("insert", "") or ""),
                    replacement=str(raw_op.get("replacement", "") or ""),
                )
            )
        if ops:
            plan.patches.append(FilePatch(target_file=normalized_target, ops=ops))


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
    return _normalize_module_folder_path(path.replace("\\", "/").strip().lstrip("./"))


def _to_pascal_case(snake: str) -> str:
    """Convert ``snake_case`` to ``PascalCase``.

    Used to keep module folder names consistent with O3DE's PascalCase convention
    instead of leaking ``module_id`` (which is snake_case for keyword routing) into
    the on-disk folder structure.
    """

    return "".join(part.capitalize() for part in snake.split("_") if part)


def _normalize_module_include_line(include_line: str) -> str:
    """Normalize an ``#include`` line so XXProjectModule.cpp registration is robust.

    Two repairs:
      1. **Strip ``Source/`` / ``Include/`` prefixes**. Agents occasionally emit
         ``#include <Source/CoreLoop/Foo.h>`` thinking that's how the project
         tree looks from the include search path. It isn't — Source/ is the
         in-Gem layout, not an include root. Strip the prefix and switch
         angle→quoted (``Source/...``) or angle stays angle (``Include/...``
         becomes ``XXProject/...``). Without this fix, ``_resolve_local_include``
         rejects the line and the entire module-include block gets filtered,
         so the component never registers in the Module.
      2. **PascalCase the module folder segment**. ``core_loop/Foo.h`` →
         ``CoreLoop/Foo.h``, matching the on-disk casing rule.

    Returns ``include_line`` unchanged when no path is found.
    """

    def _strip_root(body: str) -> tuple[str, str]:
        """Return ``(normalized_body, preferred_style)`` where preferred_style is
        ``'quoted'`` for in-module headers or ``'angle'`` for public headers, so
        the caller can pick the correct bracket style after a ``Source/Include/``
        prefix gets stripped. Style stays ``''`` when no prefix was stripped, in
        which case the caller keeps the original brackets."""
        b = body.replace("\\", "/").lstrip("./")
        if b.startswith("Source/"):
            return b[len("Source/"):], "quoted"
        if b.startswith("Include/XXProject/"):
            return "XXProject/" + b[len("Include/XXProject/"):], "angle"
        if b.startswith("Include/"):
            return b[len("Include/"):], "angle"
        if b.startswith("Gem/Source/"):
            return b[len("Gem/Source/"):], "quoted"
        if b.startswith("Gem/Include/XXProject/"):
            return "XXProject/" + b[len("Gem/Include/XXProject/"):], "angle"
        if b.startswith("Gem/Include/"):
            return b[len("Gem/Include/"):], "angle"
        return b, ""

    def _quoted(match: re.Match[str]) -> str:
        body, preferred = _strip_root(match.group(2))
        body = _normalize_module_folder_path_under_root(body)
        if preferred == "angle":
            return f"{match.group(1)}<{body}>"
        return f'{match.group(1)}"{body}"'

    def _angle(match: re.Match[str]) -> str:
        body, preferred = _strip_root(match.group(2))
        body = _normalize_module_folder_path_under_root(body)
        if preferred == "quoted":
            return f'{match.group(1)}"{body}"'
        return f"{match.group(1)}<{body}>"

    new_line = re.sub(r'(#\s*include\s+)"([^"]+)"', _quoted, include_line)
    new_line = re.sub(r"(#\s*include\s+)<([^>]+)>", _angle, new_line)
    return new_line


def _normalize_module_folder_path_under_root(rel_path: str) -> str:
    """Normalize path that already has Source/Include stripped (e.g. ``core_loop/Foo.h``).

    ``core_loop/Foo.h`` -> ``CoreLoop/Foo.h``. Untouched if the first segment is
    not a snake_case identifier.
    """

    parts = rel_path.replace("\\", "/").split("/")
    if parts and parts[0].islower() and "_" in parts[0]:
        parts[0] = _to_pascal_case(parts[0])
    return "/".join(parts)


def _normalize_module_folder_path(path: str) -> str:
    """Force any module folder under ``Source/`` or ``Include/`` to PascalCase.

    ``Gem/Source/core_loop/Foo.h`` -> ``Gem/Source/CoreLoop/Foo.h``
    ``Source/level_world/Foo.cpp`` -> ``Source/LevelWorld/Foo.cpp``

    Untouched when the path doesn't contain a ``Source``/``Include`` segment, or
    when the segment after it isn't a snake_case identifier (e.g. ``XXProject``
    keeps its own casing). Operates only on the segment immediately following
    the Source/Include marker, so deep-nested file names stay as-is.
    """

    parts = path.split("/")
    for i, part in enumerate(parts):
        if part in ("Source", "Include") and i + 1 < len(parts):
            child = parts[i + 1]
            if child and child.islower() and "_" in child:
                parts[i + 1] = _to_pascal_case(child)
            break
    return "/".join(parts)


def _normalize_cmake_entry(entry: str) -> str | None:
    normalized = _normalize_project_path(entry)
    if normalized.startswith("Gem/"):
        valid, _note = _validate_project_path(normalized, require_file=True)
        if not valid:
            return None
        normalized = normalized.removeprefix("Gem/")
    # Apply the module-folder PascalCase rule one more time after stripping the
    # ``Gem/`` prefix, since cmake entries are stored without it and the path
    # marker comparisons start at the bare ``Source/`` / ``Include/`` segment.
    normalized = _normalize_module_folder_path(normalized)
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


_INCLUDE_REWRITE_RE = re.compile(
    r'(^\s*#\s*include\s+)(?:"([^"]+)"|<([^>]+)>)',
    re.MULTILINE,
)


# Common AZ::* / AZStd:: / AzFramework / Physics types and the angle-bracket
# include each one needs. Drives ``_auto_inject_az_includes`` which adds
# missing #includes to generated source files when the agent referenced a
# type but forgot the header. Keep this conservative — only types we are
# confident about, and only headers known to ship with O3DE. New entries can
# be added as additional gameplay surfaces show up in real codegen output.
#
# The keys are matched as whole tokens via ``\b<key>\b`` against the file
# content, so partial matches like ``MyVector3`` won't trigger injection.
_AZ_TYPE_TO_INCLUDE: tuple[tuple[str, str], ...] = (
    # AzCore math
    ("AZ::Vector2", "AzCore/Math/Vector2.h"),
    ("AZ::Vector3", "AzCore/Math/Vector3.h"),
    ("AZ::Vector4", "AzCore/Math/Vector4.h"),
    ("AZ::Quaternion", "AzCore/Math/Quaternion.h"),
    ("AZ::Transform", "AzCore/Math/Transform.h"),
    ("AZ::Matrix3x3", "AzCore/Math/Matrix3x3.h"),
    ("AZ::Matrix3x4", "AzCore/Math/Matrix3x4.h"),
    ("AZ::Matrix4x4", "AzCore/Math/Matrix4x4.h"),
    ("AZ::Aabb", "AzCore/Math/Aabb.h"),
    ("AZ::Obb", "AzCore/Math/Obb.h"),
    ("AZ::Color", "AzCore/Math/Color.h"),
    ("AZ::Crc32", "AzCore/Math/Crc.h"),
    ("AZ::Uuid", "AzCore/Math/Uuid.h"),
    # AzCore component / entity
    ("AZ::Entity", "AzCore/Component/Entity.h"),
    ("AZ::EntityId", "AzCore/Component/EntityId.h"),
    ("AZ::Component", "AzCore/Component/Component.h"),
    ("AZ::ComponentDescriptor", "AzCore/Component/ComponentBus.h"),
    ("AZ::ComponentBus", "AzCore/Component/ComponentBus.h"),
    ("AZ::TickBus", "AzCore/Component/TickBus.h"),
    ("AZ::TransformBus", "AzCore/Component/TransformBus.h"),
    ("AZ::TransformInterface", "AzCore/Component/TransformBus.h"),
    # AzCore serialization / reflect / RTTI
    ("AZ::ReflectContext", "AzCore/Serialization/SerializeContext.h"),
    ("AZ::SerializeContext", "AzCore/Serialization/SerializeContext.h"),
    ("AZ::EditContext", "AzCore/Serialization/EditContext.h"),
    ("AZ::BehaviorContext", "AzCore/RTTI/BehaviorContext.h"),
    # AzCore allocator
    ("AZ::SystemAllocator", "AzCore/Memory/SystemAllocator.h"),
    # AzCore EBus / events
    ("AZ::EBus", "AzCore/EBus/EBus.h"),
    ("AZ::Event", "AzCore/EBus/Event.h"),
    ("AZ::EventHandler", "AzCore/EBus/Event.h"),
    # AzCore time
    ("AZ::ScriptTimePoint", "AzCore/Script/ScriptTimePoint.h"),
    # AZStd containers / strings
    ("AZStd::string", "AzCore/std/string/string.h"),
    ("AZStd::string_view", "AzCore/std/string/string_view.h"),
    ("AZStd::vector", "AzCore/std/containers/vector.h"),
    ("AZStd::array", "AzCore/std/containers/array.h"),
    ("AZStd::unordered_map", "AzCore/std/containers/unordered_map.h"),
    ("AZStd::unordered_set", "AzCore/std/containers/unordered_set.h"),
    ("AZStd::map", "AzCore/std/containers/map.h"),
    ("AZStd::set", "AzCore/std/containers/set.h"),
    ("AZStd::pair", "AzCore/std/utils.h"),
    ("AZStd::function", "AzCore/std/functional.h"),
    ("AZStd::shared_ptr", "AzCore/std/smart_ptr/shared_ptr.h"),
    ("AZStd::unique_ptr", "AzCore/std/smart_ptr/unique_ptr.h"),
    # AzFramework input
    ("AzFramework::InputChannel", "AzFramework/Input/Channels/InputChannel.h"),
    ("AzFramework::InputChannelEventListener", "AzFramework/Input/Events/InputChannelEventListener.h"),
    ("AzFramework::InputDeviceKeyboard", "AzFramework/Input/Devices/Keyboard/InputDeviceKeyboard.h"),
    ("AzFramework::InputDeviceMouse", "AzFramework/Input/Devices/Mouse/InputDeviceMouse.h"),
    ("AzFramework::InputDeviceGamepad", "AzFramework/Input/Devices/Gamepad/InputDeviceGamepad.h"),
    # Physics (AzPhysics)
    ("AzPhysics::SceneQuery", "AzFramework/Physics/Common/PhysicsSceneQueryRequests.h"),
    ("AzPhysics::SceneInterface", "AzFramework/Physics/PhysicsScene.h"),
    ("AzPhysics::RigidBody", "AzFramework/Physics/RigidBodyBus.h"),
    ("Physics::CharacterRequestBus", "AzFramework/Physics/CharacterBus.h"),
    ("Physics::RigidBodyRequestBus", "AzFramework/Physics/RigidBodyBus.h"),
)


def _auto_inject_az_includes(plan: CodegenPlan) -> dict[str, list[str]]:
    """Add missing ``#include`` lines for AZ::* / AZStd:: types we can detect.

    The single biggest source of "cargo-build dies mid-run with C2039: 'Vector3'
    is not a member of 'AZ'" errors is the LLM emitting ``AZ::Vector3 m_pos;``
    without the matching ``#include <AzCore/Math/Vector3.h>``. The auto-fixer
    here scans each generated file for known type tokens, compares against the
    file's existing ``#include`` set, and inserts whatever's missing right
    after the last existing include (or right after ``#pragma once`` when the
    file has no includes yet).

    This is a deterministic safety net: even if the prompt-level guidance gets
    ignored by the model, the workflow won't ship a non-compiling .cpp. It is
    intentionally conservative — only types in ``_AZ_TYPE_TO_INCLUDE`` get
    repaired, and only when the include is *not* already present.
    """

    rewrites: dict[str, list[str]] = {}

    def _existing_include_set(content: str) -> set[str]:
        return {path for path, _style in _all_includes(content)}

    def _inject(content: str, missing: list[str]) -> str:
        # Build a stable, sorted list of new include lines for predictable diffs.
        new_lines = "\n".join(f"#include <{path}>" for path in sorted(missing))
        # Prefer inserting right after the LAST existing include so engine
        # headers stay grouped together. Fall back to right after #pragma once,
        # then to the very top of the file.
        last_include = None
        for match in _INCLUDE_REWRITE_RE.finditer(content):
            last_include = match
        if last_include is not None:
            line_end = content.find("\n", last_include.end())
            if line_end < 0:
                return content + "\n" + new_lines + "\n"
            return content[: line_end + 1] + new_lines + "\n" + content[line_end + 1:]
        pragma_match = re.search(r"^[ \t]*#\s*pragma\s+once\b.*$", content, re.MULTILINE)
        if pragma_match is not None:
            line_end = content.find("\n", pragma_match.end())
            if line_end < 0:
                return content + "\n\n" + new_lines + "\n"
            return content[: line_end + 1] + "\n" + new_lines + "\n" + content[line_end + 1:]
        return new_lines + "\n\n" + content

    def _scan(file_list: list[GeneratedFile]) -> None:
        for index, file in enumerate(file_list):
            existing = _existing_include_set(file.content)
            missing: list[str] = []
            seen: set[str] = set()
            for type_name, include_path in _AZ_TYPE_TO_INCLUDE:
                if include_path in existing or include_path in seen:
                    continue
                pattern = r"\b" + re.escape(type_name) + r"\b"
                if re.search(pattern, file.content):
                    missing.append(include_path)
                    seen.add(include_path)
            if not missing:
                continue
            new_content = _inject(file.content, missing)
            file_list[index] = replace(file, content=new_content)
            rewrites[file.relative_path] = [f"+ #include <{path}>" for path in sorted(missing)]

    _scan(plan.files)
    _scan(plan.addition_files)
    return rewrites


def _auto_fix_includes(plan: CodegenPlan) -> dict[str, list[str]]:
    """Rewrite #include lines (quoted or angle-bracket) when the suggested fix is clear.

    Walks every generated file's content; for each ``#include "..."`` or
    ``#include <...>`` that does not resolve and where ``_suggest_include_fix``
    produces a unique replacement, edits the content in place and records the rewrite.
    The original bracket style (quotes vs angle) is preserved. Returns
    ``relative_path -> ["old -> new", ...]``. Files without rewrites are unchanged.
    """

    rewrites: dict[str, list[str]] = {}
    all_files = list(plan.files) + list(plan.addition_files)
    if not all_files:
        return rewrites

    generated_paths = {_normalize_project_path(f.relative_path) for f in all_files}

    def _maybe_rewrite_in(file_list: list[GeneratedFile]) -> None:
        for index, file in enumerate(file_list):
            including_path = PurePosixPath(file.relative_path)
            per_file: list[str] = []

            def replacement(match: re.Match[str]) -> str:
                quoted = match.group(2)
                angled = match.group(3)
                if quoted is not None:
                    include_path = quoted.replace("\\", "/").strip()
                    opener, closer = '"', '"'
                else:
                    include_path = (angled or "").replace("\\", "/").strip()
                    opener, closer = "<", ">"
                if not _should_validate_local_include(include_path, generated_paths):
                    return match.group(0)
                if _resolve_local_include(including_path, include_path, generated_paths):
                    return match.group(0)
                suggestion = _suggest_include_fix(including_path, include_path, generated_paths)
                if not suggestion or suggestion == include_path:
                    return match.group(0)
                per_file.append(f"{include_path} -> {suggestion}")
                return f"{match.group(1)}{opener}{suggestion}{closer}"

            new_content = _INCLUDE_REWRITE_RE.sub(replacement, file.content)
            if per_file:
                file_list[index] = replace(file, content=new_content)
                rewrites[file.relative_path] = per_file

    _maybe_rewrite_in(plan.files)
    _maybe_rewrite_in(plan.addition_files)
    return rewrites


def _validate_generated_include_paths(plan: CodegenPlan) -> tuple[dict[str, list[str]], list[str]]:
    """Return ``(file_errors, module_include_errors)`` for the plan.

    ``file_errors[relative_path]`` lists the include problems for that single file,
    so callers can skip only the offending files. ``module_include_errors`` are
    plan-wide problems with ``XXProjectModule.cpp`` include lines.
    """

    all_files = list(plan.files) + list(plan.addition_files)
    generated_paths = {_normalize_project_path(file.relative_path) for file in all_files}
    file_errors: dict[str, list[str]] = {}

    for file in all_files:
        including_path = PurePosixPath(file.relative_path)
        per_file: list[str] = []
        for include_path, _style in _all_includes(file.content):
            if not _should_validate_local_include(include_path, generated_paths):
                continue
            resolved = _resolve_local_include(including_path, include_path, generated_paths)
            if resolved:
                continue
            suggestion = _suggest_include_fix(including_path, include_path, generated_paths)
            if suggestion:
                per_file.append(
                    f"include `{include_path}` does not resolve from `{including_path.parent.as_posix()}`. "
                    f"Use `{suggestion}` or move the header to the matching public Include path."
                )
            else:
                per_file.append(_unresolved_xxproject_include_message(include_path))

        # Companion-header check: a .cpp is meaningless if the .h it `#include
        # "X.h"`s does not exist anywhere. The general include validator above
        # only kicks in when the basename overlaps with another generated file;
        # bare basenames that match nothing slip through (the bug that let
        # StatsComponent.cpp ship without StatsComponent.h). Catch every
        # quoted-basename include against on-disk + plan presence here.
        if file.relative_path.endswith(".cpp"):
            cpp_dir = including_path.parent
            for include_path, style in _all_includes(file.content):
                if style != "quoted":
                    continue
                inc = include_path.replace("\\", "/").strip()
                if not inc or "/" in inc or inc.startswith(".."):
                    # Sub-path quoted includes are already covered by the
                    # general validator. We only need to backstop bare
                    # basenames like "X.h".
                    continue
                # Same-dir resolution: either in the plan or already on disk.
                same_dir_plan = (cpp_dir / inc).as_posix()
                if same_dir_plan in generated_paths:
                    continue
                if (PROJECT_ROOT / same_dir_plan).exists():
                    continue
                # Also accept a public-include hit (rare, but agents sometimes
                # use a basename when the header lives under Gem/Include/).
                public_plan = PurePosixPath("Gem/Include/XXProject", inc).as_posix()
                if public_plan in generated_paths or (PROJECT_ROOT / public_plan).exists():
                    continue
                per_file.append(
                    f"companion header `{inc}` referenced from `{cpp_dir.as_posix()}/{including_path.name}` "
                    f"does not exist (neither in this codegen plan nor on disk). "
                    f"Emit the matching `.h` in the same spec, or remove the include."
                )

        if per_file:
            file_errors[file.relative_path] = per_file

    module_errors: list[str] = []
    module_path = PurePosixPath("Gem/Source/XXProjectModule.cpp")
    for include_line in plan.module_includes:
        for include_path, _style in _all_includes(include_line):
            if not _should_validate_local_include(include_path, generated_paths):
                continue
            if not _resolve_local_include(module_path, include_path, generated_paths):
                suggestion = _suggest_include_fix(module_path, include_path, generated_paths)
                module_errors.append(
                    f"XXProjectModule.cpp module include `{include_path}` cannot resolve against generated files."
                    + (f" Suggested include: `{suggestion}`." if suggestion else "")
                )
    return file_errors, module_errors


def _unresolved_xxproject_include_message(include_path: str) -> str:
    """Actionable error for project-internal includes that no spec generates."""

    normalized = include_path.strip().replace("\\", "/")
    if normalized.startswith("XXProject/"):
        return (
            f"include `{include_path}` references an XXProject public header that this run does not generate "
            "and that does not already exist on disk. Either let EngineIntegrationAgent emit the matching EBus "
            "header in the same round (preferred), or defer this file to a later run after the dependency lands."
        )
    return (
        f"include `{include_path}` does not match any generated XXProject header/source path "
        "and is not a known engine/Gem prefix."
    )


_QUOTED_INCLUDE_RE = re.compile(r'^\s*#\s*include\s+"([^"]+)"', re.MULTILINE)
_ANGLE_INCLUDE_RE = re.compile(r"^\s*#\s*include\s+<([^>]+)>", re.MULTILINE)


def _quoted_includes(text: str) -> list[str]:
    return [m.group(1).replace("\\", "/").strip() for m in _QUOTED_INCLUDE_RE.finditer(text)]


def _angle_includes(text: str) -> list[str]:
    return [m.group(1).replace("\\", "/").strip() for m in _ANGLE_INCLUDE_RE.finditer(text)]


def _all_includes(text: str) -> list[tuple[str, str]]:
    """Yield ``(include_path, style)`` for every ``#include`` line.

    ``style`` is ``"quoted"`` for ``#include "..."`` and ``"angle"`` for
    ``#include <...>``. Both forms can carry XXProject/* paths; the preflight
    treats them the same when checking against generated files.
    """

    pairs: list[tuple[str, str]] = []
    pairs.extend((p, "quoted") for p in _quoted_includes(text))
    pairs.extend((p, "angle") for p in _angle_includes(text))
    return pairs


_EXTERNAL_INCLUDE_PREFIXES = (
    "AzCore/", "AzFramework/", "AzToolsFramework/", "AzNetworking/", "AzTest/",
    "AzQtComponents/",
    "Atom/", "AtomBridge/", "AtomLyIntegration/", "Atom_",
    "LmbrCentral/", "EMotionFX/", "PhysX/", "MultiplayerCore/", "Multiplayer/",
    "ScriptCanvas/", "GraphCanvas/", "ImGui/", "DebugDraw/", "GameState/",
    "StartingPointInput/", "MiniAudio/", "WhiteBox/",
)


def _should_validate_local_include(include_path: str, generated_paths: set[str]) -> bool:
    """Return True when this include path looks like a project-internal header.

    Skipped (returns False) for known engine / Gem prefixes and for any path that
    doesn't look like XXProject's own naming convention. Quoted and angle-bracket
    includes go through the same logic; the caller is responsible for stripping
    the surrounding ``"``/``<>``.
    """

    include = include_path.strip().replace("\\", "/")
    if not include:
        return False
    if include.startswith(_EXTERNAL_INCLUDE_PREFIXES):
        return False
    if include.startswith("XXProject/"):
        return True
    if ".." in PurePosixPath(include).parts:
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
        include in generated_basenames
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
