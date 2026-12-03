# MagicToonEngine 代码缺陷审查报告

本目录是对 MagicToonEngine 现有源代码做静态审查后产出的缺陷记录，按严重程度分级，每条缺陷都给出**文件:行号**、触发条件、影响和修复建议。

## 文档索引

| 文件 | 内容 |
| --- | --- |
| [01-缺陷总览.md](01-缺陷总览.md) | 全部缺陷清单表格（按等级分组），可作为修复排期清单 |
| [02-P0-严重缺陷.md](02-P0-严重缺陷.md) | 第十轮历史快照：严重缺陷 1 条 |
| [03-P1-高危缺陷.md](03-P1-高危缺陷.md) | 第十轮历史快照：高危缺陷 15 条 |
| [04-P2-中等缺陷.md](04-P2-中等缺陷.md) | 第十轮历史快照 42 条；P2-47、P2-49 已修复并移出活动清单 |
| [05-P3-低危与代码质量.md](05-P3-低危与代码质量.md) | 第十轮历史快照：低危与代码质量问题 19 条 |
| [06-架构与工程化建议.md](06-架构与工程化建议.md) | 跨模块的架构级建议与分批次修复路线图 |
| [07-修复复核记录.md](07-修复复核记录.md) | 十轮历史审查记录及截至 2026-12-03 的定向复核补记 |
| [08-ImGui拆分复核报告.md](08-ImGui拆分复核报告.md) | IMGUI 第三方库 2026-11-21 拆分（18 个提交、21 个 cpp）的完整记录：四阶段路线图、拆分后文件地图、复核结论、问题清单与处理顺序（原 `ImGui拆分路线图.md` 已并入本文档） |

## 第十轮基准快照（`614159f`，2026-11-20）

- 该基准快照记录 **77 项**：P0 为 1 项，P1 为 15 项，P2 为 42 项，P3 为 19 项。此数字是 `614159f` 时的清单统计，不代表当前 HEAD 已逐条复核后的活动缺陷数。
- 第九轮（`49c55d3..788c173`）只有 `788c173` 动了代码：`Clang/CompileCommands.cpp` 新增 `FindCompiler`（跳过前置 `sccache`/`ccache` 与可选 `--`）与 `StripGccVersion`（识别 `g++-13` 这类数字后缀），**P2-46 修复并移出清单**。
- 第十轮（`788c173..614159f`，8 个提交，另有 `2b630c4`）：`2b630c4` 把"解析源 / 生成体"两处手写契约收敛成 `Internal/Codegen/ObjectInterfaceContract.h` 单一表（3 处降为 2 处），并修掉成功路径不卸载 → **P2-39 删除**；`220bba3` 把类 ID 从进程内自增换成 `HashFNV1a64(headerPath + "|" + className)`、`ObjectTag` 也从 `std::hash<std::string>` 换成同一套 FNV → **P2-45 删除**；`f47dc50`/`a03a50e` 把逐头解析改成按头并行（每 job 独立 `CXIndex`，结果按输入序回收）；`9969b88`/`614159f` 把 `IO` 全量 API 从 `std::wstring` 迁到 `std::filesystem::path`（`CACHE`/`CONFIG` 宏改名 `ENGINE_CACHE`/`ENGINE_CONFIG`，删除 `SerializeMacro.h`）。新增 **P1-19**、**P2-47 / P2-48**、**P3-19 至 P3-23**。
- **部分修复 3 条**：P2-22（`ObjectType` 仍不校验）、P2-37（同模块同名仍撞，且该处宽字符写法在非 Windows 目标编不过）、P3-13（README / CMake 注释残留）。
- 已修复的 14 条（P0-02、P1-01、P1-02、**P1-03**、P1-17、P2-21、P2-32、**P2-38**、**P2-39**、**P2-45**、**P2-46**、P3-12、P3-14、P3-15）已从缺陷清单移除，修复过程与提交对照见 [07-修复复核记录.md](07-修复复核记录.md)。
- **第七轮（`e2e45d2..5e72262`，13 个提交）修掉 2 条、新增 4 条**：`5ad6ae7` 把增量判据从 mtime 换成**文件内容 FNV-1a 哈希**（`GetFileContentHashesParallel` 并行算），顺带整条修掉 **P2-38**（缓存改为"全部任务成功后落盘"）与 **P1-03**（坏缓存行 `try/catch` 跳过）；`5e72262` 把 `FindEngineClass.cpp`（1256 行）拆进 `Clang/`（`AstClassCollector` / `CompileCommands` / `HeaderMacroScan` / `ClangOwnership` / `ClangPathUtility`），逻辑等价并修掉旧实现"解析失败仍返回半成品 TU 时泄漏"。新增 **P2-42**（libclang 解析靠白名单开关 + `INCLUDE` 兜底，任一 error 诊断即整次生成失败）与 **P3-16 / P3-17 / P3-18**。
- 注意：`MAGIC_DEV` 仍为 `0`，增量路径在线，P1-04 的"增量脱钩"仍在（判据换了、仍不看产物）；一旦把宏改回 `1`，增量整体关闭且 `Run()` 收尾必定报错返回（**P2-41**，现在与磁盘上有没有缓存文件无关，任何 DEV 构建必失败）。
- P1-02 / P2-32 修复后仍留了两处缺口（读文件任务体未自包 `try/catch`、MagicCodegenTool 未注册 `ErrorCapture`），见 [07 第 7.3 节](07-修复复核记录.md)；其中第二条在 `a0dc2d6` 之后**依然成立**（`LOG_OUTPUT` 只在 `_DEBUG` 有输出）。

