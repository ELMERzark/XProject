## 2026-04-28T09:29:21.942257+00:00 / 我要做一个第三人称动作原型

### specialist-execution

好的，DevOpsAgent 已接收任务。这是项目的第一个任务，我将基于 ProducerAgent 的拆解框架和 GameDirector/CreativeDirector 的设计输入，来定义 DevOps 的构建、CI 和自动化验证方案。

### 1. 我理解的目标

为“第三人称动作原型”项目建立可靠的构建与持续集成（CI）基础，确保所有代码变更都能被快速、一致地验证。具体包括：
- **项目构建自动化**：配置 CMake 构建系统，确保 `XXProject` 项目（基于 O3DE 标准）能够顺利编译，包含所有必要的 Gem（如 GameState, PhysX, Audio）。
- **CI 流水线配置**：创建一套基础的 CI 配置（例如 `.github/workflows/` 或 `ci_config.yaml`），在每次提交后自动执行编译检查和简单的无头测试。
- **静态分析与规范检查**：集成代码格式化/静态分析工具（如 clang-format, clang-tidy），将编码规范检查纳入 CI。
- **性能基线**：配合 PerformanceAgent，设定一个初始的性能基线，用于监控后续变更对帧率、加载时间的影响。

### 2. 当前需求如何兼容已有系统

这是项目的首个任务，**项目持久记忆中无任何历史数据**。因此，当前需求不构成任何冲突。

为确保未来所有 DevOps 相关工作与游戏逻辑和创意方向无缝衔接，我需要建立一套和设计文档一致的命名、路径和契约规范。

- **兼容性宣言**：我的产出 `ci_config.yaml` 和 CMakeLists.txt 将遵循以下全局约定：
    - **命名规范**：CMake 目标（Target）和源文件路径必须与 GameDirector 和 CreativeDirector 的定义保持一致。
        - 项目名：`XXProject`
        - Gem 列表（示例）：`Gem::GameState`, `Gem::PhysX`, `Gem::Audio`
        - 核心组件库：`XXProject.Static` 用于编辑器/运行时逻辑，`XXProject.Tests` 用于测试代码。
    - **数据契约**：CI 流程会验证游戏数据文件的完整性（例如，确保所有在 `TechnicalDesign.md` 和 `SystemBusContract.md` 中声明的 `.scriptcanvas`, `.prefab`, `.assetinfo` 文件都存在且路径正确）。如果缺少文件，CI 将产生警告。
    - **EBus 契约**：CI 会包含一个静态分析步骤（例如使用 `O3DE Editor -ProjectTools` 模式），扫描 `BusContract.md` 中声明的 EBus 事件和参数，确认它们被正确地用于 C++/Lua 脚本中。这可以在编译阶段防止接口不匹配。
- **工具链假设**：
    - 构建平台：Windows (x64)。
    - 构建工具：CMake 3.22+，Visual Studio 2022。
    - O3DE 版本：O3DE Stable 23.10 (假设，后续由 TechnicalDirector 确认)。

### 3. 我的交付清单

我将在 `/project/setup/` 和 `/build/` 目录下产出 DevOps 相关文件，并在 CI 仓库中配置流水线。

**交付物 1：`/project/setup/ci_config.yaml` - 持续集成配置文件**

