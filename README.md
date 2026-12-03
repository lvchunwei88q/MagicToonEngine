# MagicToonEngine

[简体中文](README.md) | [English](README.en.md)

MagicToonEngine 是一个基于 C++ 的卡通渲染验证引擎，主要用于渲染效果原型开发与可视化验证。项目采用 CMake 组织模块；使用仓库根目录的 `RunMagicBuilder.bat`（Windows）或 `RunMagicBuilder.sh`（Linux）进行环境检测和构建，也可以手动使用 Visual Studio / MSBuild 生成项目。

支持 Windows 10/11 x64（MSVC）和 Linux（GCC）构建。macOS、Android、iOS 等平台当前不受支持。

## 环境要求

| 组件 | 要求 | 说明 |
| --- | --- | --- |
| 操作系统 | Windows 10/11 x64 或 Linux | Windows 使用 MSVC；Linux 使用 GCC |
| C++ 编译器 | Windows：MSVC 19.30+；Linux：GCC 12.1+ | MagicBuilder 会检查平台、编译器版本及 Windows 目标架构 |
| Visual Studio | 2022 或 2026（Windows） | 需安装“使用 C++ 的桌面开发”工作负载和 Windows SDK，提供 MSVC 编译器 |
| CMake | 3.20 或更高 | 由根目录 `CMakeLists.txt` 控制最低版本 |
| Git | 可用版本 | 用于获取源码 |
| Git LFS | 必需 | 用于下载 `Engine/ThirdParty` 中的大文件 |
| Ninja | 必需，不可选 | Python 版 MagicBuilder 的必需构建依赖；必须可从 `PATH` 调用 |
| Python | 3.12 或更高 | 构建辅助脚本（构建环境检测、构建流程自动化）使用 Python 实现；需可通过 `py -3` 或 `python` 调用，推荐 64 位 |

> Ninja 是 Python 版 MagicBuilder 的硬性前置条件，不安装或未加入 `PATH` 时环境检测会失败。Windows 下还需确保 `cl` 与对应的 MSVC 环境变量可用；Linux 下需确保 GCC 的 `g++` 可从 `PATH` 调用。

> Python 3.12 及以上用于运行仓库的构建辅助脚本（环境检测与构建流程自动化）。可用 `py -3 --version` 或 `python --version` 确认当前版本；若只有 3.11 或更低版本，请先升级。

## 构建环境检测

环境检测流水线检查 Python、Git、Git LFS、CMake、Ninja 与编译器。环境检测始终执行；默认只检测，不构建或运行测试：

```powershell
.\RunMagicBuilder.bat
```

使用 `--print-envcheck-json` 可输出供 CI 或脚本消费的 JSON；`--no-color` 可禁用 ANSI 颜色。

Linux 使用启动脚本直接运行：

```bash
bash RunMagicBuilder.sh
```

## 获取源码

先安装 Git LFS 并初始化：

```powershell
git lfs install
git clone https://github.com/lvchunwei88q/MagicToonEngine.git
cd MagicToonEngine
```

如果仓库已存在，则可以在项目目录中执行：

```powershell
git lfs pull
```

或者直接使用仓库自带脚本更新：

```powershell
.\Update.bat
```

> `ThirdParty` 目录中包含项目依赖的第三方库和资源；若未安装 Git LFS，可能无法正确获取这些文件。

## 构建

在仓库根目录执行以下命令，启动器会准备 Windows x64 MSVC 环境并运行 MagicBuilder：

```powershell
.\RunMagicBuilder.bat --build
```

使用 `--build` 构建完整项目，使用 `--test` 运行已有构建中的测试程序：

```powershell
.\RunMagicBuilder.bat --build
.\RunMagicBuilder.bat --test
.\RunMagicBuilder.bat --build --test
.\RunMagicBuilder.bat --build --config Release --jobs 8
```

MagicBuilder 使用 Ninja，在对应的 `out\Ninja_Debug` 或 `out\Ninja_Release` 目录中配置和构建，并将产物输出到对应的 `Binary` 目录。它会生成 `compile_commands.json`，并复制到 `out\compile_commands.json` 供 clangd 等 IDE 工具使用；每次运行都会用当前配置更新该文件。需要完全重新构建时，可删除对应的 Ninja 构建目录。

Windows 构建阶段会探测当前控制台代码页，并让 CMake 配置与 Ninja 构建在同一代码页下执行。MSVC/Ninja 的头文件依赖跟踪要求 CMake 记录的依赖前缀与 `cl` 输出的编码一致；如果代码页不一致，Ninja 可能无法识别头文件依赖，导致修改头文件后未触发重新编译。

`MagicCodegenTool` 使用 CMake 在运行前从当前构建目录生成的编译数据库副本 `out\engine_codegen_generate\engine_generate_info\engine_compile_commands.buildmeta` 解析头文件；工具根据 `--generate-dir` 和 `MagicConfig.h` 中定义的文件名定位该副本，不会读取供 IDE 使用的 `out\compile_commands.json`。此解析数据库由 CMake 的 Ninja/Makefile 生成器提供。解析结果还包括每个含 `MCLASS(...)` 的目标头文件对应的 `.ast` 语法树，以及记录类、函数、访问级别和 `MMEMBER(...)` 成员变量的 `engine_class_info.log`。遇到 Clang 或标记解析错误时，MagicCodegenTool 会继续检查其他独立头文件/类，汇总诊断后再停止依赖该阶段结果的后续阶段；写生成头文件时也会尝试其他文件，并汇总所有写入错误。

