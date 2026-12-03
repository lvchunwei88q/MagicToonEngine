include(${PROJECT_SOURCE_DIR}/Engine/Cmake/macro.cmake)

# add test Object Test
AddEngineTest(ObjectTest
    Core/ObjectTest.cpp
    Common/TestFramework.h
)

# add test Absolute Path Test
AddEngineTest(AbsolutePathTest
    Core/AbsolutePathTest.cpp
    Common/TestFramework.h
)

# add test LibClang Test
AddEngineTest(LibClangTest
    LibClang/LibClangTest.cpp
    Common/TestFramework.h
)
set(LIBCLANG_ROOT "${PROJECT_SOURCE_DIR}/Engine/ThirdParty/libclang")
if(WIN32)
    set(LIBCLANG_PLATFORM_DIR "${LIBCLANG_ROOT}/lib/win64")
    set(LIBCLANG_LIBRARY "${LIBCLANG_PLATFORM_DIR}/libclang.lib")
    set(LIBCLANG_RUNTIME "${LIBCLANG_PLATFORM_DIR}/libclang.dll")
elseif(CMAKE_SYSTEM_NAME STREQUAL "Linux")
    set(LIBCLANG_PLATFORM_DIR "${LIBCLANG_ROOT}/lib/linux")
    set(LIBCLANG_LIBRARY "${LIBCLANG_PLATFORM_DIR}/libclang.so")
    set(LIBCLANG_RUNTIME "${LIBCLANG_LIBRARY}")
else()
    message(FATAL_ERROR "LibClangTest does not support ${CMAKE_SYSTEM_NAME}")
endif()

if(NOT EXISTS "${LIBCLANG_LIBRARY}" OR NOT EXISTS "${LIBCLANG_RUNTIME}")
    message(FATAL_ERROR "LibClangTest requires libclang in ${LIBCLANG_PLATFORM_DIR}")
endif()
target_include_directories(LibClangTest PRIVATE "${LIBCLANG_ROOT}")
target_link_libraries(LibClangTest PRIVATE "${LIBCLANG_LIBRARY}")
#In MagicCodegenTool, libclang.dll or .so has already been copied to the specified location, so there's no need to copy it again.

# ImGui smoke test (Win32 + D3D11 window, docking, widget coverage).
AddEngineTest(ImGuiSmokeTest
    ImGui/ImGuiSmokeTest.cpp
    Common/TestFramework.h
)
target_link_libraries(ImGuiSmokeTest PRIVATE
    Core
    Logger
    IMGUI
    d3d11
    dxgi
    dwmapi
    user32
    gdi32
)

# add test plfw Test
AddEngineTest(plfwTest
    plfw/smoke.cpp
    Common/TestFramework.h
)
target_link_libraries(plfwTest PRIVATE
    PLFW
)
# ...

get_property(MAGICBUILDER_TEST_TARGETS GLOBAL PROPERTY MAGICBUILDER_TEST_TARGETS)
if(MAGICBUILDER_TEST_TARGETS)
    add_custom_target(MagicBuilderTests DEPENDS ${MAGICBUILDER_TEST_TARGETS})

    set(MAGICBUILDER_TEST_EXECUTABLE_LIST "")
    foreach(TEST_TARGET IN LISTS MAGICBUILDER_TEST_TARGETS)
        string(APPEND MAGICBUILDER_TEST_EXECUTABLE_LIST "$<TARGET_FILE:${TEST_TARGET}>\n")
    endforeach()
    file(GENERATE
        OUTPUT "${CMAKE_BINARY_DIR}/magicbuilder_test_executables_$<CONFIG>.txt"
        CONTENT "${MAGICBUILDER_TEST_EXECUTABLE_LIST}"
    )
endif()