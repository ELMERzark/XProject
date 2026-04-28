"""Example: plan an O3DE material edit through the MAF MCP bridge."""

from __future__ import annotations

import json
import sys
from pathlib import Path

CURRENT_DIR = Path(__file__).resolve().parent
CODE_DIR = CURRENT_DIR.parent
if str(CODE_DIR) not in sys.path:
    sys.path.insert(0, str(CODE_DIR))

from xxproject_maf.editor_mcp_bridge import EditorMCPBridge, MaterialEditRequest, MaterialPropertyChange
from xxproject_maf.mcp_http_client import MCPHttpClientAdapter


def main() -> int:
    request = MaterialEditRequest(
        material_asset="Assets/Materials/Prototype/Crate.material",
        target_scope="agent_decides",
        owning_agent="EnvironmentArtAgent",
        usage_memory_hint="该材质用于可拾取箱子，需要和道具高亮/可交互提示保持一致。",
        entity_id="{selected-entity-id}",
        reason="让可拾取箱子更容易被玩家识别。",
        save_asset=False,
        create_variant=True,
        changes=(
            MaterialPropertyChange("baseColor.color", [0.2, 0.75, 1.0, 1.0], "color_rgba"),
            MaterialPropertyChange("roughness.factor", 0.45, "float"),
        ),
    )
    bridge = EditorMCPBridge()
    plan = bridge.plan_material_property_update(request, actor="EditorToolsAgent", dry_run=True)
    print(json.dumps(plan.to_dict(), ensure_ascii=False, indent=2))

    http_payload = MCPHttpClientAdapter().build_payload(plan)
    print("\nHTTP payload preview:")
    print(json.dumps(http_payload, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())