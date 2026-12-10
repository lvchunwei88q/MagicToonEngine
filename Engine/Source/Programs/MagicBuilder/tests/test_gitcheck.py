"""Tests for the Git and Git LFS checks.

Both checks report on the *shell*, so the four supported situations are replayed
by substituting `shutil.which` and `subprocess` inside `envcheck.gitcheck`: git
missing, git without Git LFS, git with a Git LFS helper that cannot run, and a
working pair. Nothing here reads the machine's real toolchain, so the suite gives
the same answer in a bare container and on a fully set-up workstation.

Git is advisory — the engine builds without it — so every situation here is
expected to yield `OK` or `WARN`, never `FAIL`.
"""

from __future__ import annotations

import subprocess
import unittest
from unittest.mock import patch

from stage.envcheck.gitcheck import check_git_installation, check_git_lfs
from stage.envcheck.model import Status

GIT_PATH = r"C:\Program Files\Git\cmd\git.exe"
GIT_LFS_PATH = r"C:\Program Files\Git\mingw64\bin\git-lfs.exe"
GIT_VERSION = "git version 2.51.2.windows.1"
LFS_VERSION = "git-lfs/3.8.1 (GitHub; windows amd64; go 1.27.3; git a662a6db)"
# git's wording when an entry named git-lfs is in its search path but cannot be
# executed. It is also what a machine without Git LFS installed tends to print.
LFS_NOT_EXECUTABLE = (
    "fatal: 'lfs' appears to be a git command, but we were not able to execute it. "
    "Maybe git-lfs is broken?"
)
# git's wording when nothing named git-lfs is reachable at all.
LFS_NOT_A_COMMAND = "git: 'lfs' is not a git command. See 'git --version'."


def fake_which(tools: dict[str, str | None]):
    """Stand-in for `shutil.which`: answers only for the tools a case provides."""
    return lambda name: tools.get(name)


def fake_run(responses: dict[tuple[str, ...], subprocess.CompletedProcess[str]]):
    """Stand-in for `subprocess.run`: matches on the arguments after the executable."""
    def run(args, **kwargs):
        key = tuple(args[1:])
        if key not in responses:
            raise AssertionError(f"unexpected command: {args}")
        return responses[key]

    return run


def completed(args, returncode: int, stdout: str = "", stderr: str = "") -> subprocess.CompletedProcess[str]:
    return subprocess.CompletedProcess(args, returncode, stdout, stderr)


