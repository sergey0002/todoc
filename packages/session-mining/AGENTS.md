# AGENTS.md — session-mining

Rules for agents working inside this package directory.

## Boundary

- The package is self-contained and must stay extractable into its own repository without code
  changes. Its only non-PyPI dependency is `skill-manager` (skill format, index, placement).
- Never import the host application, neither in code nor in tests.
- No file of the package refers to a path outside this directory; Markdown links point only to
  files inside it.
- Test fixtures are copies under `tests/fixtures/` (the Kilo DDL and rows were dumped from a real
  Kilo Code 7.8.40 store); tests never read files of the host repository or a real harness store.
- The package never writes to a harness store: drivers open the store read-only in place (`file:...?mode=ro` + `PRAGMA query_only`) and fall back to a temporary copy only when read-only opening fails (a WAL store without a readable `-shm`).

## Local gates

There is no CI and none is added. Run the gates from this directory before every commit that
touches the package:

```bash
python3 -m venv .venv && .venv/bin/pip install -q -e <skill-manager folder> -e '.[dev]'
.venv/bin/python -m pytest -q
.venv/bin/python -m coverage run -m pytest -q
.venv/bin/python -m coverage report --fail-under=100
.venv/bin/python -m mypy --strict src
```

Golden files (`tests/golden/`) are refreshed with `SESSION_MINING_UPDATE_GOLDEN=1`; review the
diff before committing.

Before a release and after any change of the boundary also run the isolation check (it copies
this package and `skill-manager` to a temporary place, installs both into a fresh environment,
runs the tests with 100 % coverage and `mypy --strict`, and checks that the host application is
not importable):

```bash
.venv/bin/python tools/check_isolated.py [--skill-manager PATH]
```

## Field runs

`tools/mock_llm.py` is a scripted OpenAI-compatible model; with `tools/kilo-mock.json` a real
`kilo run` produces a session with known content (markers, a blind retry, a verified write).
Use it to refresh `tests/fixtures/` after a Kilo store change.

## Commits and releases

- Commits that touch the package use the scope `(session-mining)` and do not mix in host changes.
- The package has its own version (`session_mining.__version__`) and `CHANGELOG.md`.
- Error codes, event fields and the output schemas (`session-mining/session@1`, `findings@1`,
  `feed@1`) are stable API: change them only with a changelog entry.
