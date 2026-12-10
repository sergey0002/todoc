---
id: "doc:projects/todoc/plan/cross-platform-remaining-bugs-fix.md"
title: "Кроссплатформенный мягкий фикс остатка багов Windows: точка входа, POSIX-пути, тесты истории"
doc_type: plan
lang: ru
status: active
status_basis: "План открыт пользователем 2026-12-05 для закрытия bug-cli-not-reachable-from-harness, bug-cli-returns-windows-paths-with-backslash, bug-history-tests-windows-chmod-line-endings без изменения поведения на Linux"
tags: [plan, bugs, cross-platform, windows, linux, paths, history, bootstrap]
related: ["[[open-bug-backlog-closure]]", "[[bug-cli-not-reachable-from-harness]]", "[[bug-cli-returns-windows-paths-with-backslash]]", "[[bug-history-tests-windows-chmod-line-endings]]"]
created: 2026-12-05
updated: 2026-12-09
---

# Кроссплатформенный мягкий фикс остатка багов Windows: точка входа, POSIX-пути, тесты истории — план реализации

> **Исполнителю (агенту):** план самодостаточен — читай его, а не историю сессии.
> Работай по задачам сверху вниз; шаги отмечаются чекбоксами (`- [ ]`) в том же
> коммите, который делает шаг. Начинай всегда с первого неотмеченного.

**Цель:** закрыть [[bug-cli-not-reachable-from-harness]], [[bug-cli-returns-windows-paths-with-backslash]] и [[bug-history-tests-windows-chmod-line-endings]] так, чтобы результат одинаково
корректно работал на Linux и на Windows, не меняя существующего поведения CLI
на Linux.
**Спека:** `demo/bugs/bug-cli-not-reachable-from-harness.md`,
`demo/bugs/bug-cli-returns-windows-paths-with-backslash.md`,
`demo/bugs/bug-history-tests-windows-chmod-line-endings.md`;
аудит-вердикты — в «Заметках»/«Закрытие» соответствующих репортов (2026-12-05).
**Стек:** Python 3.11+, Click, pytest, bash + PowerShell launchers, git. Без новых
runtime-зависимостей.

> **Контекст аудита (2026-12-05):** [[bug-no-runtime-contract-for-windows-wsl-harness]], [[bug-unicode-encode-error-windows-stdout]], [[bug-windows-path-separator-test-failure]], [[bug-history-revert-line-endings-windows]] уже закрыты как
> `fixed` — их трогать не нужно. Остались три: [[bug-cli-not-reachable-from-harness]] (чистый клон падает на
> `pathspec`), [[bug-cli-returns-windows-paths-with-backslash]] (остаток native-путей в `changes.py`), [[bug-history-tests-windows-chmod-line-endings]]
> (Windows-хрупкость тестов истории: chmod и CRLF). Все три — не про Linux-баги,
> а про отсутствие явного кроссплатформенного контракта.

## 1. Критерии успеха

1. В чистом клоне (`git clone … && cd …`) команда `tools/bootstrap.sh --version`
   печатает `todoc, version 0.1.0` без ручных шагов: скрипт сам создаёт `.venv`
   и ставит зависимости (Linux), а `tools/bootstrap.ps1` — на Windows.
2. Ни один JSON/CLI-вывод пути (`change open/archive/apply/verify`) не содержит
   backslash на любой платформе: `"\\" not in path`. Проверяется тестом под
   `CliRunner` на Linux (эмуляция Windows-путей не нужна — тест ловит `str()`
   там, где нужен `.as_posix()`).
3. `journal.jsonl` всегда пишется с LF на любой платформе; `events_bytes`
   совпадает с `stat().st_size` на Linux и Windows.
4. Тесты истории проходят на Windows (chmod-тесты пропускаются через
   `skipif(sys.platform == "win32")`, line-ending-тесты не зависят от новой
   строки платформы) и продолжают проходить на Linux без `skip`-ов.
5. Гейты: полный `pytest` зелёный, `coverage report --fail-under=100`,
   `validate --root demo --all` = 0 диагностик, `linkcheck` = 0 битых,
   `tools/bug_acceptance.py --gate` проходит с обновлёнными пробами.
6. [[bug-cli-not-reachable-from-harness]], [[bug-cli-returns-windows-paths-with-backslash]], [[bug-history-tests-windows-chmod-line-endings]] переведены в `fixed` с записью коммита и
   результата проверки в «Заметках» (после подтверждения пользователем).

## 2. Вне скоупа

- Не трогать [[bug-no-runtime-contract-for-windows-wsl-harness]], [[bug-unicode-encode-error-windows-stdout]], [[bug-windows-path-separator-test-failure]], [[bug-history-revert-line-endings-windows]] — они уже `fixed`; их код (`_configure_utf8_stdio`,
  `.as_posix()` в `change open`, байт-точный revert) считается эталоном.
