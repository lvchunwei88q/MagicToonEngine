"""Build and run the test executables registered by CMake."""

from __future__ import annotations

import argparse
import subprocess

from common.stage_status import StageStatus
from common.build_utils import (
    GENERATOR,
    build_directory,
    output_encoding,
    project_root,
    stream_command,
    windows_code_page,
)

TEST_BUILD_TARGET = "MagicBuilderTests"
TEST_EXECUTABLE_LIST = "magicbuilder_test_executables_{config}.txt"
TEST_TIMEOUT_SECONDS = 20


def run_test_stage(options: argparse.Namespace) -> StageStatus:
    """Configure, build, and run tests listed by CMake."""
    root = project_root()
    build_dir = build_directory(root, options.config)
    test_list = build_dir / TEST_EXECUTABLE_LIST.format(config=options.config)
    code_page = windows_code_page()
    configure = [
        "cmake",
        "-S",
        str(root),
        "-B",
        str(build_dir),
        "-G",
        GENERATOR,
        f"-DCMAKE_BUILD_TYPE={options.config}",
        "-DCMAKE_EXPORT_COMPILE_COMMANDS=ON",
    ]

    print()
    print("MagicToonEngine - Tests")
    print("-" * 62)
    print("  [1/2] Configure")
    status = stream_command(configure, root, options.dry_run, code_page)
    if status != 0:
        print(f"  Test configuration failed (exit code {status}).")
        return StageStatus.FAIL

    build = ["cmake", "--build", str(build_dir), "--target", TEST_BUILD_TARGET]
    if options.jobs is not None:
        build.extend(["--parallel", str(options.jobs)])
    print("  [2/2] Build test targets")
    status = stream_command(build, root, options.dry_run, code_page)
    if status != 0:
        print(f"  Test target build failed (exit code {status}).")
        return StageStatus.FAIL

    if options.dry_run:
        print(
            f"  Dry run: would read {test_list.relative_to(root)} and run each test "
            f"(timeout: {TEST_TIMEOUT_SECONDS}s)."
        )
        return StageStatus.STOP

    try:
        executables = [
            line.strip()
            for line in test_list.read_text(encoding="utf-8-sig").splitlines()
            if line.strip()
        ]
    except OSError as exc:
        print(f"  Could not read test executable list {test_list}: {exc}")
        return StageStatus.FAIL

    if not executables:
        print(f"  Test executable list is empty: {test_list}")
        return StageStatus.FAIL

    encoding = output_encoding(code_page)
    failures = 0
    for index, executable in enumerate(executables, start=1):
        print(f"  [{index}/{len(executables)}] {executable}")
        try:
            result = subprocess.run(
                [executable],
                cwd=str(root),
                capture_output=True,
                timeout=TEST_TIMEOUT_SECONDS,
                check=False,
            )
        except subprocess.TimeoutExpired as exc:
            failures += 1
            print(f"      Timed out after {TEST_TIMEOUT_SECONDS} seconds.")
            stdout = exc.stdout
            stderr = exc.stderr
        except OSError as exc:
            failures += 1
            print(f"      Could not start test: {exc}")
            continue
        else:
            stdout = result.stdout
            stderr = result.stderr
            if result.returncode:
                failures += 1
                print(f"      Test failed (exit code {result.returncode}).")
            else:
                print("      Test passed.")

        for label, captured in (("stdout", stdout), ("stderr", stderr)):
            if captured:
                text = captured.decode(encoding, "replace")
                print(f"      {label}:")
                print(text, end="" if text.endswith(("\n", "\r")) else "\n")

    print()
    print(f"  {len(executables) - failures} passed | {failures} failed")
    return StageStatus.FAIL if failures else StageStatus.OK
