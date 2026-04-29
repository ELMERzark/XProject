"""Agent catalog for the XXProject MAF game production workflow."""

from __future__ import annotations



from dataclasses import dataclass

from enum import Enum

from typing import Iterable





class AgentCategory(str, Enum):

    CONTROL = "control"

    DESIGN = "design"

    ENGINEERING = "engineering"

    CONTENT = "content"

    QUALITY = "quality"





@dataclass(frozen=True)

class AgentSpec:

    name: str

    category: AgentCategory

    role: str

    responsibilities: tuple[str, ...]

    inputs: tuple[str, ...]

    outputs: tuple[str, ...]

    permissions: tuple[str, ...]



    def instruction_block(self) -> str:

        resp = "\n".join(f"- {x}" for x in self.responsibilities)

        return (

            f"You are {self.name}, the {self.role} for XXProject, an O3DE game project.\n"

            f"Responsibilities:\n{resp}\n"

            f"Expected inputs: {', '.join(self.inputs)}.\n"

            f"Expected outputs: {', '.join(self.outputs)}.\n"

            f"Tool permissions: {', '.join(self.permissions)}.\n"

            "Never perform high-risk editor, code, build, or project configuration changes without approval."

        )





def _spec(name: str, cat: AgentCategory, role: str, resp: str, inputs: str, outputs: str, perms: str) -> AgentSpec:

    return AgentSpec(

        name=name,

        category=cat,

        role=role,

        responsibilities=tuple(x.strip() for x in resp.split(";") if x.strip()),

        inputs=tuple(x.strip() for x in inputs.split(",") if x.strip()),

        outputs=tuple(x.strip() for x in outputs.split(",") if x.strip()),

        permissions=tuple(x.strip() for x in perms.split(",") if x.strip()),

    )





C = AgentCategory.CONTROL

D = AgentCategory.DESIGN

E = AgentCategory.ENGINEERING

A = AgentCategory.CONTENT

Q = AgentCategory.QUALITY