- Не добавлять CI/GitHub Actions (`.github/workflows/` в репо нет и не
  добавляется — правило 6 AGENTS.md).
- Не менять публичный JSON-контракт CLI: только нормализация разделителей и
  кодировки новой строки, набор полей и коды диагностик неизменны.
- Не делать `pip install` в системный Python и не переписывать существующий
  `.venv` в рабочем чекауте; провижининг только в `.venv` проекта или temp-клоне.
- Не закрывать `design-q-terminal-status-guard, design-q-review-first-cost` и не переоткрывать закрытые баги.
- Не автоматизировать сетевую установку в юнит-тестах: тесты проверяют
  структуру скриптов, реальный прогон — ручная приёмка на чистом клоне.

## 3. Глобальные ограничения

- Python 3.11+; новые зависимости не добавляются (`pyproject.toml` не меняется
  по `dependencies`).
- Файлы — источник истины; после прямой правки — `todoc sync --root demo --apply <путь>`.
- Пути в API/JSON — всегда POSIX (`as_posix()`), это уже контракт ([[bug-cli-returns-windows-paths-with-backslash]]).
- Переносы строк в служебных файлах датасета и журнала — LF (`\n`) на любой ОС.
- Тесты не должны зависеть от `core.autocrlf` и семантики `chmod` ОС.
- `tools/bootstrap.sh` и `tools/todoc` передают аргументы через `"$@"`, без
  пересборки строки ([[bug-cli-not-reachable-from-harness]], [[bug-no-runtime-contract-for-windows-wsl-harness]]).
- Гейт покрытия 100% (`src/todoc/`) — падение блокирует сдачу кода.
- Коммиты и смену статусов репортов делать только по явному разрешению
  пользователя; шаги плана — не исключение.
- Все команды ниже — запуск из корня репо. Без установки:
  `env PYTHONPATH=src:packages/skill-manager/src python3 -m todoc …`;
  гейт покрытия — `env PYTHONPATH=src .venv/bin/python -m coverage …`.

## 4. Архитектура и файловая карта

Подход: три независимых, локальных изменения без рефакторинга. (а) Провижининг
точки входа — в launcher-скриптах; (б) нормализация путей — точечная замена
`str(relative_to(...))` → `.as_posix()` в `application/changes.py`; (в)
устранение платформенной зависимости переносов строк — журнал пишет байты с
`\n`, тесты пишут байты и помечают POSIX-only chmod-сценарии. Каждый файл
меняется изолированно, поэтому задачи можно сдавать отдельными PR.

| Файл | Роль / изменение |
|---|---|
| `tools/bootstrap.sh` | Linux/WSL: создать `.venv`, поставить `-e packages/skill-manager -e '.[dev]'`, запустить CLI; `--setup` — только провижининг |
| `tools/todoc` | без изменений логики: остаётся тонкой обёрткой над `bootstrap.sh` |
| `tools/bootstrap.ps1` | NEW. Windows-native: `python -m venv .venv`, `.venv\Scripts\pip install …`, запуск CLI |
| `tools/todoc.ps1` | вызывает `bootstrap.ps1 "$@"` вместо прямого `& python` |
| `src/todoc/application/changes.py` | `str(...relative_to...)` → `.as_posix()` (строки 219, 426, 438, 449, 726, 729; тексты ошибок 245/253/259 — тоже) |
| `src/todoc/adapters/history/journal.py` | `append_event` пишет байты `line + b"\n"` (LF) |
| `src/todoc/output/envelope.py` | `--out` пишет с `newline="\n"` |
| `src/todoc/output/saved_plan.py`, `src/todoc/application/registry.py` | текстовые записи получают `newline="\n"` (детерминированный LF); `config.py` вне скоупа (аудит) |
| `tests/test_bootstrap.py` | NEW. Структурные проверки launcher-скриптов |
| `tests/cli/test_change_paths_posix.py` | NEW. Регрессия POSIX-путей change-команд |
| `tests/unit/test_journal_newline.py` | NEW. LF в журнале и `events_bytes` == размер файла |
| `tests/unit/test_history.py` | `posix_only`-маркер на chmod-тестах; `write_bytes` в revert-тесте; `core.autocrlf=false` в `git_repo` |
| `.gitattributes` | NEW. `* text=auto eol=lf` + бинарные исключения |

## 5. Задачи

### Задача 1: провижининг точки входа (bug-cli-not-reachable-from-harness)

