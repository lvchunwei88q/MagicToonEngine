"""Minimum tool versions for the MagicToonEngine development environment.

This module is imported by `environment_stage` *before* the interpreter version
gate runs, so it must stay syntax-compatible with unsupported interpreters: no
newer syntax, no project imports, no side effects.

`MIN_CMAKE` mirrors the `cmake_minimum_required` of the root `CMakeLists.txt`:
the environment check must never demand more than the build system itself does.

The module lives in `common` and deliberately stays out of `envcheck`: importing
anything from that package runs `envcheck/__init__.py` and pulls in every check
module, which is exactly what the gate must not do before it has judged the
interpreter. The `build_` prefix also keeps the name clear of the
`requirements` / `requirements.txt` convention used by package managers.

Keep these values in sync with the environment table in README.md / README.en.md.
"""

MIN_PYTHON = (3, 12)
MIN_CMAKE = (3, 20, 0)

# Supported toolchains: MSVC on Windows, GCC on Linux. The floors are support
# decisions rather than consequences of any single source file: 19.30 is the
# Visual Studio 2022 toolset (see README), 12.1 is the oldest GCC this project
# targets.
MIN_MSVC = (19, 30)
MIN_GCC = (12, 1)