## 后续定向复核（`c24c602`，2026-11-25）

本次只针对 `614159f` 之后改动的代码和对应文档做定向核对，**没有重新审查全部 77 条缺陷**。各缺陷文件中的路径和结论仍以其标注的历史基准为准；不要将第十轮的条目总数理解为当前已验证状态。

- **P1-19 曾通过旧批处理构建入口部分缓解**：`d757c07` 恢复了 MSVC `/showIncludes` 依赖标记；`ac8aee2` 让旧入口在配置和构建前固定使用代码页 936。`08-ImGui拆分复核报告.md` 记录了当时通过该入口获得非零 Ninja 依赖的实测。该批处理入口现已移除；当前 MagicBuilder 会在配置和构建时复用同一代码页，仍需以当前入口复测依赖跟踪。原“所有 obj 都是 `#deps 0`”仅适用于 2026-11-19 的旧基准。
- **P1-15 仍需处理**：测试目标已增加到 `ObjectTest`、`AbsolutePathTest`、`LibClangTest` 和 `ImGuiSmokeTest` 四个，但当前 CMake 中仍没有 `enable_testing()` / `add_test()`，CTest 不会运行它们。`ObjectTest` 中“不可序列化”类仍带 `MSERIALIZATION`；新增的 `AbsolutePathTest` 只输出路径，不覆盖工作目录缓存失效。
- **P3-13 文档不一致已在本次修订**：根 README 的第三方目录路径与不存在的 `GenerateVSProject.bat` 已纠正，中英文版本均补充环境检测流水线命令；顶层 CMake 的 Visual Studio 启动项目注释也已修正。
- **当时对 P2-47 的平台范围判断已被后续支持矩阵修正取代**：本次确认项目支持 Windows/MSVC 与 Linux/GCC，因此 Linux 路径编译兼容性属于支持要求，已在最新定向复核中修复。

## 定向复核（`6168e81`，2026-12-01）

本次只核对 2026-11-25 之后的构建辅助工具改动、测试目标清单和相关文档，没有重新审查全部历史缺陷。更早的轮次数字和实测仍是各自日期的历史记录。