**Файлы:**
- Modify: `tools/bootstrap.sh:1-33`
- Create: `tools/bootstrap.ps1`
- Modify: `tools/todoc.ps1:26-27` (последние две строки)
- Test: `tests/test_bootstrap.py`

**Интерфейсы:**
- Consumes: `pyproject.toml` (`[project.optional-dependencies].dev`), пакет
  `packages/skill-manager`.
- Produces: `tools/bootstrap.sh [--setup] [todoc args…]`; при `--setup` только
  ставит зависимости и выходит 0; без `--setup` гарантирует рабочий CLI.
  `tools/bootstrap.ps1 [-Setup] [todoc args…]` — зеркало.

- [ ] **Шаг 1: написать падающий тест**

```python
# tests/test_bootstrap.py
import pathlib
import re

REPO = pathlib.Path(__file__).resolve().parents[1]

def test_bootstrap_sh_provisions_venv_and_deps():
    text = (REPO / "tools" / "bootstrap.sh").read_text(encoding="utf-8")
    assert "-m venv" in text, "bootstrap.sh must create a venv"
    assert re.search(r"pip\s+install", text), "bootstrap.sh must install deps"
    assert "packages/skill-manager" in text
    assert 'exec "$PYTHON" -m todoc "$@"' in text

def test_bootstrap_ps1_provisions_venv_and_deps():
    text = (REPO / "tools" / "bootstrap.ps1").read_text(encoding="utf-8")
    assert "-m venv" in text
    assert re.search(r"pip\s+install", text)
    assert "packages\\skill-manager" in text or "packages/skill-manager" in text

def test_todoc_ps1_delegates_to_bootstrap():
    text = (REPO / "tools" / "todoc.ps1").read_text(encoding="utf-8")
    assert "bootstrap.ps1" in text
    assert "-m todoc" not in text  # запуск только через bootstrap
```

- [ ] **Шаг 2: убедиться, что тест падает**

Run: `env PYTHONPATH=src:packages/skill-manager/src python3 -m pytest tests/test_bootstrap.py -q`
Expected: FAIL — `bootstrap.sh` не содержит `-m venv`/`pip install`; нет `bootstrap.ps1`.

- [ ] **Шаг 3: реализовать провижининг в `tools/bootstrap.sh`**

```bash
#!/usr/bin/env bash
# Bootstrap launcher for `todoc`: provision deps in .venv (once) and run the CLI.
# Usage: tools/bootstrap.sh [--setup] <todoc args...>
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
VENV="$ROOT_DIR/.venv"
VENV_PY="$VENV/bin/python"

setup_only=0
if [[ "${1:-}" == "--setup" ]]; then
  setup_only=1; shift
fi

pick_system_python() {
  if command -v python3 >/dev/null 2>&1; then command -v python3; else return 1; fi
}

provision() {
  local sys_py; sys_py="$(pick_system_python)" || {
    echo "todoc: no python3 interpreter found" >&2; exit 127; }
  if [[ ! -x "$VENV_PY" ]]; then
    # On Ubuntu без python3-venv ensurepip падает, но интерпретатор создаётся.
    "$sys_py" -m venv "$VENV" 2>/dev/null || true
  fi
  local pkgs=("$ROOT_DIR/packages/skill-manager" "${ROOT_DIR}[dev]")
  if "$VENV_PY" -m pip --version >/dev/null 2>&1; then
    "$VENV_PY" -m pip install -e "${pkgs[0]}" -e "${pkgs[1]}"
  else
    # venv без pip: ставим системным pip в интерпретатор venv.
    "$sys_py" -m pip --python "$VENV_PY" install -e "${pkgs[0]}" -e "${pkgs[1]}"
  fi
}

py_has_deps() {
  [[ -x "$VENV_PY" ]] && "$VENV_PY" -c 'import click, pathspec, jsonschema, markdown_it' 2>/dev/null
}

if [[ "$setup_only" -eq 1 ]]; then
  provision
  "$VENV_PY" -m todoc --version
  exit 0
fi

if ! py_has_deps; then
  if [[ "${TODOC_NO_AUTO_SETUP:-0}" == "1" ]]; then
    echo "todoc: deps missing; run: tools/bootstrap.sh --setup" >&2
    exit 127
  fi
  provision
fi

PYTHON="$VENV_PY"
export PYTHONPATH="$ROOT_DIR/src:$ROOT_DIR/packages/skill-manager/src${PYTHONPATH:+:$PYTHONPATH}"
exec "$PYTHON" -m todoc "$@"
```

- [ ] **Шаг 4: создать `tools/bootstrap.ps1` (зеркало для Windows)**

