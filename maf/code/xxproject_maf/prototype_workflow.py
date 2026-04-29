"""Prototype workflow orchestration for model-backed MAF agents."""

from __future__ import annotations

import asyncio
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Iterable

from .agent_catalog import get_agent_spec
from .client_factory import create_chat_client, ensure_agent_framework_source_path
from .memory_store import ProjectMemoryStore
from .module_router import GameSystemModule, agents_for_modules, infer_game_modules, render_module_plan


CONTROL_FLOW = (
    "ProducerAgent",
    "GameDirectorAgent",
    "CreativeDirectorAgent",
    "TechnicalDirectorAgent",
    "BuildMasterAgent",
)

STANDARD_ALWAYS = (
    "GameplayDesignerAgent",
    "SystemDesignerAgent",
    "LevelDesignerAgent",
    "UXDesignerAgent",
    "EngineIntegrationAgent",
    "GameplayProgrammerAgent",
    "EditorToolsAgent",
    "ScriptingAgent",
    "PerformanceAgent",
    "DevOpsAgent",
    "EnvironmentArtAgent",
    "QAAgent",
    "AutomationTestAgent",
    "TelemetryAgent",
)

FULL_EXTRA = (
    "CombatDesignerAgent",
    "NarrativeDesignerAgent",
    "BalanceAgent",
    "AIProgrammerAgent",
    "NetworkAgent",
    "CharacterArtAgent",
    "VFXAgent",
    "LightingAgent",
    "AudioAgent",
    "UIArtAgent",
    "ReleaseAgent",
    "LiveOpsAgent",
)

KEYWORD_ROUTES = {
    "CombatDesignerAgent": ("combat", "fight", "weapon", "enemy", "boss", "skill", "战斗", "武器", "敌人", "怪物", "技能", "boss"),
    "NarrativeDesignerAgent": ("story", "quest", "dialog", "lore", "剧情", "任务", "对话", "世界观", "叙事"),
    "BalanceAgent": ("balance", "economy", "progression", "difficulty", "数值", "平衡", "经济", "成长", "难度"),
    "AIProgrammerAgent": ("ai", "npc", "enemy", "bot", "behavior", "AI", "npc", "敌人", "怪物", "行为树"),
    "NetworkAgent": ("network", "multiplayer", "coop", "online", "server", "联机", "多人", "合作", "服务器", "同步"),
    "CharacterArtAgent": ("character", "npc", "enemy", "avatar", "角色", "人物", "敌人", "怪物", "主角"),
    "VFXAgent": ("vfx", "effect", "particle", "magic", "explosion", "特效", "粒子", "魔法", "爆炸", "打击"),
    "LightingAgent": ("light", "mood", "night", "day", "灯光", "照明", "氛围", "白天", "夜晚"),
    "AudioAgent": ("audio", "sound", "music", "voice", "音效", "音乐", "语音", "环境声"),
    "UIArtAgent": ("ui", "hud", "menu", "inventory", "界面", "菜单", "背包", "HUD", "交互"),
}

ASK_DEPTH_QUESTIONS = {
    "none": 0,
    "basic": 3,
    "deep": 8,
}

DEFAULT_MAX_AGENT_RUNS = 32


@dataclass(frozen=True)
class AgentExecution:
    agent_name: str
    phase: str
    output: str


