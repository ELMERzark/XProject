"""Direct-tool subcommands: build / test / editor-boot / grep / commit.

These are the agent-facing tools surfaced as CLI debugging entry points.
A real agent (Phase γ) would call the underlying functions; this command
group exists so a human can drive them by hand for inspection.

Each command returns:
  - 0 if the tool reported ok
  - 1 if the tool reported failure
  - 2 if argparse / user error
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

from ... import paths as _paths
from ...tools import build as build_tool
from ...tools import editor as editor_tool
from ...tools import files as files_tool
from ...tools import git as git_tool
from ...tools import testrun as testrun_tool
from ..output import OutputMode, format_table, to_json


def register(subparsers: argparse._SubParsersAction) -> None:
    p_tool = subparsers.add_parser("tool", help="Direct invocation of MAF tools (debug).")
    tool_sub = p_tool.add_subparsers(dest="noun", required=True, metavar="<noun>")

    # build
    p_build = tool_sub.add_parser("build", help="Run cmake build.")
    p_build.add_argument("--target", default="Editor", help="cmake target (default: Editor).")
    p_build.add_argument("--profile", default="profile", help="cmake config (default: profile).")
    p_build.add_argument("--timeout", type=int, default=1800, help="seconds (default: 1800).")
    p_build.add_argument("--task-id", help="for log dir nesting + audit prefix.")
    p_build.set_defaults(handler=_cmd_build)

    # test
    p_test = tool_sub.add_parser("test", help="Run pytest against a directory.")
    p_test.add_argument("--root", default="code/tests", help="test root (default: code/tests).")
    p_test.add_argument("--filter", help="-k filter expression.")
    p_test.add_argument("--timeout", type=int, default=600, help="seconds (default: 600).")
    p_test.add_argument("--task-id", help="for log dir + audit prefix.")
    p_test.set_defaults(handler=_cmd_test)

    # editor-boot
    p_eb = tool_sub.add_parser(
        "editor-boot",
        help="Headless --server boot of O3DE Editor; verifies basic Gem reflection.",
    )
    p_eb.add_argument("--profile", default="profile")
    p_eb.add_argument("--timeout", type=int, default=300)
    p_eb.add_argument("--task-id")
    p_eb.set_defaults(handler=_cmd_editor_boot)

    # grep
    p_grep = tool_sub.add_parser("grep", help="Regex grep across files.")
    p_grep.add_argument("pattern", help="Regex pattern.")
    p_grep.add_argument("--glob", default="**/*", help="Glob filter (default: **/*).")
    p_grep.add_argument("--root", default=".", help="Search root (default: cwd).")
    p_grep.add_argument("-i", action="store_true", dest="ignore_case", help="case-insensitive.")
    p_grep.add_argument("--max-hits", type=int, default=200)
    p_grep.set_defaults(handler=_cmd_grep)

    # commit
    p_commit = tool_sub.add_parser(
        "commit",
        help="git_commit wrapper. Honors ADR-001 (no push) and ADR-007 (auto prefix).",
    )
    p_commit.add_argument("-m", "--message", required=True, help="Human summary.")
    p_commit.add_argument("--task", dest="task_id", help="Adds [maf-task: <id> ...] prefix.")
    p_commit.add_argument("--attempt", type=int)
    p_commit.add_argument("--max-attempts", type=int, default=5)
    p_commit.add_argument(
        "--kind",
        choices=("work", "verify-result", "failed-summary", "plain"),
        default="work",
    )
    p_commit.add_argument("--allow-empty", action="store_true")
    p_commit.add_argument("paths", nargs="+", help="Files to add + commit.")
    p_commit.set_defaults(handler=_cmd_commit)


# --- handlers ---


def _cmd_build(args: argparse.Namespace) -> int:
    log_to = _paths.REPORTS_DIR / "build"
    result = build_tool.build_project(
        build_dir=_paths.BUILD_DIR,
        target=args.target,
        profile=args.profile,
        timeout_sec=args.timeout,
        log_to=log_to,
        task_id=args.task_id,
    )
    _emit(args.mode, result, build_tool.summarize_for_prompt(result))
    return 0 if result.ok else 1


def _cmd_test(args: argparse.Namespace) -> int:
    test_root = Path(args.root)
    if not test_root.is_absolute():
        test_root = _paths.MAF_ROOT / test_root
    log_to = _paths.REPORTS_DIR / "tests"
    result = testrun_tool.run_python_tests(
        python_exe=_paths.PYTHON_EXE,
        test_root=test_root,
        filter_expr=args.filter,
        timeout_sec=args.timeout,
        log_to=log_to,
        task_id=args.task_id,
    )
    _emit(args.mode, result, testrun_tool.summarize_for_prompt(result))
    return 0 if result.ok else 1


def _cmd_editor_boot(args: argparse.Namespace) -> int:
    log_to = _paths.REPORTS_DIR / "editor_boot"
    result = editor_tool.start_editor(
        build_dir=_paths.BUILD_DIR,
        project_root=_paths.PROJECT_ROOT,
        profile=args.profile,
        headless_server=True,
        timeout_sec=args.timeout,
        log_to=log_to,
        task_id=args.task_id,
    )
    _emit(args.mode, result, editor_tool.summarize_for_prompt(result))
    return 0 if result.started_ok else 1


def _cmd_grep(args: argparse.Namespace) -> int:
    flags = re.IGNORECASE if args.ignore_case else 0
    hits = files_tool.grep_files(
        args.pattern,
        glob=args.glob,
        root=args.root,
        flags=flags,
        max_hits=args.max_hits,
    )
    if args.mode == OutputMode.JSON.value:
        print(to_json([
            {
                "path": str(h.path),
                "line": h.line_no,
                "match": h.match_text,
                "text": h.line,
            } for h in hits
        ]))
        return 0
    rows = [[str(h.path), str(h.line_no), _truncate(h.line, 100)] for h in hits]
    print(format_table(["path", "line", "text"], rows, empty_text="(no matches)"))
    return 0


def _cmd_commit(args: argparse.Namespace) -> int:
    try:
        result = git_tool.git_commit(
            args.message,
            args.paths,
            cwd=_paths.PROJECT_ROOT,
            task_id=args.task_id,
            attempt=args.attempt,
            max_attempts=args.max_attempts,
            kind=args.kind,
            allow_empty=args.allow_empty,
        )
    except git_tool.GitForbiddenSubcommandError as exc:
        # Should never trip from this CLI surface, but be loud if it does.
        print(f"error: {exc}", file=sys.stderr)
        return 1
    except git_tool.GitCommandError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    if args.mode == OutputMode.JSON.value:
        print(to_json(result))
    else:
        print(f"committed {result.sha}: {result.message}")
        for p in result.paths:
            print(f"  - {p}")
    return 0


def _emit(mode: str, result_obj, human_text: str) -> None:
    """Print result_obj as JSON or its summarize_for_prompt text."""
    if mode == OutputMode.JSON.value:
        print(to_json(result_obj))
    else:
        print(human_text)


def _truncate(s: str, max_chars: int) -> str:
    if len(s) <= max_chars:
        return s
    return s[: max_chars - 3] + "..."
