"""MCP tool policy model for XXProject.



This module intentionally does not mutate O3DE yet. It defines the tool surface,

risk levels, and dry-run execution contract that the real MCP server should honor.

"""

from __future__ import annotations



from dataclasses import dataclass, field

from enum import Enum

from typing import Any, Mapping

from uuid import uuid4





class ToolRisk(str, Enum):

    READ_ONLY = "read_only"

    LOW_RISK_WRITE = "low_risk_write"

    BATCH_WRITE = "batch_write"

    HIGH_RISK = "high_risk"

    DESTRUCTIVE = "destructive"





class ApprovalMode(str, Enum):

    NEVER = "never"

    DRY_RUN_FIRST = "dry_run_first"

    HUMAN_REQUIRED = "human_required"

    DISABLED = "disabled"





@dataclass(frozen=True)

class MCPToolSpec:

    name: str

    description: str

    risk: ToolRisk

    approval: ApprovalMode

    allowed_permissions: tuple[str, ...]

    returns: str





@dataclass(frozen=True)

class ToolCallPlan:

    operation_id: str

    actor: str

    tool: MCPToolSpec

    arguments: Mapping[str, Any]

    dry_run: bool

    status: str

    notes: tuple[str, ...] = field(default_factory=tuple)



    def to_dict(self) -> dict[str, Any]:

        return {

            "operation_id": self.operation_id,

            "actor": self.actor,

            "tool": self.tool.name,

            "risk": self.tool.risk.value,

            "approval": self.tool.approval.value,

            "dry_run": self.dry_run,

            "status": self.status,

            "arguments": dict(self.arguments),

            "notes": list(self.notes),

        }





def _tool(name: str, desc: str, risk: ToolRisk, approval: ApprovalMode, perms: str, returns: str) -> MCPToolSpec:

    return MCPToolSpec(name, desc, risk, approval, tuple(x.strip() for x in perms.split(",") if x.strip()), returns)





R = ToolRisk.READ_ONLY

L = ToolRisk.LOW_RISK_WRITE

B = ToolRisk.BATCH_WRITE

H = ToolRisk.HIGH_RISK

X = ToolRisk.DESTRUCTIVE

N = ApprovalMode.NEVER

D = ApprovalMode.DRY_RUN_FIRST

A = ApprovalMode.HUMAN_REQUIRED

OFF = ApprovalMode.DISABLED



MCP_TOOL_SPECS: tuple[MCPToolSpec, ...] = (

    _tool("o3de_project_read_manifest", "Read project.json and enabled Gem names.", R, N, "read_only", "project manifest summary"),

    _tool("o3de_editor_get_state", "Read current O3DE Editor state.", R, N, "read_only", "editor state summary"),

    _tool("o3de_entity_list", "List entities in the current level.", R, N, "read_only", "entity tree summary"),

    _tool("o3de_component_describe", "Describe component type reflected fields and services.", R, N, "read_only", "component metadata"),

    _tool("o3de_asset_list", "List source/product assets and processing state.", R, N, "read_only", "asset catalog"),

    _tool("o3de_log_read", "Read Editor AssetProcessor or GameLauncher logs.", R, N, "read_only", "log excerpt"),

    _tool("o3de_entity_create", "Create an entity in the current level.", L, D, "editor_low_risk, editor_batch", "created entity id"),

    _tool("o3de_entity_rename", "Rename an existing entity.", L, D, "editor_low_risk, editor_batch", "rename result"),

    _tool("o3de_component_add", "Add a component to an entity.", L, D, "editor_low_risk, editor_batch", "component id"),

    _tool("o3de_component_set_property", "Set a reflected component property.", L, D, "editor_low_risk, editor_batch", "property change result"),

    _tool("o3de_prefab_create", "Create a Prefab from a selected entity group.", L, D, "editor_low_risk, editor_batch", "prefab path"),

    _tool("o3de_level_save", "Save the current level.", L, D, "editor_low_risk, editor_batch", "save result"),

    _tool("o3de_level_blockout_generate", "Generate a graybox level blockout.", B, A, "editor_batch", "blockout report"),

    _tool("o3de_encounter_place", "Place enemies triggers cover rewards and markers.", B, A, "editor_batch", "encounter placement report"),

    _tool("o3de_lighting_setup", "Apply lighting and post-process setup.", B, A, "editor_batch", "lighting report"),
    _tool("o3de_material_set_properties", "Set material properties or create a material variant through the Editor MCP bridge.", B, A, "editor_batch, editor_low_risk, asset_plan", "material edit dry-run or execution report"),

    _tool("o3de_asset_import_plan", "Plan asset import and validation.", B, D, "asset_plan, editor_batch", "asset import plan"),

    _tool("o3de_scriptcanvas_generate", "Generate ScriptCanvas or ScriptEvents scaffolding.", B, A, "script_change, editor_batch", "script generation report"),

    _tool("o3de_cpp_component_create", "Create C++ gameplay component files and registrations.", H, A, "code_change", "code change plan or result"),

    _tool("o3de_gem_modify", "Modify project Gem structure or CMake registrations.", H, A, "code_change", "Gem modification plan or result"),

    _tool("o3de_build_run", "Run O3DE configure build or test commands.", H, A, "build_execute", "build report"),

    _tool("o3de_project_config_modify", "Modify project configuration files.", H, A, "approval_request", "config change plan or result"),

    _tool("o3de_destructive_cleanup", "Delete or clean generated files.", X, OFF, "", "disabled"),

)



TOOLS_BY_NAME: dict[str, MCPToolSpec] = {tool.name: tool for tool in MCP_TOOL_SPECS}





class MCPToolGateway:

    """Policy-aware gateway for future real MCP calls."""



    def __init__(self, *, default_dry_run: bool = True) -> None:

        self.default_dry_run = default_dry_run



    def plan_call(self, tool_name: str, arguments: Mapping[str, Any] | None = None, *, actor: str, dry_run: bool | None = None) -> ToolCallPlan:

        tool = TOOLS_BY_NAME[tool_name]

        requested_dry_run = self.default_dry_run if dry_run is None else dry_run

        notes: list[str] = []

        if tool.approval == ApprovalMode.DISABLED:

            status = "blocked"

            notes.append("Tool is disabled by policy.")

        elif tool.approval == ApprovalMode.HUMAN_REQUIRED and not requested_dry_run:

            status = "needs_human_approval"

            notes.append("High-risk or batch operation requires approval before execution.")

        elif tool.approval == ApprovalMode.DRY_RUN_FIRST and not requested_dry_run:

            status = "ready_after_dry_run_review"

            notes.append("Low-risk write should be preceded by a dry-run summary.")

        else:

            status = "planned"

        return ToolCallPlan(f"op_{uuid4().hex[:12]}", actor, tool, arguments or {}, requested_dry_run, status, tuple(notes))



    async def execute(self, tool_name: str, arguments: Mapping[str, Any] | None = None, *, actor: str, dry_run: bool | None = None) -> dict[str, Any]:

        plan = self.plan_call(tool_name, arguments, actor=actor, dry_run=dry_run)

        result = plan.to_dict()

        result["message"] = "MCP execution is not wired yet; this is a policy-aware dry-run/plan result."

        return result

