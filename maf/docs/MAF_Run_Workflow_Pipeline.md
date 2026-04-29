# MAF Run Workflow Pipeline

本文档描述当你执行 `maf/run_maf.bat "<原型任务>"` 之后，从 shell 入口一路到 O3DE Editor 的完整调用链路。所有 mermaid 图都是基于当前代码 (`maf/code/xxproject_maf/*.py`、`Editor/Scripts/xxproject_mcp/*.py`) 实测出来的。

## 0. 版本信息

| 项目 | 内容 |
|---|---|
| 文档生成日期 | 2026-04-29 |
| MAF 代码根 | `G:/AXX/O3DE/Projects/XXProject/maf/code` |
| Editor MCP 根 | `G:/AXX/O3DE/Projects/XXProject/Editor/Scripts/xxproject_mcp` |
| 外部 venv | `G:/AXX/O3DE/Projects/XXProject/maf_venv` (Python 3.13) |
| Editor 内 Python | O3DE EditorPythonBindings (Python 3.10) |
| 实测确认 | DeepSeek `deepseek-chat`，记忆已有 7 轮历史 / 28 个 agent memory |

## 1. 顶层流水线（一次完整 run 的所有阶段）

```mermaid
flowchart TB
    Shell["run_maf.bat / run_maf.sh<br/>(maf/ 根)"]
    BatLogic{"读取 MAF_PYTHON / MAF_VENV_DIR<br/>否则用 ../maf_venv/Scripts/python.exe"}
    PyEntry["python -B run_workflow.py &lt;task&gt; ...flags"]
    Argparse{"argparse 路由<br/>(run_workflow.py:312)"}

    %% 非模型 flag 直接出
    DryRun["--dry-run<br/>print_dry_run<br/>(workflows.py 静态 blueprint)"]
    Mermaid["--mermaid<br/>render_mermaid"]
    Agents["--agents<br/>print_agent_catalog"]
    CheckCfg["--check-config<br/>resolve_model_config"]
    MemStat["--memory-status<br/>ProjectMemoryStore.status()"]
    ChatDbg["--chat<br/>run_single_turn_sync<br/>(单 Agent 调试)"]

    %% 主入口：带 task 文本
    HasTask{{"task 文本非空？"}}
    RunProto["run_prototype()<br/>(run_workflow.py:157)"]

    Shell --> BatLogic --> PyEntry --> Argparse
    Argparse --> DryRun
    Argparse --> Mermaid
    Argparse --> Agents
    Argparse --> CheckCfg
    Argparse --> MemStat
    Argparse --> ChatDbg
    Argparse --> HasTask
    HasTask -->|是| RunProto
    HasTask -->|否| Help["argparse 打 help<br/>退出码 2"]

    %% run_prototype 内部
    subgraph PROTO["run_prototype 内部 8 步"]
        direction TB
        S1["1. print_selected_agents<br/>= module_router.infer_game_modules<br/>+ prototype_workflow.select_prototype_agents<br/>+ cap_selected_agents"]
        S2["2. ProjectMemoryStore.load_context<br/>(maf/memory/)"]
        S3["3. run_prototype_workflow_sync<br/>(模型阶段，烧 token)"]
        S4["4. build_codegen_plan_from_result<br/>从 agent 输出 JSON 提取 o3de_codegen_spec"]
        S5{"--codegen-mode<br/>= apply / ask / plan / off ?"}
        S5a["apply_codegen_plan<br/>写到 XXProject/Gem/<br/>UTF-8 + CRLF"]
        S6["wait_for_manual_build_if_needed<br/>(暂停等用户编译 Editor)"]
        S7{"--editor-mode<br/>= after-build / plan / off<br/>+ build_status == passed ?"}
        S7a["build_editor_action_plan_from_result<br/>= 解析 editor_action_spec<br/>+ MCPToolGateway.plan_call (dry-run)"]
        S8["build_game_feature_package<br/>(7 阶段聚合报告)"]
        S9[("memory_store.append_*<br/>project_memory.json<br/>agent_memory/*.md")]
        S10[/"输出 markdown 到 stdout<br/>或 --output 指定路径"/]
    end

    RunProto --> S1 --> S2 --> S3 --> S4 --> S5
    S5 -->|apply 或 ask=Y| S5a
    S5 -->|plan 或 ask=N| S6
    S5a --> S6
    S5 -->|off| S7
    S6 --> S7
    S7 -->|执行| S7a
    S7 -->|gated| S8
    S7a --> S8
    S8 --> S9 --> S10

    classDef storage fill:#fff8d6,stroke:#a07000;
    classDef decision fill:#fff,stroke:#c62828,stroke-width:2px;
    classDef sideflag fill:#e8f0fe,stroke:#1a73e8;
    class S9 storage
    class HasTask,Argparse,S5,S7,BatLogic decision
    class DryRun,Mermaid,Agents,CheckCfg,MemStat,ChatDbg sideflag
```

