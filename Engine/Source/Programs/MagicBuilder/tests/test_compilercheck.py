"""Tests for the supported-platform and MSVC target checks."""

from __future__ import annotations

import os
import subprocess
import unittest
from unittest.mock import patch

from stage.envcheck.compilercheck import check_compiler
from stage.envcheck.model import Status


class CompilerCheckTests(unittest.TestCase):
    def test_unsupported_platform_is_rejected_without_compiler_probe(self) -> None:
        """A platform that is neither Windows nor Linux is rejected before any probe."""
        with (
            patch("stage.envcheck.compilercheck.sys.platform", "darwin"),
            patch("stage.envcheck.compilercheck.shutil.which") as find_compiler,
            patch("stage.envcheck.compilercheck.subprocess.run") as run_compiler,
        ):
            result = check_compiler()

        self.assertIs(result.status, Status.FAIL)
        self.assertIn("Linux with GCC", result.detail[0])
        find_compiler.assert_not_called()
        run_compiler.assert_not_called()

    def test_linux_accepts_gcc_and_rejects_clang_or_old_gcc(self) -> None:
        """Linux accepts GCC at or above the floor and rejects Clang and old GCC."""
        cases = (
            ("g++ (Ubuntu 13.3.0-6ubuntu2~24.04) 13.3.0", Status.OK, "gcc"),
            ("Ubuntu clang version 18.1.3 (1ubuntu1)", Status.FAIL, "clang"),
            ("g++ (Ubuntu 11.4.0-1ubuntu1) 11.4.0", Status.FAIL, "gcc"),
        )

        for output, expected_status, expected_family in cases:
            with self.subTest(output=output):
                completed = subprocess.CompletedProcess(
                    args=("g++", "--version"),
                    returncode=0,
                    stdout=output,
                    stderr="",
                )
                with (
                    patch("stage.envcheck.compilercheck.sys.platform", "linux"),
                    patch("stage.envcheck.compilercheck.shutil.which", return_value="/usr/bin/g++"),
                    patch("stage.envcheck.compilercheck.subprocess.run", return_value=completed),
                ):
                    result = check_compiler()

                self.assertIs(result.status, expected_status)
                self.assertEqual(result.data["family"], expected_family)

    def test_msvc_requires_detectable_x64_target(self) -> None:
        """MSVC must report an x64 target; x86, ARM64 and no target are rejected."""
        cases = (
            ("for x64", Status.OK),
            ("for x86", Status.FAIL),
            ("for ARM64", Status.FAIL),
            ("", Status.FAIL),
        )

        for architecture, expected_status in cases:
            with self.subTest(architecture=architecture or "unknown"):
                banner = "Microsoft C/C++ Compiler Version 19.44.35222"
                if architecture:
                    banner += f" {architecture}"
                completed = subprocess.CompletedProcess(
                    args=("cl.exe",),
                    returncode=0,
                    stdout=banner,
                    stderr="",
                )
                with (
                    patch("stage.envcheck.compilercheck.sys.platform", "win32"),
                    patch("stage.envcheck.compilercheck.shutil.which", return_value=r"C:\VS\cl.exe"),
                    patch("stage.envcheck.compilercheck.subprocess.run", return_value=completed),
                    patch.dict(os.environ, {"INCLUDE": r"C:\include", "LIB": r"C:\lib"}),
                ):
                    result = check_compiler()

                self.assertIs(result.status, expected_status)
                self.assertEqual(result.data["required_arch"], "x64")
                if expected_status is Status.FAIL:
                    self.assertTrue(any("x64" in line for line in result.detail))


if __name__ == "__main__":
    unittest.main()
