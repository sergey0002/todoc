---
id: "doc:projects/todoc/plan/test-coverage-comprehensive.md"
title: "Полное покрытие тестами: CLI контрактные, property-based, интеграционные, mutation testing"
doc_type: plan
lang: ru
created: 2026-12-04
updated: 2026-12-09
---

# Полное покрытие тестами: CLI контрактные, property-based, интеграционные, mutation testing — план реализации

> **Исполнителю (агенту):** план самодостаточен — читай его, а не историю сессии.
> Работай по задачам сверху вниз; шаги отмечаются чекбоксами (`- [ ]`) в том же
> коммите, который делает шаг. Начинай всегда с первого неотмеченного.

**Цель:** Добавить 4 слоя тестирования поверх существующих unit-тестов (397 тестов, 100% coverage), чтобы агент не натыкался на сюрпризы в CLI: контрактные CLI тесты, property-based тесты парсеров/валидаторов, интеграционные сценарии end-to-end, mutation testing gate.

**Спека:** AGENTS.md правило 3 (баг = фрикция агента), P15 (guidance в output envelope), существующий `tests/cli/test_unified_e2e.py` как основа CLI контрактного слоя.

**Стек:** pytest, hypothesis, mutmut, pytest-snapshot, subprocess (real CLI), tempfile/git для интеграционных сценариев.

## 1. Критерии успеха

1. **CLI Contract**: все 40+ подкоманд `todoc` имеют параметризованные тесты в `test_unified_e2e.py` — проверяют `ok`, `diagnostics[].code`, `guidance.mode`, `next_actions.argv` (исполнимые).
2. **Property-Based**: hypothesis тесты для 6 критических парсеров (front matter YAML-lite, markdown sections, CSV/JSON records, `.todocignore` patterns, paths/urls, paging cursors) — 0 flaky, 0 crashes на 10k+ генерациях.
3. **Integration Scenarios**: 8 end-to-end сценариев (`docs new→edit→sync→validate`, `records create→query→update→delete`, `docs move` с rewrite ссылок, `skills attach→tree→read→import`, параллельные `sync`, 10k docs load, git history preservation, broken pipe handling) — все проходят в CI.
4. **Mutation Testing**: `mutmut run --paths-to-mutate=src/todoc` — ≥90% killed mutants, 0 surviving в `cli.py`, `application/validator.py`, `typing_system/resolver.py`.

## 2. Вне скоупа

- Нагрузочные бенчмарки (отдельный план: `plan/performance-benchmarks.md`)
- Fuzzing внешних входов (API, сеть) — todoc CLI-only
- Property тесты для UI/TUI (нет UI)
- Mutation testing для тестового кода (только `src/todoc`)

## 3. Глобальные ограничения

- Python 3.11+, зависимости: `hypothesis>=6.100`, `mutmut>=2.4`, `pytest-snapshot>=0.8` — в `[project.optional-dependencies]` под `test-full`.
- Все новые тесты в `tests/` следуют структуре: `tests/contract/`, `tests/property/`, `tests/integration/`, `tests/mutation/`.
- CLI тесты используют **только** `subprocess.run([sys.executable, '-m', 'todoc', ...])` — никаких прямых импортов CLI функций.
- Output envelope schema v2 — обязательная валидация в каждом контрактном тесте.
- Гейт CI: `pytest -q && coverage --fail-under=100 && mutmut run --paths-to-mutate=src/todoc --runner="pytest -q" --min-ms=90`.

## 4. Архитектура и файловая карта

```
tests/
├── contract/                    # CLI контрактные тесты (расширение test_unified_e2e.py)
│   ├── conftest.py              # фикстуры: run_cli, envelope_schema, snapshot
│   ├── test_docs_commands.py    # docs new/list/read/search/tree/move/sync/edit
│   ├── test_records_commands.py # records list/read/create/query
│   ├── test_skills_commands.py  # skills tree/read/attach/validate
│   ├── test_types_commands.py   # types list/prompt/check-config
│   ├── test_trace_commands.py   # trace stats/tail
│   ├── test_validate_command.py # validate --all
│   └── test_global_flags.py     # --output, --root, --help, --version
├── property/                    # Property-based тесты (hypothesis)
│   ├── conftest.py
│   ├── test_front_matter.py     # YAML-lite парсер roundtrip, edge cases
│   ├── test_markdown_sections.py # section parsing, line ranges, budget
│   ├── test_csv_json_records.py  # CSV/JSON records serialize/deserialize
│   ├── test_todocignore.py       # ignore patterns, negation, precedence
│   ├── test_paths_urls.py        # path resolution, unsafe detection, symlinks
│   └── test_paging_cursors.py    # cursor encode/decode, ordering, limits
├── integration/                 # End-to-end сценарии (реальная ФС + git)
│   ├── conftest.py              # temp git repo, dataset fixture
│   ├── test_docs_lifecycle.py   # new→edit→sync→validate→move→delete
│   ├── test_records_lifecycle.py # create→query→update→delete→relations
│   ├── test_docs_move_rewrite.py # move с rewrite ссылок, history, rollback
│   ├── test_skills_workflow.py   # attach→tree→read→import→mute
│   ├── test_parallel_sync.py     # 2+ процесса sync одного датасета
│   ├── test_large_dataset.py     # 10k docs: paging, search, memory
│   ├── test_git_history.py       # history events, journal, rollback
│   └── test_broken_pipe.py       # SIGPIPE handling, stdout closure
└── mutation/                    # Mutation testing конфиг
    ├── mutmut_config.py         # исключения, таймауты
    └── README.md                # как запускать, интерпретировать

pyproject.toml                   # + [project.optional-dependencies] test-full
.github/workflows/test-full.yml  # CI gate с mutmut
```