注：`PROTO` 子图里"烧 token"的只有第 3 步和它内部的 model agent 循环。1、2、4、5a、7a、8、9 都是本地纯 Python 计算 + 文件读写。

## 2. 启动前置：env 加载和模型选型

```mermaid
flowchart LR
    PyEntry["run_workflow.py main()"] --> Resolve["client_factory.resolve_model_config<br/>(client_factory.py:113)"]
    Resolve --> EnvLoad["env_loader.load_env_files<br/>(env_loader.py:75)"]

    EnvLoad --> CheckExplicit{"--env-file 指定？"}
    CheckExplicit -->|是| LoadExplicit[("加载 --env-file")]
    CheckExplicit -->|否| LoadDefault
    LoadExplicit --> LoadDefault

    subgraph DEFAULT["默认 3 路 .env，已存在的 env var 优先"]
        E1[("maf/code/.env")]
        E2[("maf/.env")]
        E3[("XXProject/.env")]
    end

    LoadDefault["按顺序读 3 个默认 .env<br/>override=False"] --> DEFAULT

    DEFAULT --> PickProvider{"DEEPSEEK_API_KEY<br/>是否存在？"}
    PickProvider -->|是| DS["provider=deepseek<br/>model=DEEPSEEK_MODEL or 'deepseek-chat'<br/>base_url=https://api.deepseek.com"]
    PickProvider -->|否| OAI{"OPENAI_API_KEY<br/>是否存在？"}
    OAI -->|是| OA["provider=openai<br/>model=OPENAI_CHAT_COMPLETION_MODEL<br/>or 'gpt-4o-mini'"]
    OAI -->|否| Raise["raise RuntimeError<br/>'No model API key found'"]

    DS --> CreateClient["create_chat_client<br/>= OpenAIChatCompletionClient<br/>(agent-framework-openai)"]
    OA --> CreateClient

    CreateClient --> AGFRoot{"AGENT_FRAMEWORK_ROOT 存在？"}
    AGFRoot -->|是| AddPath[/"sys.path.insert<br/>agent-framework/python/packages/{core,openai}"/]
    AGFRoot -->|否| ImportMaf["import agent_framework"]
    AddPath --> ImportMaf
    ImportMaf --> Done["返回 (client, ModelClientConfig)"]

    classDef storage fill:#fff8d6,stroke:#a07000;
    classDef decision fill:#fff,stroke:#c62828,stroke-width:2px;
    class E1,E2,E3 storage
    class CheckExplicit,PickProvider,OAI,AGFRoot decision
```

## 3. 动态 Agent 选择（不需要用户手指定 agent）

输入文本带"类魂"、"背包"等关键词时，会先推导出"动态游戏模块"，再把模块依赖的 agent 都拉进来。实测对 `"我要做一个第三人称类魂动作原型，玩家能探索小关卡、打怪和拾取道具"` 这一句的输出：13 个模块、28 个 agent 被调度（cap=32，调度=29 = 28 + 1 个最后的 Producer 总结）。