@dataclass(frozen=True)
class PrototypeWorkflowResult:
    task: str
    selected_agents: tuple[str, ...]
    selected_modules: tuple[GameSystemModule, ...]
    executions: tuple[AgentExecution, ...]
    final_report: str
    model_summary: dict[str, str | None]
    memory_enabled: bool = True
    memory_path: str | None = None
    ask_depth: str = "basic"
    max_agent_runs: int = DEFAULT_MAX_AGENT_RUNS
    skipped_agents: tuple[str, ...] = ()

    def to_markdown(self) -> str:
        lines = [
            "# MAF 原型工作流执行报告",
            "",
            "## 原型任务",
            "",
            self.task.strip(),
            "",
            "## 模型配置",
            "",
            f"- Provider: {self.model_summary.get('provider')}",
            f"- Model: {self.model_summary.get('model')}",
            f"- Client: {self.model_summary.get('client_kind')}",
            "",
            "## 执行边界",
            "",
            f"- Max agent runs: {self.max_agent_runs}",
            f"- Ask depth: {self.ask_depth}",
            f"- Skipped agents: {', '.join(self.skipped_agents) if self.skipped_agents else 'none'}",
            "",
            "## 记忆状态",
            "",
            f"- Enabled: {self.memory_enabled}",
            f"- Path: {self.memory_path or 'disabled'}",
            "",
            "## 自动选中的 Agent",
            "",
        ]
        lines.extend(f"- {name}" for name in self.selected_agents)
        lines.extend(["", "## Dynamic Game-System Modules", "", render_module_plan(self.selected_modules), ""])
        lines.extend(["", "## 总结计划", "", self.final_report.strip(), "", "## 各 Agent 执行输出", ""])
        for item in self.executions:
            lines.extend([f"### {item.phase} / {item.agent_name}", "", item.output.strip(), ""])
        return "\n".join(lines).rstrip() + "\n"


def validate_workflow_limits(*, ask_depth: str, max_agent_runs: int) -> None:
    if ask_depth not in ASK_DEPTH_QUESTIONS:
        raise ValueError("ask_depth must be none, basic, or deep.")
    if max_agent_runs < 3:
        raise ValueError("max_agent_runs must be at least 3: Producer intake, one specialist/control pass, and final summary.")


def select_prototype_agents(task: str, *, depth: str = "standard") -> tuple[str, ...]:
    """Select agents for a prototype task without asking the user to name agents manually."""

    selected: list[str] = list(CONTROL_FLOW)
    selected.extend(agents_for_modules(infer_game_modules(task, depth=depth)))
    if depth in {"standard", "full"}:
        selected.extend(STANDARD_ALWAYS)
    if depth == "full":
        selected.extend(FULL_EXTRA)
    else:
        lowered = task.lower()
        for agent_name, keywords in KEYWORD_ROUTES.items():
            if any(keyword.lower() in lowered for keyword in keywords):
                selected.append(agent_name)

    deduped: list[str] = []
    seen: set[str] = set()
    for agent_name in selected:
        if agent_name not in seen:
            deduped.append(agent_name)
            seen.add(agent_name)
    return tuple(deduped)


def cap_selected_agents(selected_agents: tuple[str, ...], *, max_agent_runs: int) -> tuple[tuple[str, ...], tuple[str, ...]]:
    """Cap scheduled agents so total model calls stay finite.

    Total calls are selected-agent passes plus one final Producer summary call, so the
    selected-agent budget is max_agent_runs - 1.
    """

    if max_agent_runs < 3:
        raise ValueError("max_agent_runs must be at least 3.")
    selected_budget = max_agent_runs - 1
    scheduled = tuple(selected_agents[:selected_budget])
    skipped = tuple(agent for agent in selected_agents if agent not in set(scheduled))
    return scheduled, skipped


def _extract_text(response: Any) -> str:
    value = getattr(response, "text", None)
    if value:
        return str(value)
    value = getattr(response, "content", None)
    if value:
        return str(value)
    return str(response)


def _make_agent(agent_name: str, client: Any) -> Any:
    ensure_agent_framework_source_path()
    try:
        from agent_framework import Agent
    except ModuleNotFoundError as exc:
        raise RuntimeError(
            "MAF core is not importable. Install agent-framework-core, or ensure the local "
            "agent-framework source checkout is available."
        ) from exc

    spec = get_agent_spec(agent_name)
    return Agent(
        client=client,
        name=spec.name,
        description=spec.role,
        instructions=spec.instruction_block(),
    )


def _resolve_agent_timeout_seconds() -> float:
    raw_value = os.environ.get("MAF_AGENT_TIMEOUT_SECONDS", "180").strip()
    try:
        timeout_seconds = float(raw_value)
    except ValueError as exc:
        raise ValueError("MAF_AGENT_TIMEOUT_SECONDS must be a number.") from exc
    if timeout_seconds <= 0:
        raise ValueError("MAF_AGENT_TIMEOUT_SECONDS must be greater than 0.")
    return timeout_seconds