## 5. Задачи

### Задача 1: Инфраструктура и зависимости

**Файлы:**
- Create: `pyproject.toml` (добавить `[project.optional-dependencies] test-full`)
- Create: `tests/contract/conftest.py`
- Create: `tests/property/conftest.py`
- Create: `tests/integration/conftest.py`
- Create: `tests/mutation/mutmut_config.py`
- Modify: `.github/workflows/ci.yml` (добавить job `test-full` с mutmut)

**Интерфейсы:**
- Consumes: существующий `pytest.ini`, `pyproject.toml` (test deps)
- Produces: фикстуры `run_cli`, `dataset_root`, `git_repo`, `envelope_schema`, `snapshot`

- [ ] **Шаг 1: добавить зависимости в pyproject.toml**

```toml
[project.optional-dependencies]
test-full = [
    "hypothesis>=6.100",
    "mutmut>=2.4",
    "pytest-snapshot>=0.8",
    "pytest-xdist>=3.5",  # параллельные интеграционные
]
```

Run: `cd /home/newuser/projects/todoc && .venv/bin/python -m pip install -e '.[test-full]'`
Expected: установка без конфликтов

- [ ] **Шаг 2: создать conftest.py для contract тестов с run_cli фикстурой**

```python
# tests/contract/conftest.py
import subprocess, sys, json, jsonschema
from pathlib import Path
import pytest

ENVELOPE_SCHEMA = {
    "type": "object",
    "required": ["schema_version", "ok", "data", "diagnostics", "next_actions", "guidance"],
    "properties": {
        "schema_version": {"const": 2},
        "ok": {"type": "boolean"},
        "data": {"type": "object"},
        "diagnostics": {"type": "array"},
        "next_actions": {"type": "array"},
        "guidance": {"type": "object"},
    },
}

@pytest.fixture
def run_cli(tmp_path):
    def _run(*args, root=None, input_data=None, env=None):
        cmd = [sys.executable, '-m', 'todoc', *args]
        if root:
            cmd.extend(['--root', str(root)])
        result = subprocess.run(cmd, capture_output=True, text=True, input=input_data, env=env)
        try:
            data = json.loads(result.stdout)
        except json.JSONDecodeError:
            data = {"_raw_stdout": result.stdout, "_raw_stderr": result.stderr}
        return {"returncode": result.returncode, "stdout": result.stdout, "stderr": result.stderr, "data": data}
    return _run

@pytest.fixture
def envelope_schema():
    return ENVELOPE_SCHEMA

@pytest.fixture
def validate_envelope(envelope_schema):
    def _validate(data):
        jsonschema.validate(data, envelope_schema)
    return _validate
```

Run: `pytest tests/contract/conftest.py -v --collect-only`
Expected: collected 0 items (conftest only)

- [ ] **Шаг 3: создать conftest.py для integration с git repo fixture**

```python
# tests/integration/conftest.py
import subprocess, tempfile, shutil
from pathlib import Path
import pytest

@pytest.fixture
def git_repo(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    subprocess.run(["git", "init"], cwd=repo, check=True, capture_output=True)
    subprocess.run(["git", "config", "user.email", "test@test"], cwd=repo, check=True)
    subprocess.run(["git", "config", "user.name", "Test"], cwd=repo, check=True)
    # init demo dataset structure
    (repo / "demo").mkdir()
    (repo / "demo" / ".todoc").mkdir(parents=True)
    # copy minimal .todoc config from demo
    # ... (impl)
    return repo

@pytest.fixture
def dataset_root(git_repo):
    return git_repo / "demo"
```

Run: `pytest tests/integration/conftest.py -v --collect-only`
Expected: collected 0 items

- [ ] **Шаг 4: создать mutmut конфиг**