该文件将定义 CI 流水线的步骤（例如 GitHub Actions、Jenkins Pipeline 或 O3DE 原生 CI）。
- **步骤定义**：
    1.  **签出代码**：检出 `XXProject` 仓库。
    2.  **设置 O3DE 引擎**：下载或引用 O3DE 引擎路径（作为环境变量 `O3DE_ENGINE_PATH`）。
    3.  **注册项目**：使用 `o3de register -pp <project_path>` 命令将项目注册到引擎。
    4.  **配置 CMake**：运行 `cmake -B build/windows -S . -G "Visual Studio 17 2022" -DLY_DISABLE_TEST_MODULES=OFF` (启用测试模块)。
    5.  **构建 (Build)**：运行 `cmake --build build/windows --target XXProject.Tests XXProject.GameLauncher --config profile`。 (构建测试运行器和游戏启动器)
    6.  **运行单元测试**：运行 `build/windows/bin/profile/XXProject.Tests.exe` (假设我们有用 Google Test 或 Catch2 编写的 C++ 单元测试)。
    7.  **运行无头自动化测试**：启动 `build/windows/bin/profile/XXProject.GameLauncher.exe -NullRenderer -RunAutomationTests`。这将执行由 AutomationTestAgent 生成的 `.scriptcanvas` 自动化测试。
    8.  **静态分析 (Static Analysis)**：运行 `clang-tidy` 检查代码是否符合规范。失败则阻断 PR 合并。
    9.  **性能基线比对**：运行 `build/windows/bin/profile/XXProject.GameLauncher.exe -NullRenderer -LoadLevel "Levels/Prototype" -Benchmark"`。将结果与 `/report/PerformanceBaseline.md` 中存储的基线进行比对。如果新构建超过阈值（例如帧率下降 10%），则告警。

**交付物 2：`/build/CMakeLists.txt` 优化**

在现有 `CMakeLists.txt` 基础上进行修改，确保：
- 添加 `XXProject.Tests` 目标（基于 `GOOGLETEST`）。
- 添加 `XXProject.Benchmarks` 目标（基于 `BENCHMARK`）。
- 配置必要的包含路径和链接库，确保游戏可以正确引用引擎 Gem。
- 添加 `install()` 指令，用于将构建产物打包为可发布的 ZIP 或安装包（供 QA 提取）。

### 4. 依赖哪些其他 Agent 或 O3DE/MCP 能力

- **依赖关系**：
    - **TechnicalDirectorAgent**: 我需要其 `TechnicalDesign.md` 来确认：
        - **O3DE 引擎版本** (例如 O3DE 23.10 还是 develop)。
        - **项目结构** (Gem 列表、核心组件的 CMake 目标名称)。
        - **测试框架** (使用 Google Test, Catch2, 还是 O3DE 原生 `AzTestRunner`)。
        - **Benchmark 工具**。
    - **GameplayProgrammerAgent**: 我需要知道 C++ 组件的编译依赖 (如 `AzCore`, `PhysX`, `LmbrCentral`) 来配置 CMake 的 `find_package` 和 `target_link_libraries`。
    - **AutomationTestAgent**: 我需要其生成的自动化测试 `.scriptcanvas` 文件的路径和预期输出，以便在 CI 中调用 `-RunAutomationTests`。
    - **QAAgent**: 我需要其产出的 `QA_TestPlan.md` 来了解哪些功能需要手动/自动化验证，从而决定 CI 中哪些测试是阻塞性的。
    - **PerformanceAgent**: 我需要其产出的 `PerformanceBaseline.md` 来设置 CI 中的基准告警阈值。

- **O3DE/MCP 能力**：
    - **高风险的 MCP 操作 (需审批)**：
        - **Action**: **创建并配置 CI 仓库** (例如在 GitHub/GitLab 上创建仓库，设置 Webhook，上传 `ci_config.yaml`。)
        - **Dry-run**: 我可以先本地生成 `ci_config.yaml` 和修改后的 `CMakeLists.txt`。MCP 操作用于将此文件部署到 CI 服务器并首次运行。
    - **低风险/不需要 MCP 的操作**：
        - 纯文本文件的创建和修改（`.yaml`, `.txt`, `.py`）。这些可以在本地或通过代码审查完成。

### 5. 风险、验证方式、下一步执行建议

