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
SUPPORTED_ARCHITECTURE = "x64"

MSVC_VERSION_PATTERN = re.compile(r"Compiler Version\s+(\d+)\.(\d+)\.(\d+)", re.IGNORECASE)
MSVC_ARCH_PATTERN = re.compile(r"\bfor\s+(x64|x86|ARM64)\b", re.IGNORECASE)
MSVC_TOOLSET_PATTERN = re.compile(r"[\\/]MSVC[\\/]([\d.]+)[\\/]", re.IGNORECASE)
SDK_PATTERN = re.compile(r"Windows Kits[\\/](\d+)[\\/]Include[\\/]([\d.]+)", re.IGNORECASE)
# Both lookarounds keep the match from landing inside a longer dotted run such
# as `clang-1500.3.9.4`.
VERSION_TRIPLE_PATTERN = re.compile(r"(?<![\d.])(\d+)\.(\d+)\.(\d+)(?![\d.])")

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
    "MSVC on Windows and GCC on Linux are the supported toolchains."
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
    """Check that the current platform and compiler match project support."""
    if sys.platform == "win32":
        return _check_msvc()
    if sys.platform.startswith("linux"):
        return _check_gcc()

    return CheckResult(
        check_id="compiler.installation",
        title="Compiler",
        status=Status.FAIL,
        summary=f"Unsupported platform: {sys.platform}",
        detail=(
            "MagicToonEngine supports Windows x64 with MSVC and Linux with GCC.",
            "Use a supported operating system and compiler toolchain.",
        ),
        data={
            "installed": False,
            "family": "unsupported",
            "platform": sys.platform,
            "required": "Windows x64 with MSVC or Linux with GCC",
        },
    )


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
    elif arch_match is None:
        status = Status.FAIL
        detail.extend(
            (
                "Could not determine the MSVC target architecture.",
                f"Use an x64 MSVC Developer Command Prompt; {SUPPORTED_ARCHITECTURE} is required.",
            )
        )
    elif arch_match.group(1).lower() != SUPPORTED_ARCHITECTURE:
        status = Status.FAIL
        detail.extend(
            (
                f"MSVC target architecture {arch_match.group(1)} is not supported.",
                f"Use an x64 MSVC Developer Command Prompt; {SUPPORTED_ARCHITECTURE} is required.",
            )
        )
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
        detail.append(f"Required target architecture: {SUPPORTED_ARCHITECTURE}")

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
            "required_arch": SUPPORTED_ARCHITECTURE,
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
            detail=(str(exc), "Check that the g++ found on PATH is GCC.", GCC_REQUIREMENT),
            data={"installed": False, "family": "gcc", "executable": executable, "required": f"{GCC_TEXT}+"},
        )

    output = (result.stdout or result.stderr or "").strip()
    first_line = output.splitlines()[0] if output else ""
    if "clang" in first_line.casefold():
        return CheckResult(
            check_id="compiler.installation",
            title="Compiler",
            status=Status.FAIL,
            summary="Clang was found where GCC is required",
            detail=(first_line, GCC_REQUIREMENT),
            data={
                "installed": True,
                "family": "clang",
                "executable": executable,
                "required": f"{GCC_TEXT}+",
            },
        )
    if result.returncode != 0:
        return CheckResult(
            check_id="compiler.installation",
            title="Compiler",
            status=Status.FAIL,
            summary="GCC version check failed",
            detail=(first_line or f"g++ returned exit code {result.returncode}", GCC_REQUIREMENT),
            data={"installed": True, "family": "gcc", "executable": executable, "required": f"{GCC_TEXT}+"},
        )

    # Distributions print package metadata before the compiler release, e.g.
    # `g++ (Ubuntu 13.2.0-23ubuntu4) 13.2.0`; use the final version triple.
    triples = VERSION_TRIPLE_PATTERN.findall(first_line)
    if not triples:
        return CheckResult(
            check_id="compiler.installation",
            title="Compiler",
            status=Status.FAIL,
            summary="Could not determine the GCC version",
            detail=(first_line or "g++ returned no version information", GCC_REQUIREMENT),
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