```python
# tests/mutation/mutmut_config.py
from mutmut import config

config.mutation_runner = "pytest -q"
config.tests_dir = "tests/"
config.paths_to_mutate = ["src/todoc/"]
config.runner_timeout = 30
config.max_mutations = 2000
config.suspend_after = 50  # для CI
```

Run: `cd /home/newuser/projects/todoc && .venv/bin/python -m mutmut --help`
Expected: mutmut видит конфиг

- [ ] **Шаг 5: добавить CI job test-full в .github/workflows/ci.yml**

```yaml
test-full:
  runs-on: ubuntu-latest
  steps:
    - uses: actions/checkout@v4
    - uses: actions/setup-python@v5
      with: {python-version: '3.12'}
    - run: pip install -e '.[test-full]'
    - run: pytest -q
    - run: coverage run --branch --source=src/todoc -m pytest -q
    - run: coverage report --fail-under=100
    - run: mutmut run --paths-to-mutate=src/todoc --min-ms=90
```

Run: `git add .github/workflows/ci.yml && git commit -m "ci: add test-full job with mutmut"`
Expected: commit created

- [ ] **Шаг 6: коммит инфраструктуры**

```bash
git add pyproject.toml tests/contract/conftest.py tests/property/conftest.py tests/integration/conftest.py tests/mutation/mutmut_config.py .github/workflows/ci.yml
git commit -m "test: add infrastructure for contract/property/integration/mutation layers"
```

---

### Задача 2: CLI контрактные тесты — docs команды

**Файлы:**
- Create: `tests/contract/test_docs_commands.py`
- Modify: `tests/cli/test_unified_e2e.py` (мигрировать существующие docs тесты)

**Интерфейсы:**
- Consumes: `run_cli`, `validate_envelope`, `envelope_schema` из conftest
- Produces: покрытие всех docs подкоманд с валидацией envelope

- [ ] **Шаг 1: написать параметризованный тест для `docs list`**

```python
# tests/contract/test_docs_commands.py
import pytest
import jsonschema

DOCS_LIST_CASES = [
    (["docs", "list", "--type", "plan", "--limit", "5"], True, None),
    (["docs", "list", "--type", "unknown-type", "--limit", "5"], False, "docs.unknown_type"),
    (["docs", "list", "--status", "open", "--limit", "5"], True, None),
    (["docs", "list", "--status", "invalid-status", "--limit", "5"], False, "docs.unknown_status"),
    (["docs", "list", "--fields", "id,title,status", "--limit", "10"], True, None),
    (["docs", "list", "--fields", "nonexistent", "--limit", "5"], False, "fields.unknown"),
    (["docs", "list", "--output", "table", "--limit", "3"], True, None),
    (["docs", "list", "--output", "markdown", "--limit", "3"], True, None),
]

@pytest.mark.parametrize("args,should_ok,expected_code", DOCS_LIST_CASES)
def test_docs_list_contract(run_cli, validate_envelope, args, should_ok, expected_code):
    result = run_cli(*args, root="demo")
    validate_envelope(result["data"])
    assert result["data"]["ok"] == should_ok
    if expected_code:
        codes = [d["code"] for d in result["data"]["diagnostics"]]
        assert expected_code in codes, f"Expected {expected_code} in {codes}"
    # guidance mode check
    if not should_ok:
        assert result["data"]["guidance"]["mode"] == "on_error"
        assert result["data"]["guidance"]["items"]
        for item in result["data"]["guidance"]["items"]:
            assert "hint" in item
    # next_actions.argv executable check
    for action in result["data"]["next_actions"]:
        assert "argv" in action and isinstance(action["argv"], list)
        assert action["argv"][0] == "todoc"
```

Run: `pytest tests/contract/test_docs_commands.py::test_docs_list_contract -v`
Expected: FAIL (тест написан, реализация в CLI уже есть — должен пройти)

- [ ] **Шаг 2: аналогичные параметризованные тесты для `docs search`, `docs read`, `docs tree`, `docs new`, `docs move`, `docs sync`, `docs edit`**

```python
DOCS_SEARCH_CASES = [
    (["docs", "search", "--query", "план", "--limit", "5"], True, None),
    (["docs", "search", "--query", "", "--limit", "5"], True, None),  # bug-docs-search-empty-query: ok:true, total:0
    (["docs", "search", "--type", "plan", "--query", "лимит"], True, None),
    (["docs", "search", "--type", "unknown", "--query", "x"], True, None),  # пустой результат, не ошибка
]

DOCS_READ_CASES = [
    (["docs", "read", "--id", "doc:plan/implementation-plan.md"], True, None),
    (["docs", "read", "--id", "doc:plan/implementation-plan.md", "--section", "Цель"], True, None),
    (["docs", "read", "--id", "doc:plan/implementation-plan.md", "--section", "NotExist"], False, "docs.section_not_found"),
    (["docs", "read", "--id", "nonexistent"], False, "docs.not_found"),
]

DOCS_TREE_CASES = [
    (["docs", "tree", "--max-depth", "2", "--limit", "50"], True, None),
    (["docs", "tree", "--within", "plan", "--limit", "200"], True, None),
]

# ... аналогично для new, move, sync, edit
```