```mermaid
flowchart LR
    Task[/"原型任务文本<br/>e.g. 类魂 + 背包 + 关卡"/] --> Lower["lowercase + 中英文<br/>关键词扫"]

    Lower --> ModRouter["module_router.infer_game_modules<br/>(module_router.py:217)"]

    subgraph SEED["种子模块（无脑加）"]
        BASE["BASE_MODULE_IDS<br/>core_loop / stats_balance / level_world"]
    end

    subgraph KMOD["关键词触发的模块组"]
        KMOD1["类魂/soullike<br/>→ SOULLIKE_MODULE_IDS (11 个)"]
        KMOD2["背包/inventory → inventory_items + ui_hud"]
        KMOD3["武器/weapon → weapons + inventory_items"]
        KMOD4["技能/combat → combat_skills + feedback_audio_vfx"]
        KMOD5["敌人/enemy → enemy_ai + combat_skills"]
        KMOD6["剧情/quest → narrative_dialogue + quest_progress + ui_hud"]
        KMOD7["主角/avatar → avatar_character"]
        KMOD8["坐骑/mount → mounts"]
        KMOD9["关卡/map → level_world"]
        KMOD10["存档/save → save_persistence"]
    end

    ModRouter --> SEED
    ModRouter --> KMOD

    SEED --> DepClose["按 dependencies 拓扑闭包<br/>_add_module_with_dependencies"]
    KMOD --> DepClose

    DepClose --> ModList[("14 个 GameSystemModule 中选中的子集<br/>每个带 phase=M1..M4<br/>+ design_agents / code_agents / content_agents / qa_agents")]

    %% Agent 选择
    ModList --> AgentSel["select_prototype_agents<br/>(prototype_workflow.py:143)"]
    AgentSel --> Step1["1. CONTROL_FLOW (固定 5 个)<br/>Producer / GameDirector / TechnicalDirector<br/>/ CreativeDirector / BuildMaster"]
    AgentSel --> Step2["2. agents_for_modules<br/>从动态模块拉所有 design+code+content+qa agent"]
    AgentSel --> Step3{{"--depth = ?"}}
    Step3 -->|standard / full| Step4["3. STANDARD_ALWAYS 加 14 个<br/>常驻设计/工程/QA agent"]
    Step3 -->|compact| Step5["3'. KEYWORD_ROUTES<br/>(combat/AI/narrative/network ...)<br/>命中关键词才加"]
    Step3 -->|full| Step6["4. FULL_EXTRA 加 12 个<br/>(narrative / VFX / lighting / release / liveops...)"]

    Step1 --> Dedup
    Step4 --> Dedup
    Step5 --> Dedup
    Step6 --> Dedup
    Step2 --> Dedup["按出现顺序去重"]

    Dedup --> Cap["cap_selected_agents<br/>(prototype_workflow.py:167)"]
    Cap --> Budget{{"len(selected) ≤ max_agent_runs - 1 ?"}}
    Budget -->|是| Sched[/"selected: 全部进入调度<br/>skipped: ()"/]
    Budget -->|否| Trim[/"selected = selected[:budget]<br/>skipped = 其余"/]

    classDef storage fill:#fff8d6,stroke:#a07000;
    classDef decision fill:#fff,stroke:#c62828,stroke-width:2px;
    class ModList storage
    class Step3,Budget decision
```

## 4. 模型阶段：四段式 prompt 编排

每个 agent 的 prompt 都被注入：项目记忆块 + ask-depth 限制 + 执行预算 + 模块计划。模型只调用 `len(selected) + 1` 次（最后多一次给 Producer 做总结）。

```mermaid
flowchart TB
    Start["run_prototype_workflow_sync<br/>(prototype_workflow.py:697)"]
    Start --> Validate["validate_workflow_limits<br/>ask-depth ∈ {none/basic/deep}<br/>max_agent_runs ≥ 3"]
    Validate --> CreateClient["create_chat_client (DeepSeek 或 OpenAI)"]
    CreateClient --> LoadMem["memory_store.load_context(selected_agents)<br/>= 最近 4 轮 + 该 agent 历史尾部 3000 字符<br/>整体硬截 18000 字符"]
    LoadMem --> MakeAgents["为每个 selected agent 建一个 agent_framework.Agent<br/>注入 spec.instruction_block()"]

    MakeAgents --> Phase1
    subgraph Phase1["阶段 1: Producer 接单 (1 次模型调用)"]
        P1A["_intake_prompt<br/>= memory + ask-policy + execution-policy<br/>+ task + selected_agents + module_plan"]
        P1A --> P1B["agent.run(prompt)<br/>asyncio.wait_for, 默认 180s"]
        P1B --> P1C["AgentExecution(<br/>  ProducerAgent, 'intake', output)"]
    end

    Phase1 --> Phase2
    subgraph Phase2["阶段 2: 控制层路由 (≤4 次)"]
        P2["按 GameDirector / CreativeDirector<br/>/ TechnicalDirector / BuildMaster 顺序<br/>每个 agent 用 _agent_prompt 跑一次<br/>携带前面所有 execution 的 _compact_context"]
    end

    Phase2 --> Phase3
    subgraph Phase3["阶段 3: 专业 agent 执行 (N 次)"]
        P3A["遍历 selected 中非 CONTROL_FLOW 的 agent"]
        P3A --> P3Spec{"agent ∈ {GameplayProgrammer,<br/>EngineIntegration,<br/>EditorTools, Scripting} ?"}
        P3Spec -->|是| P3B["注入 _codegen_spec_prompt_block<br/>要求输出 o3de_codegen_spec JSON"]
        P3Spec -->|否| P3C["普通 _agent_prompt"]
        P3Spec2{"agent ∈ {LevelDesigner,<br/>EditorTools, EnvironmentArt,<br/>Lighting} ?"}
        P3A --> P3Spec2
        P3Spec2 -->|是| P3D["注入 _editor_action_spec_prompt_block<br/>要求输出 editor_action_spec JSON"]
        P3B --> P3E["agent.run(prompt) → AgentExecution(specialist-execution)"]
        P3C --> P3E
        P3D --> P3E
    end

    Phase3 --> Phase4
    subgraph Phase4["阶段 4: Producer 总结 (1 次)"]
        P4["_final_prompt<br/>携带 24000 字符上限的全部 context<br/>要求 12 项汇总<br/>包括保留所有 codegen_spec / editor_action_spec JSON"]
    end

    Phase4 --> Save{"use_memory && save_memory ?"}
    Save -->|是| MemAppend["memory_store.append_result<br/>写 project_memory.json<br/>+ 每个 agent 的 .md 追加"]
    Save -->|否| Result
    MemAppend --> Result[/"PrototypeWorkflowResult<br/>(task, selected_agents, selected_modules,<br/>executions, final_report,<br/>model_summary, ask_depth, max_agent_runs,<br/>skipped_agents)"/]

    classDef storage fill:#fff8d6,stroke:#a07000;
    classDef decision fill:#fff,stroke:#c62828,stroke-width:2px;
    class Result,MemAppend storage
    class Save,P3Spec,P3Spec2 decision
```