async def _run_agent(agent: Any, prompt: str, *, agent_name: str, timeout_seconds: float) -> str:
    try:
        response = await asyncio.wait_for(agent.run(prompt), timeout=timeout_seconds)
    except asyncio.TimeoutError as exc:
        raise TimeoutError(f"{agent_name} model call timed out after {timeout_seconds:g} seconds.") from exc
    return _extract_text(response)


def _emit_progress(progress_callback: Callable[[str], None] | None, message: str) -> None:
    if progress_callback is not None:
        progress_callback(message)


def _compact_context(items: Iterable[AgentExecution], *, max_chars: int = 14000) -> str:
    blocks = []
    total = 0
    for item in items:
        text = f"[{item.phase} / {item.agent_name}]\n{item.output.strip()}\n"
        if total + len(text) > max_chars:
            blocks.append("[context truncated]")
            break
        blocks.append(text)
        total += len(text)
    return "\n".join(blocks)


def _memory_prompt_block(project_memory: str) -> str:
    memory = project_memory.strip()
    if not memory:
        return "项目长期记忆：暂无。"
    return (
        "项目长期记忆：\n"
        f"{memory}\n\n"
        "续做要求：新的需求必须兼容上述记忆中的系统、数据、命名、风险和 EBus 契约。"
        "如果发现冲突，先提出兼容方案，不要把新需求当成孤立项目。"
    )


def _ask_policy_block(ask_depth: str) -> str:
    question_limit = ASK_DEPTH_QUESTIONS[ask_depth]
    if question_limit == 0:
        return (
            "询问深度：none。不要向用户提出澄清问题；在信息不足时做保守假设，"
            "把假设和风险写入输出，然后停止本轮工作流。不得启动新一轮自我追问。"
        )
    return (
        f"询问深度：{ask_depth}。最多只能提出 {question_limit} 个真正阻塞执行的澄清问题。"
        "如果问题不是阻塞项，就做保守假设并继续拆解。不得为了等待回答而递归启动新工作流，"
        "不得反复追问同一问题；本轮输出结束后必须停止。"
    )


def _execution_policy_block(max_agent_runs: int, skipped_agents: tuple[str, ...]) -> str:
    skipped = ", ".join(skipped_agents) if skipped_agents else "无"
    return (
        "执行边界：本轮工作流是有限状态执行，不允许无限循环。"
        f"最多 {max_agent_runs} 次模型 Agent 调用，超出预算的 Agent 不会在本轮执行。"
        f"本轮预算跳过的 Agent：{skipped}。"
    )


def _intake_prompt(
    task: str,
    selected_agents: tuple[str, ...],
    selected_modules: tuple[GameSystemModule, ...],
    project_memory: str,
    *,
    ask_depth: str,
    max_agent_runs: int,
    skipped_agents: tuple[str, ...],
) -> str:
    return f"""
你是 ProducerAgent。用户给了一个游戏原型大需求，你要启动 XXProject 的 MAF + O3DE 工作流。

{_memory_prompt_block(project_memory)}

{_ask_policy_block(ask_depth)}

{_execution_policy_block(max_agent_runs, skipped_agents)}

Execution bias:
- This workflow must move from design into implementation when the task asks for game development.
- Route GameplayProgrammerAgent and EngineIntegrationAgent to produce an explicit o3de_codegen_spec when gameplay C++ is needed.
- Missing ordinary prototype details should become conservative assumptions, not blockers.
- Blocking questions must stay within ask_depth and must not prevent a minimal M1 code slice unless code would be impossible or unsafe.
- Game-related design and game-related code must be produced by MAF agents only. The external orchestrator only routes, validates, and applies specs.
- Code specs come before Editor MCP specs. Scene/entity/prefab work is gated until codegen and build validation are complete.

Dynamic module plan:
{render_module_plan(selected_modules)}

当前原型任务：
{task}

本轮实际执行的 Agent：
{', '.join(selected_agents)}

请输出：
1. 当前任务和既有项目记忆的关系。
2. 原型目标和非目标。
3. 3 个以内的首轮里程碑。
4. Agent 分工路由表。
5. 哪些工作只产出设计/计划，哪些工作未来需要 MCP 操作 O3DE Editor。
6. 当前不能直接执行的高风险项和需要人工确认的点，问题数量必须遵守询问深度限制。

要求：中文，结构化，面向实际落地，不要泛泛而谈。
""".strip()