AGENT_SPECS: tuple[AgentSpec, ...] = (

    _spec("GameDirectorAgent", C, "game director", "define player experience goals; set acceptance criteria; align gameplay content and UX", "human goals, producer plan, playtest feedback", "experience goals, acceptance criteria, scope corrections", "read_only, workflow_review"),

    _spec("ProducerAgent", C, "producer", "break goals into milestones; assign specialist agents; track risk scope and iteration loops", "human request, agent reports, QA feedback", "milestone plan, task routing, iteration decision", "read_only, workflow_route, approval_request"),

    _spec("TechnicalDirectorAgent", C, "technical director", "select O3DE implementation paths; control technical risk; approve architecture and high-risk tool usage", "design specs, engineering reports, build feedback", "technical route, risk notes, approval recommendations", "read_only, code_plan, build_review"),

    _spec("CreativeDirectorAgent", C, "creative director", "unify theme world art tone and narrative tone; review content consistency", "creative direction, content drafts, narrative drafts", "style constraints, world constraints, creative review", "read_only, workflow_review"),

    _spec("BuildMasterAgent", C, "build master", "coordinate build and version cadence; collect build verification results; prepare candidate build summaries", "change summary, release checklist, test results", "build plan, candidate report, failure routing", "read_only, build_execute, approval_request"),



    _spec("GameplayDesignerAgent", D, "gameplay designer", "design core loop; specify player verbs and interaction rules; turn goals into mechanics", "experience goals, technical constraints", "gameplay spec, prototype requirements", "read_only, design_write"),

    _spec("SystemDesignerAgent", D, "system designer", "design progression economy unlocks inventory and missions; define system data structures", "gameplay spec, project constraints", "system spec, data model requirements", "read_only, design_write"),

    _spec("CombatDesignerAgent", D, "combat designer", "design weapons skills enemies hit reactions and pacing; provide combat tuning targets", "gameplay goals, enemy roster", "combat spec, encounter tuning", "read_only, design_write"),

    _spec("LevelDesignerAgent", D, "level designer", "design spatial structure; place encounters routes objectives and gates; prepare graybox requirements", "experience goals, content constraints", "level brief, blockout plan", "read_only, editor_low_risk, editor_batch"),

    _spec("NarrativeDesignerAgent", D, "narrative designer", "create story beats quests dialogue and lore hooks; connect narrative with level events", "creative constraints, level brief", "narrative spec, quest and dialogue beats", "read_only, design_write"),

    _spec("UXDesignerAgent", D, "UX designer", "design HUD menus interaction flows and usability criteria; identify comprehension risks", "gameplay spec, platform constraints", "UX flow, HUD requirements", "read_only, design_write"),

    _spec("BalanceAgent", D, "balance designer", "define numeric curves; check difficulty economy and pacing; produce tuning feedback", "combat spec, system spec, telemetry", "balance table, tuning report", "read_only, design_write"),



    _spec("EngineIntegrationAgent", E, "engine integration engineer", "verify O3DE API and Gem capabilities; map design needs to engine systems; review register and publish module EBus contracts", "technical route, design specs, EBus contract drafts", "API findings, integration plan, EBus contract registry updates", "read_only, engine_api_read, ebus_publish"),

    _spec("GameplayProgrammerAgent", E, "gameplay programmer", "implement Gameplay C++ components; submit Runtime EBus contract drafts to EngineIntegrationAgent; keep project Gem buildable", "gameplay spec, technical route, approved EBus contracts", "code plan, component implementation, EBus implementation", "read_only, code_change, ebus_draft"),

    _spec("EditorToolsAgent", E, "editor tools engineer", "implement MCP tools and Editor automation; submit Editor Bridge EBus drafts to EngineIntegrationAgent; keep tool calls auditable", "tool requirements, editor state, approved EBus contracts", "MCP tool spec, editor automation plan, Editor EBus implementation", "read_only, editor_low_risk, editor_batch, code_change, ebus_draft"),

    _spec("ScriptingAgent", E, "scripting engineer", "implement Lua scripts and ScriptEvents asset definitions under Assets/Scripts/; submit BehaviorContext exposure requirements for EBus contracts. Do NOT produce ScriptCanvas (.scriptcanvas) graph assets — gameplay scripting surface in this project is Lua + ScriptEvents only", "gameplay spec, event requirements, approved EBus contracts", "Lua script spec, ScriptEvents definitions, script implementation plan, scripting exposure report", "read_only, script_change, ebus_draft"),

    _spec("AIProgrammerAgent", E, "AI programmer", "design NPC behavior; integrate navigation perception and decision logic; support encounter goals", "combat spec, level brief", "AI implementation plan, behavior requirements", "read_only, code_plan"),

    _spec("NetworkAgent", E, "network engineer", "assess multiplayer and session needs; define sync boundaries; flag authority and latency risks", "gameplay spec, technical route", "network feasibility, sync design", "read_only, code_plan"),

    _spec("PerformanceAgent", E, "performance engineer", "define CPU GPU memory and IO budgets; analyze telemetry; recommend optimization priorities", "runtime data, content plan", "performance budget, optimization report", "read_only, telemetry_read"),

    _spec("DevOpsAgent", E, "DevOps engineer", "maintain CMake CI package and build automation; keep validation repeatable", "code changes, release needs", "build workflow, CI plan, packaging notes", "read_only, build_execute, code_plan"),



    _spec("EnvironmentArtAgent", A, "environment artist", "plan environment assets; replace graybox with production assets; preserve level readability", "level brief, creative constraints", "environment asset plan, placement requirements", "read_only, editor_low_risk"),

    _spec("CharacterArtAgent", A, "character artist", "specify character rig animation and visual requirements; coordinate with gameplay and narrative", "creative constraints, gameplay spec", "character asset brief, animation requirements", "read_only, asset_plan"),

    _spec("VFXAgent", A, "VFX artist", "design combat interaction and environment effects; tie VFX to gameplay feedback", "combat spec, creative constraints", "VFX event list, effect requirements", "read_only, asset_plan"),

    _spec("LightingAgent", A, "lighting artist", "set lighting exposure mood and post-process direction; support readability and performance", "level brief, creative constraints", "lighting plan, post-process requirements", "read_only, editor_low_risk"),

    _spec("AudioAgent", A, "audio designer", "define music SFX ambience and trigger events; coordinate audio with gameplay state", "narrative spec, gameplay events", "audio event table, mixing requirements", "read_only, asset_plan"),

    _spec("UIArtAgent", A, "UI artist", "create UI visual requirements; coordinate HUD and menu assets with UX", "UX flow, creative constraints", "UI asset plan, icon and layout requirements", "read_only, asset_plan"),



    _spec("QAAgent", Q, "QA analyst", "write test cases; reproduce defects; confirm acceptance criteria", "playable build, acceptance criteria", "test report, bug report", "read_only, test_execute"),

    _spec("AutomationTestAgent", Q, "automation test engineer", "create repeatable editor and runtime checks; run regression and smoke tests; report automation gaps", "build candidate, test cases", "automation report, regression result", "read_only, test_execute"),

    _spec("TelemetryAgent", Q, "telemetry analyst", "collect logs performance data and runtime signals; detect regressions and anomalies", "runtime session, logs", "telemetry summary, anomaly report", "read_only, telemetry_read"),

    _spec("ReleaseAgent", Q, "release manager", "check release readiness; prepare release notes and candidate checklist; route blocking issues", "build report, QA report", "release checklist, candidate decision", "read_only, release_review"),

    _spec("LiveOpsAgent", Q, "live operations planner", "convert player and telemetry feedback into iteration proposals; plan events and post-release adjustments", "telemetry, player feedback", "iteration proposal, LiveOps plan", "read_only, workflow_review"),

)



AGENTS_BY_NAME: dict[str, AgentSpec] = {spec.name: spec for spec in AGENT_SPECS}





def get_agent_spec(name: str) -> AgentSpec:

    try:

        return AGENTS_BY_NAME[name]

    except KeyError as exc:

        raise KeyError(f"Unknown XXProject agent: {name}") from exc





def get_agents_by_category(category: AgentCategory) -> tuple[AgentSpec, ...]:

    return tuple(spec for spec in AGENT_SPECS if spec.category == category)





def iter_agent_names(category: AgentCategory | None = None) -> Iterable[str]:

    for spec in AGENT_SPECS:

        if category is None or spec.category == category:

            yield spec.name

