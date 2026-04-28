"""Workflow blueprint and optional MAF WorkflowBuilder integration."""

from __future__ import annotations



from dataclasses import dataclass

from typing import Any, Iterable, Mapping



from .agent_catalog import AGENT_SPECS, AgentCategory, get_agents_by_category





@dataclass(frozen=True)

class WorkflowNode:

    id: str

    label: str

    lane: str

    kind: str = "agent"





@dataclass(frozen=True)

class WorkflowEdge:

    source: str

    target: str

    label: str

    feedback: bool = False

    requires_approval: bool = False





@dataclass(frozen=True)

class WorkflowBlueprint:

    name: str

    description: str

    nodes: tuple[WorkflowNode, ...]

    edges: tuple[WorkflowEdge, ...]



    def agent_edges(self) -> tuple[WorkflowEdge, ...]:

        agent_names = {spec.name for spec in AGENT_SPECS}

        return tuple(edge for edge in self.edges if edge.source in agent_names and edge.target in agent_names)





CONTROL = tuple(spec.name for spec in get_agents_by_category(AgentCategory.CONTROL))

DESIGN = tuple(spec.name for spec in get_agents_by_category(AgentCategory.DESIGN))

ENGINEERING = tuple(spec.name for spec in get_agents_by_category(AgentCategory.ENGINEERING))

CONTENT = tuple(spec.name for spec in get_agents_by_category(AgentCategory.CONTENT))

QUALITY = tuple(spec.name for spec in get_agents_by_category(AgentCategory.QUALITY))





def _agent_nodes() -> Iterable[WorkflowNode]:

    lane_by_category = {

        AgentCategory.CONTROL: "Control Orchestration",

        AgentCategory.DESIGN: "Design Production",

        AgentCategory.ENGINEERING: "Engineering Implementation",

        AgentCategory.CONTENT: "Content Production",

        AgentCategory.QUALITY: "Quality Feedback",

    }

    for spec in AGENT_SPECS:

        yield WorkflowNode(spec.name, spec.name, lane_by_category[spec.category])





def build_blueprint() -> WorkflowBlueprint:

    virtual_nodes = (

        WorkflowNode("HumanCreator", "Human Creator / Developer", "Human Decision", "human"),

        WorkflowNode("HumanApproval", "Human Approval / Experience Review", "Human Decision", "approval"),

        WorkflowNode("DesignSpecPackage", "Design Spec Package", "Design Production", "artifact"),

        WorkflowNode("ImplementationPlanPackage", "Implementation Plan Package", "Engineering Implementation", "artifact"),

        WorkflowNode("EBusContractRegistry", "EBus Contract Registry / Unified Publishing", "Engineering Implementation", "artifact"),

        WorkflowNode("ContentChangePackage", "Content Change Package", "Content Production", "artifact"),

        WorkflowNode("MCPToolLayer", "MCP Tool Layer", "Content Production", "tool"),

        WorkflowNode("O3DEEditor", "O3DE Editor / AssetProcessor / Runtime", "Content Production", "engine"),

    )

    edges: list[WorkflowEdge] = [

        WorkflowEdge("HumanCreator", "ProducerAgent", "request / goals / constraints"),

        WorkflowEdge("ProducerAgent", "GameDirectorAgent", "project breakdown"),

        WorkflowEdge("ProducerAgent", "CreativeDirectorAgent", "project breakdown"),

        WorkflowEdge("ProducerAgent", "TechnicalDirectorAgent", "project breakdown"),

        WorkflowEdge("ProducerAgent", "BuildMasterAgent", "version cadence"),

    ]

    for agent in DESIGN:

        edges.append(WorkflowEdge("GameDirectorAgent", agent, "experience goals and acceptance criteria"))

    for agent in ("NarrativeDesignerAgent", "EnvironmentArtAgent", "CharacterArtAgent", "UIArtAgent", "AudioAgent"):

        edges.append(WorkflowEdge("CreativeDirectorAgent", agent, "style and world constraints"))

    for agent in ("EngineIntegrationAgent", "GameplayProgrammerAgent", "EditorToolsAgent", "DevOpsAgent", "PerformanceAgent"):

        edges.append(WorkflowEdge("TechnicalDirectorAgent", agent, "technical route"))

    for agent in DESIGN:

        edges.append(WorkflowEdge(agent, "DesignSpecPackage", "spec / data / interface needs"))

    for agent in ("GameplayProgrammerAgent", "EditorToolsAgent", "ScriptingAgent", "AIProgrammerAgent", "NetworkAgent", "PerformanceAgent", "DevOpsAgent"):

        edges.append(WorkflowEdge("DesignSpecPackage", agent, "implementation needs"))

        edges.append(WorkflowEdge(agent, "ImplementationPlanPackage", "implementation plan"))

    for agent in ("GameplayProgrammerAgent", "EditorToolsAgent", "ScriptingAgent"):

        edges.append(WorkflowEdge(agent, "EBusContractRegistry", "EBus contract draft", requires_approval=True))

    edges.append(WorkflowEdge("EBusContractRegistry", "EngineIntegrationAgent", "review naming policies lifecycle and publish", requires_approval=True))

    edges.append(WorkflowEdge("EngineIntegrationAgent", "EBusContractRegistry", "register reviewed contract"))

    edges.append(WorkflowEdge("EBusContractRegistry", "TechnicalDirectorAgent", "major interface architecture approval", requires_approval=True))

    edges.append(WorkflowEdge("EBusContractRegistry", "ImplementationPlanPackage", "published EBus contract"))

    for agent in CONTENT:

        edges.append(WorkflowEdge("DesignSpecPackage", agent, "content / scene needs"))

        edges.append(WorkflowEdge(agent, "ContentChangePackage", "content change proposal"))

    edges.extend((

        WorkflowEdge("ImplementationPlanPackage", "MCPToolLayer", "implement or call tools", requires_approval=True),

        WorkflowEdge("ContentChangePackage", "MCPToolLayer", "generate or modify Editor content", requires_approval=True),

        WorkflowEdge("EditorToolsAgent", "MCPToolLayer", "MCP tool schema / Editor automation", requires_approval=True),

        WorkflowEdge("MCPToolLayer", "O3DEEditor", "controlled execution", requires_approval=True),

    ))

    for agent in ("QAAgent", "AutomationTestAgent", "TelemetryAgent"):

        edges.append(WorkflowEdge("O3DEEditor", agent, "playable content / logs / data"))

    for source in ("QAAgent", "AutomationTestAgent", "TelemetryAgent"):

        for target in ("ProducerAgent", "GameDirectorAgent", "TechnicalDirectorAgent"):

            edges.append(WorkflowEdge(source, target, "defect / performance / acceptance feedback", feedback=True))

    edges.extend((

        WorkflowEdge("QAAgent", "ReleaseAgent", "test result"),

        WorkflowEdge("AutomationTestAgent", "ReleaseAgent", "regression result"),

        WorkflowEdge("TelemetryAgent", "LiveOpsAgent", "runtime data"),

        WorkflowEdge("LiveOpsAgent", "ProducerAgent", "iteration proposal", feedback=True),

        WorkflowEdge("ReleaseAgent", "BuildMasterAgent", "candidate check"),

        WorkflowEdge("BuildMasterAgent", "HumanApproval", "build artifact", requires_approval=True),

        WorkflowEdge("HumanApproval", "ProducerAgent", "pass / rework / scope adjustment", feedback=True),

    ))

    return WorkflowBlueprint(

        "XXProject MAF O3DE Game Production Workflow",

        "Agent interaction workflow for MAF-driven O3DE game development.",

        tuple([*virtual_nodes, *_agent_nodes()]),

        tuple(edges),

    )





