"""Shared command and path helpers for MagicBuilder build stages."""

from __future__ import annotations

import ctypes
import re
import subprocess
import sys
from pathlib import Path

GENERATOR = "Ninja"
STEP_INDENT = "      "
UTF8_CODE_PAGE = "65001"
FALLBACK_CODE_PAGE = UTF8_CODE_PAGE


def project_root() -> Path:
    """Return the repository root containing this MagicBuilder checkout."""
    return Path(__file__).resolve().parents[5]


def build_directory(root: Path, configuration: str) -> Path:
    return root / "out" / f"Ninja_{configuration}"


def windows_code_page() -> str:
    """Return the current Windows console code page or a safe fallback."""
    if sys.platform != "win32":
        return FALLBACK_CODE_PAGE

    try:
        result = subprocess.run(
            ["cmd", "/c", "chcp"],
            capture_output=True,
            text=True,
            errors="replace",
            timeout=5,
            check=False,
        )
        match = re.search(r"(\d{3,5})", result.stdout)
        if match:
            return match.group(1)
    except (OSError, subprocess.TimeoutExpired):
        pass

    try:
        return str(ctypes.windll.kernel32.GetACP())
    except (AttributeError, OSError):
        return FALLBACK_CODE_PAGE


def output_encoding(code_page: str) -> str:
    """Return the Python codec corresponding to a Windows code page."""
    return "utf-8" if code_page == UTF8_CODE_PAGE else f"cp{code_page}"


def stream_command(
    arguments: list[str],
    working_directory: Path,
    dry_run: bool,
    code_page: str,
) -> int:
    """Run a command, echoing output and returning its exit code."""
    printable = " ".join(str(argument) for argument in arguments)
    print(f"{STEP_INDENT}$ {printable}")
    if dry_run:
        return 0

    if sys.platform == "win32":
        command_line = subprocess.list2cmdline([str(argument) for argument in arguments])
        process = subprocess.Popen(
            f"chcp {code_page} >nul & {command_line}",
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

    encoding = output_encoding(code_page)
    assert process.stdout is not None
    for raw_line in iter(process.stdout.readline, b""):
        sys.stdout.write(STEP_INDENT + raw_line.decode(encoding, "replace"))
        sys.stdout.flush()
    process.stdout.close()
    return process.wait()