Run: `pytest tests/contract/test_docs_commands.py -v`
Expected: все PASS (CLI уже реализован)

- [ ] **Шаг 3: тесты глобальных флагов `--output`, `--root`, `--help`, `--version`**

```python
GLOBAL_FLAGS_CASES = [
    (["--output", "json", "docs", "list", "--limit", "1"], True, "json"),
    (["--output", "table", "docs", "list", "--limit", "1"], True, "table"),
    (["--output", "markdown", "docs", "list", "--limit", "1"], True, "markdown"),
    (["--output", "invalid", "docs", "list"], False, "usage.error"),
    (["--root", "/nonexistent", "docs", "list"], False, "root.not_found"),
    (["--help"], True, None),
    (["--version"], True, None),
]

@pytest.mark.parametrize("args,should_ok,expected_format", GLOBAL_FLAGS_CASES)
def test_global_flags(run_cli, validate_envelope, args, should_ok, expected_format):
    result = run_cli(*args)
    validate_envelope(result["data"])
    assert result["data"]["ok"] == should_ok
```

Run: `pytest tests/contract/test_docs_commands.py::test_global_flags -v`
Expected: PASS

- [ ] **Шаг 4: мигрировать тесты из `tests/cli/test_unified_e2e.py` в новые файлы по категориям**

Run: `pytest tests/contract/ -v`
Expected: все PASS, покрытие всех docs/records/skills/types/trace/validate команд

- [ ] **Шаг 5: коммит**

```bash
git add tests/contract/test_docs_commands.py tests/contract/test_records_commands.py tests/contract/test_skills_commands.py tests/contract/test_types_commands.py tests/contract/test_trace_commands.py tests/contract/test_validate_command.py tests/contract/test_global_flags.py
git commit -m "test: add CLI contract tests for all commands with envelope validation"
```

---

### Задача 3: Property-based тесты (hypothesis)

**Файлы:**
- Create: `tests/property/test_front_matter.py`
- Create: `tests/property/test_markdown_sections.py`
- Create: `tests/property/test_csv_json_records.py`
- Create: `tests/property/test_todocignore.py`
- Create: `tests/property/test_paths_urls.py`
- Create: `tests/property/test_paging_cursors.py`

**Интерфейсы:**
- Consumes: внутренние модули парсеров (`src/todoc/adapters/formats/markdown.py`, `src/todoc/adapters/filesystem/ignore.py`, `src/todoc/application/paging.py`)
- Produces: confidence в edge cases парсеров

- [ ] **Шаг 1: front matter YAML-lite roundtrip**

```python
# tests/property/test_front_matter.py
from hypothesis import given, strategies as st, settings
from todoc.adapters.formats.markdown import parse_front_matter, render_front_matter

@settings(max_examples=5000, deadline=None)
@given(st.dictionaries(
    st.text(min_size=1, max_size=50).filter(lambda x: '\n' not in x and ':' not in x),
    st.one_of(
        st.text(max_size=200),
        st.integers(),
        st.floats(allow_nan=False, allow_infinity=False),
        st.booleans(),
        st.none(),
        st.lists(st.text(max_size=50), max_size=10),
        st.dictionaries(st.text(max_size=20), st.text(max_size=50), max_size=5),
    ),
    max_size=20
))
def test_front_matter_roundtrip(data):
    rendered = render_front_matter(data)
    parsed, _ = parse_front_matter(rendered)
    # нормализация: YAML может менять типы (int->float, null->None)
    assert _normalize(parsed) == _normalize(data)

def _normalize(obj):
    if isinstance(obj, dict):
        return {k: _normalize(v) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [_normalize(v) for v in obj]
    elif isinstance(obj, float) and obj == int(obj):
        return int(obj)
    return obj
```

Run: `pytest tests/property/test_front_matter.py -v`
Expected: PASS, 0 errors на 5000 примеров

- [ ] **Шаг 2: markdown sections parsing (section headers, line ranges, budget)**

