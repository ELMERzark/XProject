"""CLI entry point for the XXProject MAF workflow blueprint."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

CURRENT_DIR = Path(__file__).resolve().parent
if str(CURRENT_DIR) not in sys.path:
    sys.path.insert(0, str(CURRENT_DIR))

from xxproject_maf.agent_catalog import AgentCategory, get_agents_by_category
from xxproject_maf.mcp_tools import MCPToolGateway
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


def main() -> int:
    parser = argparse.ArgumentParser(description="XXProject MAF game development workflow tools.")
    parser.add_argument("--dry-run", action="store_true", help="Print the structured interaction flow.")
    parser.add_argument("--mermaid", action="store_true", help="Print a Mermaid flowchart for the workflow.")
    parser.add_argument("--agents", action="store_true", help="Print the 31-agent catalog.")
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
    print("No action selected. Use --dry-run, --mermaid, or --agents.")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
