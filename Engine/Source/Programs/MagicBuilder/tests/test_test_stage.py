"""Tests for the sequential test executable runner."""

from __future__ import annotations

import contextlib
import io
import subprocess
import tempfile
import unittest
from argparse import Namespace
from pathlib import Path
from unittest.mock import patch

from common.stage_status import StageStatus
from stage.test_stage import run_test_stage


class TestStageTests(unittest.TestCase):
    def test_runs_every_listed_executable_and_times_out_each_after_twenty_seconds(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            build_directory = root / "out" / "Ninja_Debug"
            build_directory.mkdir(parents=True)
            (build_directory / "magicbuilder_test_executables_Debug.txt").write_text(
                "first test.exe\nsecond.exe\n",
                encoding="utf-8",
            )
            options = Namespace(config="Debug", dry_run=False, jobs=None)
            timeout = subprocess.TimeoutExpired(["second.exe"], 20, output=b"partial")
            output = io.StringIO()

            with (
                patch("stage.test_stage.project_root", return_value=root),
                patch("stage.test_stage.windows_code_page", return_value="65001"),
                patch("stage.test_stage.stream_command", return_value=0) as stream_command,
                patch(
                    "stage.test_stage.subprocess.run",
                    side_effect=(
                        subprocess.CompletedProcess(["first test.exe"], 0, stdout=b"ok", stderr=b""),
                        timeout,
                    ),
                ) as run,
                contextlib.redirect_stdout(output),
            ):
                status = run_test_stage(options)

        self.assertIs(status, StageStatus.FAIL)
        self.assertEqual(run.call_count, 2)
        self.assertIn("MagicBuilderTests", stream_command.call_args_list[1].args[0])
        self.assertEqual(run.call_args_list[0].kwargs["timeout"], 20)
        self.assertEqual(run.call_args_list[1].kwargs["timeout"], 20)
        self.assertIn("Timed out after 20 seconds", output.getvalue())
        self.assertIn("partial", output.getvalue())
        self.assertIn("1 passed | 1 failed", output.getvalue())


if __name__ == "__main__":
    unittest.main()
