# MagicToonEngine

[简体中文](README.md) | [English](README.en.md)

MagicToonEngine is a C++-based cartoon rendering validation engine focused on rendering prototype development and visual verification. The project is organized with CMake; use `RunMagicBuilder.bat` (Windows) or `RunMagicBuilder.sh` (Linux) for environment checks and builds, or generate Visual Studio / MSBuild projects manually.

Windows 10/11 x64 (MSVC) and Linux (GCC) builds are supported. macOS, Android, iOS, and other platforms are not currently supported.

## Requirements

| Component | Requirement | Notes |
| --- | --- | --- |
| Operating System | Windows 10/11 x64 or Linux | Use MSVC on Windows and GCC on Linux |
| C++ Compiler | Windows: MSVC 19.30+; Linux: GCC 12.1+ | MagicBuilder checks the platform, compiler version, and Windows target architecture |
| Visual Studio | 2022 or 2026 (Windows) | Install the Desktop development with C++ workload and Windows SDK to provide the MSVC compiler |
| CMake | 3.20 or newer | Minimum version is defined by the root `CMakeLists.txt` |
| Git | Any recent version | Used to fetch source code |
| Git LFS | Required | Required to download large files in `Engine/ThirdParty` |
| Ninja | Required; not optional | Mandatory build dependency for the Python-based MagicBuilder; it must be available on `PATH` |
| Python | 3.12 or newer | Build helper scripts (environment checks and build automation) are written in Python; use `py -3`/`python` on Windows or `python3` on Linux; 64-bit recommended |

> Ninja is a hard prerequisite for the Python-based MagicBuilder. If it is not installed and available on `PATH`, the environment check fails. On Windows, `cl` and the corresponding MSVC environment variables are required; on Linux, GCC's `g++` must be available on `PATH`.

> Python 3.12 or newer is required by the repository's build helper scripts (environment checks and build automation). Run `py -3 --version` or `python --version` to confirm the version; upgrade first if only 3.11 or older is installed.

## Build Environment Check

The environment-check pipeline verifies Python, Git, Git LFS, CMake, Ninja, and the compiler. Environment checks always run; by default, no build or tests are started:

```powershell
.\RunMagicBuilder.bat
```

Use `--print-envcheck-json` to produce JSON for CI or scripts, or `--no-color` to disable ANSI colors.

On Linux, run the launcher script directly:

```bash
bash RunMagicBuilder.sh
```

## Get the Source Code

Install Git LFS and initialize it first:

```powershell
git lfs install
git clone https://github.com/lvchunwei88q/MagicToonEngine.git
cd MagicToonEngine
```

If the repository already exists, run:

```powershell
git lfs pull
```

Or update it with the repository script:

```powershell
.\Update.bat
```

> The `ThirdParty` directory contains project dependencies and assets. Without Git LFS, these files may not be fetched correctly.

## Build

Run the launcher from the repository root. It prepares the x64 MSVC environment and starts MagicBuilder:

```powershell
.\RunMagicBuilder.bat --build
```

Use `--build` to build the full project and `--test` to run test programs from an existing build:

```powershell
.\RunMagicBuilder.bat --build
.\RunMagicBuilder.bat --test
.\RunMagicBuilder.bat --build --test
.\RunMagicBuilder.bat --build --config Release --jobs 8
```

MagicBuilder uses Ninja to configure and build in the corresponding `out\Ninja_Debug` or `out\Ninja_Release` directory and places outputs in the matching `Binary` directory. It generates `compile_commands.json` and copies it to `out\compile_commands.json` for IDE tools such as clangd; each run updates that file for the selected configuration. To perform a clean rebuild, delete the corresponding Ninja build directory.

On Windows, the build stage detects the current console code page and runs CMake configuration and Ninja under the same code page. MSVC/Ninja header dependency tracking requires the encoding of CMake's recorded dependency prefix to match `cl` output; a mismatch can prevent Ninja from recognizing header dependencies and rebuilding after header changes.

Before running MagicCodegenTool, CMake copies the compilation database from the active build directory to `out\engine_codegen_generate\engine_generate_info\engine_compile_commands.buildmeta`. The tool locates this copy from `--generate-dir` and the filename defined in `MagicConfig.h`; it does not read `out\compile_commands.json` copied for IDE tooling. CMake's Ninja/Makefile generators provide the compilation database. Other outputs are written to the same `engine_generate_info` directory: one `.ast` syntax tree per target header containing `MCLASS(...)`, plus `engine_class_info.log` describing classes, functions, access levels, and members annotated with `MMEMBER(...)`. On Clang or marker-parsing errors, MagicCodegenTool continues checking independent headers/classes, reports the collected diagnostics, and then stops before stages that depend on the failed stage. When writing generated headers, it attempts the other files and reports all write failures.