## 5. Spec 落地：从 agent 文字到项目文件

模型输出本身只是 markdown，但里面会嵌入两类 JSON spec。提取逻辑用一个手写的栈式 JSON 平衡解析器（容错 markdown fence 和散落 prose）。

```mermaid
flowchart TB
    Result[/"PrototypeWorkflowResult"/] --> Mode{"--codegen-mode ?"}
    Mode -->|off| SkipCG["跳过 codegen 阶段"]
    Mode -->|plan / ask / apply| BuildPlan["build_codegen_plan_from_result<br/>(o3de_codegen.py:64)"]

    BuildPlan --> Extract["逐 execution 跑 _extract_codegen_specs<br/>= _candidate_json_blocks (markdown fence + 平衡括号)<br/>+ _unwrap_codegen_spec"]

    Extract --> Merge["_merge_spec_into_plan<br/>合并多个 spec 进同一个 CodegenPlan"]

    Merge --> Validate["_validate_project_path<br/>(只允许 Gem/Include 或 Gem/Source)<br/>+ _placeholder_content_reason<br/>(拒绝 '...' / '完整代码见下方' 等)<br/>+ _validate_generated_include_paths<br/>(本地 #include 解析检查)"]

    Validate --> HasErr{"validation_errors 非空？"}
    HasErr -->|是| Block[/"CodegenPlan.has_validation_errors=True<br/>不会 apply<br/>报告 'C++ stage blocked'"/]
    HasErr -->|否| HasWork{"has_work ?<br/>(files / type_ids /<br/>cmake_entries / module_*)"}

    HasWork -->|否| Empty[/"validation_notes 说明<br/>'agents 没输出 spec，跳过'"/]

    HasWork -->|是| ApplyMode{"--codegen-mode ?"}
    ApplyMode -->|plan| PrintOnly[/"render_plan_markdown<br/>只打印不写盘"/]
    ApplyMode -->|ask| AskUser{"input(应用？ y/N)"}
    AskUser -->|y| Apply
    AskUser -->|N| PrintOnly
    ApplyMode -->|apply / --yes| Apply["apply_codegen_plan<br/>(o3de_codegen.py:153)"]

    subgraph FILES["写盘细节"]
        F1["遍历 files[] → 写到 XXProject/Gem/...<br/>UTF-8 + CRLF<br/>(已存在的文件进 skipped)"]
        F2[/"_ensure_type_ids → Gem/Include/XXProject/XXProjectTypeIds.h"/]
        F3[/"_ensure_cmake_entries → Gem/xxproject_files.cmake"/]
        F4[/"_ensure_module_registrations → Gem/Source/XXProjectModule.cpp"/]
    end

    Apply --> FILES
    FILES --> ApplyResult[/"CodegenApplyResult<br/>(applied, changed_files, skipped_files,<br/>validation_notes, report)"/]

    ApplyResult --> WriteMem["memory_store.append_codegen_result"]

    classDef storage fill:#fff8d6,stroke:#a07000;
    classDef decision fill:#fff,stroke:#c62828,stroke-width:2px;
    class Block,Empty,PrintOnly,ApplyResult,WriteMem,F2,F3,F4 storage
    class Mode,HasErr,HasWork,AskUser,ApplyMode decision
```

## 6. Build gate + Editor MCP 计划