### 使用 MagicBuilder 构建

MagicBuilder 始终先检测环境；未指定阶段时只检测。构建和测试通过参数选择：

```powershell
.\RunMagicBuilder.bat                          # 只检测环境
.\RunMagicBuilder.bat --build                  # 检测后构建完整项目
.\RunMagicBuilder.bat --test                   # 检测后运行已有测试程序
.\RunMagicBuilder.bat --build --test           # 构建完整项目后运行测试
.\RunMagicBuilder.bat --build --configure-only # 只配置，不编译
.\RunMagicBuilder.bat --build --jobs 8         # 指定并行任务数
.\RunMagicBuilder.bat --build --dry-run        # 只打印构建命令
```

环境检测未通过时流水线会停止，构建和测试都不会执行。配置/构建时，CMake 会在所选构建目录生成 `magicbuilder_test_executables_<Config>.txt`，其中逐行列出该配置下的测试程序路径。`--test` 只读取该清单并逐个运行现有程序，不会调用 CMake；首次运行或源码更新后，先运行 `--build`（或 `--build --test`）。每项测试最多运行 20 秒，并捕获、显示标准输出和错误输出；失败或超时不会阻止后续测试，但最终会返回失败状态。`--print-envcheck-json` 只输出 JSON，不进入构建或测试。Windows 使用 `RunMagicBuilder.bat` 自动准备 x64 MSVC 环境；Linux 使用 `RunMagicBuilder.sh`。

Linux 上使用 GCC，无需 MSVC 环境：

```bash
bash RunMagicBuilder.sh                         # 只检测环境
bash RunMagicBuilder.sh --build                 # 检测后构建完整项目
bash RunMagicBuilder.sh --test                  # 检测后运行已有测试程序
bash RunMagicBuilder.sh --build --test          # 构建完整项目后运行测试
bash RunMagicBuilder.sh --build --config Release --jobs 8
```

Linux 与 Windows 使用同一组 MagicBuilder 参数；`--print-envcheck-json` 和 `--no-color` 等环境检测参数也可直接传入启动脚本。

Windows 下构建阶段会探测当前控制台代码页（探测失败时回退到系统 ANSI 代码页），并让 CMake 配置与 Ninja 构建在同一代码页下执行，避免 MSVC 依赖前缀的编码不一致导致头文件依赖失效。

也可以手动使用 CMake 配置 Visual Studio 构建，例如：

```powershell
cmake -S . -B out\VS_Debug -G "Visual Studio 17 2022" -A x64
cmake --build out\VS_Debug --config Debug
```

## 构建产物

构建完成后，可执行文件和运行时 DLL 会输出到：

```text
Binary\Debug\
Binary\Release\
```

其中：
- `Binary\Debug\`：调试版本产物
- `Binary\Release\`：发布版本产物

## 项目结构

```text
Engine/                  # 核心引擎、运行时和编辑器模块
Engine/ThirdParty/       # 第三方依赖（如 Lua、IMGUI、SPIRV-Cross 等）
Binary/                  # 构建输出目录
out/                     # CMake 生成目录
CMakeLists.txt           # 顶层 CMake 项目入口
RunMagicBuilder.bat      # Windows 环境检测与构建入口
RunMagicBuilder.sh       # Linux 环境检测与构建入口
Update.bat               # 更新源码和 LFS 依赖
```

## 第三方库说明

项目依赖的第三方组件主要用于渲染、脚本、序列化和工具链支持，简要说明如下：

| 库名 | 用途 | 说明 |
| --- | --- | --- |
| `DirectXShaderCompiler` | 着色器编译 | 用于将 HLSL / DirectX 着色器编译为可执行的 DXIL / SPIR-V 等格式。 |
| `IMGUI` | 调试界面 | 提供轻量级即时 UI，常用于编辑器、调试窗口和工具面板。 |
| `Lua` | 脚本能力 | 允许项目通过脚本扩展逻辑、配置和数据驱动行为。 |
| `SPIRV-Cross` | 着色器跨平台转换 | 用于将 SPIR-V 中间代码转换为其他图形 API 可用的格式。 |
| `WICTextureLoader` | 图片加载 | 用于在 Windows 上加载常见图片格式，例如 PNG、JPG 等纹理资源。 |
| `cereal` | 数据序列化 | 提供 C++ 对象的序列化 / 反序列化能力，便于资源和配置保存。 |
| `cmdline` | 命令行参数解析 | 用于解析工具命令行参数，便于启动和调试场景。 |
| `magic_enum` | 枚举反射 | 提供 C++ 枚举到字符串的转换与反射能力，便于调试和工具链。 |
| `nlohmann` | JSON 处理 | 用于读取和写入 JSON 配置文件和运行时数据。 |
| `ufbx` | 3D 模型加载 | 用于导入和处理 FBX 等 3D 模型资源。 |

## 说明

本项目支持 Windows/MSVC 与 Linux/GCC 本地开发和调试，适合在可视化评估、渲染效果验证和引擎原型开发场景中使用。Windows 用户可生成 Visual Studio 解决方案，再从 `out\VS` 处打开项目。