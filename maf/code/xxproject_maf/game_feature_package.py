"""Staged game feature package assembly for the XXProject MAF workflow."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .editor_action_spec import EditorActionPlan
from .o3de_codegen import CodegenPlan


PROJECT_ROOT = Path(__file__).resolve().parents[3]


@dataclass(frozen=True)
class PackageStage:
    order: int
    name: str
    status: str
    owner: str
    summary: str
    outputs: tuple[str, ...] = ()
    next_gate: str = ""


@dataclass
class GameFeaturePackage:
    task: str
    title: str
    stages: list[PackageStage] = field(default_factory=list)
    build_commands: list[str] = field(default_factory=list)
    validation_notes: list[str] = field(default_factory=list)

    @property
    def has_work(self) -> bool:
        return any(stage.status in {"ready", "applied", "dry_run"} for stage in self.stages)


def build_game_feature_package(
    result: Any,
    *,
    codegen_plan: CodegenPlan | None,
    editor_plan: EditorActionPlan | None,
    codegen_applied: bool,
    codegen_mode: str,
    editor_mode: str,
    build_status: str = "not-run",
) -> GameFeaturePackage:
    task = str(getattr(result, "task", "") or "")
    selected_modules = tuple(getattr(result, "selected_modules", ()) or ())
    package = GameFeaturePackage(
        task=task,
        title="MAF Game Feature Package",
    )

    package.stages.append(
        PackageStage(
            1,
            "Design and Memory Intake",
            "completed",
            "ProducerAgent",
            "MAF agents loaded persistent memory, selected the production agents, and produced the feature plan.",
            outputs=("Workflow report", "Updated project memory"),
        )
    )

    if selected_modules:
        package.stages.append(
            PackageStage(
                2,
                "Dynamic Module Coverage",
                "completed",
                "ProducerAgent / ModuleRouter",
                "The request was expanded into dynamic game-system modules before code and Editor stages.",
                outputs=tuple(f"{module.module_id} [{module.phase}]: {module.title}" for module in selected_modules),
                next_gate="Every selected module should be mapped to design agents and code-output agents.",
            )
        )

    # Stages 3 / 4 / 5 are always emitted with consistent numbering. When codegen is
    # disabled, blocked, or has no work, stages 4/5 fall back to ``skipped`` instead
    # of disappearing — that way the printed list is always 1, 2, 3, 4, 5, 6, 7
    # (matching the index in render_game_feature_package_markdown).
    stage_3_status = "skipped"
    if codegen_plan is None or codegen_mode == "off":
        package.stages.append(
            PackageStage(
                3,
                "C++ Gameplay Slice",
                "skipped",
                "GameplayProgrammerAgent / EngineIntegrationAgent",
                "C++ codegen was disabled for this run.",
                next_gate="Run without --codegen-mode off.",
            )
        )
    elif codegen_plan.has_validation_errors and not codegen_applied:
        stage_3_status = "blocked"
        package.stages.append(
            PackageStage(
                3,
                "C++ Gameplay Slice",
                "blocked",
                "GameplayProgrammerAgent / EngineIntegrationAgent",
                "Codegen preflight found compile-risk errors before files were applied.",
                outputs=tuple(codegen_plan.validation_errors),
                next_gate="Rerun the engineering agents so they correct o3de_codegen_spec before apply/build.",
            )
        )
    elif codegen_plan.has_work:
        stage_3_status = "applied" if codegen_applied else "ready"
        missing_module_specs = _missing_codegen_modules(selected_modules, codegen_plan)
        package.stages.append(
            PackageStage(
                3,
                "C++ Gameplay Slice",
                stage_3_status,
                "GameplayProgrammerAgent / EngineIntegrationAgent",
                "Workflow found an explicit o3de_codegen_spec and prepared project Gem code changes.",
                outputs=tuple(file.relative_path for file in codegen_plan.files) + tuple(f"missing module code spec: {module_id}" for module_id in missing_module_specs),
                next_gate="Approve codegen apply, then build the project Gem." if not codegen_applied else "Run build validation.",
            )
        )
    else:
        stage_3_status = "waiting"
        package.stages.append(
            PackageStage(
                3,
                "C++ Gameplay Slice",
                "waiting",
                "GameplayProgrammerAgent / EngineIntegrationAgent",
                "No valid o3de_codegen_spec was emitted, so no C++ files can be created.",
                outputs=tuple(codegen_plan.validation_notes),
                next_gate="Rerun after agents emit a complete o3de_codegen_spec, or ask GameplayProgrammerAgent for a code slice.",
            )
        )

    if codegen_plan is not None and codegen_plan.has_work and stage_3_status in ("applied", "ready"):
        package.stages.append(
            PackageStage(
                4,
                "CMake and Module Registration",
                stage_3_status,
                "EngineIntegrationAgent / BuildMasterAgent",
                "Codegen plan includes TypeIds, xxproject_files.cmake entries, and XXProjectModule.cpp descriptors.",
                outputs=tuple(codegen_plan.cmake_entries) + tuple(codegen_plan.module_descriptors),
                next_gate="Review generated registrations before build." if not codegen_applied else "Build profile Editor/GameLauncher target.",
            )
        )
    else:
        package.stages.append(
            PackageStage(
                4,
                "CMake and Module Registration",
                "skipped",
                "EngineIntegrationAgent / BuildMasterAgent",
                f"CMake/module registration is not exercised because the C++ slice is `{stage_3_status}`.",
                next_gate="Resolves automatically once the C++ slice reaches `applied` or `ready`.",
            )
        )

    if codegen_plan is not None and codegen_plan.has_work and stage_3_status in ("applied", "ready"):
        package.stages.append(
            PackageStage(
                5,
                "Build Validation",
                "planned",
                "BuildMasterAgent",
                "Build commands are prepared but not executed by this package yet.",
                outputs=tuple(_build_commands()),
                next_gate="Run the matching command for your platform after codegen is applied.",
            )
        )
        package.build_commands.extend(_build_commands())
    else:
        package.stages.append(
            PackageStage(
                5,
                "Build Validation",
                "skipped",
                "BuildMasterAgent",
                f"Build validation is not scheduled because the C++ slice is `{stage_3_status}`.",
                next_gate="Run again once the C++ slice produces apply-ready files.",
            )
        )

    if editor_mode == "after-build" and build_status != "passed":
        package.stages.append(
            PackageStage(
                6,
                "Editor MCP Scene Package",
                "gated",
                "BuildMasterAgent / EditorToolsAgent",
                "Editor MCP output is blocked until codegen is applied and the Editor build passes.",
                outputs=(f"build_status={build_status}",),
                next_gate="Apply codegen, build Editor successfully, then rerun with --build-status passed.",
            )
        )
    elif editor_plan is None or editor_mode == "off":
        package.stages.append(
            PackageStage(
                6,
                "Editor MCP Scene Package",
                "skipped",
                "LevelDesignerAgent / EditorToolsAgent",
                "Editor MCP planning was disabled for this run.",
                next_gate="Run without --editor-mode off.",
            )
        )
    elif editor_plan.has_work:
        package.stages.append(
            PackageStage(
                6,
                "Editor MCP Scene Package",
                "dry_run",
                "LevelDesignerAgent / EditorToolsAgent / EnvironmentArtAgent",
                "Workflow found explicit editor_action_spec blocks and converted them to MCP dry-run tool plans.",
                outputs=tuple(f"{plan.tool.name} by {plan.actor}" for plan in editor_plan.tool_plans),
                next_gate="Review dry-run, then approve HTTP MCP execution in a later execution stage.",
            )
        )
    else:
        package.stages.append(
            PackageStage(
                6,
                "Editor MCP Scene Package",
                "waiting",
                "LevelDesignerAgent / EditorToolsAgent / EnvironmentArtAgent",
                "No valid editor_action_spec was emitted, so no Editor scene operations are planned.",
                outputs=tuple(editor_plan.validation_notes),
                next_gate="Rerun after Editor-facing agents emit editor_action_spec.",
            )
        )

    package.stages.append(
        PackageStage(
            7,
            "Approval and Continuation Gates",
            "planned",
            "ProducerAgent / User",
            "The package records what can be applied now and what needs manual approval before mutating code, assets, or levels.",
            outputs=("C++ apply gate", "Editor MCP dry-run approval gate", "Build validation gate"),
            next_gate="Use the next run to continue from memory after approval/build results are known.",
        )
    )

    package.validation_notes.extend(_package_notes(codegen_plan, editor_plan))
    return package


def render_game_feature_package_markdown(package: GameFeaturePackage) -> str:
    lines = [
        "## Game Feature Package",
        "",
        f"- Title: {package.title}",
        f"- Task: {package.task}",
        "",
        "### Stages",
    ]
    for stage in package.stages:
        lines.extend(
            [
                f"{stage.order}. **{stage.name}**",
                f"   - status: `{stage.status}`",
                f"   - owner: `{stage.owner}`",
                f"   - summary: {stage.summary}",
            ]
        )
        if stage.outputs:
            lines.append("   - outputs:")
            lines.extend(f"     - `{output}`" for output in stage.outputs[:20])
            if len(stage.outputs) > 20:
                lines.append(f"     - ... {len(stage.outputs) - 20} more")
        if stage.next_gate:
            lines.append(f"   - next gate: {stage.next_gate}")
    lines.extend(["", "### Build Commands"])
    lines.extend(f"- `{command}`" for command in package.build_commands) if package.build_commands else lines.append("- none")
    lines.extend(["", "### Package Notes"])
    lines.extend(f"- {note}" for note in package.validation_notes) if package.validation_notes else lines.append("- none")
    return "\n".join(lines).rstrip() + "\n"


def _build_commands() -> list[str]:
    return [
        "Windows: cmake --build <engine-build-dir> --config profile --target XXProject.GameLauncher",
        "Windows: cmake --build <engine-build-dir> --config profile --target Editor",
        "Ubuntu: cmake --build <engine-build-dir> --config profile --target XXProject.GameLauncher -j$(nproc)",
        "Ubuntu: cmake --build <engine-build-dir> --config profile --target Editor -j$(nproc)",
    ]


def _package_notes(codegen_plan: CodegenPlan | None, editor_plan: EditorActionPlan | None) -> list[str]:
    notes: list[str] = []
    if codegen_plan is not None:
        if codegen_plan.has_validation_errors:
            notes.append("C++ stage is blocked by codegen preflight errors; do not build until the emitting agents correct the spec.")
        elif codegen_plan.has_work:
            notes.append("C++ stage is driven by o3de_codegen_spec and can update files, TypeIds, CMake, and module descriptors.")
        else:
            notes.append("C++ stage has no work because o3de_codegen_spec was missing or invalid.")
    if editor_plan is not None:
        if editor_plan.has_work:
            notes.append("Editor stage is dry-run only; HTTP MCP execution is intentionally not invoked yet.")
        else:
            notes.append("Editor stage has no work because editor_action_spec was missing or invalid.")
    notes.append("A full game requires repeated packages: M1 playable slice, M2 combat, M3 enemies/AI, M4 polish and validation.")
    notes.append("Editor MCP scene/entity output is ordered after codegen and Editor build validation.")
    return notes


def _missing_codegen_modules(selected_modules: tuple[Any, ...], codegen_plan: CodegenPlan) -> list[str]:
    if not selected_modules:
        return []
    covered = set(codegen_plan.source_modules)
    if not covered:
        return [module.module_id for module in selected_modules]
    return [module.module_id for module in selected_modules if module.module_id not in covered]
