"""Dynamic game-system module routing for the XXProject MAF workflow."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class GameSystemModule:
    module_id: str
    title: str
    reason: str
    design_agents: tuple[str, ...]
    code_agents: tuple[str, ...]
    content_agents: tuple[str, ...] = ()
    qa_agents: tuple[str, ...] = ("QAAgent",)
    dependencies: tuple[str, ...] = ()
    phase: str = "M1"

    @property
    def all_agents(self) -> tuple[str, ...]:
        ordered: list[str] = []
        for group in (self.design_agents, self.code_agents, self.content_agents, self.qa_agents):
            for agent_name in group:
                if agent_name not in ordered:
                    ordered.append(agent_name)
        return tuple(ordered)


MODULE_LIBRARY: tuple[GameSystemModule, ...] = (
    GameSystemModule(
        "core_loop",
        "Core Loop and Player Verbs",
        "Every game feature package needs a core loop and playable verb definition.",
        ("GameDirectorAgent", "GameplayDesignerAgent", "SystemDesignerAgent"),
        ("GameplayProgrammerAgent", "EngineIntegrationAgent"),
        ("UXDesignerAgent",),
        phase="M1",
    ),
    GameSystemModule(
        "combat_skills",
        "Skill and Combat System",
        "Soullike games depend on attack timing, hit reactions, stamina windows, and skill contracts.",
        ("CombatDesignerAgent", "GameplayDesignerAgent", "BalanceAgent", "SystemDesignerAgent"),
        ("GameplayProgrammerAgent", "EngineIntegrationAgent", "ScriptingAgent"),
        ("VFXAgent", "AudioAgent"),
        dependencies=("core_loop", "stats_balance"),
        phase="M2",
    ),
    GameSystemModule(
        "stats_balance",
        "Stats, Progression, and Balance",
        "Soullike pacing needs attributes, damage, stamina, tuning tables, and progression constraints.",
        ("SystemDesignerAgent", "BalanceAgent", "CombatDesignerAgent"),
        ("GameplayProgrammerAgent", "EngineIntegrationAgent"),
        ("UXDesignerAgent",),
        dependencies=("core_loop",),
        phase="M1",
    ),
    GameSystemModule(
        "inventory_items",
        "Inventory and Item System",
        "Items, pickups, consumables, equipment, and persistence need their own data and EBus contracts.",
        ("SystemDesignerAgent", "GameplayDesignerAgent", "UXDesignerAgent", "BalanceAgent"),
        ("GameplayProgrammerAgent", "EngineIntegrationAgent", "ScriptingAgent"),
        ("UIArtAgent",),
        dependencies=("stats_balance",),
        phase="M3",
    ),
    GameSystemModule(
        "avatar_character",
        "Avatar and Character System",
        "The player avatar needs identity, body representation, camera assumptions, animation hooks, and equipment attachment points.",
        ("GameplayDesignerAgent", "SystemDesignerAgent", "UXDesignerAgent"),
        ("GameplayProgrammerAgent", "EngineIntegrationAgent"),
        ("CharacterArtAgent",),
        dependencies=("core_loop", "inventory_items"),
        phase="M2",
    ),
    GameSystemModule(
        "mounts",
        "Mount System",
        "Mounts require movement mode transitions, ownership, interaction, camera, and animation hooks.",
        ("GameplayDesignerAgent", "SystemDesignerAgent", "BalanceAgent"),
        ("GameplayProgrammerAgent", "EngineIntegrationAgent", "ScriptingAgent"),
        ("CharacterArtAgent",),
        dependencies=("avatar_character", "core_loop"),
        phase="M4",
    ),
    GameSystemModule(
        "weapons",
        "Weapon System",
        "Weapons need equipment slots, attack profiles, durability or upgrade data, and combat integration.",
        ("CombatDesignerAgent", "SystemDesignerAgent", "BalanceAgent", "UXDesignerAgent"),
        ("GameplayProgrammerAgent", "EngineIntegrationAgent"),
        ("CharacterArtAgent", "VFXAgent", "AudioAgent"),
        dependencies=("inventory_items", "combat_skills"),
        phase="M2",
    ),
    GameSystemModule(
        "enemy_ai",
        "Enemy and AI System",
        "Soullike gameplay needs enemy behavior, perception, aggro, attacks, and encounter contracts.",
        ("CombatDesignerAgent", "LevelDesignerAgent", "BalanceAgent"),
        ("AIProgrammerAgent", "GameplayProgrammerAgent", "EngineIntegrationAgent"),
        ("CharacterArtAgent", "VFXAgent", "AudioAgent"),
        dependencies=("combat_skills", "stats_balance"),
        phase="M3",
    ),
    GameSystemModule(
        "narrative_dialogue",
        "Narrative and Dialogue System",
        "Story, NPC dialogue, lore, and branching interactions require narrative design and script hooks.",
        ("NarrativeDesignerAgent", "SystemDesignerAgent", "UXDesignerAgent"),
        ("ScriptingAgent", "GameplayProgrammerAgent", "EngineIntegrationAgent"),
        ("AudioAgent", "UIArtAgent"),
        dependencies=("core_loop",),
        phase="M4",
    ),
    GameSystemModule(
        "quest_progress",
        "Quest and Progress System",
        "Objectives, checkpoints, quest state, and rewards need data contracts and persistence boundaries.",
        ("NarrativeDesignerAgent", "SystemDesignerAgent", "GameplayDesignerAgent", "BalanceAgent"),
        ("GameplayProgrammerAgent", "EngineIntegrationAgent", "ScriptingAgent"),
        ("UXDesignerAgent", "UIArtAgent"),
        dependencies=("inventory_items", "narrative_dialogue"),
        phase="M4",
    ),
    GameSystemModule(
        "level_world",
        "Level, Encounter, and World Structure",
        "Playable content needs graybox, encounter placement, navigation assumptions, and readability rules.",
        ("LevelDesignerAgent", "GameDirectorAgent", "CombatDesignerAgent"),
        ("EditorToolsAgent", "EngineIntegrationAgent"),
        ("EnvironmentArtAgent", "LightingAgent", "VFXAgent", "AudioAgent"),
        dependencies=("core_loop", "enemy_ai"),
        phase="M1",
    ),
    GameSystemModule(
        "ui_hud",
        "UI, HUD, and Menus",
        "Player feedback needs health, stamina, inventory, dialogue, prompts, and usability criteria.",
        ("UXDesignerAgent", "SystemDesignerAgent", "BalanceAgent"),
        ("ScriptingAgent", "GameplayProgrammerAgent", "EngineIntegrationAgent"),
        ("UIArtAgent",),
        dependencies=("stats_balance", "inventory_items", "narrative_dialogue"),
        phase="M3",
    ),
    GameSystemModule(
        "save_persistence",
        "Save, Progression Persistence, and Runtime Data",
        "Large games need persistent player state, inventory, progression, world flags, and migration rules.",
        ("SystemDesignerAgent", "TechnicalDirectorAgent"),
        ("GameplayProgrammerAgent", "EngineIntegrationAgent", "DevOpsAgent"),
        (),
        dependencies=("inventory_items", "quest_progress", "stats_balance"),
        phase="M4",
    ),
    GameSystemModule(
        "feedback_audio_vfx",
        "Feedback, Audio, and VFX",
        "Combat readability depends on hit feedback, audio cues, particles, camera reactions, and telemetry hooks.",
        ("CreativeDirectorAgent", "CombatDesignerAgent", "UXDesignerAgent"),
        ("ScriptingAgent", "GameplayProgrammerAgent", "EngineIntegrationAgent"),
        ("VFXAgent", "AudioAgent", "LightingAgent"),
        dependencies=("combat_skills",),
        phase="M2",
    ),
)


BASE_MODULE_IDS = ("core_loop", "stats_balance", "level_world")
SOULLIKE_MODULE_IDS = (
    "core_loop",
    "stats_balance",
    "combat_skills",
    "weapons",
    "enemy_ai",
    "inventory_items",
    "avatar_character",
    "level_world",
    "ui_hud",
    "feedback_audio_vfx",
    "save_persistence",
)

KEYWORD_MODULES: tuple[tuple[tuple[str, ...], tuple[str, ...]], ...] = (
    (("soullike", "soul-like", "dark souls", "elden", "类魂"), SOULLIKE_MODULE_IDS),
    (("inventory", "item", "pickup", "loot", "背包", "道具", "拾取"), ("inventory_items", "ui_hud")),
    (("avatar", "character", "主角", "角色", "外观"), ("avatar_character",)),
    (("mount", "ride", "坐骑", "骑乘"), ("mounts",)),
    (("weapon", "武器", "装备"), ("weapons", "inventory_items")),
    (("skill", "combat", "attack", "battle", "技能", "战斗", "攻击"), ("combat_skills", "feedback_audio_vfx")),
    (("story", "dialog", "quest", "剧情", "对话", "任务"), ("narrative_dialogue", "quest_progress", "ui_hud")),
    (("enemy", "ai", "boss", "敌人", "怪物", "boss"), ("enemy_ai", "combat_skills")),
    (("level", "map", "world", "关卡", "地图", "场景"), ("level_world",)),
    (("save", "progress", "存档", "进度"), ("save_persistence",)),
)

KEYWORD_MODULES = KEYWORD_MODULES + (
    (("类魂",), SOULLIKE_MODULE_IDS),
    (("背包", "道具", "拾取"), ("inventory_items", "ui_hud")),
    (("主角", "角色", "外观"), ("avatar_character",)),
    (("坐骑", "骑乘"), ("mounts",)),
    (("武器", "装备"), ("weapons", "inventory_items")),
    (("技能", "战斗", "攻击"), ("combat_skills", "feedback_audio_vfx")),
    (("剧情", "对话", "任务"), ("narrative_dialogue", "quest_progress", "ui_hud")),
    (("敌人", "怪物"), ("enemy_ai", "combat_skills")),
    (("关卡", "地图", "场景"), ("level_world",)),
    (("存档", "进度"), ("save_persistence",)),
)

MODULES_BY_ID = {module.module_id: module for module in MODULE_LIBRARY}


def infer_game_modules(task: str, *, depth: str = "standard") -> tuple[GameSystemModule, ...]:
    lowered = task.lower()
    selected_ids: list[str] = list(BASE_MODULE_IDS)
    for keywords, module_ids in KEYWORD_MODULES:
        if any(keyword.lower() in lowered for keyword in keywords):
            selected_ids.extend(module_ids)
    if depth == "full":
        selected_ids.extend(module.module_id for module in MODULE_LIBRARY)

    ordered: list[GameSystemModule] = []
    seen: set[str] = set()
    for module_id in selected_ids:
        _add_module_with_dependencies(module_id, ordered, seen)
    return tuple(ordered)


def agents_for_modules(modules: tuple[GameSystemModule, ...]) -> tuple[str, ...]:
    selected: list[str] = []
    for module in modules:
        for agent_name in module.all_agents:
            if agent_name not in selected:
                selected.append(agent_name)
    return tuple(selected)


def render_module_plan(modules: tuple[GameSystemModule, ...]) -> str:
    if not modules:
        return "No game-system modules selected."
    lines = ["Dynamic game-system modules:"]
    for module in modules:
        lines.append(
            f"- {module.module_id} ({module.phase}): {module.title}; "
            f"design={','.join(module.design_agents)}; code={','.join(module.code_agents)}"
        )
    return "\n".join(lines)


def _add_module_with_dependencies(module_id: str, ordered: list[GameSystemModule], seen: set[str]) -> None:
    if module_id in seen:
        return
    module = MODULES_BY_ID.get(module_id)
    if module is None:
        return
    for dependency in module.dependencies:
        _add_module_with_dependencies(dependency, ordered, seen)
    ordered.append(module)
    seen.add(module_id)