```mermaid
flowchart TB
    Applied{"codegen_applied 且<br/>--editor-mode == after-build 且<br/>build_status != passed ?"}

    Applied -->|是| Pause["wait_for_manual_build_if_needed<br/>(run_workflow.py:113)"]
    Pause --> Prompt[/"打印:<br/>[BUILD 1/1] Codegen has been applied<br/>Manual build status [continue/failed/stop]:"/]
    Prompt --> Input{{"用户输入"}}
    Input -->|continue| Pass["build_status = 'passed'"]
    Input -->|failed / stop / EOF| KeepGate["build_status 不变<br/>仍然 != passed"]

    Applied -->|否| Skip["跳过手动 build 暂停"]

    Pass --> EditorMode{"editor_mode<br/>+ build_status"}
    Skip --> EditorMode
    KeepGate --> EditorMode

    EditorMode -->|off| EditorOff[/"打印 '[MCP 0/0] Editor MCP stage disabled.'"/]
    EditorMode -->|after-build && passed| AllowExec["editor_allowed = True"]
    EditorMode -->|plan| AllowExec
    EditorMode -->|after-build && != passed| GateBuild[/"打印 '[MCP 0/0] gated: waiting for Editor build'<br/>输出 fixed gate report"/]

    AllowExec --> BuildEditor["build_editor_action_plan_from_result<br/>(editor_action_spec.py:37)"]

    BuildEditor --> ExtractSpec["_extract_editor_action_specs<br/>(同款 _candidate_json_blocks 平衡解析)"]

    ExtractSpec --> ForEach{"对每条 action..."}
    ForEach --> Validate2["tool ∈ TOOLS_BY_NAME 内？<br/>arguments 是 dict？"]
    Validate2 -->|否| Skip2["进 validation_notes，跳过"]
    Validate2 -->|是| ForceDry["dry_run 强制为 True<br/>(即使 agent 写了 false)"]
    ForceDry --> Plan["MCPToolGateway.plan_call<br/>(mcp_tools.py:222)"]

    Plan --> Status{"approval × dry_run<br/>= ?"}
    Status -->|HUMAN_REQUIRED && !dry| NeedHuman["status='needs_human_approval'"]
    Status -->|DRY_RUN_FIRST && !dry| NeedDry["status='ready_after_dry_run_review'"]
    Status -->|DISABLED| Blocked["status='blocked'"]
    Status -->|其他| Planned["status='planned'"]

    NeedHuman --> AddPlan
    NeedDry --> AddPlan
    Blocked --> AddPlan
    Planned --> AddPlan["EditorActionPlan.tool_plans.append(ToolCallPlan)"]

    AddPlan --> Render[/"render_editor_action_plan_markdown<br/>+ memory_store.append_editor_action_plan"/]

    Render --> Pkg["build_game_feature_package<br/>(game_feature_package.py:40)<br/>= 7 阶段聚合:<br/>1.Design Intake / 2.Module Coverage<br/>3.C++ Slice / 4.CMake / 5.Build<br/>6.Editor MCP / 7.Approval"]

    Pkg --> Final[/"渲染 markdown<br/>--output 指定路径或 stdout<br/>+ memory_store.append_feature_package"/]

    classDef storage fill:#fff8d6,stroke:#a07000;
    classDef decision fill:#fff,stroke:#c62828,stroke-width:2px;
    class Render,Final storage
    class Applied,Input,EditorMode,Validate2,Status,ForEach decision
```

## 7. HTTP MCP transport（外部 Python 3.13 ↔ Editor Python 3.10）

上面第 6 节产出的 dry-run plan 当前不会自动 POST 给 Editor。要真正调到 Editor，需要外部用 `MCPHttpClientAdapter.post_plan` 或者用 PowerShell `Invoke-RestMethod` 直接打 `/mcp/tools/call`。

