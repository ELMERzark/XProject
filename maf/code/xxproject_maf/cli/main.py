"""Entry point for ``python -m xxproject_maf.cli.main``.

Top-level CLI structure:

    maf <verb> [<noun> ...] [args...]

Verbs:
  - status                          summary dump
  - add "<text>"                    queue a new feature
  - feature list                    list features
  - task    list [--feature ...]    list tasks
  - gate    list / show / answer / sync
  - tool    build / test / editor-boot / grep / commit
  - run     (stub — Phase γ)

Exit codes:
  0  success
  1  business-level failure (item not found, conflict)
  2  user error (bad args, parser failure)  -- argparse uses 2 by default
  3  system error (memory file corrupt, lock contention)
"""
from __future__ import annotations

import argparse
import sys
from typing import Optional, Sequence

from .output import OutputMode

_DESCRIPTION = "MAF V2 — XXProject closed-loop agent workflow."


def build_parser() -> argparse.ArgumentParser:
    """Construct the top-level parser. Subcommands self-register from cli.commands.*."""
    parser = argparse.ArgumentParser(prog="maf", description=_DESCRIPTION)
    parser.add_argument(
        "--mode",
        choices=[m.value for m in OutputMode],
        default=OutputMode.HUMAN.value,
        help="output format (default: human)",
    )
    sub = parser.add_subparsers(dest="verb", required=True, metavar="<verb>")

    # Lazy imports so a syntax error in any one command file doesn't kill the whole CLI.
    from .commands import state_cmds, gate, tool, run as run_cmd

    state_cmds.register(sub)
    gate.register(sub)
    tool.register(sub)
    run_cmd.register(sub)

    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    """Programmatic entry point. Returns the exit code instead of calling ``sys.exit``.

    Tests use this with ``argv=[...]`` to exercise the dispatcher without
    spawning a subprocess. The ``__main__`` shim below calls ``sys.exit``.
    """
    parser = build_parser()
    args = parser.parse_args(argv)
    handler = getattr(args, "handler", None)
    if handler is None:
        parser.print_help(sys.stderr)
        return 2
    try:
        return handler(args)
    except SystemExit as exc:
        # argparse / sub-handlers may raise SystemExit; preserve their code.
        return int(exc.code or 0)


if __name__ == "__main__":  # pragma: no cover -- exercised via subprocess in tests
    sys.exit(main())
