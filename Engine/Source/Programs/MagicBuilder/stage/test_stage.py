"""Build and run the test executables registered by CMake."""

from __future__ import annotations

import argparse
import subprocess

from common.stage_status import StageStatus
from common.build_utils import (
    build_directory,
    output_encoding,
    project_root,
    windows_code_page,
)

TEST_EXECUTABLE_LIST = "magicbuilder_test_executables_{config}.txt"
TEST_TIMEOUT_SECONDS = 20
TEST_OUTPUT_INDENT = "            "


def run_test_stage(options: argparse.Namespace) -> StageStatus:
    """Run the test executables listed by the existing CMake build."""
    root = project_root()
    build_dir = build_directory(root, options.config)
    test_list = build_dir / TEST_EXECUTABLE_LIST.format(config=options.config)
    code_page = windows_code_page()

    print()
    print("MagicToonEngine - Tests")
    print("-" * 62)
    if options.dry_run:
        print(
            f"  Dry run: would read {test_list.relative_to(root)} and run each listed test "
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
        print("  Configure and build the project with --build before using --test.")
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
            print("      Build the listed test executable with --build, then retry.")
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
                for line in text.splitlines():
                    print(f"{TEST_OUTPUT_INDENT}{line}")

    print()
    print(f"  {len(executables) - failures} passed | {failures} failed")
    return StageStatus.FAIL if failures else StageStatus.OK
