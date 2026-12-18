# This is the top-level CMake project file. Global configuration is performed here and subprojects are included.

# We use CMake to build a modular system and classify modules into Public, Private, and Internal categories.

# Special attention must be paid to inter-module dependencies: do not place public interface headers from other modules into this module's Public directory; otherwise, linking errors will occur when the module is referenced externally.

# Unless a module must be accessed by other modules, its interfaces should be placed in the Private directory.

# This approach helps control dependencies between modules and avoids unnecessary coupling.

cmake_minimum_required (VERSION 3.20)
project ("MagicToonEngine")

include(Engine/Cmake/common.cmake)
include(Engine/Cmake/macro.cmake)

# =============================================== Core Modules ================================================
# Third-party Core projects.
ThirdPartyCoreModule(ufbx)
ThirdPartyCoreModule(SPIRV-Cross)
ThirdPartyCoreModule(WICTextureLoader)
ThirdPartyCoreModule(Lua)
ThirdPartyCoreModule(PLFW)
ThirdPartyCoreModule(D3D12MemoryAllocator)
# VulkanMemoryAllocator This is a single-header library, so there's no need to build a target.

# Engine Core projects.
CoreModule(Core)
CoreModule(Logger)

#========================================================== We'll only start MagicCodegenTool after all the core modules are ready.
# Tools project includes subprojects.
MagicCodegenToolModule(${MAGIC_CODEGEN_TOOL_TARGET} --generate-dir ${CMAKE_GENERATE_OUTPUT_DIRECTORY})

# ============================================== Engine Modules ================================================
# Third-party projects.
ThirdPartyModule(IMGUI)

# Engine project includes subprojects.
RuntimeModule(RenderCore)
RuntimeModule(RenderRT)

EditorModule(AssetPipeline)
EditorModule(RenderUI)
EditorModule(RenderEditor)
EditorModule(RenderLauncher)
EditorModule(EngineProject)
EditorModule(Editor)
EditorModule(MagicEditor)
EditorModule(MagicLauncher)

add_subdirectory(Tests)

# Set the Visual Studio startup project to MagicEditor.
set_property(DIRECTORY ${CMAKE_CURRENT_SOURCE_DIR} PROPERTY VS_STARTUP_PROJECT MagicEditor)
# Output path for generated MagicCodegenTool files.
apply_codegen_generate_path()