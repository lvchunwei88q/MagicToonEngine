"""C++ compiler availability, version and environment checks.

The toolchain environment belongs to the user: this module never calls
`vcvars`, never edits PATH and never looks for Visual Studio on disk. It only
reports what the current shell already exposes, so custom setups, hand-tuned
environments and container images work unchanged.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys

from common.build_requirements import MIN_GCC, MIN_MSVC

from .model import CheckResult, CheckSpec, Status

COMMAND_TIMEOUT_SECONDS = 10

MSVC_VERSION_PATTERN = re.compile(r"Compiler Version\s+(\d+)\.(\d+)\.(\d+)", re.IGNORECASE)
MSVC_ARCH_PATTERN = re.compile(r"\bfor\s+(x64|x86|ARM64)\b", re.IGNORECASE)
MSVC_TOOLSET_PATTERN = re.compile(r"[\\/]MSVC[\\/]([\d.]+)[\\/]", re.IGNORECASE)
SDK_PATTERN = re.compile(r"Windows Kits[\\/](\d+)[\\/]Include[\\/]([\d.]+)", re.IGNORECASE)
# Both lookarounds keep the match from landing inside a longer dotted run such
# as `clang-1500.3.9.4`.
VERSION_TRIPLE_PATTERN = re.compile(r"(?<![\d.])(\d+)\.(\d+)\.(\d+)(?![\d.])")

# `g++` is the GCC C++ driver on Unix-like systems and the only toolchain this
# project supports there.
GCC_EXECUTABLE = "g++"

MSVC_TEXT = f"{MIN_MSVC[0]}.{MIN_MSVC[1]}"
GCC_TEXT = f"{MIN_GCC[0]}.{MIN_GCC[1]}"

MSVC_REQUIREMENT = f"MSVC {MSVC_TEXT} or later is required (Visual Studio 2022 17.0 or newer)"
GCC_REQUIREMENT = f"GCC {GCC_TEXT} or later is required on Linux (MSVC is required on Windows)"
MSVC_ENVIRONMENT_HINT = (
    "Start a Developer Command Prompt, or call "
    '"%VSINSTALLDIR%\\VC\\Auxiliary\\Build\\vcvars64.bat" before running MagicBuilder.'
)
GCC_INSTALL_HINT = (
    "Install GCC (for example `apt install build-essential`) so that `g++` is on PATH; "
    "MSVC and GCC are the supported toolchains."
)


def _environment_entry_count(name: str) -> int:
    """Number of non-empty entries in a PATH-style environment variable."""
    value = os.environ.get(name, "")
    return len([part for part in value.split(os.pathsep) if part.strip()])


def _windows_sdk_version() -> str:
    """Best-effort Windows SDK version from the ambient MSVC environment."""
    from_env = os.environ.get("WindowsSDKVersion", "").strip().strip("\\/")
    if from_env:
        return from_env

    include = os.environ.get("INCLUDE", "")
    match = SDK_PATTERN.search(include)
    if match is not None:
        return f"{match.group(1)}.{match.group(2)}".replace("..", ".").rstrip(".")

    return ""


def _padded(version: tuple[int, ...]) -> tuple[int, int, int]:
    """Pad a version tuple to three components for comparison."""
    parts = list(version) + [0, 0, 0]
    return (parts[0], parts[1], parts[2])


def check_compiler() -> CheckResult:
    """Detect the C++ compiler exposed by the current environment."""
    if sys.platform == "win32":
        return _check_msvc()
    return _check_gcc()


def _check_msvc() -> CheckResult:
    executable = shutil.which("cl")
    if executable is None:
        return CheckResult(
            check_id="compiler.installation",
            title="Compiler",
            status=Status.FAIL,
            summary="MSVC compiler cl.exe was not found on PATH",
            detail=(MSVC_ENVIRONMENT_HINT, MSVC_REQUIREMENT),
            data={
                "installed": False,
                "family": "msvc",
                "required": f"{MSVC_TEXT}+",
            },
        )

    try:
        result = subprocess.run(
            (executable,),
            capture_output=True,
            text=True,
            errors="replace",
            timeout=COMMAND_TIMEOUT_SECONDS,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return CheckResult(
            check_id="compiler.installation",
            title="Compiler",
            status=Status.FAIL,
            summary="MSVC version check timed out",
            detail=(f"Command: {executable}", MSVC_REQUIREMENT),
            data={"installed": True, "family": "msvc", "executable": executable, "required": f"{MSVC_TEXT}+"},
        )
    except OSError as exc:
        return CheckResult(
            check_id="compiler.installation",
            title="Compiler",
            status=Status.FAIL,
            summary="Could not run MSVC",
            detail=(str(exc), "Check the cl.exe found on PATH.", MSVC_REQUIREMENT),
            data={"installed": False, "family": "msvc", "executable": executable, "required": f"{MSVC_TEXT}+"},
        )

    output = "\n".join(part for part in (result.stdout, result.stderr) if part)
    match = MSVC_VERSION_PATTERN.search(output)
    if match is None:
        first_line = output.strip().splitlines()[0] if output.strip() else "cl.exe returned no version information"
        return CheckResult(
            check_id="compiler.installation",
            title="Compiler",
            status=Status.FAIL,
            summary="Could not determine the MSVC version",
            detail=(first_line, "Check that the cl.exe found on PATH is a working MSVC toolchain."),
            data={"installed": True, "family": "msvc", "executable": executable, "required": f"{MSVC_TEXT}+"},
        )

    version = _padded(tuple(int(part) for part in match.groups()))
    version_text = ".".join(str(part) for part in match.groups())
    satisfies = version >= _padded(MIN_MSVC)

    include_paths = _environment_entry_count("INCLUDE")
    lib_paths = _environment_entry_count("LIB")
    environment_ready = include_paths > 0 and lib_paths > 0

    arch_match = MSVC_ARCH_PATTERN.search(output)
    toolset_match = MSVC_TOOLSET_PATTERN.search(executable)
    sdk = _windows_sdk_version()

    summary = f"cl {version_text}"
    if arch_match is not None:
        summary += f" | {arch_match.group(1)}"
    if toolset_match is not None:
        summary += f" | toolset {toolset_match.group(1)}"

    detail = [f"Executable: {executable}", f"INCLUDE: {include_paths} path(s) | LIB: {lib_paths} path(s)"]
    if sdk:
        detail.append(f"Windows SDK: {sdk}")

    if not satisfies:
        status = Status.FAIL
        detail.extend((f"Installed MSVC {version_text} is below {MSVC_TEXT}.", MSVC_REQUIREMENT))
    elif not environment_ready:
        status = Status.FAIL
        detail.extend(
            (
                "cl.exe is on PATH but INCLUDE/LIB are empty: the MSVC environment is not initialised.",
                MSVC_ENVIRONMENT_HINT,
            )
        )
    else:
        status = Status.OK
        detail.append(f"Required: MSVC {MSVC_TEXT} or later")

    return CheckResult(
        check_id="compiler.installation",
        title="Compiler",
        status=status,
        summary=summary,
        detail=tuple(detail),
        data={
            "installed": True,
            "family": "msvc",
            "executable": executable,
            "version": version_text,
            "required": f"{MSVC_TEXT}+",
            "satisfies_requirement": satisfies,
            "environment_ready": environment_ready,
            "include_paths": include_paths,
            "lib_paths": lib_paths,
            "sdk": sdk,
            "arch": arch_match.group(1) if arch_match is not None else "",
        },
    )


def _check_gcc() -> CheckResult:
    executable = shutil.which(GCC_EXECUTABLE)
    if executable is None:
        return CheckResult(
            check_id="compiler.installation",
            title="Compiler",
            status=Status.FAIL,
            summary="GCC compiler g++ was not found on PATH",
            detail=(GCC_INSTALL_HINT, GCC_REQUIREMENT),
            data={"installed": False, "family": "gcc", "required": f"{GCC_TEXT}+"},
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
            check_id="compiler.installation",
            title="Compiler",
            status=Status.FAIL,
            summary="GCC version check timed out",
            detail=(f"Command: {executable} --version", GCC_REQUIREMENT),
            data={"installed": True, "family": "gcc", "executable": executable, "required": f"{GCC_TEXT}+"},
        )
    except OSError as exc:
        return CheckResult(
            check_id="compiler.installation",
            title="Compiler",
            status=Status.FAIL,
            summary="Could not run GCC",
            detail=(str(exc), "Check the g++ found on PATH.", GCC_REQUIREMENT),
            data={"installed": False, "family": "gcc", "executable": executable, "required": f"{GCC_TEXT}+"},
        )

    output = (result.stdout or result.stderr or "").strip()
    first_line = output.splitlines()[0] if output else ""
    # Distributions print the package version first and the compiler release
    # last, for example `g++ (Ubuntu 13.2.0-23ubuntu4) 13.2.0`, so the last
    # triple on the line is the one to report.
    triples = VERSION_TRIPLE_PATTERN.findall(first_line)
    if not triples:
        return CheckResult(
            check_id="compiler.installation",
            title="Compiler",
            status=Status.FAIL,
            summary="Could not determine the GCC version",
            detail=(first_line or "g++ returned no version information", "Check that the g++ on PATH is a working GCC toolchain."),
            data={"installed": True, "family": "gcc", "executable": executable, "required": f"{GCC_TEXT}+"},
        )

    version_text = ".".join(triples[-1])
    satisfies = _padded(tuple(int(part) for part in triples[-1])) >= _padded(MIN_GCC)

    detail = [f"Executable: {executable}"]
    if satisfies:
        status = Status.OK
        detail.append(f"Required: GCC {GCC_TEXT} or later")
    else:
        status = Status.FAIL
        detail.extend((f"Installed GCC {version_text} is below {GCC_TEXT}.", GCC_REQUIREMENT))

    return CheckResult(
        check_id="compiler.installation",
        title="Compiler",
        status=status,
        summary=f"g++ {version_text}",
        detail=tuple(detail),
        data={
            "installed": True,
            "family": "gcc",
            "executable": executable,
            "version": version_text,
            "required": f"{GCC_TEXT}+",
            "satisfies_requirement": satisfies,
        },
    )


def compiler_checks() -> tuple[CheckSpec, ...]:
    """Return compiler checks required by this project."""
    return (CheckSpec("compiler.installation", "Compiler", check_compiler),)
