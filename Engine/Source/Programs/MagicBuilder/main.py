"""Entry point for the sequential MagicToonEngine build pipeline."""

import argparse

# ========================================================  environment_stage
from stage.environment_stage import add_arguments as add_environment_arguments
from stage.environment_stage import run_environment_stage
# ========================================================  build_stage
from stage.build_stage import add_arguments as add_build_arguments
from stage.build_stage import run_build_stage
from common.stage_status import StageStatus
from stage.test_stage import run_test_stage

# ========================================================

def build_parser():
    parser = argparse.ArgumentParser(
        prog="main.py",
        description="MagicToonEngine build pipeline",
    )
    parser.add_argument("--no-color", action="store_true", help="Disable ANSI colors")
    parser.add_argument("--build", action="store_true", help="Configure and build the full project")
    parser.add_argument("--test", action="store_true", help="Run tests from the existing build")
    parser.add_argument(
        "--configure-only",
        action="store_true",
        help="Run the CMake configure step and stop before building",
    )
    add_environment_arguments(parser)
    add_build_arguments(parser)
    return parser


def main(argv=None) -> int:
    parser = build_parser()
    options = parser.parse_args(argv)

    if options.configure_only and options.test:
        parser.error("--configure-only cannot be combined with --test")

    status = run_environment_stage(options)
    if not status.allows_next_stage:
        return status.exit_code

    if not (options.build or options.test or options.configure_only):
        print("Environment checks completed; no build or tests were requested.")
        return status.exit_code

    status = StageStatus.OK
    if options.build or options.configure_only:
        status = run_build_stage(options)
        if status is StageStatus.FAIL:
            return status.exit_code
        if options.configure_only:
            return status.exit_code

    if options.test:
        return run_test_stage(options).exit_code
    return status.exit_code


if __name__ == "__main__":
    raise SystemExit(main())