```python
# tests/property/test_markdown_sections.py
from hypothesis import given, strategies as st, settings
from todoc.adapters.formats.markdown import extract_sections, find_section

@settings(max_examples=2000)
@given(st.lists(st.tuples(
    st.text(alphabet=st.characters(blacklist_categories=('Cc',)), min_size=1, max_size=30).filter(lambda x: '\n' not in x),
    st.text(max_size=500),
), max_size=20))
def test_sections_roundtrip(sections):
    md = "\n\n".join(f"# {title}\n{body}" for title, body in sections)
    extracted = extract_sections(md)
    assert len(extracted) == len(sections)
    for (title, body), (ex_title, ex_body, ex_start, ex_end) in zip(sections, extracted):
        assert ex_title == title
        assert ex_body.strip() == body.strip()

@settings(max_examples=1000)
@given(
    st.text(alphabet=st.characters(blacklist_categories=('Cc',)), min_size=1, max_size=100),
    st.integers(min_value=1, max_value=1000),
    st.integers(min_value=0, max_value=100),
)
def test_find_section_budget(title_query, budget, total_lines):
    # генерируем документ с известной секцией
    md = f"# {title_query}\n" + "\n".join(f"line {i}" for i in range(total_lines))
    result = find_section(md, title_query, budget=budget)
    assert result is not None
    assert len(result.lines) <= budget
    assert result.section_total_lines == total_lines + 1
```

Run: `pytest tests/property/test_markdown_sections.py -v`
Expected: PASS

- [ ] **Шаг 3: CSV/JSON records serialize/deserialize**

```python
# tests/property/test_csv_json_records.py
from hypothesis import given, strategies as st, settings
from todoc.adapters.formats.csvfmt import csv_to_records, records_to_csv
from todoc.adapters.formats.jsonfmt import json_to_records, records_to_json

@settings(max_examples=2000)
@given(st.lists(st.dictionaries(
    st.text(min_size=1, max_size=20).filter(lambda x: ',' not in x and '\n' not in x),
    st.one_of(st.text(max_size=100), st.integers(), st.floats(allow_nan=False), st.booleans()),
    min_size=1, max_size=10
), max_size=50))
def test_csv_roundtrip(records):
    if not records:
        return
    csv_data = records_to_csv(records)
    parsed = csv_to_records(csv_data)
    assert len(parsed) == len(records)
    for orig, parsed_rec in zip(records, parsed):
        assert _normalize(orig) == _normalize(parsed_rec)

@settings(max_examples=2000)
@given(st.lists(st.dictionaries(
    st.text(min_size=1, max_size=20),
    st.one_of(st.text(max_size=100), st.integers(), st.floats(allow_nan=False), st.booleans(), st.none()),
    min_size=1, max_size=10
), max_size=50))
def test_json_roundtrip(records):
    json_data = records_to_json(records)
    parsed = json_to_records(json_data)
    assert len(parsed) == len(records)
    for orig, parsed_rec in zip(records, parsed):
        assert _normalize(orig) == _normalize(parsed_rec)
```

Run: `pytest tests/property/test_csv_json_records.py -v`
Expected: PASS

- [ ] **Шаг 4: .todocignore patterns (negation, precedence, glob matching)**

```python
# tests/property/test_todocignore.py
from hypothesis import given, strategies as st, settings
from todoc.adapters.filesystem.ignore import match_path

@settings(max_examples=5000)
@given(
    st.lists(st.text(alphabet=st.characters(whitelist_categories=('L', 'N', 'Pd', 'Pc')), min_size=1, max_size=30), max_size=20),
    st.text(alphabet=st.characters(whitelist_categories=('L', 'N', 'Pd', 'Pc')), min_size=1, max_size=100),
)
def test_ignore_patterns(patterns, path):
    # patterns: список строк правил .todocignore
    # path: тестируемый путь
    # проверяем: детерминированность, нет crashes
    result = match_path(patterns, path)
    assert isinstance(result, bool)

# специфичные кейсы
def test_negation_precedence():
    patterns = ["*.log", "!important.log"]
    assert match_path(patterns, "debug.log") == True   # ignored
    assert match_path(patterns, "important.log") == False  # not ignored
    assert match_path(patterns, "other.txt") == False

def test_directory_precedence():
    patterns = ["build/", "!build/keep/"]
    assert match_path(patterns, "build/output.txt") == True
    assert match_path(patterns, "build/keep/file.txt") == False
```

Run: `pytest tests/property/test_todocignore.py -v`
Expected: PASS

- [ ] **Шаг 5: paths/urls resolution, unsafe detection, symlinks**

```python
# tests/property/test_paths_urls.py
from hypothesis import given, strategies as st, settings
from todoc.adapters.filesystem.ignore import is_safe_path, resolve_within_root

@settings(max_examples=5000)
@given(st.text(min_size=1, max_size=200))
def test_is_safe_path_no_crash(path):
    # не должно падать на любом вводе
    result = is_safe_path(path)
    assert isinstance(result, bool)

@settings(max_examples=2000)
@given(
    st.text(min_size=1, max_size=100).filter(lambda x: '\0' not in x),
    st.text(min_size=1, max_size=100).filter(lambda x: '\0' not in x),
)
def test_resolve_within_root(root, rel):
    try:
        result = resolve_within_root(root, rel)
        assert result.is_relative_to(root) or result == root
    except (ValueError, OSError):
        pass  # ожидаемо для unsafe путей
```