```powershell
# Bootstrap for `todoc` on native Windows. Usage: tools\bootstrap.ps1 [-Setup] <args...>
$ErrorActionPreference = "Stop"
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Definition
$RootDir = Split-Path -Parent $ScriptDir
$Venv = Join-Path $RootDir ".venv"
$VenvPy = Join-Path $Venv "Scripts\python.exe"

$SetupOnly = $false
if ($args.Count -gt 0 -and $args[0] -eq "-Setup") { $SetupOnly = $true; $args = $args[1..($args.Count-1)] }

function Get-SystemPython {
    $c = Get-Command python -ErrorAction SilentlyContinue
    if ($c) { return $c.Source }
    $c3 = Get-Command python3 -ErrorAction SilentlyContinue
    if ($c3) { return $c3.Source }
    throw "todoc: no python interpreter found"
}

function Invoke-Provision {
    $sys = Get-SystemPython
    if (-not (Test-Path $VenvPy)) { & $sys -m venv $Venv }
    & $VenvPy -m pip install -e (Join-Path $RootDir "packages\skill-manager") -e "$RootDir[dev]"
}

if ($SetupOnly) { Invoke-Provision; & $VenvPy -m todoc --version; exit 0 }

$hasDeps = $false
if (Test-Path $VenvPy) {
    & $VenvPy -c "import click, pathspec, jsonschema, markdown_it" 2>$null
    $hasDeps = ($LASTEXITCODE -eq 0)
}
if (-not $hasDeps) {
    if ($env:TODOC_NO_AUTO_SETUP -eq "1") { Write-Error "deps missing; run tools\bootstrap.ps1 -Setup"; exit 127 }
    Invoke-Provision
}
$env:PYTHONPATH = "$RootDir\src;$RootDir\packages\skill-manager\src"
& $VenvPy -m todoc @args
exit $LASTEXITCODE
```

- [ ] **Шаг 5: переключить `tools/todoc.ps1` на bootstrap**

Заменить последние две строки (`& $Python -m todoc @args` / `exit $LASTEXITCODE`) на:

```powershell
& (Join-Path $PSScriptRoot "bootstrap.ps1") @args
exit $LASTEXITCODE
```

- [ ] **Шаг 6: убедиться, что структурный тест проходит**

Run: `env PYTHONPATH=src:packages/skill-manager/src python3 -m pytest tests/test_bootstrap.py -q`
Expected: PASS (3 passed).

- [ ] **Шаг 7: ручная приёмка на чистом клоне (Linux)**

```bash
rm -rf /tmp/clone && git clone -q . /tmp/clone && cd /tmp/clone
tools/bootstrap.sh --version
# ожидается: todoc, version 0.1.0
tools/bootstrap.sh --setup && echo SETUP_OK
```

- [ ] **Шаг 8: коммит**

```bash
git add tools/bootstrap.sh tools/bootstrap.ps1 tools/todoc.ps1 tests/test_bootstrap.py
git commit -m "fix(bootstrap): provision .venv and deps for a clean clone (bug-cli-not-reachable-from-harness)"
```

### Задача 2: POSIX-нормализация путей в change-командах (bug-cli-returns-windows-paths-with-backslash)

**Файлы:**
- Modify: `src/todoc/application/changes.py:219,245,253,259,426,438,449,726,729`
- Test: `tests/cli/test_change_paths_posix.py`

**Интерфейсы:**
- Consumes: `change open --apply`, `change archive --apply`, `change apply --apply`,
  `change verify` (существующие команды).
- Produces: во всех полях `path`/`target`/диагностиках — POSIX-строки
  (`a/b/c.json`), никогда `a\b\c.json`.

- [ ] **Шаг 1: написать падающий тест** (самодостаточный: `tests/` не пакет,
  импортировать `tests.*` и хелперы из других модулей нельзя — дублируй `_run/_json`)

```python
# tests/cli/test_change_paths_posix.py
import json

from click.testing import CliRunner

from todoc.cli import cli
from todoc.config import init_dataset
from todoc.errors import TodocError


def _run(runner, args):
    result = runner.invoke(cli, args)
    if isinstance(result.exception, TodocError):
        result.exit_code = result.exception.exit_code
    return result


def _json(result):
    return json.loads(result.stdout)


def test_change_paths_are_posix(tmp_path):
    init_dataset(tmp_path)
    runner = CliRunner()
    opened = _json(_run(runner, ["change", "open", "--apply", "--root", str(tmp_path),
                                 "--title", "Пути"]))["data"]["result"]
    assert "\\" not in opened["path"], opened["path"]
    change_id = opened["change_id"]

    archived = _json(_run(runner, ["change", "archive", "--apply", "--root", str(tmp_path),
                                   "--id", change_id]))["data"]["result"]
    assert "\\" not in (archived.get("path") or ""), archived
```

