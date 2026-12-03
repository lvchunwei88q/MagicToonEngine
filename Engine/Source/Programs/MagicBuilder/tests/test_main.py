"""Tests for optional build and test stages in the MagicBuilder pipeline."""

from __future__ import annotations

import unittest
from unittest.mock import patch

from common.stage_status import StageStatus
from main import main


class MainPipelineTests(unittest.TestCase):
    def test_environment_check_runs_without_build_or_tests_by_default(self) -> None:
        with (
            patch("main.run_environment_stage", return_value=StageStatus.OK) as env_stage,
            patch("main.run_build_stage") as build_stage,
            patch("main.run_test_stage") as test_stage,
        ):
            result = main([])

        self.assertEqual(result, 0)
        env_stage.assert_called_once()
        build_stage.assert_not_called()
        test_stage.assert_not_called()

    def test_failed_environment_check_blocks_build_and_tests(self) -> None:
        with (
            patch("main.run_environment_stage", return_value=StageStatus.FAIL),
            patch("main.run_build_stage") as build_stage,
            patch("main.run_test_stage") as test_stage,
        ):
            result = main(["--build", "--test"])

        self.assertEqual(result, StageStatus.FAIL.exit_code)
        build_stage.assert_not_called()
        test_stage.assert_not_called()

    def test_test_option_uses_test_stage_without_full_project_build(self) -> None:
        with (
            patch("main.run_environment_stage", return_value=StageStatus.OK),
            patch("main.run_build_stage") as build_stage,
            patch("main.run_test_stage", return_value=StageStatus.OK) as test_stage,
        ):
            result = main(["--test"])

        self.assertEqual(result, 0)
        build_stage.assert_not_called()
        test_stage.assert_called_once()

    def test_build_and_test_run_as_separate_stages_in_order(self) -> None:
        stages = []
        with (
            patch("main.run_environment_stage", return_value=StageStatus.OK),
            patch("main.run_build_stage", side_effect=lambda _: stages.append("build") or StageStatus.OK),
            patch("main.run_test_stage", side_effect=lambda _: stages.append("test") or StageStatus.OK),
        ):
            result = main(["--build", "--test"])

        self.assertEqual(result, 0)
        self.assertEqual(stages, ["build", "test"])


if __name__ == "__main__":
    unittest.main()