```mermaid
flowchart LR
    subgraph EXT["外部 Python 3.13 (maf_venv)"]
        direction TB
        EClient["MCPHttpClientAdapter<br/>(mcp_http_client.py)"]
        EClient --> ELoad["load_env_files()<br/>读 O3DE_MCP_HTTP_URL<br/>+ O3DE_MCP_HTTP_API_KEY"]
        ELoad --> EBuild["build_payload(EditorMCPPlan)<br/>JSON: operation_id / actor / tool /<br/>dry_run / arguments / risk / approval / notes"]
        EBuild --> EPost["urllib POST 30s<br/>http://127.0.0.1:8765/mcp/tools/call<br/>带可选 'Authorization: Bearer ...'"]
    end

    subgraph EDITOR["O3DE Editor.exe (Python 3.10)"]
        direction TB
        Boot["Editor 启动 → EditorPythonBindings<br/>扫 Editor/Scripts/bootstrap.py"]
        Boot --> Import["import xxproject_mcp.server"]
        Import --> Start["start_from_project(project_root)"]

        Start --> LoadCfg["_load_config<br/>读 maf/mcp/editor_mcp_config.json<br/>(enabled / host / port / base_path /<br/>api_key / allow_execute_without_approval)"]
        LoadCfg --> CreateSrv["_TickDrivenHTTPServer<br/>(socket timeout 0.25s)"]
        CreateSrv --> Pump{"PySide2.QtCore.QTimer<br/>20ms 可用？"}
        Pump -->|是| QtPump["Qt QTimer pump<br/>(首选)"]
        Pump -->|否| TickPump["TickBus pump<br/>(fallback)"]

        QtPump --> Tick["每 tick: select.select 非阻塞<br/>每次最多处理 4 条请求"]
        TickPump --> Tick

        Tick --> Handler["XXProjectMCPRequestHandler"]
        Handler --> Path{"HTTP path"}
        Path -->|GET /mcp/health| Health[/"返 200 ok JSON"/]
        Path -->|POST /mcp/tools/call| Auth{"Bearer token 校验"}
        Path -->|其他| NotFound[/"404"/]

        Auth -->|失败| Unauth[/"401"/]
        Auth -->|通过| Dispatch["dispatch_tool_call<br/>= TOOL_HANDLERS[tool]"]

        subgraph DISPATCH["18 个工具按字典路由"]
            direction TB
            R["6 read_tools<br/>(read_tools.py 真读 azlmbr/磁盘)"]
            E["4 entity_tools<br/>(entity_create/rename/<br/>component_add/component_set_property<br/>真接 azlmbr Editor API)"]
            L["5 level_tools<br/>(prefab_create/level_save<br/>真接，blockout/encounter/<br/>lighting 仍 dry-run)"]
            A["2 asset_tools<br/>(asset_import_plan/<br/>scriptcanvas_generate dry-run)"]
            M["1 material_tools<br/>(material_set_properties dry-run)"]
        end

        Dispatch --> DISPATCH

        DISPATCH --> Handles["_handles 句柄注册表<br/>(register_entity / resolve_entity /<br/>register_component / resolve_component)"]
        Handles --> Azlmbr["azlmbr.editor / azlmbr.entity /<br/>azlmbr.legacy.general / azlmbr.prefab<br/>+ AZ::Outcome 解包"]

        Azlmbr --> RespJSON["JSON 响应<br/>status: ok / dry_run_ok / executed /<br/>execute_failed / not_available / blocked"]
    end

    EPost -.HTTP 127.0.0.1:8765.-> Handler
    RespJSON -.HTTP 200 + JSON.-> EClient

    subgraph LOG["共享日志"]
        Logfile[("maf/mcp/editor_mcp_runtime.log<br/>UTF-8 + CRLF")]
    end

    Tick -.写一行.-> Logfile
    Boot -.写一行.-> Logfile
    Start -.写一行.-> Logfile

    classDef storage fill:#fff8d6,stroke:#a07000;
    classDef decision fill:#fff,stroke:#c62828,stroke-width:2px;
    class Logfile,Health,NotFound,Unauth,RespJSON storage
    class Pump,Path,Auth decision
```

## 8. Editor 内 18 个工具的当前状态