- [ ] **Шаг 2: убедиться, что тест падает на Windows-семантике**

Тест-ловушка: на Linux он проходит, поэтому ловим не платформу, а реализацию —
статической регрессией ниже (шаг 3) и повторным прогоном. Для локального
«красного» сначала выполнить:

Run: `env PYTHONPATH=src:packages/skill-manager/src python3 -m pytest tests/cli/test_change_paths_posix.py -q`
Expected: PASS на Linux (пути уже `/`). Красный результат обеспечивает шаг 3-проверка:
`grep -n 'str(.*relative_to' src/todoc/application/changes.py` — сейчас печатает
строки 219/426/438/449/726/729.

- [ ] **Шаг 3: заменить `str(...relative_to(...))` на `.as_posix()`**

Точные замены в `src/todoc/application/changes.py`:

```python
# было: str(record_path(root, change_id).relative_to(root))
record_path(root, change_id).relative_to(root).as_posix()

# было: str(record_path(root, change_id).relative_to(root))  (426, 438, 449)
record_path(root, change_id).relative_to(root).as_posix()

# было: str(target.relative_to(root))  (726)
target.relative_to(root).as_posix()

# было: str(moved.relative_to(root))  (729)
moved.relative_to(root).as_posix()
```

Тексты ошибок (245/253/259, сообщения о symlink) — тоже `.as_posix()`, чтобы
диагностики не расходились с путями. Не менять логику и коды ошибок.

- [ ] **Шаг 4: статическая регрессия — в плане проверки**

Run: `grep -nE 'str\([^)]*relative_to' src/todoc/application/changes.py`
Expected: пусто (0 строк).

- [ ] **Шаг 5: прогнать change-тесты**

Run: `env PYTHONPATH=src:packages/skill-manager/src python3 -m pytest tests/cli/test_cli_changes.py tests/cli/test_bugfixes.py tests/cli/test_change_paths_posix.py -q`
Expected: PASS, все зелёные.

- [ ] **Шаг 6: коммит**

```bash
git add src/todoc/application/changes.py tests/cli/test_change_paths_posix.py
git commit -m "fix(changes): emit POSIX paths in JSON and diagnostics (bug-cli-returns-windows-paths-with-backslash)"
```

### Задача 3: LF-журнал и детерминированные текстовые записи (bug-history-tests-windows-chmod-line-endings, production-часть)

**Файлы:**
- Modify: `src/todoc/adapters/history/journal.py:38-48`
- Modify: `src/todoc/output/envelope.py:127-133`
- Modify: `src/todoc/output/saved_plan.py:110`
- Modify: `src/todoc/application/registry.py:194`
- Test: `tests/unit/test_journal_newline.py`

**Интерфейсы:**
- Consumes: `journal.append_event`, `journal.events_bytes`, `journal.rewrite`.
- Produces: файл журнала всегда с `\n`; `events_bytes(events) == journal_path(root).stat().st_size`
  на любой ОС.

- [ ] **Шаг 1: написать падающий тест**

```python
# tests/unit/test_journal_newline.py
from todoc.adapters.history import journal


def test_append_event_writes_lf_only(root):
    journal.append_event(root, {"kind": "doc.edit", "paths": []})
    journal.append_event(root, {"kind": "doc.edit", "paths": []})
    raw = journal.journal_path(root).read_bytes()
    assert b"\r\n" not in raw, "journal must use LF, not CRLF"
    assert raw.endswith(b"\n")


def test_events_bytes_matches_file_size(root):
    journal.append_event(root, {"kind": "doc.edit", "paths": [{"path": "a.md"}]})
    events = journal.read_events(root)
    on_disk = journal.journal_path(root).stat().st_size
    assert journal.events_bytes(events) == on_disk
```

- [ ] **Шаг 2: убедиться, что тест падает**

Run: `env PYTHONPATH=src:packages/skill-manager/src python3 -m pytest tests/unit/test_journal_newline.py -q`
Expected: на Linux оба PASS (LF уже). Для доказательства платформенности —
шаг 3 делает запись байтовой; до него `append_event` использует текстовый режим,
который на Windows даёт CRLF. Красный сценарий воспроизводится эмуляцией:
`grep -n 'open("a"' src/todoc/adapters/history/journal.py` (сейчас строка 45).

- [ ] **Шаг 3: `append_event` пишет байты**

```python
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("ab") as fh:                 # бинарный режим: LF на любой ОС
        fh.write((line + "\n").encode("utf-8"))
        fh.flush()
        os.fsync(fh.fileno())
    return rev
```

- [ ] **Шаг 4: `--out` и прочие текстовые записи — `newline=""`/`newline="\n"`**

`src/todoc/output/envelope.py`:

```python
    if out_path:
        with open(out_path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
```

`src/todoc/output/saved_plan.py:110`, `src/todoc/application/registry.py:194`
— добавить `newline="\n"` в вызовы `write_text`/`open(..., "w", ...)` для
служебных файлов. Поведение на Linux не
меняется (LF и так), на Windows — стабильный LF.

> **Отклонение (аудит):** `src/todoc/config.py` не трогаем. Это init-скаффолдинг
> датасета (`.todoc/` типы/правила/шаблоны), он не входит в симптом [[bug-history-tests-windows-chmod-line-endings]]
> (журнал, revert, git), а правка всех `write_text` даст шумный дифф без
> функционального эффекта для бага. На Windows он тоже создаст LF через
> `atomic_write`/новый `env`-путь, но раз данные `.todoc/` читаются через
> `read_text` (нормализация), остаточный CRLF не ломает поведение.

- [ ] **Шаг 5: убедиться, что тесты проходят**

Run: `env PYTHONPATH=src:packages/skill-manager/src python3 -m pytest tests/unit/test_journal_newline.py tests/unit/test_history.py -q`
Expected: PASS, весь `test_history.py` зелёный.

- [ ] **Шаг 6: коммит**

```bash
git add src/todoc/adapters/history/journal.py src/todoc/output/envelope.py src/todoc/output/saved_plan.py src/todoc/application/registry.py tests/unit/test_journal_newline.py
git commit -m "fix(history): write journal and text outputs with LF on every OS (bug-history-tests-windows-chmod-line-endings)"
```

### Задача 4: Windows-безопасный набор тестов истории (bug-history-tests-windows-chmod-line-endings, test-часть)

**Файлы:**
- Modify: `tests/unit/test_history.py:14-32,178-190,424-445,518-525,603-610,683-689,692-712,826-835,931-936`
- Modify: `tests/unit/conftest.py` (создать, если нет) — маркер `posix_only`

**Интерфейсы:**
- Consumes: `pytest`, `sys.platform`.
- Produces: маркер `posix_only`; `git_repo` с `core.autocrlf=false`; тесты пишут
  байты, а не текст.

- [ ] **Шаг 1: падающий тест-индикатор**

На Linux это структурная проверка (Windows недоступен в CI):

```python
# tests/unit/test_cross_platform_guards.py
import pathlib

REPO = pathlib.Path(__file__).resolve().parents[2]


def test_history_chmod_tests_are_posix_only():
    text = (REPO / "tests" / "unit" / "test_history.py").read_text(encoding="utf-8")
    assert "posix_only" in text
    # chmod-сценарии должны быть помечены, иначе на Windows они падают
    for name in ("test_content_at_unreadable_file", "test_remove_object_survives_locked_directory",
                 "test_trim_objects_survives_locked_directory", "test_trim_objects_reports_locked_orphan",
                 "test_section_bounds_on_unreadable_file", "test_truncated_last_line_survives_unreadable_journal"):
        idx = text.index(f"def {name}")
        assert "posix_only" in text[max(0, idx - 200):idx], name
```

- [ ] **Шаг 2: убедиться, что тест падает**

Run: `env PYTHONPATH=src:packages/skill-manager/src python3 -m pytest tests/unit/test_cross_platform_guards.py -q`
Expected: FAIL — маркера `posix_only` и декораторов нет.

- [ ] **Шаг 3: добавить маркер и пометить chmod-тесты**

В `tests/unit/test_history.py` после импортов:

```python
import sys

posix_only = pytest.mark.skipif(sys.platform == "win32",
                                reason="chmod не ограничивает доступ на Windows")
```

Декорировать `@posix_only` шесть тестов: `test_content_at_unreadable_file`,
`test_section_bounds_on_unreadable_file`, `test_truncated_last_line_survives_unreadable_journal`,
`test_remove_object_survives_locked_directory`, `test_trim_objects_survives_locked_directory`,
`test_trim_objects_reports_locked_orphan`. Тело тестов не менять (на Linux chmod работает).

- [ ] **Шаг 4: revert-тест пишет байты**

`tests/unit/test_history.py:189`:

```python
        doc.write_bytes(plan["content"].encode("utf-8"))
```

(вместо `doc.write_text(plan["content"], encoding="utf-8")` — текстовый режим
на Windows даёт `\r\r\n`).

- [ ] **Шаг 5: `git_repo` фиксирует LF**

В `git_repo` fixture (строки 424-445) после `git("init", "-q")`:

```python
    git("config", "core.autocrlf", "false")
```

(git-тесты `test_git_backend_read_at`, `test_content_at_falls_back_to_git`,
`test_before_content_falls_back_to_git`).

- [ ] **Шаг 6: убедиться, что тесты проходят на Linux**

