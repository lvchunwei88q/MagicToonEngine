"""MagicBuilder unit tests.

Discovery-based suite: no third-party runner, no plugins, no fixtures on disk.

Run the whole suite from `Engine/Source/Programs/MagicBuilder`:

    python -m unittest discover -s tests -t . -v

`-s tests` points discovery at this package and `-t .` keeps MagicBuilder as the
import root, so modules are reported as `tests.test_*` instead of bare
`test_*` and stay the same modules that `python -m unittest tests.<module>`
imports. Top-level discovery without `-t .` adds `tests` itself to `sys.path`,
which both drops the package prefix and loads every file under a second name.

To run a single module or case, keep the same import root:

    python -m unittest tests.test_gitcheck -v
    python -m unittest tests.test_gitcheck.GitCheckTests.test_git_missing -v
"""
