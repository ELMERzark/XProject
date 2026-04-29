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
from xxproject_maf.editor_action_spec import build_editor_action_plan_from_result, render_editor_action_plan_markdown
from xxproject_maf.game_feature_package import build_game_feature_package, render_game_feature_package_markdown
from xxproject_maf.memory_store import ProjectMemoryStore
from xxproject_maf.mcp_tools import MCPToolGateway
from xxproject_maf.module_router import infer_game_modules, render_module_plan
from xxproject_maf.o3de_codegen import apply_codegen_plan, build_codegen_plan_from_result, render_plan_markdown
from xxproject_maf.prototype_workflow import (
    DEFAULT_MAX_AGENT_RUNS,
    cap_selected_agents,
    run_prototype_workflow_sync,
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


def print_selected_agents(task: str, *, depth: str, max_agent_runs: int) -> tuple[tuple[str, ...], tuple[str, ...]]:
    modules = infer_game_modules(task, depth=depth)
    print("Dynamic game-system modules:")
    for module in modules:
        print(f"- {module.module_id} [{module.phase}]: {module.title}")
    print("")
    requested = select_prototype_agents(task, depth=depth)
    selected, skipped = cap_selected_agents(requested, max_agent_runs=max_agent_runs)
    print("Prototype workflow selected agents:")
    for agent_name in selected:
        print(f"- {agent_name}")
    print(f"Execution cap: max_agent_runs={max_agent_runs}, scheduled_agent_calls={len(selected) + 1}")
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
    list_only: bool,
    memory_dir: str | None,
    use_memory: bool,
    ask_depth: str,
    max_agent_runs: int,
    codegen_mode: str,
    editor_mode: str,
    package_mode: str,
    build_status: str,
    no_build_pause: bool,
) -> int:
    try:
        _selected, _skipped = print_selected_agents(task, depth=depth, max_agent_runs=max_agent_runs)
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
            progress_callback=lambda message: print(message, flush=True),
        )
    except Exception as exc:
        print(f"MAF prototype workflow failed: {exc}")
        return 1

    markdown = result.to_markdown()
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
                ProjectMemoryStore(memory_dir).append_codegen_result(
                    task=task,
                    report=codegen_report,
                    applied=apply_result.applied,
                    agents=("GameplayProgrammerAgent", "EngineIntegrationAgent", "BuildMasterAgent"),
                )
        elif use_memory:
            ProjectMemoryStore(memory_dir).append_codegen_result(
                task=task,
                report=codegen_report,
                applied=False,
                agents=("GameplayProgrammerAgent", "EngineIntegrationAgent"),
            )

    build_status = wait_for_manual_build_if_needed(
        codegen_applied=codegen_applied,
        editor_mode=editor_mode,
        build_status=build_status,
        no_build_pause=no_build_pause,
    )

    editor_allowed = editor_mode == "plan" or (editor_mode == "after-build" and build_status == "passed")
    if editor_mode != "off" and editor_allowed:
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
    parser.add_argument("--output", help="Optional markdown report path for the automatic prototype workflow.")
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
            list_only=args.list_selected,
            memory_dir=args.memory_dir,
            use_memory=not args.no_memory,
            ask_depth=args.ask_depth,
            max_agent_runs=args.max_agent_runs,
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