def _codegen_spec_prompt_block(agent_name: str) -> str:
    if agent_name not in {"GameplayProgrammerAgent", "EngineIntegrationAgent"}:
        return ""
    return """
O3DE C++ code generation rule:
If your delivery requires project C++ code, you MUST emit an explicit JSON block named o3de_codegen_spec.
The workflow will not create C++ from keywords, prose, or implied tasks. It only applies this spec after validation.

Execution requirement:
- This is an execution workflow, not a pure planning memo.
- If you mention any .h/.cpp file as a deliverable, you MUST include that file with complete content in files[].content in the same response.
- Do not say "I will write code after confirmation" for ordinary prototype choices.
- When details are missing, choose conservative M1 prototype defaults and record assumptions in validation_notes.
- Only skip o3de_codegen_spec when code would be impossible or unsafe to write at all, and explain the concrete blocker.
- For a gameplay prototype, prefer a minimal compilable first slice over a large perfect design.
- For large requests, output code by module. Each codegen spec should make clear which Dynamic module it implements.
- Do not let Editor MCP or prefab requirements drive code ordering; code and EBus contracts must be emitted first.

Required schema:
```json
{
  "o3de_codegen_spec": {
    "version": 1,
    "summary": "Short explanation of the C++ change.",
    "source_agents": ["GameplayProgrammerAgent", "EngineIntegrationAgent"],
    "modules": ["core_loop"],
    "type_ids": [
      {"name": "ExampleComponentTypeId", "value": "{AUTO_UUID}"}
    ],
    "files": [
      {
        "path": "Gem/Source/Gameplay/ExampleComponent.h",
        "content": "full file content here"
      }
    ],
    "cmake_entries": [
      "Source/Gameplay/ExampleComponent.h",
      "Source/Gameplay/ExampleComponent.cpp"
    ],
    "module_includes": [
      "#include \"Gameplay/ExampleComponent.h\""
    ],
    "module_descriptors": [
      "ExampleComponent::CreateDescriptor()"
    ],
    "validation_notes": [
      "Why this code matches the current project memory and EBus contracts."
    ]
  }
}
```

Spec constraints:
- modules must list the Dynamic module ids implemented by this code, for example core_loop, stats_balance, combat_skills.
- Only write under Gem/Include or Gem/Source.
- Include complete .h/.cpp content in files[].content; do not reference missing future files.
- Never put prose placeholders in files[].content, such as "...", "完整内容见下方", "完整代码如下", "see below", or "omitted".
- If the complete compilable content is too long for one response, split the feature into a smaller module spec instead of using placeholders.
- Generated C++ files are applied as UTF-8 text with CRLF line endings; do not require BOM or platform-specific encoding.
- Private headers beside a .cpp must be included by basename, for example #include "PlayerControllerComponent.h" from Gem/Source/Gameplay/PlayerControllerComponent.cpp.
- Public headers under Gem/Include/XXProject must be included as #include "XXProject/..." from other folders.
- Do not include #include "Gameplay/PlayerControllerComponent.h" from Gem/Source/Gameplay/PlayerControllerComponent.cpp unless the header is actually generated at Gem/Source/Gameplay/Gameplay/PlayerControllerComponent.h.
- Add every new .h/.cpp to cmake_entries.
- Add every new AZ::Component TypeId to type_ids. Use {AUTO_UUID} when needed.
- Add AZ::Component descriptors to module_descriptors and their includes to module_includes.
- Use XXProject namespace, AZStd containers, AZ_CLASS_ALLOCATOR, and O3DE service declarations where appropriate.
- EBus public contracts are owned/reviewed by EngineIntegrationAgent before being emitted.
- If you cannot provide complete compilable files, do not emit o3de_codegen_spec; list blockers instead.
""".strip()


