"""Entry point for the sequential MagicToonEngine build pipeline."""

import argparse

# ========================================================  environment_stage
from stage.environment_stage import add_arguments as add_environment_arguments
from stage.environment_stage import run_environment_stage
# ========================================================  build_stage
from stage.build_stage import add_arguments as add_build_arguments
from stage.build_stage import run_build_stage

# ========================================================

def build_parser():
    parser = argparse.ArgumentParser(
        prog="main.py",
        description="MagicToonEngine build pipeline",
    )
    parser.add_argument("--no-color", action="store_true", help="Disable ANSI colors")
    add_environment_arguments(parser)
    add_build_arguments(parser)
    return parser


def main(argv=None) -> int:
    options = build_parser().parse_args(argv)

    # Each stage decides for itself whether the pipeline may continue; `main`
    # only relays that decision and the exit code it maps to.
    status = run_environment_stage(options)
    if not status.allows_next_stage:
        return status.exit_code

    return run_build_stage(options).exit_code


if __name__ == "__main__":
    raise SystemExit(main())