- **风险分析**：
    - **风险1 (高)**: CI 中运行无头游戏启动器时，O3DE 可能会由于缺少图形驱动、空渲染器配置错误或 LUA 脚本错误而崩溃。
        - **缓解措施**: 确保 `-NullRenderer` 参数正确，并在 CI agent 上安装 Visual Studio 运行时。CI 脚本应包含 `Try/Catch` 逻辑，捕获崩溃并输出错误日志。
    - **风险2 (中)**: 自动化 `.scriptcanvas` 测试可能因为场景加载时序问题而失败（例如，在场景完全加载前尝试查找角色）。
        - **缓解措施**: 要求 AutomationTestAgent 在脚本中使用 `WaitForEntity()` 或 `GameEntityContextBus::OnGameEntityContextActivated` 事件来确保场景就绪。
    - **风险3 (低)**: CI 构建时间过长，阻塞开发流程。
        - **缓解措施**: 启用 CMake 的 `ccache` 或 `sccache` 进行增量编译。仅在有代码变更时触发构建（通过 Webhook 过滤）。

- **验证方式**：
    - **手动验证 (M1)**：由 DevOpsAgent 在本地执行 `cmake --build`，确认项目可以编译通过。然后通过 MCP 在 CI 环境中触发一次完整的流水线运行，观察是否成功。
    - **自动验证 (M2/M3)**：CI 流水线本身将作为验证。每次 PR 提交，CI 都需要通过绿色状态（成功编译 + 测试通过）。如果失败，PR 将被自动阻塞。

- **下一步执行建议**：
    1.  **立即行动**：等待 **TechnicalDirectorAgent** 产出 `TechnicalDesign.md` 和 **GameplayProgrammerAgent** 的代码结构确定后，立即开始修改 `/build/CMakeLists.txt` 并编写 `ci_config.yaml`。
    2.  **并行工作**：在等待设计文档的同时，可以开始研究 O3DE 的测试框架（`AzTestRunner`）和自动化测试 API (`AutoGen/TestFramework`)，为后续编写测试用例做准备。
    3.  **MCP 预备**：标记一个 **dry-run** 的 MCP 操作：*"在 GitHub Actions 仓库中创建 `XXProject.CI` workflow，并上传 `ci_config.yaml`"*。等待 ProducerAgent 或负责人批准后执行。
    4.  **不需要 MCP**：修改 `CMakeLists.txt` 和创建本地脚本文档不需要 MCP，可以直接在 IDE 或文本编辑器中完成。

### 6. 询问（如果需要）

根据询问深度限制（basic, 最多3个阻塞问题），我需要确认以下事项以确保我的 CI 配置能够正确执行。这些是真正阻塞执行的。

1.  **确认Q1 (阻塞级): 用于验证的 O3DE 引擎版本和构建工具链？**
    *   *保守假设*：假设使用 O3DE 23.10.0 正式版和 Visual Studio 2022 (v143) 工具链进行构建。
    *   *需要人工确认*：是否可以确认引擎版本和构建环境？如果不是，请指定，否则我按保守假设配置流水线。

2.  **确认Q2 (阻塞级): 自动化测试的运行方式？**
    *   *保守假设*：假设使用 O3DE 的 `AzTestRunner` 来运行 C++ 单元测试（`XXProject.Tests`），并使用 `-RunAutomationTests` 参数来驱动 `.scriptcanvas` 自动化测试。
    *   *需要人工确认*：自动化测试是否需要独立的启动器进程？例如，是否需要先启动编辑器，然后再通过 `RemoteConsole` 或 `Test Framework CLI` 来执行？如果是，请提供启动参数或脚本模板。

3.  **确认Q3 (阻塞级): CI 的制品和发布目标？**
    *   *保守假设*：假设 CI 构建的最终制品是一个包含资源包 `.pak` 文件和游戏启动器 `.exe` 的 ZIP 压缩包，用于 QA 手动提取和测试。
    *   *需要人工确认*：制品是否需要被打包成适用于特定平台（如 Windows, Android）的安装程序（MSI/APK）？是否需要上传到特定的存储桶（如 S3、Artifactory）？如果不需要，则按保守假设输出一个 `.zip` 包到 CI 服务器本地。