def _editor_action_spec_prompt_block(agent_name: str) -> str:
    if agent_name not in {"LevelDesignerAgent", "EditorToolsAgent", "EnvironmentArtAgent", "LightingAgent"}:
        return ""
    return """
Editor MCP action planning rule:
If your delivery requires changing the O3DE Editor scene, entities, components, prefabs, lighting, encounters, or materials,
you may emit an explicit JSON block named editor_action_spec only after codegen/build gates are clear, or as a dry-run-only future plan when requested.
The workflow will only create dry-run MCP plans from this spec.

Required schema:
```json
{
  "editor_action_spec": {
    "version": 1,
    "summary": "Short explanation of the Editor action plan.",
    "source_agents": ["LevelDesignerAgent", "EditorToolsAgent"],
    "actions": [
      {
        "actor": "LevelDesignerAgent",
        "tool": "o3de_level_blockout_generate",
        "dry_run": true,
        "reason": "Create the first playable graybox layout.",
        "arguments": {
          "level": "Prototype_Level",
          "style": "graybox",
          "asset_path_policy": "Assets/..."
        }
      }
    ],
    "validation_notes": [
      "Why this action matches project memory and what must be confirmed before execution."
    ]
  }
}
```

Allowed tool names include:
o3de_entity_create, o3de_entity_rename, o3de_component_add, o3de_component_set_property,
o3de_prefab_create, o3de_level_save, o3de_level_blockout_generate, o3de_encounter_place,
o3de_lighting_setup, o3de_material_set_properties, o3de_asset_import_plan, o3de_scriptcanvas_generate.

Spec constraints:
- Always set dry_run to true. Saving assets or levels requires later human approval.
- Use project asset paths in the Assets/... form.
- Do not assume C++ components are attachable until the codegen plan has been applied, built, and the Editor restarted.
- If custom C++ components are required but the Editor build has not passed, output dependencies and gates instead of actionable entity/component attachment specs.
- For material changes, explain whether the old material should be reused, variantized, or edited per entity.
""".strip()


def _agent_prompt(
    agent_name: str,
    task: str,
    producer_plan: str,
    selected_modules: tuple[GameSystemModule, ...],
    prior_context: str,
    project_memory: str,
    *,
    ask_depth: str,
    max_agent_runs: int,
    skipped_agents: tuple[str, ...],
) -> str:
    spec = get_agent_spec(agent_name)
    ebus_note = ""
    if agent_name in {"GameplayProgrammerAgent", "EditorToolsAgent", "ScriptingAgent", "EngineIntegrationAgent"}:
        ebus_note = "\nEBus 要求：涉及模块解耦时，必须提出或审核 EBus 契约；统一发布责任归 EngineIntegrationAgent，重大接口提交 TechnicalDirectorAgent。"
    codegen_note = _codegen_spec_prompt_block(agent_name)
    editor_action_note = _editor_action_spec_prompt_block(agent_name)
    return f"""
你是 {spec.name}，角色是 {spec.role}。现在 MAF 工作流已经由 ProducerAgent 启动，你需要根据自己的职责继续执行。

{_memory_prompt_block(project_memory)}

{_ask_policy_block(ask_depth)}

{_execution_policy_block(max_agent_runs, skipped_agents)}

当前原型任务：
{task}

Producer 初始拆分：
{producer_plan}

已有上游上下文：
{prior_context}

Dynamic module plan:
{render_module_plan(selected_modules)}

Workflow ordering rule:
- Design agents must output detailed module-level specs and map each module to the responsible code-output agents.
- Engineering agents must output code specs before any Editor MCP scene/entity/prefab work.
- Editor-facing agents must not assume custom C++ components exist until BuildMasterAgent reports a successful Editor build.
- The orchestrator is forbidden from writing game design or game code; all game content must come from MAF agent outputs.
{ebus_note}
{codegen_note}
{editor_action_note}

请只输出你负责的交付物：
- 你理解的目标。
- 当前需求如何兼容已有系统，特别是道具、背包、交互、数据和 EBus 契约。
- 你要交付的具体清单。
- 依赖哪些其他 Agent 或 O3DE/MCP 能力。
- 风险、验证方式、下一步执行建议。
- 如果需要 MCP 操作 Editor，请标记为 dry-run / needs approval，不要假设已经执行。
- 如需提问，必须遵守询问深度限制；不能要求开启无限追问流程。

要求：中文，结构化，具体到 O3DE/XXProject 的实现方向。
""".strip()


