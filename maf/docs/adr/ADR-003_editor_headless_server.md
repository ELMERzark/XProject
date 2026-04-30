# ADR-003: O3DE Editor 自动化用 headless `--server` 模式启动

- **状态**: Accepted
- **日期**: 2026-04-30
- **决策者**: 用户

## 上下文

V2 闭环 verifier 需要自动启动 O3DE Editor 验证组件能 reflect、能挂 entity、
不崩。Editor 在 Windows 上以 GUI 模式启动需要图形上下文、可能弹窗、关闭还要
处理保存对话框。在 CI / 自动循环里这些都是阻塞或不稳定源。

## 决策

EditorBootVerifier 启动 Editor **优先用 headless `--server` 模式**：

```
<MAF_PROJECT_ROOT>\build\windows\bin\profile\Editor.exe ^
    --regset="/Amazon/AzCore/Bootstrap/sys_game_folder=XXProject" ^
    --rhi=null ^
    --autoexec_ide=0 ^
    --server ^
    --runpython=<verify_script>
```

只用于 verify；如果将来某个 verify 项必须有真实图形输出（例如 screenshot 看
材质），再单独走有 GUI 启动路径，作为例外。

## 备选方案

- **方案 A** (被否): GUI 模式启动 + 自动 esc 关弹窗。否决：太脆，UI 自动化是噩梦。
- **方案 B** (被否): 完全不启动 Editor，只靠编译期检查。否决：reflect / EBus 注册
  是运行时行为，编译过不代表 Editor 能挂上。
- **方案 C** (采纳): headless `--server` 走默认路径，必要时单独例外。

## 后果

### 正向

- 启动稳定、无 GUI 干扰。
- 适合在自动循环里反复跑。

### 负向

- 部分 GUI 相关 reflect（Edit Context UI handler 真实展示）无法验证，需要 LLM
  截图 verifier 或人审兜底（见 `V2_overview.md` Verify 分层清单 #8、#16）。
- `--server` 模式的 sandbox 行为跟正常 Editor 略有差异，少数 bug 可能漏。

### 不可逆程度

- 容易回退 / 切到 GUI 模式只需改 `start_editor` 工具的默认参数。

## 验证

- `start_editor(headless_server=True)` 在干净项目上能 60s 内启动 + 看到
  `"Engine initialized"` 日志。
- 启动后由工具主动 kill 进程，留 PID 给 audit。

## 相关 ADR

- 无