Run: `pytest tests/property/test_paths_urls.py -v`
Expected: PASS

- [ ] **Шаг 6: paging cursors encode/decode, ordering, limits**

```python
# tests/property/test_paging_cursors.py
from hypothesis import given, strategies as st, settings
from todoc.application.paging import encode_cursor, decode_cursor, Cursor

@settings(max_examples=5000)
@given(
    st.integers(min_value=0, max_value=10000),
    st.integers(min_value=1, max_value=1000),
    st.sampled_from(["asc", "desc"]),
    st.dictionaries(st.text(max_size=20), st.text(max_size=50), max_size=10),
)
def test_cursor_roundtrip(offset, limit, order, extra):
    cursor = Cursor(offset=offset, limit=limit, order=order, extra=extra)
    encoded = encode_cursor(cursor)
    decoded = decode_cursor(encoded)
    assert decoded.offset == offset
    assert decoded.limit == limit
    assert decoded.order == order
    assert decoded.extra == extra

@settings(max_examples=1000)
@given(st.text(max_size=200))
def test_decode_invalid_cursor(s):
    # не должно падать на мусорном вводе
    try:
        decode_cursor(s)
    except (ValueError, TypeError):
        pass
```

Run: `pytest tests/property/test_paging_cursors.py -v`
Expected: PASS

- [ ] **Шаг 7: коммит property тестов**

```bash
git add tests/property/
git commit -m "test: add property-based tests for parsers, ignore, paths, paging"
```

---

### Задача 4: Интеграционные end-to-end сценарии

**Файлы:**
- Create: `tests/integration/test_docs_lifecycle.py`
- Create: `tests/integration/test_records_lifecycle.py`
- Create: `tests/integration/test_docs_move_rewrite.py`
- Create: `tests/integration/test_skills_workflow.py`
- Create: `tests/integration/test_parallel_sync.py`
- Create: `tests/integration/test_large_dataset.py`
- Create: `tests/integration/test_git_history.py`
- Create: `tests/integration/test_broken_pipe.py`

**Интерфейсы:**
- Consumes: `git_repo`, `dataset_root`, `run_cli` (через subprocess), реальный CLI
- Produces: confidence в полных workflows, git history, concurrency

- [ ] **Шаг 1: docs lifecycle (new→edit→sync→validate→move→delete)**

```python
# tests/integration/test_docs_lifecycle.py
def test_docs_full_lifecycle(git_repo, dataset_root, run_cli):
    # 1. new
    result = run_cli("docs", "new", "--apply", "--type", "plan", "--title", "Test Plan", "--dir", "plan", root=dataset_root)
    assert result["data"]["ok"]
    doc_id = result["data"]["result"]["id"]
    doc_path = result["data"]["result"]["path"]

    # 2. read
    result = run_cli("docs", "read", "--id", doc_id, root=dataset_root)
    assert result["data"]["ok"]

    # 3. edit (прямое редактирование файла + sync)
    full_path = dataset_root / doc_path
    content = full_path.read_text()
    new_content = content.replace("Test Plan", "Updated Plan")
    full_path.write_text(new_content)
    result = run_cli("sync", "--root", str(dataset_root), doc_path)
    assert result["data"]["ok"]

    # 4. validate
    result = run_cli("validate", "--root", str(dataset_root), "--all")
    assert result["data"]["ok"]

    # 5. move
    result = run_cli("docs", "move", "--root", str(dataset_root), "--id", doc_id, "--to", "plan/moved-plan.md")
    assert result["data"]["ok"]

    # 6. delete (через move в archive или rm)
    # ... проверка что документ перемещён/удалён, история сохранена
```

Run: `pytest tests/integration/test_docs_lifecycle.py -v`
Expected: PASS

- [ ] **Шаг 2: records lifecycle (create→query→update→delete→relations)**

```python
# tests/integration/test_records_lifecycle.py
def test_records_full_lifecycle(git_repo, dataset_root, run_cli):
    # create entity_type via queue install or custom
    # create record
    # query
    # update
    # delete
    # verify relations integrity
```

Run: `pytest tests/integration/test_records_lifecycle.py -v`
Expected: PASS

- [ ] **Шаг 3: docs move с rewrite ссылок, history, rollback**

```python
# tests/integration/test_docs_move_rewrite.py
def test_docs_move_rewrites_links(git_repo, dataset_root, run_cli):
    # создаем doc A с ссылкой на doc B
    # move doc B
    # проверяем что ссылка в A обновилась
    # проверяем history event kind=docs.move
    # rollback через history
```