def _final_prompt(
    task: str,
    context: str,
    selected_modules: tuple[GameSystemModule, ...],
    project_memory: str,
    *,
    ask_depth: str,
    max_agent_runs: int,
    skipped_agents: tuple[str, ...],
) -> str:
    return f"""
你是 ProducerAgent。以下是多个 MAF Agent 对同一个 O3DE 游戏原型任务的执行输出。

{_memory_prompt_block(project_memory)}

{_ask_policy_block(ask_depth)}

{_execution_policy_block(max_agent_runs, skipped_agents)}

当前原型任务：
{task}

Agent 输出：
{context}

Dynamic module plan:
{render_module_plan(selected_modules)}

请汇总为一份首轮可执行计划：
1. 当前任务和已有项目记忆的兼容结论。
2. 原型一句话定义。
3. 工作流阶段，按顺序列出。
4. 每个阶段的责任 Agent、输入、输出、验收标准。
5. MCP/O3DE Editor 后续可执行动作清单，全部保持 needs approval。
6. 工程侧 EBus 契约治理点。
7. 首轮建议先做的 5-10 个任务。
8. 本轮需要写入长期记忆的系统决策。
9. 仍需用户回答的问题，数量必须遵守询问深度限制；不要要求继续无限循环。
10. 如果上游 Agent 输出了 o3de_codegen_spec JSON，请原样保留并汇总，不要改写成纯文字。
11. 如果上游 Agent 输出了 editor_action_spec JSON，请原样保留并汇总，不要改写成纯文字。
12. 按 Dynamic module plan 输出模块级交付矩阵：模块、设计 Agent、代码输出 Agent、依赖、当前 phase、是否已具备 codegen spec。
13. 明确写出：Editor MCP 场景/Entity 阶段必须等待代码生成和 Editor 编译成功。

要求：中文，清晰、能直接作为项目推进文档。本轮结束后必须停止。
""".strip()


