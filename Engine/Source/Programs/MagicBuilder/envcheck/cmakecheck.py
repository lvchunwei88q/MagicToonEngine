"""CMake installation and version checks."""

from __future__ import annotations

import re
import shutil
import subprocess

from common.build_requirements import MIN_CMAKE

from .model import CheckResult, CheckSpec, Status

MIN_CMAKE_TEXT = ".".join(str(part) for part in MIN_CMAKE[:2])
REQUIREMENT = "CMake " + MIN_CMAKE_TEXT + " or later is required by this project"
COMMAND_TIMEOUT_SECONDS = 10
VERSION_PATTERN = re.compile(r"cmake version\s+(\d+)\.(\d+)(?:\.(\d+))?", re.IGNORECASE)


def check_cmake() -> CheckResult:
    executable = shutil.which("cmake")
    if executable is None:
        return CheckResult(
            check_id="cmake.installation",
            title="CMake",
            status=Status.FAIL,
            summary="CMake was not found on PATH",
            detail=(REQUIREMENT,),
            data={"installed": False, "required": MIN_CMAKE_TEXT + "+"},
        )

    try:
        result = subprocess.run(
            (executable, "--version"),
            capture_output=True,
            text=True,
            errors="replace",
            timeout=COMMAND_TIMEOUT_SECONDS,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return CheckResult(
            check_id="cmake.installation",
            title="CMake",
            status=Status.FAIL,
            summary="CMake version check timed out",
            detail=(f"Command: {executable} --version",),
            data={"installed": True, "executable": executable, "required": MIN_CMAKE_TEXT + "+"},
        )
    except OSError as exc:
        return CheckResult(
            check_id="cmake.installation",
            title="CMake",
            status=Status.FAIL,
            summary="Could not run CMake",
            detail=(str(exc),),
            data={"installed": False, "executable": executable, "required": MIN_CMAKE_TEXT + "+"},
        )

    output = (result.stdout or result.stderr).strip()
    if result.returncode != 0:
        return CheckResult(
            check_id="cmake.installation",
            title="CMake",
            status=Status.FAIL,
            summary="CMake version command failed",
            detail=(output or f"Exit code: {result.returncode}",),
            data={
                "installed": True,
                "executable": executable,
                "exit_code": result.returncode,
                "required": MIN_CMAKE_TEXT + "+",
            },
        )

    match = VERSION_PATTERN.search(output)
    if match is None:
        return CheckResult(
            check_id="cmake.installation",
            title="CMake",
            status=Status.FAIL,
            summary="Could not determine the CMake version",
            detail=(output or "CMake returned no version information",),
            data={"installed": True, "executable": executable, "required": MIN_CMAKE_TEXT + "+"},
        )

    version = tuple(int(part or 0) for part in match.groups())
    satisfies = version >= MIN_CMAKE
    version_text = ".".join(str(part) for part in version)
    return CheckResult(
        check_id="cmake.installation",
        title="CMake",
        status=Status.OK if satisfies else Status.FAIL,
        summary=f"CMake {version_text}",
        detail=(
            f"Executable: {executable}",
            REQUIREMENT if not satisfies else f"Required: CMake {MIN_CMAKE_TEXT} or later",
        ),
        data={
            "installed": True,
            "executable": executable,
            "version": version_text,
            "required": MIN_CMAKE_TEXT + "+",
            "satisfies_requirement": satisfies,
        },
    )


def cmake_checks() -> tuple[CheckSpec, ...]:
    """Return CMake checks required by this project."""
    return (CheckSpec("cmake.installation", "CMake", check_cmake),)