- **P1-15 仍未闭环**：`Tests/CMakeLists.txt` 现在有五个目标：`ObjectTest`、`AbsolutePathTest`、`LibClangTest`、`ImGuiSmokeTest`、`plfwTest`。仍未发现 `enable_testing()` / `add_test()`，CTest 不会运行这些目标；`ObjectTest` 的“不可序列化”用例矛盾和 `AbsolutePathTest` 未覆盖工作目录缓存失效也仍需处理。
- **P1-19 状态需区分构建入口**：旧批处理构建入口曾固定使用代码页 936，现已移除；MagicBuilder 则运行时探测当前代码页，并在 CMake 配置和 Ninja 构建命令中使用同一值。本次没有用 MagicBuilder 重建并复测 `ninja -t deps`，因此只将其记为代码层面的缓解，不把历史实测外推到当前入口。绕过 MagicBuilder 的外部构建仍需单独验证。
- **P2-49 已修复**：环境检查按支持矩阵分流为 Windows/MSVC x64 与 Linux/GCC；拒绝 macOS 等不支持平台、非 x64 或无法识别的 MSVC 目标，以及 Linux 上的 Clang。GCC 支持保留。修复及测试记录见 [复核记录第 17 节](07-修复复核记录.md)。
- **P2-47 已修复**：`WriteMetadataFiles.cpp` 改用原生 `IO::path` 进行路径拼接，避免 Linux 上 `std::wstring` / 宽字符字面量与 `std::filesystem::path` 类型不兼容。修复记录见 [复核记录第 18 节](07-修复复核记录.md)。
- **P3-13 文档同步**：中英文 README 已补充 MagicBuilder 的 CMake/Ninja 构建阶段、配置、并行任务和 dry-run 用法；缺陷文档仍需持续与脚本行为同步。

## 最新定向复核（`6e132d4`，2026-12-03）

本次核对 `0f51819`（上次文档同步）之后的 30 个提交，重点是 MagicBuilder 测试阶段、Tests 重构、MagicCodegenTool/CMake 调整，并首次对当前构建目录做了 `ninja -t deps` 实测。未重新审查全部历史缺陷；未变更模块的条目沿用前轮结论。

- **P1-15 形态变化，仍未闭环**：
  - MagicBuilder 新增 `--test` 阶段（`9e434f5`）：CMake 通过 `MAGICBUILDER_TEST_TARGETS` 全局属性生成 `magicbuilder_test_executables_<Config>.txt` 清单（`Tests/CMakeLists.txt:66-76`），`--test` 逐个运行清单中的测试程序，每项 20 秒超时、捕获输出，失败不中断后续但最终返回失败。测试不再是"编译通过就算过"，但 `--test` 是显式选项，`--build` 本身不跑测试；全仓库仍无 `enable_testing()` / `add_test()`，CTest 依旧不会运行它们。
  - `ObjectTest` 的矛盾用例从"报红"变成**假绿**：`18df880` 把 `ExpectThrows` 的断言从 `EXPECT_TRUE(threw)` 改成 `ASSERT_FALSE(threw)`，`6e132d4` 再拆成 `ExpectingToThrow`（断言抛）/ `NotExpectingToThrow`（断言不抛）。`ObjectRejectsSerializationWhenDisabled`（`ObjectTest.cpp:182-195`）现在用 `NotExpectingToThrow`，而 `NonSerializableTestObject` 仍标 `MCLASS(MSERIALIZATION)`、`Serialize()` 不抛 → 断言通过、用例变绿，但用例名和消息仍声称"拒绝序列化"，验证的恰是相反行为。根因（类标错宏）未动。
  - `AbsolutePathTest` 已从"只输出路径"改为 `EXPECT_FALSE(path.empty())` 断言，但仍不覆盖工作目录缓存失效（P1-08）。
