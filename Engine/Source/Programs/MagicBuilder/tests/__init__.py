"""MagicBuilder unit tests.

Discovery-based suite: no third-party runner, no plugins, no fixtures on disk.

Run the whole suite from `Engine/Source/Programs/MagicBuilder`:

    python -m unittest discover -s tests -v

`-s tests` points discovery at this package; the modules are found by the default
`test*.py` pattern. Use `python -m` rather than `python tests/<file>.py` so the
MagicBuilder directory stays on `sys.path` and the checks keep importing as
`envcheck.*`.

To run a single module or case, keep the same import root:

    python -m unittest tests.test_gitcheck -v
    python -m unittest tests.test_gitcheck.GitCheckTests.test_git_missing -v
"""
