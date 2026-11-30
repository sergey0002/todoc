# AGENTS.md — skill-manager

Rules for agents working inside this package directory.

## Boundary

- The package is self-contained and must stay extractable into its own
  repository without code changes.
- Never import the host application, neither in code nor in tests.
- No file of the package refers to a path outside this directory: no `../`
  beyond the package root, no host source, dataset or documentation paths.
  Links in Markdown point only to files inside this directory.
- Test fixtures are copies under `tests/fixtures/`; tests never read files of
  the host repository.
- Service files of the package inside a vault live only in
  `<vault>/.skill-manager/`, and the scanner always skips that directory.

## Local gates

There is no CI and none is added. Run the gates from this directory before
every commit that touches the package:

```bash
python3 -m venv .venv && .venv/bin/pip install -q -e '.[dev]'
.venv/bin/python -m pytest -q
.venv/bin/python -m coverage run -m pytest -q
.venv/bin/python -m coverage report --fail-under=100
.venv/bin/python -m mypy --strict src/skill_manager
```

Before a release and after any change of the boundary (`pyproject.toml`,
fixtures, `tests/test_boundary.py`) also run the isolation check:

```bash
.venv/bin/python tools/check_isolated.py
```

It copies this directory to a temporary place outside the repository, creates
a fresh virtual environment, installs the package with its `dev` extra, runs
the tests and checks that the host application is not importable there.

## Commits and releases

- Commits that touch the package use the scope `(skill-manager)`, for example
  `feat(skill-manager): vault scanner`, and do not mix in host changes.
- The package has its own version (`skill_manager.__version__`), its own
  `CHANGELOG.md` and tags `skill-manager-vX.Y.Z`.
- Error and diagnostic codes are stable API: rename only with a changelog
  entry.