```mermaid
flowchart LR
    subgraph READ["read_tools.py（6 个，全部 wired）"]
        direction TB
        T1["o3de_project_read_manifest<br/>读 project.json"]
        T2["o3de_editor_get_state<br/>general.get_current_level_*"]
        T3["o3de_entity_list<br/>SearchBus + register_entity 入缓存"]
        T4["o3de_component_describe<br/>FindComponentTypeIdsByEntityType<br/>+ FindComponentTypeNames"]
        T5["o3de_asset_list<br/>walk Assets/"]
        T6["o3de_log_read<br/>4 类日志白名单 tail"]
    end

    subgraph WRITE_REAL["真改 Editor 的工具（6 个）"]
        direction TB
        W1["o3de_entity_create<br/>ToolsApplicationRequestBus<br/>CreateNewEntity / CreateNewEntityAtPosition<br/>+ SetName + 可选 AddComponentsOfType"]
        W2["o3de_entity_rename<br/>EditorEntityAPIBus SetName"]
        W3["o3de_component_add<br/>FindComponentTypeIdsByEntityType<br/>+ AddComponentsOfType"]
        W4["o3de_component_set_property<br/>SetComponentProperty<br/>(必要时先 GetComponentOfType)"]
        W5["o3de_prefab_create<br/>CreatePrefabInMemory 或<br/>CreatePrefabAndSaveToDisk<br/>save_asset=True 需 approved=True"]
        W6["o3de_level_save<br/>general.save_level()<br/>需 approved=True"]
    end

    subgraph DRY["保留 dry-run only（5 个）"]
        direction TB
        D1["o3de_level_blockout_generate<br/>WhiteBox/Mesh 组合，项目特定"]
        D2["o3de_encounter_place<br/>encounter prefab 项目特定"]
        D3["o3de_lighting_setup<br/>preset → component 映射<br/>依赖 Atom feature gem"]
        D4["o3de_asset_import_plan<br/>需 AssetProcessor 异步轮询"]
        D5["o3de_scriptcanvas_generate<br/>asset 文件格式生成"]
    end

    subgraph MAT["独立桥（1 个，dry-run）"]
        direction TB
        M1["o3de_material_set_properties<br/>EditorMCPBridge<br/>+ MaterialEditRequest<br/>真 Atom Material 写入 = not_implemented"]
    end

    subgraph ORCH["不在 Editor 端实现（4 个）"]
        direction TB
        O1["o3de_cpp_component_create<br/>已由外部 o3de_codegen.py 处理"]
        O2["o3de_gem_modify"]
        O3["o3de_build_run"]
        O4["o3de_project_config_modify"]
    end

    subgraph DIS["策略禁用（1 个）"]
        DZ["o3de_destructive_cleanup<br/>ApprovalMode.DISABLED"]
    end

    classDef wired fill:#dbf3d6,stroke:#2e7d32;
    classDef dryrun fill:#fff8d6,stroke:#a07000;
    classDef external fill:#e8e8e8,stroke:#666;
    classDef disabled fill:#ffd6d6,stroke:#c62828;
    class T1,T2,T3,T4,T5,T6,W1,W2,W3,W4,W5,W6 wired
    class D1,D2,D3,D4,D5,M1 dryrun
    class O1,O2,O3,O4 external
    class DZ disabled
```

## 9. 持久记忆（跨 run 状态）

```mermaid
flowchart TB
    Memory[("maf/memory/")]
    Memory --> ProjJSON[("project_memory.json<br/>UTF-8 + CRLF<br/>4 个 array 段:<br/>runs / codegen_runs /<br/>editor_action_plans / feature_packages")]
    Memory --> AgentDir[("agent_memory/<br/>每个 agent 一个 .md<br/>append-only<br/>当前 28 个文件")]

    subgraph LOAD["每次 run 启动时"]
        L1["read_data() → 取 runs[-4:]"]
        L2["对每个 selected agent，<br/>读 agent_memory/{name}.md 尾部 3000 字符"]
        L3["合并整体硬截 18000 字符"]
        L4[/"返 project_memory<br/>注入到所有 agent prompt"/]
    end

    subgraph WRITE["每次 run 结束时"]
        W1["append_result<br/>写本轮 run 到 runs[]<br/>+ 每个 agent 的 .md 追加"]
        W2["append_codegen_result<br/>(若启用了 codegen)"]
        W3["append_editor_action_plan<br/>(若产出了 plan)"]
        W4["append_feature_package<br/>(若启用了 package-mode)"]
    end

    Memory -. ProjectMemoryStore.load_context .-> LOAD
    WRITE -. ProjectMemoryStore.append_* .-> Memory

    classDef storage fill:#fff8d6,stroke:#a07000;
    class Memory,ProjJSON,AgentDir,L4 storage
```

## 10. 静态 Agent 交互图（来自 workflows.py blueprint，39 节点 / 85 边）

`run_maf.bat --mermaid` 输出的就是这张静态图。它和上面动态执行的 prototype workflow 是两件事：blueprint 描述"理论上 31 个 agent 谁该跟谁说话"，prototype workflow 是"本轮实际选哪几个 agent + 跑哪些 prompt"。下面给一个简化版（lane 折叠）方便对照：