- **P1-19 首次对当前构建目录实测，部分缓解、残留可见**：`out/Ninja_Debug`（2026-12-03 生成，CMake 4.5 / MSVC 14.52）中 `ninja -t deps` 共 165 条，**161 条非零、4 条为零**。零依赖的恰是 `LibClangTest`、`plfwTest`、`AbsolutePathTest`、`ImGuiSmokeTest` 四个测试 obj；`ObjectTest.cpp.obj` 有 27 条依赖。`imgui.cpp.obj` 为 `#deps 15`，列表包含 `imgui_core_private.h` 等私有头（新工具链下依赖列表只含项目内头文件，不再列系统头，历史"142 条"的验收数字已过时，应改为"私有头在依赖列表中"）。MagicBuilder 的代码页机制（`stage/build_stage.py` + `common/build_utils.py` 的 `windows_code_page()` / `stream_command()`）已核对；但当前树里仍有 4 个 obj 丢失依赖，与代码页/输出语言不一致的机制吻合，说明绕过 MagicBuilder 或两阶段代码页不一致的风险真实存在。建议经 MagicBuilder 重编这 4 个测试目标后复测；外部入口仍未验证。
- **P2-47 / P2-49 维持已修复**：`WriteMetadataFiles.cpp` 现为 `IO::path` + `u8path` 写法（行号更新为 `:27-39`）；编译器检查移到 `stage/envcheck/compilercheck.py`，支持矩阵判定不变。Git LFS 检查细化为"未安装 / 装了但无法执行"两种状态（`8c9c755`），MagicBuilder 自带 `tests/` 单元测试包扩充。
- **P3-13 漂移已当日修正**：`update.bat` 已删除（`3a2a3ea`），但中英文 README 的"获取源码"示例与项目结构树仍引用 `Update.bat`；现已移除这两处引用（根 README 经用户确认后修改）。
- **其余改动不影响缺陷状态**：`GENERATE_HEADER_LINKPATH` 变量移除、改用 `MAGIC_CODEGEN_TARGETS` 全局属性（`8c8be20`，`macro.cmake:131-140`）；libclang 按平台分目录（`lib/win64`、`lib/linux`）；Lua 目录大小写统一为 `Lua`；Logo 资源移到 `Engine/Content/Editor/logo`。`MAGIC_DEV` 仍为 `0`，P1-04 / P2-36 / P2-41 / P3-16 等增量链路条目原样保留；`CORE`/`LOGGER`/`RENDERCORE` 模块名大小写未改（P2-40 仍在）；`IO.h` 宏仍无括号、文件末尾仍缺换行（P3-22 仍在）。

## 审查范围

已逐文件阅读的部分（约 68 个源文件、16k 行）：

- `Engine/Source/Core/Core`：对象系统、子系统框架、JobSystem、LuaVM、文件与路径、序列化设施、数学库、Checker
- `Engine/Source/Core/Logger`：日志实现与后台刷盘线程
- `Engine/Source/Programs/MagicCodegenTool`：反射代码生成全流程（扫描 / 成员解析 / 宏生成 / 文件写出），以及 `Clang/` 下的 libclang 支持层（`AstClassCollector`、`CompileCommands`、`HeaderMacroScan`、`ClangOwnership`、`ClangPathUtility`）
- `Engine/Source/Runtime/RenderCore`、`RenderRT`：D3D11 设备、缓冲区管理、交换链与 RTV
- `Engine/Source/Editor`：Editor、MagicEditor、MagicLauncher、EngineProject、AssetPipeline、RenderUI、RenderEditor、RenderLauncher
- 根目录 `CMakeLists.txt`、`Engine/Cmake/*.cmake`、`RunMagicBuilder.bat`、`RunMagicBuilder.sh`、`clice.toml`、`README.md`、`Tests`
- 2026-12-01 定向复核：`Engine/Source/Programs/MagicBuilder` 的构建流水线、环境检查和阶段状态，以及 `Tests/CMakeLists.txt` 的目标列表
- 2026-12-03 定向复核：MagicBuilder 的 `stage/`（build / test / envcheck）与 `common/`、`tests/` 布局，`Tests/` 全部测试源与 `TestFramework.h`，`Engine/Cmake/macro.cmake`、根 `CMakeLists.txt`、`WriteMetadataFiles.cpp`、`IO.h`，并对 `out/Ninja_Debug` 做 `ninja -t deps` 只读实测

