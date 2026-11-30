"""Outcome of one pipeline stage.

Stages report a `StageStatus` instead of a bare integer so `main()` can ask a
semantic question ("may the next stage run?") while the shell still receives a
stable exit code. The numeric value orders the outcomes; `exit_code` is what the
process returns to the caller.

This module sits outside `envcheck` and carries no imports beyond the standard
library: `environment_stage` loads it before the interpreter version gate runs.
"""

from __future__ import annotations

from enum import IntEnum


class StageStatus(IntEnum):
    """What a stage concluded, and whether the pipeline may continue."""

    # Every check passed and the stage did its work.
    OK = (0, 0)
    # Only warnings: the pipeline may continue, the exit code stays clean.
    WARN = (1, 0)
    # Stopped on purpose for a non-error reason (JSON mode, configure-only).
    STOP = (2, 0)
    # Errors: the pipeline cannot continue.
    FAIL = (3, 1)
    # The interpreter itself is too old to run the tool.
    UNSUPPORTED = (4, 2)

    def __new__(cls, value: int, exit_code: int) -> "StageStatus":
        member = int.__new__(cls, value)
        member._value_ = value
        member.exit_code = exit_code
        return member

    @property
    def allows_next_stage(self) -> bool:
        """True when the pipeline may run the following stage."""
        return self in (StageStatus.OK, StageStatus.WARN)