```mermaid
flowchart LR
    Human([Human Creator]) --> Producer
    Producer --> GameDir[GameDirector]
    Producer --> CreativeDir[CreativeDirector]
    Producer --> TechDir[TechnicalDirector]
    Producer --> BuildMaster

    GameDir --> Designs[Design 7 agents]
    CreativeDir --> Content[Content 6 agents]
    TechDir --> Engineering[Engineering 8 agents]

    Designs --> DSP[(DesignSpecPackage)]
    DSP --> Engineering
    DSP --> Content
    Engineering --> IPP[(ImplementationPlanPackage)]
    Content --> CCP[(ContentChangePackage)]

    Engineering -.EBus 草案.-> Registry[(EBusContractRegistry)]
    Registry -.审核.-> EngInteg[EngineIntegrationAgent]
    Registry -.重大接口.-> TechDir
    EngInteg -.登记.-> Registry
    Registry --> IPP

    IPP --> MCP[/MCP Tool Layer/]
    CCP --> MCP
    MCP --> Editor[/O3DE Editor/]
    Editor --> Quality[Quality 5 agents]

    Quality -. feedback .-> Producer
    Quality -. feedback .-> GameDir
    Quality -. feedback .-> TechDir

    Quality --> Release[ReleaseAgent]
    Release --> BuildMaster
    BuildMaster --> HumanApproval([Human Approval])
    HumanApproval -. feedback .-> Producer
```

完整 31-agent 静态图请直接执行：

```bat
G:/AXX/O3DE/Projects/XXProject/maf/run_maf.bat --mermaid
```

## 11. 一次最小完整调用的实测命令序列

```bat
:: 0. 不烧 token 的状态摸底
G:\AXX\O3DE\Projects\XXProject\maf\run_maf.bat --check-config
G:\AXX\O3DE\Projects\XXProject\maf\run_maf.bat --memory-status
G:\AXX\O3DE\Projects\XXProject\maf\run_maf.bat --agents
G:\AXX\O3DE\Projects\XXProject\maf\run_maf.bat --dry-run

:: 1. 看一个原型任务会调多少 agent / 哪些动态模块（不烧 token）
G:\AXX\O3DE\Projects\XXProject\maf\run_maf.bat ^
    "我要做一个第三人称类魂动作原型，玩家能探索小关卡、打怪和拾取道具" ^
    --list-selected

:: 2. 跑一次完整 prototype 工作流（烧 token，约 29 次模型调用）
G:\AXX\O3DE\Projects\XXProject\maf\run_maf.bat ^
    "我要做一个第三人称类魂动作原型..." ^
    --depth standard ^
    --ask-depth basic ^
    --max-agent-runs 32 ^
    --codegen-mode ask ^
    --editor-mode after-build ^
    --output G:\AXX\O3DE\Projects\XXProject\maf\docs\last_run_report.md

:: 3. codegen apply 后系统会暂停，等用户在另一个终端编译 Editor
::    cmake --build <build-dir> --config profile --target Editor
::    完成后回到原终端输入 'continue'

:: 4. Editor 启动后用 PowerShell 验证 MCP 通路
::    Invoke-RestMethod http://127.0.0.1:8765/mcp/health
```

## 12. 关键参考文件

| 阶段 | 文件 |
|---|---|
| Shell 入口 | `maf/run_maf.bat` / `maf/run_maf.sh` |
| CLI argparse | `maf/code/run_workflow.py` |
| Env 加载 | `maf/code/xxproject_maf/env_loader.py` |
| 模型客户端 | `maf/code/xxproject_maf/client_factory.py` |
| Agent 名册 | `maf/code/xxproject_maf/agent_catalog.py` |
| 模块路由 | `maf/code/xxproject_maf/module_router.py` |
| Workflow 编排 | `maf/code/xxproject_maf/prototype_workflow.py` |
| 静态 blueprint | `maf/code/xxproject_maf/workflows.py` |
| Codegen | `maf/code/xxproject_maf/o3de_codegen.py` |
| Editor action spec | `maf/code/xxproject_maf/editor_action_spec.py` |
| Game feature package | `maf/code/xxproject_maf/game_feature_package.py` |
| MCP 工具谱 + Gateway | `maf/code/xxproject_maf/mcp_tools.py` |
| 材质桥 | `maf/code/xxproject_maf/editor_mcp_bridge.py` |
| HTTP 客户端 | `maf/code/xxproject_maf/mcp_http_client.py` |
| EBus 契约 | `maf/code/xxproject_maf/ebus_registry.py` |
| 记忆 | `maf/code/xxproject_maf/memory_store.py` |
| MCP 配置 | `maf/mcp/editor_mcp_config.json` |
| MCP 运行日志 | `maf/mcp/editor_mcp_runtime.log` |
| Editor bootstrap | `Editor/Scripts/bootstrap.py` |
| Editor MCP server | `Editor/Scripts/xxproject_mcp/server.py` |
| Editor 工具 handlers | `Editor/Scripts/xxproject_mcp/{read,entity,level,asset,material}_tools.py` |
| Session 句柄表 | `Editor/Scripts/xxproject_mcp/_handles.py` |
