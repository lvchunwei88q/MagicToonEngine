include(${PROJECT_SOURCE_DIR}/Engine/Cmake/macro.cmake)

add_module_sources(MagicCodegenTool)

# add library
add_executable(MagicCodegenTool 
    ${MagicCodegenTool_SOURCES}
    ${MagicCodegenTool_HEADERS}
)

target_include_directories(MagicCodegenTool
    PUBLIC
        ${CMAKE_CURRENT_SOURCE_DIR}/Public # Other projects can access it too

    PRIVATE
        ${CMAKE_CURRENT_SOURCE_DIR}/Internal # Other projects can't be accessed
        ${THIRD_PARTY_DIR}
)

# add core library
target_link_libraries(MagicCodegenTool PRIVATE Core)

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
    message(FATAL_ERROR "MagicCodegenTool does not support ${CMAKE_SYSTEM_NAME}")
endif()
if(NOT EXISTS "${LIBCLANG_LIBRARY}" OR NOT EXISTS "${LIBCLANG_RUNTIME}")
    message(FATAL_ERROR "MagicCodegenTool requires libclang in ${LIBCLANG_PLATFORM_DIR}")
endif()

# Add libclang library
target_include_directories(MagicCodegenTool PRIVATE "${LIBCLANG_ROOT}")
target_link_libraries(MagicCodegenTool PRIVATE "${LIBCLANG_LIBRARY}")
add_custom_command(TARGET MagicCodegenTool POST_BUILD
    COMMAND ${CMAKE_COMMAND} -E copy_if_different
        "${LIBCLANG_RUNTIME}"
        "$<TARGET_FILE_DIR:MagicCodegenTool>"
    VERBATIM
)
