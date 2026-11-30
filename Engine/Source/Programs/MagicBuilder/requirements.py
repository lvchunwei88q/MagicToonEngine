"""Minimum tool versions for the MagicToonEngine development environment.

This module is imported by `environment_stage` *before* the interpreter version
gate runs, so it must stay syntax-compatible with unsupported interpreters: no
newer syntax, no project imports, no side effects.

`MIN_CMAKE` mirrors the `cmake_minimum_required` of the root `CMakeLists.txt`:
the environment check must never demand more than the build system itself does.

Keep these values in sync with the environment table in README.md / README.en.md.
"""

MIN_PYTHON = (3, 12)
MIN_CMAKE = (3, 20, 0)
