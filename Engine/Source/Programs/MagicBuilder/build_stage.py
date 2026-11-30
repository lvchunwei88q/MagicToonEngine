"""Configure and build stage for the MagicToonEngine pipeline.

The stage owns two external steps: the CMake configure and the Ninja build. It
reuses the directory layout of `Build.bat` (`out/Ninja_<Config>`) so both entry
points share artifacts instead of producing parallel build trees, and it pins
the console code page on Windows: CMake records the localized MSVC include
prefix at configure time and Ninja compares that text byte-for-byte at build
time, so configure and build must run under the same code page.
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

DEFAULT_CONFIGURATION = "Debug"
CONFIGURATIONS = ("Debug", "Release")
GENERATOR = "Ninja"
WINDOWS_CODE_PAGE = "936"
COMPILE_DATABASE = "compile_commands.json"
STEP_INDENT = "      "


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
        "--configure-only",
        action="store_true",
        help="Run the CMake configure step and stop before building",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print the commands that would run without executing them",
    )


def _project_root() -> Path:
    """Root of the repository: MagicBuilder sits four levels below it."""
    return Path(__file__).resolve().parents[4]


def _build_directory(root: Path, configuration: str) -> Path:
    return root / "out" / f"Ninja_{configuration}"


def _output_encoding() -> str:
    return "cp936" if sys.platform == "win32" else "utf-8"


def _stream(arguments: list[str], working_directory: Path, dry_run: bool) -> int:
    """Run one external command, echoing its output and returning its exit code."""
    printable = " ".join(str(argument) for argument in arguments)
    print(f"{STEP_INDENT}$ {printable}")
    if dry_run:
        return 0

    if sys.platform == "win32":
        # `shell=True` with a single string keeps the quoting intact; passing the
        # command as an argv list makes Python escape inner quotes and cmd fails.
        command_line = subprocess.list2cmdline([str(argument) for argument in arguments])
        process = subprocess.Popen(
            f"chcp {WINDOWS_CODE_PAGE} >nul & {command_line}",
            cwd=str(working_directory),
            shell=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
        )
    else:
        process = subprocess.Popen(
            [str(argument) for argument in arguments],
            cwd=str(working_directory),
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
        )

    encoding = _output_encoding()
    assert process.stdout is not None
    for raw_line in iter(process.stdout.readline, b""):
        sys.stdout.write(STEP_INDENT + raw_line.decode(encoding, "replace"))
        sys.stdout.flush()
    process.stdout.close()
    return process.wait()


def run_build_stage(options: argparse.Namespace) -> int:
    """Configure the project and build it with the requested configuration."""
    root = _project_root()
    build_directory = _build_directory(root, options.config)

    print()
    print("MagicToonEngine - Build")
    print("-" * 62)
    print(f"  Configuration   {options.config}")
    print(f"  Build directory {build_directory.relative_to(root)}")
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
    status = _stream(configure, root, options.dry_run)
    if status != 0:
        print()
        print(f"  Configure failed (exit code {status}).")
        return 1

    if options.configure_only:
        print()
        print("  Configure done; stopping before the build step.")
        return 0

    build = ["cmake", "--build", str(build_directory)]
    if options.jobs is not None:
        build.extend(["--parallel", str(options.jobs)])

    print()
    print("  [2/2] Build")
    status = _stream(build, root, options.dry_run)
    if status != 0:
        print()
        print(f"  Build failed (exit code {status}).")
        return 1

    if options.dry_run:
        print()
        print("  Dry run: no command was executed.")
        return 0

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
    return 0
