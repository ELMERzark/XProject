"""CLI entry point for the XXProject MAF workflow blueprint and model agents."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

CURRENT_DIR = Path(__file__).resolve().parent
if str(CURRENT_DIR) not in sys.path:
    sys.path.insert(0, str(CURRENT_DIR))

from xxproject_maf.agent_catalog import AgentCategory, get_agents_by_category
from xxproject_maf.agent_runtime import check_model_config, run_single_turn_sync
from xxproject_maf.editor_action_spec import (
    build_editor_action_plan,
    build_editor_action_plan_from_result,
    render_editor_action_plan_markdown,
)
from xxproject_maf.game_feature_package import build_game_feature_package, render_game_feature_package_markdown
from xxproject_maf.memory_store import ProjectMemoryStore
from xxproject_maf.mcp_tools import MCPToolGateway
from xxproject_maf.module_router import infer_game_modules, render_module_plan
from xxproject_maf.o3de_codegen import (
    apply_codegen_plan,
    build_codegen_plan_from_result,
    extract_component_names,
    render_plan_markdown,
)
from xxproject_maf.prototype_workflow import (
    DEFAULT_CODEGEN_MODULES_PER_RUN,
    DEFAULT_MAX_AGENT_RUNS,
    agents_in_module_codegen_loop,
    cap_selected_agents,
    run_post_build_mcp_pass_sync,
    run_prototype_workflow_sync,
    select_codegen_modules,
    select_prototype_agents,
)
from xxproject_maf.workflows import build_blueprint, render_mermaid, summarize_blueprint


def print_agent_catalog() -> None:
    print("XXProject MAF Agent Catalog")
    print("=" * 36)
    for category in AgentCategory:
        print(f"\n[{category.value}]")
        for spec in get_agents_by_category(category):
            print(f"- {spec.name}: {spec.role}")


def print_dry_run() -> None:
    blueprint = build_blueprint()
    for line in summarize_blueprint(blueprint):
        print(line)
    print("\nKey interactions:")
    for edge in blueprint.edges:
        flags = []
        if edge.feedback:
            flags.append("feedback")
        if edge.requires_approval:
            flags.append("approval")
        suffix = f" [{' / '.join(flags)}]" if flags else ""
        print(f"- {edge.source} -> {edge.target}: {edge.label}{suffix}")
    print("\nMCP policy probe:")
    gateway = MCPToolGateway(default_dry_run=True)
    sample = gateway.plan_call(
        "o3de_level_blockout_generate",
        {"level": "Prototype_Level", "style": "graybox"},
        actor="LevelDesignerAgent",
    )
    print(json.dumps(sample.to_dict(), ensure_ascii=False, indent=2))


def print_model_config(env_file: str | None) -> int:
    try:
        config = check_model_config(env_file)
    except Exception as exc:
        print(f"Model config error: {exc}")
        return 1
    print(json.dumps(config, ensure_ascii=False, indent=2))
    return 0


def print_memory_status(memory_dir: str | None) -> int:
    store = ProjectMemoryStore(memory_dir)
    for line in store.status().to_lines():
        print(line)
    return 0


def run_chat(prompt: str, *, agent_name: str, env_file: str | None) -> int:
    try:
        config = check_model_config(env_file)
        print("Model client:")
        print(json.dumps(config, ensure_ascii=False, indent=2))
        print(f"\n[{agent_name}] thinking...\n")
        result = run_single_turn_sync(prompt, agent_name=agent_name, env_file=env_file)
    except Exception as exc:
        print(f"MAF agent chat failed: {exc}")
        return 1
    print(result)
    return 0


def print_selected_agents(
    task: str,
    *,
    depth: str,
    max_agent_runs: int,
    memory_dir: str | None,
    use_memory: bool,
    codegen_modules_per_run: int,
) -> tuple[tuple[str, ...], tuple[str, ...]]:
    modules = infer_game_modules(task, depth=depth)
    print("Dynamic game-system modules:")
    for module in modules:
        print(f"- {module.module_id} [{module.phase}]: {module.title}")
    print("")
    requested = select_prototype_agents(task, depth=depth)
    selected, skipped = cap_selected_agents(requested, max_agent_runs=max_agent_runs)

    covered_module_ids: tuple[str, ...] = ()
    if use_memory:
        covered_module_ids = ProjectMemoryStore(memory_dir).get_covered_module_ids()
    picked_modules, deferred_modules = select_codegen_modules(
        modules,
        covered_module_ids=covered_module_ids,
        max_per_run=codegen_modules_per_run,
    )
    module_loop_agents = agents_in_module_codegen_loop(picked_modules, selected)
    module_loop_calls = sum(
        sum(1 for n in m.code_agents if n in set(selected)) for m in picked_modules
    )

    print("Module codegen plan:")
    print(f"- Picked this run ({codegen_modules_per_run} cap):")
    for module in picked_modules:
        print(f"    {module.module_id} [{module.phase}]: {module.title}")
    if not picked_modules:
        print("    (none)")
    if covered_module_ids:
        print("- Already covered (skipped):")
        for module_id in covered_module_ids:
            print(f"    {module_id}")
    if deferred_modules:
        print("- Deferred to next run:")
        for module in deferred_modules:
            print(f"    {module.module_id} [{module.phase}]: {module.title}")
    if module_loop_agents:
        print(f"- Per-module agents this run: {', '.join(module_loop_agents)}")
    print("")

    print("Prototype workflow selected agents:")
    for agent_name in selected:
        suffix = "  (per-module loop)" if agent_name in set(module_loop_agents) else ""
        print(f"- {agent_name}{suffix}")

    selected_set = set(selected)
    control_count = sum(
        1 for n in ("GameDirectorAgent", "CreativeDirectorAgent", "TechnicalDirectorAgent", "BuildMasterAgent")
        if n in selected_set
    )
    specialist_count = sum(
        1 for n in selected if n not in {
            "ProducerAgent", "GameDirectorAgent", "CreativeDirectorAgent",
            "TechnicalDirectorAgent", "BuildMasterAgent",
        } and n not in set(module_loop_agents)
    )
    total_calls = 1 + control_count + module_loop_calls + specialist_count + 1
    print(
        f"Execution cap: max_agent_runs={max_agent_runs}, "
        f"scheduled_agent_calls={total_calls} "
        f"(intake=1 + control={control_count} + module-codegen={module_loop_calls} + "
        f"specialists={specialist_count} + final=1)"
    )
    if skipped:
        print("Skipped by execution cap:")
        for agent_name in skipped:
            print(f"- {agent_name}")
    return selected, skipped


def wait_for_manual_build_if_needed(*, codegen_applied: bool, editor_mode: str, build_status: str, no_build_pause: bool) -> str:
    if no_build_pause or not codegen_applied or editor_mode != "after-build" or build_status == "passed":
        return build_status

    print("\n[BUILD 1/1] Codegen has been applied. Manual Editor build gate is now paused.")
    print("Please build Editor / project manually in your normal O3DE environment.")
    print("After the build succeeds, type `continue` and press Enter.")
    print("If the build failed, type `failed`. Press Enter without input to stop before MCP.\n")
    try:
        answer = input("Manual build status [continue/failed/stop]: ").strip().lower()
    except EOFError:
        return build_status
    if answer == "continue":
        print("[BUILD 1/1] Manual build marked as passed. Editor MCP planning can continue.")
        return "passed"
    if answer == "failed":
        print("[BUILD 1/1] Manual build marked as failed. Editor MCP remains gated.")
        return "failed"
    print("[BUILD 1/1] Manual build not confirmed. Editor MCP remains gated.")
    return build_status


def print_mcp_progress(*, editor_plan: object | None, editor_mode: str, build_status: str) -> None:
    if editor_mode == "off":
        print("[MCP 0/0] Editor MCP stage disabled.")
        return
    if editor_mode == "after-build" and build_status != "passed":
        print(f"[MCP 0/0] gated: waiting for Editor build to pass. build_status={build_status}")
        return
    if editor_plan is None:
        print("[MCP 0/0] no Editor MCP plan was created.")
        return
    tool_plans = getattr(editor_plan, "tool_plans", ())
    if not tool_plans:
        print("[MCP 0/0] no editor_action_spec tool calls found.")
        return
    total = len(tool_plans)
    for index, tool_plan in enumerate(tool_plans, start=1):
        print(
            f"[MCP {index}/{total}] {tool_plan.tool.name} by {tool_plan.actor} "
            f"dry_run={tool_plan.dry_run} status={tool_plan.status}"
        )


def run_prototype(
    task: str,
    *,
    env_file: str | None,
    depth: str,
    output: str | None,
    output_mode: str,
    list_only: bool,
    memory_dir: str | None,
    use_memory: bool,
    ask_depth: str,
    max_agent_runs: int,
    codegen_modules_per_run: int,
    codegen_mode: str,
    editor_mode: str,
    package_mode: str,
    build_status: str,
    no_build_pause: bool,
) -> int:
    try:
        _selected, _skipped = print_selected_agents(
            task,
            depth=depth,
            max_agent_runs=max_agent_runs,
            memory_dir=memory_dir,
            use_memory=use_memory,
            codegen_modules_per_run=codegen_modules_per_run,
        )
        store = ProjectMemoryStore(memory_dir)
        print(f"Ask depth: {ask_depth}")
        print(f"Memory: {'enabled' if use_memory else 'disabled'}")
        if use_memory:
            print(f"Memory dir: {store.memory_dir.as_posix()}")
            print(f"Stored workflow runs: {store.status().run_count}")
        if list_only:
            return 0

        print("\nRunning MAF prototype workflow...")
        print(render_module_plan(infer_game_modules(task, depth=depth)))
        print("This calls a finite number of model Agents, then assembles a staged Game Feature Package.")
        print("C++ code is applied only from explicit O3DE codegen specs.")
        print("Editor MCP actions are gated until the Editor build passes, unless --editor-mode plan is used.")
        print("Persistent memory is loaded before the run and updated after the run.\n")
        result = run_prototype_workflow_sync(
            task,
            env_file=env_file,
            depth=depth,
            memory_dir=memory_dir,
            use_memory=use_memory,
            save_memory=use_memory,
            ask_depth=ask_depth,
            max_agent_runs=max_agent_runs,
            codegen_modules_per_run=codegen_modules_per_run,
            progress_callback=lambda message: print(message, flush=True),
        )
    except Exception as exc:
        print(f"MAF prototype workflow failed: {exc}")
        return 1

    markdown = result.to_markdown(output_mode=output_mode)
    codegen_report = ""
    editor_report = ""
    package_report = ""
    codegen_plan = None
    editor_plan = None
    codegen_applied = False
    if codegen_mode != "off":
        codegen_plan = build_codegen_plan_from_result(result)
        codegen_report = render_plan_markdown(codegen_plan)
        print("\n" + codegen_report)
        should_apply = codegen_mode == "apply"
        if codegen_mode == "ask" and codegen_plan.has_work:
            try:
                answer = input("Apply this O3DE C++ codegen plan to XXProject/Gem? [y/N]: ").strip().lower()
                should_apply = answer in {"y", "yes"}
            except EOFError:
                should_apply = False
        if should_apply and codegen_plan.has_work:
            apply_result = apply_codegen_plan(codegen_plan)
            codegen_applied = apply_result.applied
            codegen_report = apply_result.report
            print("\n" + codegen_report)
            if use_memory:
                applied_components = extract_component_names(codegen_plan) if apply_result.applied else []
                store = ProjectMemoryStore(memory_dir)
                store.append_codegen_result(
                    task=task,
                    report=codegen_report,
                    applied=apply_result.applied,
                    agents=("GameplayProgrammerAgent", "EngineIntegrationAgent", "BuildMasterAgent"),
                    # Persist only modules that actually emitted C++ this run.
                    # Design-only modules don't belong in covered_module_ids, or
                    # the next-run picker will skip them despite never having
                    # generated their code.
                    source_modules=tuple(codegen_plan.code_source_modules),
                    applied_components=tuple(applied_components),
                )
                if codegen_plan.design_doc_files:
                    store.append_design_docs(
                        task=task,
                        files=tuple(d.relative_path for d in codegen_plan.design_doc_files),
                        agents=tuple(codegen_plan.source_agents),
                        modules=tuple(codegen_plan.source_modules),
                        modules_by_file={k: list(v) for k, v in codegen_plan.design_doc_modules.items()},
                    )
        elif use_memory:
            ProjectMemoryStore(memory_dir).append_codegen_result(
                task=task,
                report=codegen_report,
                applied=False,
                agents=("GameplayProgrammerAgent", "EngineIntegrationAgent"),
                # See note above: covered_module_ids is computed from
                # code_source_modules only, so the next-run picker treats a
                # design-doc-only run as "module not yet code-covered".
                source_modules=tuple(codegen_plan.code_source_modules),
            )

    build_status = wait_for_manual_build_if_needed(
        codegen_applied=codegen_applied,
        editor_mode=editor_mode,
        build_status=build_status,
        no_build_pause=no_build_pause,
    )

    # Post-build MCP pass (B+C) — only fires when codegen actually applied and the
    # user marked the Editor build as passed. Re-invokes 4 editor-facing agents
    # with prompts that list the now-compiled components, so they can emit a
    # refreshed editor_action_spec that *attaches* those components.
    editor_allowed = editor_mode == "plan" or (editor_mode == "after-build" and build_status == "passed")
    post_build_executions: tuple = ()
    should_run_post_build = (
        codegen_applied
        and codegen_plan is not None
        and codegen_plan.has_work
        and editor_mode != "off"
        and build_status == "passed"
    )
    if should_run_post_build:
        store = ProjectMemoryStore(memory_dir)
        # Components already compiled by previous applied codegen runs (cumulative).
        # Exclude the ones we just emitted this round so the post-build prompt's
        # "historical" vs "just-built" distinction stays clean.
        all_applied = store.get_applied_components() if use_memory else ()
        just_built = tuple(extract_component_names(codegen_plan))
        just_built_set = set(just_built)
        historical = tuple(c for c in all_applied if c not in just_built_set)

        if just_built or historical:
            print(f"\n[POST-BUILD] Components compiled into Editor: historical={len(historical)}, just-built={len(just_built)}")
            print("[POST-BUILD] Re-invoking editor-facing agents with the available-components context...")
            try:
                producer_intake = next(
                    (ex.output for ex in result.executions if ex.agent_name == "ProducerAgent" and ex.phase == "intake"),
                    "",
                )
                project_memory = store.load_context(result.selected_agents) if use_memory else ""
                post_build_executions = run_post_build_mcp_pass_sync(
                    task=task,
                    producer_plan=producer_intake,
                    selected_modules=result.selected_modules,
                    project_memory=project_memory,
                    available_built_components=historical,
                    just_built_components=just_built,
                    picked_module_ids=result.picked_codegen_modules,
                    env_file=env_file,
                    ask_depth=ask_depth,
                    max_agent_runs=max_agent_runs,
                    skipped_agents=result.skipped_agents,
                    progress_callback=lambda message: print(message, flush=True),
                )
            except Exception as exc:
                print(f"[POST-BUILD] failed: {exc}")
                post_build_executions = ()

    if editor_mode != "off" and editor_allowed:
        if post_build_executions:
            # Use the post-build agent outputs as the source of truth for MCP planning.
            texts = [(ex.agent_name, ex.output) for ex in post_build_executions]
            editor_plan = build_editor_action_plan(task, texts, default_dry_run=True)
        else:
            editor_plan = build_editor_action_plan_from_result(result, default_dry_run=True)
        print_mcp_progress(editor_plan=editor_plan, editor_mode=editor_mode, build_status=build_status)
        editor_report = render_editor_action_plan_markdown(editor_plan)
        print("\n" + editor_report)
        if use_memory and editor_plan.has_work:
            ProjectMemoryStore(memory_dir).append_editor_action_plan(
                task=task,
                report=editor_report,
                agents=tuple(editor_plan.source_agents) or ("LevelDesignerAgent", "EditorToolsAgent"),
            )
    elif editor_mode == "after-build":
        print_mcp_progress(editor_plan=None, editor_mode=editor_mode, build_status=build_status)
        editor_report = (
            "## Editor MCP Action Plan\n\n"
            "- Title: Editor MCP gated by build validation\n"
            "- Reason: Editor scene/entity/prefab output waits until codegen is applied and the Editor build passes.\n"
            f"- Build status: `{build_status}`\n\n"
            "### Planned Tool Calls\n- none\n\n"
            "### Validation Notes\n"
            "- This follows the workflow rule: code first, build Editor, then Editor MCP.\n"
            "- Re-run with `--build-status passed` after a successful build, or use `--editor-mode plan` for dry-run planning only.\n"
        )
        print("\n" + editor_report)

    if package_mode != "off":
        package = build_game_feature_package(
            result,
            codegen_plan=codegen_plan,
            editor_plan=editor_plan,
            codegen_applied=codegen_applied,
            codegen_mode=codegen_mode,
            editor_mode=editor_mode,
            build_status=build_status,
        )
        package_report = render_game_feature_package_markdown(package)
        print("\n" + package_report)
        if use_memory:
            ProjectMemoryStore(memory_dir).append_feature_package(
                task=task,
                report=package_report,
                agents=("ProducerAgent", "GameplayProgrammerAgent", "EngineIntegrationAgent", "EditorToolsAgent", "BuildMasterAgent"),
            )

    if output:
        path = Path(output)
        path.parent.mkdir(parents=True, exist_ok=True)
        if codegen_report:
            markdown = markdown.rstrip() + "\n\n" + codegen_report
        if editor_report:
            markdown = markdown.rstrip() + "\n\n" + editor_report
        if package_report:
            markdown = markdown.rstrip() + "\n\n" + package_report
        path.write_text(markdown, encoding="utf-8", newline="\r\n")
        print(f"Report written: {path.as_posix()}")
    else:
        print("\n" + markdown)
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(
        description="XXProject MAF game development workflow tools.",
        epilog=(
            "Default usage: python run_workflow.py \"prototype task description\". "
            "That runs the automatic multi-agent prototype workflow with persistent memory and finite execution caps."
        ),
    )
    parser.add_argument("task", nargs="*", help="Prototype task text. If provided without flags, runs the automatic MAF workflow.")
    parser.add_argument("--dry-run", action="store_true", help="Print the structured interaction flow.")
    parser.add_argument("--mermaid", action="store_true", help="Print a Mermaid flowchart for the workflow.")
    parser.add_argument("--agents", action="store_true", help="Print the 31-agent catalog.")
    parser.add_argument("--check-config", action="store_true", help="Load env files and print selected model provider without calling the model.")
    parser.add_argument("--memory-status", action="store_true", help="Print persistent workflow memory status.")
    parser.add_argument("--chat", help="Debug only: run one model-backed MAF Agent turn with this user prompt.")
    parser.add_argument("--agent", default="ProducerAgent", help="Agent name for --chat. Default: ProducerAgent.")
    parser.add_argument("--env-file", help="Optional env file to load before defaults.")
    parser.add_argument("--depth", choices=("compact", "standard", "full"), default="standard", help="Automatic workflow breadth. Default: standard.")
    parser.add_argument("--ask-depth", choices=("none", "basic", "deep"), default="basic", help="Clarification question limit. none=0, basic=3, deep=8. Default: basic.")
    parser.add_argument("--max-agent-runs", type=int, default=DEFAULT_MAX_AGENT_RUNS, help=f"Hard cap for model Agent calls. Default: {DEFAULT_MAX_AGENT_RUNS}.")
    parser.add_argument(
        "--codegen-modules-per-run",
        type=int,
        default=DEFAULT_CODEGEN_MODULES_PER_RUN,
        help=(
            f"How many dynamic game-system modules emit C++ codegen this run. Already-covered "
            f"modules from previous runs are skipped automatically; the rest are deferred to the "
            f"next run. Default: {DEFAULT_CODEGEN_MODULES_PER_RUN}."
        ),
    )
    parser.add_argument("--output", help="Optional markdown report path for the automatic prototype workflow.")
    parser.add_argument(
        "--output-mode",
        choices=("summary", "full"),
        default="full",
        help=(
            "Report verbosity. 'full' (default) includes every agent's raw output (often hundreds of KB). "
            "'summary' drops the per-agent dump and keeps run header + module/agent selection + final plan."
        ),
    )
    parser.add_argument("--list-selected", action="store_true", help="Only print selected agents for the prototype task without model calls.")
    parser.add_argument("--memory-dir", help="Optional persistent memory directory. Default: XXProject/maf/memory.")
    parser.add_argument("--no-memory", action="store_true", help="Disable loading and saving persistent workflow memory for this run.")
    parser.add_argument("--codegen-mode", choices=("off", "plan", "ask", "apply"), default="ask", help="O3DE C++ codegen stage. Default: ask.")
    parser.add_argument("--editor-mode", choices=("off", "after-build", "plan"), default="after-build", help="Editor MCP action planning stage. Default: after-build.")
    parser.add_argument("--package-mode", choices=("off", "plan"), default="plan", help="Staged Game Feature Package report. Default: plan.")
    parser.add_argument("--build-status", choices=("not-run", "passed", "failed"), default="not-run", help="Known Editor build status for MCP gating. Default: not-run.")
    parser.add_argument("--no-build-pause", action="store_true", help="Do not pause after applying codegen for manual Editor build confirmation.")
    parser.add_argument("--yes", action="store_true", help="Apply generated O3DE code without an interactive confirmation prompt.")
    args = parser.parse_args()

    if args.agents:
        print_agent_catalog()
        return 0
    if args.mermaid:
        print(render_mermaid())
        return 0
    if args.dry_run:
        print_dry_run()
        return 0
    if args.check_config:
        return print_model_config(args.env_file)
    if args.memory_status:
        return print_memory_status(args.memory_dir)
    if args.chat:
        return run_chat(args.chat, agent_name=args.agent, env_file=args.env_file)

    task = " ".join(args.task).strip()
    if task:
        return run_prototype(
            task,
            env_file=args.env_file,
            depth=args.depth,
            output=args.output,
            output_mode=args.output_mode,
            list_only=args.list_selected,
            memory_dir=args.memory_dir,
            use_memory=not args.no_memory,
            ask_depth=args.ask_depth,
            max_agent_runs=args.max_agent_runs,
            codegen_modules_per_run=args.codegen_modules_per_run,
            codegen_mode="apply" if args.yes else args.codegen_mode,
            editor_mode=args.editor_mode,
            package_mode=args.package_mode,
            build_status=args.build_status,
            no_build_pause=args.no_build_pause,
        )

    parser.print_help()
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