Run: `env PYTHONPATH=src:packages/skill-manager/src python3 -m pytest tests/unit/test_history.py tests/unit/test_cross_platform_guards.py -q`
Expected: PASS; на Linux `posix_only`-тесты выполняются (не skipped).

- [ ] **Шаг 7: ручная приёмка на Windows**

Чек-лист (выполнять на Windows-машине, результат — в «Прогресс»):

```
python -m pytest tests/unit/test_history.py -v
# ожидается: PASSED + SKIPPED(win32) для 6 chmod-тестов; 0 FAILED
python -m pytest tests/unit/test_journal_newline.py -q
# ожидается: 2 passed
tools\bootstrap.ps1 --version
# ожидается: todoc, version 0.1.0
```

- [ ] **Шаг 8: коммит**

```bash
git add tests/unit/test_history.py tests/unit/test_cross_platform_guards.py
git commit -m "test(history): mark POSIX-only chmod cases and write bytes for cross-OS runs (bug-history-tests-windows-chmod-line-endings)"
```

### Задача 5: кроссплатформенный гейт, `.gitattributes`, пробы приёмки

**Файлы:**
- Create: `.gitattributes`
- Modify: `tools/bug_acceptance.py:893-898` (windows-пробы → исполнимые/структурные)
- Test: `tests/unit/test_cross_platform_guards.py` (расширить)

**Интерфейсы:**
- Consumes: существующие пробы реестра, `docs list` инвентарь.
- Produces: воспроизводимый кросс-платформенный контроль; `--gate` без
  «вечных» `not_applicable`.

- [ ] **Шаг 1: `.gitattributes`**

```gitattributes
* text=auto eol=lf
*.bat text eol=crlf
*.ps1 text eol=crlf
*.png binary
*.jpg binary
*.pdf binary
```

- [ ] **Шаг 2: обновить пробы [[bug-cli-returns-windows-paths-with-backslash]], [[bug-history-tests-windows-chmod-line-endings]] в `tools/bug_acceptance.py`**

Заменить `windows_only(...)` для [[bug-cli-returns-windows-paths-with-backslash]] и [[bug-history-tests-windows-chmod-line-endings]] на исполнимые пробы:

```python
def probe_bug_032(ctx: Ctx) -> tuple[str, str]:
    src = (REPO / "src" / "todoc" / "application" / "changes.py").read_text(encoding="utf-8")
    bad = re.findall(r"str\([^)]*relative_to", src)
    root = ctx.fresh("posix")
    code, body, _ = call(root, "change", "open", "--apply", "--title", "Пути")
    path = result(body).get("path", "")
    ok = not bad and code == 0 and "\\" not in path
    return (FIXED if ok else OPEN, f"native_path_strings={len(bad)} open_exit={code} path={path}")

def probe_bug_034_windows(ctx: Ctx) -> tuple[str, str]:
    hist = (REPO / "tests" / "unit" / "test_history.py").read_text(encoding="utf-8")
    journal_src = (REPO / "src" / "todoc" / "adapters" / "history" / "journal.py").read_text(encoding="utf-8")
    posix_marked = hist.count("posix_only") >= 7   # 1 определение маркера + 6 декораторов
    writes_bytes = "doc.write_bytes" in hist
    lf_journal = 'open("ab")' in journal_src
    ok = posix_marked and writes_bytes and lf_journal
    return (FIXED if ok else OPEN,
            f"posix_marks={hist.count('posix_only')} write_bytes={writes_bytes} lf_journal={lf_journal}")
```

`re` и `result` уже импортированы/определены в `tools/bug_acceptance.py`
(`import re`, `def result(body)`); убедиться перед правкой.

Зарегистрировать: `Probe("bug-cli-returns-windows-paths-with-backslash", ..., "any", probe_bug_032)` и
`Probe("bug-history-tests-windows-chmod-line-endings", ..., "any", probe_bug_034_windows)`.

- [ ] **Шаг 3: убедиться, что пробы зелёные**

Run: `env PYTHONPATH=src:packages/skill-manager/src python3 tools/bug_acceptance.py --root demo --only bug-cli-returns-windows-paths-with-backslash, bug-history-tests-windows-chmod-line-endings`
Expected: обе строки `fixed` с evidence.

- [ ] **Шаг 4: полный гейт приёмки**

Run: `env PYTHONPATH=src:packages/skill-manager/src python3 tools/bug_acceptance.py --root demo --gate`
Expected: exit 0, `GATE` без проблем ([[bug-cli-not-reachable-from-harness]]-проба увидит `pip install`/`-m venv`).

- [ ] **Шаг 5: коммит**