def render_mermaid(blueprint: WorkflowBlueprint | None = None) -> str:

    blueprint = blueprint or build_blueprint()

    lines = ["flowchart LR"]

    lane_to_nodes: dict[str, list[WorkflowNode]] = {}

    for node in blueprint.nodes:

        lane_to_nodes.setdefault(node.lane, []).append(node)

    for idx, (lane, nodes) in enumerate(lane_to_nodes.items(), start=1):

        lines.append(f"  subgraph lane{idx}[{lane}]")

        for node in nodes:

            label = node.label.replace('"', "'")

            if node.kind in {"tool", "engine"}:

                lines.append(f"    {node.id}{{\"{label}\"}}")

            else:

                lines.append(f"    {node.id}[\"{label}\"]")

        lines.append("  end")

    for edge in blueprint.edges:

        arrow = "-.->" if edge.feedback else "-->"

        label = edge.label.replace('"', "'")

        lines.append(f"  {edge.source} {arrow}|{label}| {edge.target}")

    approval_nodes = sorted({edge.target for edge in blueprint.edges if edge.requires_approval})

    lines.append("  classDef approval stroke:#c62828,stroke-width:2px;")

    if approval_nodes:

        lines.append(f"  class {','.join(approval_nodes)} approval;")

    return "\n".join(lines)





def create_maf_agents(client: Any, *, tools: Mapping[str, Any] | None = None) -> dict[str, Any]:

    from agent_framework import Agent

    created: dict[str, Any] = {}

    for spec in AGENT_SPECS:

        agent_tools = [tools[p] for p in spec.permissions if tools and p in tools]

        created[spec.name] = Agent(

            client=client,

            name=spec.name,

            description=spec.role,

            instructions=spec.instruction_block(),

            tools=agent_tools,

        )

    return created





def build_maf_workflow(client: Any, *, tools: Mapping[str, Any] | None = None) -> Any:

    from agent_framework import WorkflowBuilder

    agents = create_maf_agents(client, tools=tools)

    blueprint = build_blueprint()

    builder = WorkflowBuilder(name=blueprint.name, description=blueprint.description, start_executor=agents["ProducerAgent"])

    for edge in blueprint.agent_edges():

        builder.add_edge(agents[edge.source], agents[edge.target])

    return builder.build()





def summarize_blueprint(blueprint: WorkflowBlueprint | None = None) -> list[str]:

    blueprint = blueprint or build_blueprint()

    agent_count = sum(1 for node in blueprint.nodes if node.kind == "agent")

    feedback_count = sum(1 for edge in blueprint.edges if edge.feedback)

    approval_count = sum(1 for edge in blueprint.edges if edge.requires_approval)

    return [

        f"Workflow: {blueprint.name}",

        f"Nodes: {len(blueprint.nodes)} total, {agent_count} agents",

        f"Edges: {len(blueprint.edges)} total, {feedback_count} feedback, {approval_count} approval-gated",

        "EBus gate: implementation agents -> EBusContractRegistry -> EngineIntegrationAgent",

        "Start: HumanCreator -> ProducerAgent",

        "Execution gate: MCPToolLayer -> O3DEEditor",

        "Feedback loop: QA/Automation/Telemetry/Approval -> Producer/GameDirector/TechnicalDirector",

    ]