Run: `pytest tests/integration/test_docs_move_rewrite.py -v`
Expected: PASS

- [ ] **Шаг 4: skills workflow (attach→tree→read→import→mute)**

```python
# tests/integration/test_skills_workflow.py
def test_skills_workflow(git_repo, dataset_root, run_cli):
    # attach skills dir
    # tree shows skills
    # read skill
    # import (dispatcher)
    # mute/unmute
```

Run: `pytest tests/integration/test_skills_workflow.py -v`
Expected: PASS

- [ ] **Шаг 5: параллельные sync (2+ процесса, locks, race conditions)**

```python
# tests/integration/test_parallel_sync.py
import multiprocessing, time

def test_parallel_sync_no_corruption(git_repo, dataset_root, run_cli):
    def sync_worker(worker_id):
        # каждый воркер создаёт/редактирует свой документ
        # sync
        return worker_id

    with multiprocessing.Pool(4) as pool:
        results = pool.map(sync_worker, range(4))

    # validate после всех
    result = run_cli("validate", "--root", str(dataset_root), "--all")
    assert result["data"]["ok"]
    # нет lock errors, нет corrupted index
```

Run: `pytest tests/integration/test_parallel_sync.py -v`
Expected: PASS

- [ ] **Шаг 6: большой датасет (10k docs: paging, search, memory)**

```python
# tests/integration/test_large_dataset.py
@pytest.mark.slow
def test_large_dataset_performance(git_repo, dataset_root, run_cli):
    # создать 10k plan документов через цикл
    # проверить paging: list --limit 100, next_cursor
    # проверить search производительность
    # проверить память < 500MB
```

Run: `pytest tests/integration/test_large_dataset.py -v -m slow`
Expected: PASS (в CI может быть отдельный job)

- [ ] **Шаг 7: git history preservation (events, journal, rollback)**

```python
# tests/integration/test_git_history.py
def test_git_history_preserved(git_repo, dataset_root, run_cli):
    # серию операций: new, edit, move, sync
    # проверить git log --oneline имеет коммиты
    # проверить .todoc/history/events.jsonl имеет события
    # rollback через history revert
```

Run: `pytest tests/integration/test_git_history.py -v`
Expected: PASS

- [ ] **Шаг 8: broken pipe handling (SIGPIPE, stdout closure)**

```python
# tests/integration/test_broken_pipe.py
import signal, subprocess, sys

def test_broken_pipe_handling(dataset_root):
    # запустить todoc docs list --limit 10000 | head -5
    # не должно падать с broken pipe error
    proc = subprocess.Popen([sys.executable, '-m', 'todoc', 'docs', 'list', '--limit', '10000', '--root', str(dataset_root)],
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    stdout, _ = proc.communicate(input=b'', timeout=5)
    # head закрывает pipe — процесс должен завершиться корректно
    assert proc.returncode in (0, -signal.SIGPIPE, 141)  # 141 = SIGPIPE
```

Run: `pytest tests/integration/test_broken_pipe.py -v`
Expected: PASS

- [ ] **Шаг 9: коммит интеграционных тестов**

```bash
git add tests/integration/
git commit -m "test: add integration e2e scenarios for all critical workflows"
```

---

### Задача 5: Mutation Testing Gate

**Файлы:**
- Modify: `tests/mutation/mutmut_config.py` (настройка исключений)
- Modify: `.github/workflows/ci.yml` (mutmut job с порогом)

**Интерфейсы:**
- Consumes: mutmut, pytest
- Produces: ≥90% killed mutants, CI gate

- [ ] **Шаг 1: запустить mutmut локально, проанализировать выживших**

```bash
cd /home/newuser/projects/todoc
.venv/bin/python -m mutmut run --paths-to-mutate=src/todoc --runner="pytest -q" --min-ms=90
.venv/bin/python -m mutmut results
```

Run: ожидаем увидеть surviving mutants

- [ ] **Шаг 2: добавить тесты для выживших мутантов в критических модулях**

Критические модули (0 surviving):
- `src/todoc/cli.py` — CLI wiring, envelope construction
- `src/todoc/application/validator.py` — validation logic
- `src/todoc/typing_system/resolver.py` — type resolution
- `src/todoc/application/sync.py` — sync logic
- `src/todoc/application/move_rewrite.py` — link rewriting

Для каждого surviving mutant — добавить конкретный тест (unit/contract/property), который его убивает.

- [ ] **Шаг 3: настроить mutmut конфиг с исключениями для некритичных**

```python
# tests/mutation/mutmut_config.py
config.exclude = [
    "src/todoc/__main__.py",
    "src/todoc/composition.py",
    "src/todoc/ports/*",
]
```

- [ ] **Шаг 4: обновить CI gate с порогом 90%**

