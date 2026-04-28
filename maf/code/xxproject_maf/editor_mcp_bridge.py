"""Middle layer between MAF workflow intent and O3DE Editor MCP tools."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import PurePosixPath
from typing import Any, Mapping

from .mcp_tools import MCPToolGateway, ToolCallPlan


MATERIAL_TARGET_SCOPES = ("agent_decides", "source_asset", "material_variant", "entity_instance")


@dataclass(frozen=True)
class MaterialPropertyChange:
    """One material property edit requested by an agent."""

    property_path: str
    value: Any
    value_type: str = "auto"

    def to_dict(self) -> dict[str, Any]:
        return {
            "property_path": self.property_path,
            "value": self.value,
            "value_type": self.value_type,
        }


@dataclass(frozen=True)
class MaterialEditRequest:
    """Safe, auditable material edit request before it reaches the Editor MCP server.

    The target is intentionally not guessed by the bridge. If target_scope is
    ``agent_decides``, the owning agent must use project memory to decide whether the
    old material should be reused, variantized, or changed on an entity instance.
    """

    material_asset: str
    changes: tuple[MaterialPropertyChange, ...]
    target_scope: str = "agent_decides"
    owning_agent: str = "EnvironmentArtAgent"
    usage_memory_hint: str = ""
    entity_id: str | None = None
    component_id: str | None = None
    level_name: str | None = None
    reason: str = ""
    save_asset: bool = False
    create_variant: bool = True
    variant_suffix: str = "_maf_preview"

    def to_tool_arguments(self) -> dict[str, Any]:
        return {
            "material_asset": self.material_asset,
            "target_scope": self.target_scope,
            "owning_agent": self.owning_agent,
            "usage_memory_hint": self.usage_memory_hint,
            "entity_id": self.entity_id,
            "component_id": self.component_id,
            "level_name": self.level_name,
            "changes": [change.to_dict() for change in self.changes],
            "reason": self.reason,
            "save_asset": self.save_asset,
            "create_variant": self.create_variant,
            "variant_suffix": self.variant_suffix,
            "editor_api": "Editor Python API + Atom Material API",
            "asset_path_policy": "Assets/...",
        }


@dataclass(frozen=True)
class EditorMCPPlan:
    """Result produced by the bridge before any Editor mutation happens."""

    plan: ToolCallPlan
    tool_arguments: Mapping[str, Any]
    validation_notes: tuple[str, ...] = field(default_factory=tuple)
    confirmation_questions: tuple[str, ...] = field(default_factory=tuple)

    def to_dict(self) -> dict[str, Any]:
        data = self.plan.to_dict()
        data["tool_arguments"] = dict(self.tool_arguments)
        data["validation_notes"] = list(self.validation_notes)
        data["confirmation_questions"] = list(self.confirmation_questions)
        return data


class EditorMCPBridge:
    """Policy and translation layer for O3DE Editor MCP operations.

    MAF agents describe intent. This project-side layer validates shape and risk,
    then emits one MCP tool call plan. The real Editor MCP server is expected to run
    over HTTP first, inside the project-started O3DE Editor Python 3.10 environment.
    """

    def __init__(self, gateway: MCPToolGateway | None = None) -> None:
        self.gateway = gateway or MCPToolGateway(default_dry_run=True)

    def plan_material_property_update(
        self,
        request: MaterialEditRequest,
        *,
        actor: str = "EditorToolsAgent",
        dry_run: bool = True,
    ) -> EditorMCPPlan:
        validation_notes = self._validate_material_request(request)
        confirmation_questions = self._material_confirmation_questions(request)
        arguments = request.to_tool_arguments()
        plan = self.gateway.plan_call(
            "o3de_material_set_properties",
            arguments,
            actor=actor,
            dry_run=dry_run,
        )
        return EditorMCPPlan(
            plan=plan,
            tool_arguments=arguments,
            validation_notes=tuple(validation_notes),
            confirmation_questions=tuple(confirmation_questions),
        )

    def _validate_material_request(self, request: MaterialEditRequest) -> list[str]:
        notes: list[str] = []
        if not request.material_asset:
            raise ValueError("material_asset is required.")
        normalized = request.material_asset.replace("\\", "/")
        path = PurePosixPath(normalized)
        if path.is_absolute():
            raise ValueError("material_asset must be project-relative, not absolute.")
        if not normalized.startswith("Assets/"):
            raise ValueError("material_asset must use the Assets/... source asset path policy.")
        if not normalized.lower().endswith((".material", ".materialtype", ".azmaterial")):
            notes.append("Material asset extension is unusual; Editor MCP server must verify the asset type.")
        if request.target_scope not in MATERIAL_TARGET_SCOPES:
            raise ValueError(f"target_scope must be one of: {', '.join(MATERIAL_TARGET_SCOPES)}.")
        if not request.changes:
            raise ValueError("At least one material property change is required.")
        for change in request.changes:
            if not change.property_path.strip():
                raise ValueError("Material property_path cannot be empty.")
        if request.target_scope == "entity_instance" and not request.entity_id:
            notes.append("Entity instance target was requested without entity_id; Editor MCP server must resolve selection or reject.")
        if request.target_scope == "agent_decides":
            notes.append("Owning agent must confirm whether to reuse, variantize, or instance-edit the old material before dry-run.")
        if request.save_asset:
            notes.append("Saving material assets requires explicit human approval after dry-run.")
        if request.save_asset and not request.create_variant and request.target_scope == "source_asset":
            notes.append("This may modify the source material directly; approval should call out all affected usages.")
        if request.create_variant:
            notes.append("Bridge will ask the Editor MCP server to create or target a material variant first.")
        return notes

    def _material_confirmation_questions(self, request: MaterialEditRequest) -> list[str]:
        questions: list[str] = []
        if request.target_scope == "agent_decides":
            questions.append(
                f"请 {request.owning_agent} 基于项目记忆确认：旧材质是否仍适合该模块，应该复用、创建变体，还是只改实体实例？"
            )
        if request.save_asset:
            questions.append("是否允许保存材质资产？保存前必须先审阅 dry-run 报告。")
        if request.create_variant:
            questions.append(f"是否使用材质变体后缀 {request.variant_suffix}，避免覆盖原始材质？")
        if not request.entity_id and request.target_scope == "entity_instance":
            questions.append("实体实例修改需要明确 entity_id，是否使用当前 Editor 选中实体？")
        return questions[:3]