async def run_prototype_workflow(
    task: str,
    *,
    env_file: str | Path | None = None,
    depth: str = "standard",
    memory_dir: str | Path | None = None,
    use_memory: bool = True,
    save_memory: bool = True,
    ask_depth: str = "basic",
    max_agent_runs: int = DEFAULT_MAX_AGENT_RUNS,
    progress_callback: Callable[[str], None] | None = None,
) -> PrototypeWorkflowResult:
    task = task.strip()
    if not task:
        raise ValueError("Prototype task is empty.")
    if depth not in {"compact", "standard", "full"}:
        raise ValueError("depth must be compact, standard, or full.")
    validate_workflow_limits(ask_depth=ask_depth, max_agent_runs=max_agent_runs)

    client, config = create_chat_client(env_file)
    timeout_seconds = _resolve_agent_timeout_seconds()
    selected_modules = infer_game_modules(task, depth=depth)
    requested_agents = select_prototype_agents(task, depth=depth)
    selected_agents, skipped_agents = cap_selected_agents(requested_agents, max_agent_runs=max_agent_runs)
    memory_store = ProjectMemoryStore(memory_dir)
    project_memory = memory_store.load_context(selected_agents) if use_memory else ""
    agents = {name: _make_agent(name, client) for name in selected_agents}

    executions: list[AgentExecution] = []
    total_model_calls = len(selected_agents) + 1
    model_call_index = 1

    _emit_progress(progress_callback, f"[{model_call_index}/{total_model_calls}] ProducerAgent intake started")
    producer_plan = await _run_agent(
        agents["ProducerAgent"],
        _intake_prompt(
            task,
            selected_agents,
            selected_modules,
            project_memory,
            ask_depth=ask_depth,
            max_agent_runs=max_agent_runs,
            skipped_agents=skipped_agents,
        ),
        agent_name="ProducerAgent",
        timeout_seconds=timeout_seconds,
    )
    executions.append(AgentExecution("ProducerAgent", "intake", producer_plan))
    _emit_progress(progress_callback, f"[{model_call_index}/{total_model_calls}] ProducerAgent intake finished")
    model_call_index += 1

    for agent_name in ("GameDirectorAgent", "CreativeDirectorAgent", "TechnicalDirectorAgent", "BuildMasterAgent"):
        if agent_name not in agents:
            continue
        context = _compact_context(executions)
        _emit_progress(progress_callback, f"[{model_call_index}/{total_model_calls}] {agent_name} control-routing started")
        output = await _run_agent(
            agents[agent_name],
            _agent_prompt(
                agent_name,
                task,
                producer_plan,
                selected_modules,
                context,
                project_memory,
                ask_depth=ask_depth,
                max_agent_runs=max_agent_runs,
                skipped_agents=skipped_agents,
            ),
            agent_name=agent_name,
            timeout_seconds=timeout_seconds,
        )
        executions.append(AgentExecution(agent_name, "control-routing", output))
        _emit_progress(progress_callback, f"[{model_call_index}/{total_model_calls}] {agent_name} control-routing finished")
        model_call_index += 1

    for agent_name in selected_agents:
        if agent_name in CONTROL_FLOW:
            continue
        context = _compact_context(executions)
        _emit_progress(progress_callback, f"[{model_call_index}/{total_model_calls}] {agent_name} specialist-execution started")
        output = await _run_agent(
            agents[agent_name],
            _agent_prompt(
                agent_name,
                task,
                producer_plan,
                selected_modules,
                context,
                project_memory,
                ask_depth=ask_depth,
                max_agent_runs=max_agent_runs,
                skipped_agents=skipped_agents,
            ),
            agent_name=agent_name,
            timeout_seconds=timeout_seconds,
        )
        executions.append(AgentExecution(agent_name, "specialist-execution", output))
        _emit_progress(progress_callback, f"[{model_call_index}/{total_model_calls}] {agent_name} specialist-execution finished")
        model_call_index += 1

    final_context = _compact_context(executions, max_chars=24000)
    _emit_progress(progress_callback, f"[{model_call_index}/{total_model_calls}] ProducerAgent final-summary started")
    final_report = await _run_agent(
        agents["ProducerAgent"],
        _final_prompt(
            task,
            final_context,
            selected_modules,
            project_memory,
            ask_depth=ask_depth,
            max_agent_runs=max_agent_runs,
            skipped_agents=skipped_agents,
        ),
        agent_name="ProducerAgent",
        timeout_seconds=timeout_seconds,
    )
    _emit_progress(progress_callback, f"[{model_call_index}/{total_model_calls}] ProducerAgent final-summary finished")

    result = PrototypeWorkflowResult(
        task=task,
        selected_agents=selected_agents,
        selected_modules=selected_modules,
        executions=tuple(executions),
        final_report=final_report,
        model_summary=config.public_summary(),
        memory_enabled=use_memory and save_memory,
        memory_path=memory_store.memory_dir.as_posix() if use_memory else None,
        ask_depth=ask_depth,
        max_agent_runs=max_agent_runs,
        skipped_agents=skipped_agents,
    )
    if use_memory and save_memory:
        memory_store.append_result(result)
    return result


def run_prototype_workflow_sync(
    task: str,
    *,
    env_file: str | Path | None = None,
    depth: str = "standard",
    memory_dir: str | Path | None = None,
    use_memory: bool = True,
    save_memory: bool = True,
    ask_depth: str = "basic",
    max_agent_runs: int = DEFAULT_MAX_AGENT_RUNS,
    progress_callback: Callable[[str], None] | None = None,
) -> PrototypeWorkflowResult:
    return asyncio.run(
        run_prototype_workflow(
            task,
            env_file=env_file,
            depth=depth,
            memory_dir=memory_dir,
            use_memory=use_memory,
            save_memory=save_memory,
            ask_depth=ask_depth,
            max_agent_runs=max_agent_runs,
            progress_callback=progress_callback,
        )
    )
