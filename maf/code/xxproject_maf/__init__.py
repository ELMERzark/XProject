"""XXProject MAF workflow package."""
from .agent_catalog import AGENT_SPECS, AgentCategory, AgentSpec, get_agent_spec
from .mcp_tools import MCP_TOOL_SPECS, MCPToolGateway, ToolRisk
from .ebus_registry import EBUS_PUBLISHER_AGENT, EBusContractDraft, EBusContractRegistry
from .workflows import build_blueprint, build_maf_workflow, render_mermaid

__all__ = [
    "AGENT_SPECS", "AgentCategory", "AgentSpec", "get_agent_spec",
    "MCP_TOOL_SPECS", "MCPToolGateway", "ToolRisk",
    "EBUS_PUBLISHER_AGENT", "EBusContractDraft", "EBusContractRegistry",
    "build_blueprint", "build_maf_workflow", "render_mermaid",
]
