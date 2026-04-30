# ADR-002: 引擎 / 项目 / 虚拟环境 路径边界

- **状态**: Accepted
- **日期**: 2026-04-30
- **决策者**: 用户

## 上下文

V2 工作流要调 cmake build / start_editor / 读 Gem 源码等大量本地路径相关操作。
路径如果散落在各工具实现里，更改环境时要全工程改一遍；同时 maf_venv 选错会
撞上系统 Python 缺包导致莫名其妙的失败。

## 决策

**三条硬路径**集中常量化，由 `run_maf.env`（环境变量）覆盖，工具层只读这些常量：

| 名字              | 默认路径                                         | 含义                |
|-------------------|--------------------------------------------------|---------------------|
| `MAF_ENGINE_ROOT` | `g:\AXX\O3DE\o3de`                               | O3DE 引擎根         |
| `MAF_PROJECT_ROOT`| `g:\AXX\O3DE\Projects\XXProject`                 | 当前项目根          |
| `MAF_VENV_DIR`    | `g:\AXX\O3DE\Projects\XXProject\maf_venv`        | Python 虚拟环境     |

衍生的常量（不可被 env 覆盖，由前三者推导）：

- `MAF_BUILD_DIR` = `<MAF_PROJECT_ROOT>\build\windows`
- `MAF_GEM_ROOT` = `<MAF_PROJECT_ROOT>\Gem`
- `MAF_MAF_ROOT` = `<MAF_PROJECT_ROOT>\maf`
- `MAF_PYTHON` = `<MAF_VENV_DIR>\Scripts\python.exe`

## 备选方案

- **方案 A** (被否): 路径全部硬编码在工具里。否决：搬机器 / 切项目都要全改。
- **方案 B** (被否): 通过 CLI 参数每次传入。否决：太啰嗦，工具调用层全部要透传。
- **方案 C** (采纳): env 集中 + 启动器探测 + 工具层只读常量模块。

## 后果

### 正向

- 切环境改一份 `run_maf.env`。
- 工具不直接 import 路径字面量，可单测时 mock。

### 负向

- 启动器要做存在性探测，路径错给清晰报错（不能 fallback 到系统 python）。

## 验证

- `run_maf.bat` 启动时若 `MAF_PYTHON` 不存在 → 直接 exit code 1 + 友好错误。
- 工具单测断言：`tools.paths.python_exe` 等于 `MAF_VENV_DIR\Scripts\python.exe`。

## 相关 ADR

- 无（基础约束）