```yaml
# .github/workflows/ci.yml
- name: Mutation testing
  run: |
    mutmut run --paths-to-mutate=src/todoc --runner="pytest -q" --min-ms=90
    mutmut results --threshold=90
```

- [ ] **Шаг 5: коммит mutation gate**

```bash
git add tests/mutation/mutmut_config.py .github/workflows/ci.yml
git commit -m "test: add mutation testing gate with 90% threshold"
```

---

### Задача 6: Регрессионный генератор из баг-репортов

**Файлы:**
- Create: `tools/bug_to_test.py` (скрипт: баг-репорт → тест в test_unified_e2e.py)
- Modify: `tests/contract/test_regression.py` (автогенерируемые тесты)

**Интерфейсы:**
- Consumes: баг-репорты в `demo/bugs/` с полем `steps` (точные команды)
- Produces: тест для каждого `status: open|triaged` баг-репорта

- [ ] **Шаг 1: написать скрипт парсинга баг-репортов**

```python
# tools/bug_to_test.py
import frontmatter, re
from pathlib import Path

def extract_cli_commands(bug_path):
    """Извлекает команды из секции 'Шаги воспроизведения' баг-репорта."""
    post = frontmatter.load(bug_path)
    content = post.content
    # ищем блоки кода с bash/todoc командами
    commands = re.findall(r'```(?:bash|sh)\n(todoc .+?)\n```', content, re.DOTALL)
    return commands

def generate_test(bug_id, commands, expected_diagnostics):
    """Генерирует pytest тест для баг-репорта."""
    # template...
```

Run: `python tools/bug_to_test.py --help`
Expected: usage

- [ ] **Шаг 2: запустить на всех open баг-репортах, сгенерировать тесты**

```bash
python tools/bug_to_test.py --bugs-dir demo/bugs --output tests/contract/test_regression.py
```

Run: `pytest tests/contract/test_regression.py -v`
Expected: PASS (баги уже фиксены) или FAIL (если баг не фиксен — тест показывает ожидаемое поведение)

- [ ] **Шаг 3: добавить в CI как отдельный шаг**

```yaml
- name: Generate regression tests from bug reports
  run: python tools/bug_to_test.py --bugs-dir demo/bugs --output tests/contract/test_regression.py
```

- [ ] **Шаг 4: коммит**

```bash
git add tools/bug_to_test.py tests/contract/test_regression.py .github/workflows/ci.yml
git commit -m "test: add bug-report to regression test generator"
```

---

## 6. Definition of Done

- [ ] Все 4 слоя тестов добавлены и проходят в CI
- [ ] `pytest -q` — 0 failed (unit + contract + property + integration)
- [ ] `coverage run --branch --source=src/todoc -m pytest -q && coverage report --fail-under=100` — 100%
- [ ] `mutmut run --paths-to-mutate=src/todoc --min-ms=90` — ≥90% killed, 0 surviving в критических модулях
- [ ] CLI контрактные тесты покрывают все 40+ подкоманд с валидацией envelope v2
- [ ] Property тесты: 0 crashes на 10k+ генерациях для 6 парсеров
- [ ] Интеграционные: 8 сценариев end-to-end проходят (включая параллельные sync, 10k docs)
- [ ] Регрессионные тесты автогенерируются из баг-репортов
- [ ] Документация: `tests/README.md` с описанием слоёв, как запускать, как добавлять тесты
- [ ] CI pipeline: `test-full` job зелёный

## 7. Риски и митигации

| Риск | Вероятность | Влияние | Митигация | Владелец |
|------|-------------|---------|-----------|----------|
| Property тесты flaky на CI (hypothesis database) | Средняя | Низкая | `--hypothesis-profile=ci` с фиксированным seed, `database=sqlite` в репо | Test owner |
| Integration тесты медленные (>5 мин) | Высокая | Средняя | `@pytest.mark.slow` + отдельный CI job, xdist для параллелизма | Test owner |
| Mutmut слишком медленный (>30 мин) | Высокая | Высокая | `--suspend-after=50` в CI, полный прогон только на main, кэш mutmut | Test owner |
| CLI тесты ломаются при изменении output envelope | Средняя | Высокая | Schema v2 зафиксирован, breaking changes → major version, тесты как контракт | CLI owner |
| Генерация тестов из баг-репортов создаёт шум | Низкая | Низкая | Только для `status: open|triaged`, review перед коммитом | Test owner |

## 8. Прогресс и отклонения

<!-- Resume-безопасность: исполнитель новой сессии начинает с первого
     неотмеченного чекбокса и читает этот раздел. Любое отклонение от плана —
     здесь: что не собралось, какой тест оказался неверным, какой подход выбран
     вместо планового и почему. Шаги задним числом не переписывать. -->