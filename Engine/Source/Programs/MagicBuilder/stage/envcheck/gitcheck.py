"""Git and Git LFS availability checks."""

from __future__ import annotations

import shutil
import subprocess

from .model import CheckResult, CheckSpec, Status

COMMAND_TIMEOUT_SECONDS = 10

GIT_LFS_INSTALL_HINT = (
    "Install Git LFS from https://git-lfs.com and run `git lfs install` once in this repository."
)
# Wording git uses when it cannot map the `lfs` subcommand onto a working helper.
# It says "not a git command" when nothing named git-lfs is reachable, and
# "appears to be a git command" when it found an entry but could not execute it.
# Both mean the helper is missing rather than the user's repository being broken.
GIT_LFS_UNRESOLVED_HINTS = (
    "is not a git command",
    "appears to be a git command",
)


def _run_git(args: tuple[str, ...]) -> tuple[subprocess.CompletedProcess[str] | None, str | None]:
    git_path = shutil.which("git")
    if git_path is None:
        return None, "Git executable was not found on PATH"

    try:
        result = subprocess.run(
            (git_path, *args),
            capture_output=True,
            text=True,
            errors="replace",
            timeout=COMMAND_TIMEOUT_SECONDS,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return None, f"`git {' '.join(args)}` timed out"
    except OSError as exc:
        return None, f"Could not run Git: {exc}"
    return result, None


def check_git_installation() -> CheckResult:
    result, error = _run_git(("--version",))
    if error is not None:
        return CheckResult(
            check_id="git.installation",
            title="Git Installation",
            status=Status.FAIL,
            summary="Git is not available",
            detail=(error,),
            data={"installed": False},
        )

    assert result is not None
    version = result.stdout.strip()
    if result.returncode != 0:
        return CheckResult(
            check_id="git.installation",
            title="Git Installation",
            status=Status.FAIL,
            summary="Git command failed",
            detail=(result.stderr.strip() or f"Exit code: {result.returncode}",),
            data={"installed": False, "exit_code": result.returncode},
        )

    return CheckResult(
        check_id="git.installation",
        title="Git Installation",
        status=Status.OK,
        summary=version or "Git is installed",
        detail=(f"Executable: {shutil.which('git')}",),
        data={"installed": True, "version": version, "executable": shutil.which("git")},
    )


def _lfs_failure(message: str, exit_code: int) -> CheckResult:
    """Explain a failed `git lfs` call in terms of the installation, not git's wording.

    `git lfs` fails identically for a missing helper and for a broken one, and
    its own suggestion ("Maybe git-lfs is broken?") sends users looking in the
    wrong place. The helper's presence on PATH decides which case this is.
    """
    executable = shutil.which("git-lfs")
    first_line = next(
        (line.strip() for line in message.splitlines() if line.strip()),
        f"`git lfs version` exited with code {exit_code}",
    )
    unresolved = any(hint in message for hint in GIT_LFS_UNRESOLVED_HINTS)

    if executable is not None:
        summary = "Git LFS is installed but could not be executed"
        detail = (
            f"Executable: {executable}",
            first_line,
            "Reinstall Git LFS if the helper keeps failing.",
        )
        reason = "not-executable"
    elif unresolved:
        summary = "Git LFS is not installed"
        detail = (GIT_LFS_INSTALL_HINT, f"git said: {first_line}")
        reason = "not-installed"
    else:
        summary = "Git LFS is not available"
        detail = (
            first_line,
            "Check that Git LFS is installed and that `git lfs version` works in this shell.",
        )
        reason = "unknown"

    return CheckResult(
        check_id="git.lfs",
        title="Git LFS",
        status=Status.FAIL,
        summary=summary,
        detail=detail,
        data={
            "available": False,
            "reason": reason,
            "exit_code": exit_code,
            "executable": executable or "",
        },
    )


def check_git_lfs() -> CheckResult:
    result, error = _run_git(("lfs", "version"))
    if error is not None:
        return CheckResult(
            check_id="git.lfs",
            title="Git LFS",
            status=Status.FAIL,
            summary="Git LFS is not available",
            detail=(error,),
            data={"available": False},
        )

    assert result is not None
    version = (result.stdout or result.stderr).strip()
    if result.returncode != 0:
        return _lfs_failure(version, result.returncode)

    return CheckResult(
        check_id="git.lfs",
        title="Git LFS",
        status=Status.OK,
        summary=version or "Git LFS is available",
        detail=("Git LFS command is available through Git",),
        data={"available": True, "version": version},
    )


def git_checks() -> tuple[CheckSpec, ...]:
    """Return checks for Git and its Git LFS extension."""
    return (
        CheckSpec("git.installation", "Git Installation", check_git_installation),
        CheckSpec("git.lfs", "Git LFS", check_git_lfs),
    )