```bash
git add .gitattributes tools/bug_acceptance.py tests/unit/test_cross_platform_guards.py
git commit -m "chore: cross-platform acceptance probes and LF gitattributes"
```

## 6. Definition of Done

- [ ] Все задачи 1–5 отмечены; каждый шаг закоммичен.
- [ ] `env PYTHONPATH=src:packages/skill-manager/src python3 -m pytest -q` — 0 failed.
- [ ] `env PYTHONPATH=src .venv/bin/python -m coverage run --branch --source=src/todoc -m pytest -q`
      и `.venv/bin/python -m coverage report -m --fail-under=100` — 100%.
- [ ] `env PYTHONPATH=src:packages/skill-manager/src python3 -m todoc validate --root demo --all` — 0 диагностик.
- [ ] `python3 tools/linkcheck.py` — 0 битых.
- [ ] `python3 tools/bug_acceptance.py --root demo --gate` — exit 0.
- [ ] Чистый клон: `tools/bootstrap.sh --version` → `todoc, version 0.1.0`.
- [ ] Ручной Windows-прогон (чек-лист задачи 4, шаг 7) записан в §8.
- [ ] `docs/state/11-known-issues.md` и `demo/state/11-known-issues.md` синхронизированы.
- [ ] [[bug-cli-not-reachable-from-harness]], [[bug-cli-returns-windows-paths-with-backslash]], [[bug-history-tests-windows-chmod-line-endings]] переведены в `fixed` (после разрешения
      пользователя) с датой и коммитом в «Заметках».

## 7. Риски и митигации

| Риск | Вероятность | Влияние | Митигация | Владелец |
|---|---|---|---|---|
| Автоустановка зависимостей требует сети | С | В | `TODOC_NO_AUTO_SETUP=1` отключает авто-провижининг; `--setup` — явный режим; тесты не ходят в сеть | исполнитель |
| `pip install -e "$ROOT[dev]"` ломается на путях с пробелами | Н | С | кавычки вокруг путей; ручная приёмка в клоне с пробелом в пути | исполнитель |
| `.gitattributes` вызвал массовый renormalize диффа | С | С | отдельный коммит только для `.gitattributes`; `git add --renormalize .` осознанно, ревью диффа | исполнитель |
| skip chmod-тестов на Windows снижает покрытие | С | Н | скрываются только POSIX-only сценарии; прод-код тот же, ветви покрыты на Linux | исполнитель |
| Изменение `append_event` на бинарный ломает существующий журнал | Н | В | формат строки не меняется (`line + "\n"`); `iter_events` совместим; регрессия `test_journal_newline` | исполнитель |
| POSIX-замена в текстах ошибок меняет сообщения | Н | Н | меняется только разделитель в `path`; коды и формулировки сохраняются | исполнитель |
| Нет Windows-раннера → [[bug-history-tests-windows-chmod-line-endings]] не подтвердить автоматически | В | С | структурные пробы + чек-лист ручной приёмки; без Windows-прогона не ставить `fixed` | пользователь/исполнитель |

## 8. Прогресс и отклонения

- 2026-12-05: план создан. Исходное состояние: [[bug-cli-not-reachable-from-harness]], [[bug-cli-returns-windows-paths-with-backslash]], [[bug-history-tests-windows-chmod-line-endings]] = `open`,
  [[bug-no-runtime-contract-for-windows-wsl-harness]], [[bug-unicode-encode-error-windows-stdout]], [[bug-windows-path-separator-test-failure]], [[bug-history-revert-line-endings-windows]] = `fixed` (закрыты аудитом). Аудит-выводы и доказательства —
  в «Закрытие»/«Заметки» соответствующих репортов.
- 2026-12-05, аудит плана перед реализацией (проверено по коду):
  1. `python3 -m venv` на этой Ubuntu **падает** (нет ensurepip) и создаёт venv
     без pip — поэтому `provision()` использует системный `pip --python`, если
     у venv нет своего pip (проверено: установка через `python3 -m pip --python
     .venv/bin/python install -e …` работает, `tools/todoc --version` → 0.1.0).
  2. `tests/` — не пакет (нет `__init__.py`): тесты не импортируют `tests.*`;
     хелперы `_run/_json` дублируются локально.
  3. Native-пути в `changes.py` — строки 219, 426, 438, 449, 726, 729
     (проверено `grep -nE 'str\(.*relative_to'`); тексты 245/253/259 — f-string
     с `.relative_to(root)`, тоже нормализуются.
  4. `journal.append_event` — текстовая запись (`open("a")`), ключевая точка
     [[bug-history-tests-windows-chmod-line-endings]]; `--out`/saved_plan/registry — тоже текстовые записи.
- Реализация начата; шаги отмечаются по мере выполнения.