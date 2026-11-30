"""Entry point for the sequential MagicToonEngine build pipeline."""

import argparse

# ========================================================  environment_stage
from environment_stage import add_arguments as add_environment_arguments
from environment_stage import run_environment_stage
# ========================================================  build_stage
from build_stage import add_arguments as add_build_arguments
from build_stage import run_build_stage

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


def main(argv=None):
    options = build_parser().parse_args(argv)

    # Pipeline stages run in order; a failing stage stops the pipeline.
    status = run_environment_stage(options)
    if status != 0 or options.print_envcheck_json:
        return status

    return run_build_stage(options)


if __name__ == "__main__":
    raise SystemExit(main())
