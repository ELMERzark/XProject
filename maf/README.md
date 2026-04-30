# MAF V2 — XXProject 多 agent 闭环工作流

> 当前实施状态：**Phase α**（工具基础设施 + memory + CLI 骨架）。
> `maf run "<需求>"` 闭环主循环还未实现，等 Phase γ。

## TL;DR

```bat
cd g:\AXX\O3DE\Projects\XXProject\maf
run_maf.bat status              :: 看当前状态
run_maf.bat add "<需求文本>"    :: 加 feature 进队列
run_maf.bat gate list           :: 看待 human gate
```

## 设计目标

V2 把 V1 的"31 agent 平铺接力 + 一次性 spec apply"改成：

- **5 层 agent 架构** (L0 ProjectDirector → L4 Verifier，递归调度)
- **工具用** (agent 自己 read/write/grep/build/test/start_editor)
- **闭环 verify** (确定性 / LLM / 人审三层裁决)
- **每 task 自动 commit** (本地，永不 push — `ADR-001`)
- **统一编码** (UTF-8 无 BOM + CRLF — `ADR-008`)

完整设计见 [docs/architecture/V2_overview.md](docs/architecture/V2_overview.md)。

## 顶部硬约束（任何实施都必须遵守）

1. **`ADR-001`** 全流程禁止 `git push`。所有 commit 仅本地。
2. **`ADR-008`** 所有落地文件 UTF-8 无 BOM + CRLF；写盘走 `tools/files.py::write_file`。
3. **`ADR-002`** 引擎 / 项目 / venv 路径由 `run_maf.env` 三个 env 变量集中控制。

## 目录布局

```
maf/
├── KEY.txt                    # API key
├── README.md                  # 本文件
├── run_maf.bat / .sh          # 启动器
├── run_maf.env.example        # env 模板
├── code/
│   ├── xxproject_maf/         # 工作流主包 (cli, tools, memory, supervisors, verifiers)
│   ├── prompts/               # L3 specialist 人格 prompt 库
│   └── tests/                 # 单测
├── docs/
│   ├── architecture/          # V2 总览 / 工具栈 / verify 分层
│   ├── adr/                   # 8 份决策记录
│   └── runbook/               # CLI 手册 / 故障排查
├── memory/                    # 项目状态机 (project_state.json + agent_traces/)
├── design/                    # AI 产出的"游戏设计"文档
├── reports/                   # verify run / build / human gate 快照
└── mcp/                       # MCP server bridge (按需启用)
```

## Phase 实施分期

| Phase | 内容 | 状态 |
|---|---|---|
| α | 工具基础设施 + memory v2 + CLI 骨架 | **当前** |
| β | 5 个 Verifier agent；只观察记录，不接管控制流 | 待开 |
| γ | 5 层 Supervisor + 闭环主循环替换控制流 | 待开 |
| δ | HumanGate 完整交互 + `maf add` 增量需求流 | 待开 |

## 文档入口

- 想跑命令？→ [docs/runbook/quick_start.md](docs/runbook/quick_start.md)
- 想看架构？→ [docs/architecture/V2_overview.md](docs/architecture/V2_overview.md)
- 想看决策？→ [docs/adr/](docs/adr/)