### Building with MagicBuilder

MagicBuilder always checks the environment first; without a stage option, it only performs those checks. Choose building and testing explicitly:

```powershell
.\RunMagicBuilder.bat                          # environment checks only
.\RunMagicBuilder.bat --build                  # check, then build the full project
.\RunMagicBuilder.bat --test                   # check, then run existing test programs
.\RunMagicBuilder.bat --build --test           # build the full project, then run tests
.\RunMagicBuilder.bat --build --configure-only # configure without compiling
.\RunMagicBuilder.bat --build --jobs 8         # set the number of parallel jobs
.\RunMagicBuilder.bat --build --dry-run        # print build commands only
```

A failing check stops the pipeline, so neither the build nor tests run. During configuration/build, CMake writes `magicbuilder_test_executables_<Config>.txt` in the selected build directory, with one executable path per line. `--test` only reads that list and runs the existing programs; it does not call CMake. Run `--build` first on a fresh checkout or after source changes (or use `--build --test`). Each executable has a 20-second timeout, and stdout/stderr are captured and displayed. Failed or timed-out tests do not prevent remaining tests from running, but the stage returns failure. `--print-envcheck-json` emits JSON only and skips both stages. The Windows launcher prepares x64 MSVC; Linux uses `RunMagicBuilder.sh`.

On Linux, MagicBuilder uses GCC and does not require an MSVC environment:

```bash
bash RunMagicBuilder.sh                         # environment checks only
bash RunMagicBuilder.sh --build                 # check, then build the full project
bash RunMagicBuilder.sh --test                  # check, then run existing test programs
bash RunMagicBuilder.sh --build --test          # build the full project, then run tests
bash RunMagicBuilder.sh --build --config Release --jobs 8
```

Linux and Windows use the same MagicBuilder options. Environment-check options such as `--print-envcheck-json` and `--no-color` can also be passed to either launcher.

On Windows the build stage also probes the current console code page (falling back to the system ANSI code page) and runs both the CMake configure and the Ninja build under it, so an encoding mismatch can no longer break MSVC header dependency tracking.

You can also configure a Visual Studio build manually with CMake:

```powershell
cmake -S . -B out\VS_Debug -G "Visual Studio 17 2022" -A x64
cmake --build out\VS_Debug --config Debug
```

## Build Artifacts

After a successful build, the executables and runtime DLLs are placed in:

```text
Binary\Debug\
Binary\Release\
```

Where:
- `Binary\Debug\` contains debug build outputs
- `Binary\Release\` contains release build outputs

## Project Structure

```text
Engine/                  # Core engine, runtime, and editor modules
Engine/ThirdParty/       # Third-party dependencies (for example Lua, IMGUI, SPIRV-Cross, etc.)
Binary/                  # Build output directory
out/                     # CMake generation directory
CMakeLists.txt           # Top-level CMake entry point
RunMagicBuilder.bat      # Windows environment-check and build entry point
RunMagicBuilder.sh       # Linux environment-check and build entry point
Update.bat               # Update source code and LFS dependencies
```

## Third-Party Library Overview

The project depends on several third-party components for rendering, scripting, serialization, and toolchain support. A brief summary is listed below:

| Library | Purpose | Description |
| --- | --- | --- |
| `DirectXShaderCompiler` | Shader compilation | Compiles HLSL / DirectX shaders into executable formats such as DXIL or SPIR-V. |
| `IMGUI` | Debug UI | Provides a lightweight immediate-mode GUI for editor panels, debug windows, and tools. |
| `Lua` | Scripting | Enables script-driven logic, configuration, and data behaviors. |
| `SPIRV-Cross` | Shader cross-compilation | Converts SPIR-V intermediate code to formats usable by other graphics APIs. |
| `WICTextureLoader` | Image loading | Loads common image formats on Windows, such as PNG and JPG textures. |
| `cereal` | Serialization | Provides C++ object serialization and deserialization for config and asset data. |
| `cmdline` | Command-line parsing | Parses command-line options for tools and debugging workflows. |
| `magic_enum` | Enum reflection | Converts C++ enums to strings and provides reflection-like utilities for debugging and tooling. |
| `nlohmann` | JSON processing | Reads and writes JSON configuration files and runtime data. |
| `ufbx` | 3D model loading | Imports and processes 3D model assets such as FBX files. |

## Notes

This project supports local development and debugging with Windows/MSVC and Linux/GCC, and is suitable for visual evaluation, rendering effect verification, and engine prototype development. Windows users can generate the Visual Studio solution and open it from `out\VS`.