class GitCheckTests(unittest.TestCase):
    """One test per supported situation of the (git, git-lfs) pair."""

    def run_checks(self, tools, responses):
        """Run both checks against a prepared shell and return their results."""
        with (
            patch("stage.envcheck.gitcheck.shutil.which", side_effect=fake_which(tools)),
            patch("stage.envcheck.gitcheck.subprocess.run", side_effect=fake_run(responses)),
        ):
            return check_git_installation(), check_git_lfs()

    def test_git_missing(self) -> None:
        """Neither git nor a Git LFS helper exists: both checks warn, no command runs."""
        git_result, lfs_result = self.run_checks(tools={}, responses={})

        self.assertIs(git_result.status, Status.WARN)
        self.assertEqual(git_result.summary, "Git is not available")
        self.assertEqual(git_result.detail[0], "Git executable was not found on PATH")
        self.assertTrue(git_result.detail[1].startswith("Install Git"))

        self.assertIs(lfs_result.status, Status.WARN)
        self.assertEqual(lfs_result.summary, "Git LFS is not available")
        self.assertEqual(lfs_result.detail[0], "Git executable was not found on PATH")
        self.assertTrue(lfs_result.detail[1].startswith("Install Git"))
        self.assertFalse(lfs_result.data["available"])

    def test_git_without_lfs(self) -> None:
        """git works but has no Git LFS helper: LFS is reported as not installed.

        git prints both variants below when the helper is missing, and the second
        one suggests a broken install, so the check must not repeat it as the
        verdict.
        """
        for message in (LFS_NOT_EXECUTABLE, LFS_NOT_A_COMMAND):
            with self.subTest(message=message):
                git_result, lfs_result = self.run_checks(
                    tools={"git": GIT_PATH},
                    responses={
                        ("--version",): completed((GIT_PATH, "--version"), 0, stdout=GIT_VERSION),
                        ("lfs", "version"): completed((GIT_PATH, "lfs", "version"), 1, stderr=message),
                    },
                )

                self.assertIs(git_result.status, Status.OK)
                self.assertEqual(git_result.summary, GIT_VERSION)

                self.assertIs(lfs_result.status, Status.WARN)
                self.assertEqual(lfs_result.summary, "Git LFS is not installed")
                self.assertEqual(lfs_result.data["reason"], "not-installed")
                self.assertTrue(lfs_result.detail[0].startswith("Install Git LFS"))
                self.assertTrue(lfs_result.detail[1].startswith("git said:"))

    def test_git_with_broken_lfs(self) -> None:
        """The helper exists on PATH but cannot run: an install problem, not a missing one."""
        git_result, lfs_result = self.run_checks(
            tools={"git": GIT_PATH, "git-lfs": GIT_LFS_PATH},
            responses={
                ("--version",): completed((GIT_PATH, "--version"), 0, stdout=GIT_VERSION),
                ("lfs", "version"): completed((GIT_PATH, "lfs", "version"), 1, stderr=LFS_NOT_EXECUTABLE),
            },
        )

        self.assertIs(git_result.status, Status.OK)
        self.assertIs(lfs_result.status, Status.WARN)
        self.assertEqual(lfs_result.summary, "Git LFS is installed but could not be executed")
        self.assertEqual(lfs_result.data["reason"], "not-executable")
        self.assertEqual(lfs_result.data["executable"], GIT_LFS_PATH)
        self.assertIn(GIT_LFS_PATH, lfs_result.detail[0])

    def test_git_with_lfs(self) -> None:
        """Both tools work: versions are reported and nothing needs installing."""
        git_result, lfs_result = self.run_checks(
            tools={"git": GIT_PATH, "git-lfs": GIT_LFS_PATH},
            responses={
                ("--version",): completed((GIT_PATH, "--version"), 0, stdout=GIT_VERSION),
                ("lfs", "version"): completed((GIT_PATH, "lfs", "version"), 0, stdout=LFS_VERSION),
            },
        )

        self.assertIs(git_result.status, Status.OK)
        self.assertEqual(git_result.summary, GIT_VERSION)
        self.assertEqual(git_result.data["executable"], GIT_PATH)

        self.assertIs(lfs_result.status, Status.OK)
        self.assertEqual(lfs_result.summary, LFS_VERSION)
        self.assertTrue(lfs_result.data["available"])
        self.assertEqual(lfs_result.data["version"], LFS_VERSION)
        self.assertEqual(lfs_result.detail, ("Git LFS command is available through Git",))

    def test_checks_never_fail(self) -> None:
        """Invariant: no shell state produces a failure.

        Any `Status.FAIL` stops the environment stage, and the engine builds
        without Git, so these checks are only allowed to pass or warn.
        """
        scenarios = (
            ("git missing", {}, {}),
            (
                "git broken",
                {"git": GIT_PATH},
                {
                    ("--version",): completed((GIT_PATH, "--version"), 1, stderr="fatal: not a git installation"),
                    ("lfs", "version"): completed((GIT_PATH, "lfs", "version"), 1, stderr=LFS_NOT_A_COMMAND),
                },
            ),
            (
                "lfs missing",
                {"git": GIT_PATH},
                {
                    ("--version",): completed((GIT_PATH, "--version"), 0, stdout=GIT_VERSION),
                    ("lfs", "version"): completed((GIT_PATH, "lfs", "version"), 1, stderr=LFS_NOT_A_COMMAND),
                },
            ),
        )
        for label, tools, responses in scenarios:
            with self.subTest(scenario=label):
                for result in self.run_checks(tools=tools, responses=responses):
                    self.assertIsNot(result.status, Status.FAIL, f"{result.check_id} failed")


if __name__ == "__main__":
    unittest.main()
