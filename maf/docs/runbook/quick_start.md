# MAF V2 快速上手

> 当前状态：Phase α 已交付（工具基础设施 + memory + CLI）。
> `maf run "<需求>"` 还未实现，等 Phase γ。

## 0. 前置检查

```bat
:: 必备路径都在吗？
dir g:\AXX\O3DE\o3de
dir g:\AXX\O3DE\Projects\XXProject
dir g:\AXX\O3DE\Projects\XXProject\maf_venv\Scripts\python.exe
type g:\AXX\O3DE\Projects\XXProject\maf\KEY.txt
```

如有任一不存在，参考 `docs/adr/ADR-002_engine_paths.md` 调整或重建。

## 1. 启动器

所有命令通过 `run_maf.bat`（Windows）或 `run_maf.sh`（Linux/macOS）转发。

```bat
cd g:\AXX\O3DE\Projects\XXProject\maf
run_maf.bat status
```

启动器会：
1. 读 `run_maf.env`（如有；否则用默认路径）
2. 探测 `maf_venv\Scripts\python.exe` 必须存在，否则报错退出
3. 调 `python -m xxproject_maf.cli.main <子命令> ...`

## 2. 子命令清单（动词 + 名词风格）

### 项目状态

```
maf status
    输出 features / tasks / open issues / pending gates 概览
```

### Feature 队列管理

```
maf add "<需求文本>"
    把需求 append 进 feature 队列；下次 `maf run` 自动接

maf feature list
    列所有 features

maf task list [--feature <id>] [--state <state>]
    列 tasks，可按 feature / state 过滤
```

### Human Gate

```
maf gate list
    列所有 pending human gate

maf gate show <gate_id>
    显示 question + evidence + 答复区域

maf gate answer <gate_id> "<回答>"
    通过 CLI 直接答复

maf gate sync [<gate_id> | --all]
    用户编辑了 maf/reports/human_gate/<id>.md 之后回写 memory
```

### 工具直调（debug / 手动）

```
maf tool build [--target Editor]
maf tool test [--filter <pattern>]
maf tool editor-boot
maf tool grep "<pattern>" [--glob <pattern>]
maf tool commit [--task <id>] -m "<message>" <files>...
```

### 占位 (Phase γ 实现)

```
maf run "<需求>"     -> 当前报错: not implemented in Phase α
```

## 3. 第一次跑

α 期间最实用的两条：

```bat
:: 1) 看一下当前空白状态
run_maf.bat status

:: 2) 喂一条需求进队列（不会立刻开始做，等 maf run 实现）
run_maf.bat add "做一个第三人称 soulslike 单机原型，cube 主角"

:: 3) 再看一下，应该看到一条 feature 在 pending
run_maf.bat status
```

## 4. 故障排查

| 现象 | 排查 |
|---|---|
| `MAF python not found: ...` | 检查 `maf_venv\Scripts\python.exe` 是否存在；或在 `run_maf.env` 里设 `MAF_PYTHON=...` |
| `maf run` 报 not implemented | 正常，Phase γ 还没做 |
| `project_state.json` 损坏 | 直接删 `maf/memory/project_state.json`；下次启动重建空状态 |
| 文件编码异常 (BOM / 裸 LF) | 跑 `python -m xxproject_maf.tools.verify_encoding` 找出 + 修 |
| `git push` 报错 | 工具层不暴露，[ADR-001] 禁止；如需推送由人手动 `git push` |

## 5. 相关文档

- `docs/architecture/V2_overview.md` — 整体架构
- `docs/adr/ADR-*.md` — 关键决策记录
- `README.md` — 项目根入口
