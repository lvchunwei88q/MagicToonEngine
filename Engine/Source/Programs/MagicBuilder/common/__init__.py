"""Shared definitions used by every pipeline stage.

The package holds only modules that are safe to import *before* the interpreter
version gate: `build_requirements` (bare constants) and `stage_status` (standard
library only). Keeping them here leaves the builder root for the entry point and
the stage modules. Nothing in this package may import `envcheck`.
"""
