"""Configure and build stage for the MagicToonEngine pipeline.

The stage owns two external steps: the CMake configure and the Ninja build. It
uses the `out/Ninja_<Config>` directory layout to share artifacts between
configurations of this entry point, and it pins the console code page on
Windows: CMake records the localized MSVC include prefix at configure time
and Ninja compares that text byte-for-byte at build time, so configure and
build must run under the same code page.
"""

from __future__ import annotations

import argparse
import shutil
import sys

from common.stage_status import StageStatus
from common.build_utils import GENERATOR, build_directory as get_build_directory
from common.build_utils import project_root, stream_command, windows_code_page

DEFAULT_CONFIGURATION = "Debug"
CONFIGURATIONS = ("Debug", "Release")
COMPILE_DATABASE = "compile_commands.json"


def add_arguments(parser: argparse.ArgumentParser) -> None:
    """Register options owned by the build stage."""
    parser.add_argument(
        "--config",
        choices=CONFIGURATIONS,
        default=DEFAULT_CONFIGURATION,
        help=f"Build configuration (default: {DEFAULT_CONFIGURATION})",
    )
    parser.add_argument(
        "--jobs",
        type=int,
        default=None,
        metavar="N",
        help="Parallel compile jobs (default: let Ninja decide)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print the commands that would run without executing them",
    )


def run_build_stage(options: argparse.Namespace) -> StageStatus:
    """Configure and build the full project."""
    root = project_root()
    build_directory = get_build_directory(root, options.config)
    code_page = windows_code_page()

    print()
    print("MagicToonEngine - Build")
    print("-" * 62)
    print(f"  Configuration   {options.config}")
    print(f"  Build directory {build_directory.relative_to(root)}")
    if sys.platform == "win32":
        print(f"  Code page       {code_page}")
    print()

    configure = [
        "cmake",
        "-S",
        str(root),
        "-B",
        str(build_directory),
        "-G",
        GENERATOR,
        f"-DCMAKE_BUILD_TYPE={options.config}",
        "-DCMAKE_EXPORT_COMPILE_COMMANDS=ON",
    ]

    print("  [1/2] Configure")
    # `_stream` returns the child process' own exit code, which is a different
    # scale from `StageStatus`; the stage translates it.
    status = stream_command(configure, root, options.dry_run, code_page)
    if status != 0:
        print()
        print(f"  Configure failed (exit code {status}).")
        return StageStatus.FAIL

    if options.configure_only:
        print()
        print("  Configure done; stopping before the build step.")
        return StageStatus.STOP

    build = ["cmake", "--build", str(build_directory)]
    if options.jobs is not None:
        build.extend(["--parallel", str(options.jobs)])

    print()
    print("  [2/2] Build")
    status = stream_command(build, root, options.dry_run, code_page)
    if status != 0:
        print()
        print(f"  Build failed (exit code {status}).")
        return StageStatus.FAIL

    if options.dry_run:
        print()
        print("  Dry run: no command was executed.")
        return StageStatus.STOP

    source_database = build_directory / COMPILE_DATABASE
    target_database = root / "out" / COMPILE_DATABASE
    if source_database.is_file():
        shutil.copyfile(source_database, target_database)
        print()
        print(f"  Compile database: {target_database.relative_to(root)}")
    else:
        print()
        print(f"  Warning: {COMPILE_DATABASE} was not produced by the configure step.")
        print(f"  Artifacts: Binary/{options.config}")
        return StageStatus.WARN

    print(f"  Artifacts: Binary/{options.config}")
    return StageStatus.OK