除核对 WIC 输出所有权和 ImGui ID 作用域外，未审查 `Engine/ThirdParty`（第三方库本体，含 libclang 二进制）、`Engine/Content` 资源、ImGui 通知系统的绘制细节（`Tools/ImGuiNotify.h` 属于上游改造代码）。

## 分级标准

| 等级 | 判定标准 | 处理建议 |
| --- | --- | --- |
| **P0 严重** | 确定的未定义行为（悬垂/二次释放/越界）、必然崩溃、不可逆数据丢失。不修则任何后续功能都建立在不稳地基上 | 立即修复，修复前不应继续扩展功能 |
| **P1 高** | 特定但常见的路径下崩溃、功能完全失效、启动失败、并发数据竞争、构建产物不确定 | 当前迭代必修 |
| **P2 中** | 逻辑错误（结果不对但不崩）、异常未捕获的边界情况、性能瓶颈、误导性的 API 语义 | 排入近期迭代 |
| **P3 低** | 命名/拼写、死代码、注释与实现不符、文档与脚本不一致 | 顺手清理 |

## 关于结论的说明

- 第十轮在临时目录用已有 Debug 工具复跑了全量生成（删哈希缓存后 238 个头 / 8 个类 / 退出码 0），并实测了 `ninja -t deps`（当时 121 个 obj 全为 `#deps 0`）。其余该轮结论来自静态调用链检查，未运行图形编辑器；后续 P1-19 状态见本页上方的定向复核记录。
  - P0/P1 中标注了「需要 X 条件才触发」的条目，触发条件已在正文写明；
  - 少数条目（例如「测试断言与实现矛盾」）属于逻辑推演结论，正文给出了推导过程，便于复核。
- 第十轮基准为 `614159f`，覆盖 `2b630c4` 之后 `f47dc50`、`a03a50e`、`dc27caf`、`220bba3`、`74d70c0`、`9969b88`、`06edb21`、`614159f` 八个提交；增量 ID 验证与历史检查点见 [修复复核记录](07-修复复核记录.md)。
- 报告不包含"建议重写"这类空泛结论。`06-架构与工程化建议.md` 中的建议均由具体缺陷归纳而来。

## 修复顺序建议（第十轮基准存档，非当前排期）

1. **收尾 P1-19 的残余路径**：2026-12-03 实测当前树 161/165 个 obj 依赖非零，但 4 个测试 obj 仍 `#deps 0`。经 MagicBuilder 重编这 4 个目标后复测 `ninja -t deps` 与头文件改动触发重编；绕过 MagicBuilder 的外部构建仍需单独验证代码页一致性。
2. 其余优先级按第十轮时的历史建议保留：处理 P0-03，覆盖交换链重建失败后的绘制路径。
3. 再修 P1-02 的残留与退出码语义：把 `ErrorCapture` 接到 MagicCodegenTool 的日志、读文件任务体自包 `try/catch`，以及 P3-16 的"空清单被误判失败"。（P2-39 已随 `2b630c4` 修掉，Logger 在成功路径上也会正常刷盘）
4. 然后 P1-04 / P2-36 / P2-41：把增量生成做成"真的正确"——补上"产物是否存在"的判断，并把 `MAGIC_DEV` 拆成"日志"和"增量"两个宏（否则一次 DEV 构建必然失败）。内容哈希那一半 `5ad6ae7` 已经做完，不需要再动。
5. 处理 P2-40、P2-42、P2-48，分别检查模块名匹配、强制包含和"同一头内同名类"的 ID 唯一性（P2-45 的跨头碰撞已随 `220bba3` 修掉）。
6. 之后按模块推进 P1-05 ~ P1-16 与 P2。
