---
id: "doc:projects/todoc/archive/plan/todocignore-state-and-archive-taxonomy.md"
title: "Границы индексации .todocignore, таксономия snake_case с папкой state и семантика архива archive (план реализации)"
doc_type: plan
lang: ru
status: done
status_basis: "Подтверждено пользователем до введения поля status_basis (2026-12-03); основание — в истории PR и сессий"
created: 2026-11-28
updated: 2026-12-09
covers: ["doc:projects/todoc/archive/ideas/todocignore.md", "doc:projects/todoc/archive/ideas/type-naming-and-state-dir.md", "doc:projects/todoc/archive/ideas/archive-dir-type.md"]
derived_from: ["projects/todoc/archive/ideas/todocignore.md#section:Предложение@sha256:b095399652c4336233a87c103160b88ea9cd65aa23262af648bd6642ea970565", "projects/todoc/archive/ideas/type-naming-and-state-dir.md#section:Предложение@sha256:ba3957e03a31e218cf84bc6a30757c8e2ccf2f42252983ab2342d5bd7777ab26", "projects/todoc/archive/ideas/archive-dir-type.md#section:Предложение@sha256:ab80fe9fc50a3778bb41c8b06b91592934d76fa8f7a8b2aeaf1ae0111e4c8a37"]
tags: [plan, todocignore, state, archive, snake-case, search, scanner, cli]
related: ["[[todocignore]]", "[[type-naming-and-state-dir]]", "[[archive-dir-type]]", "[[doc:folder-config-idea]]", "[[skills-engine]]", "[[typed-tree-projection]]", "[[docs-move]]", "[[constitution]]"]
---

# Границы индексации `.todocignore`, таксономия `snake_case` с папкой `state` и семантика архива `archive` — план реализации

> **Резюме для занятого человека (без погружения в контекст):**
> - **Суть простыми словами:** за один согласованный проход наводим порядок в границах индекса и таксономии папок/типов `todoc`: 1) вводим каскадные файлы `.todocignore` (`gitignore`-синтаксис) и команду `todoc ignore check`; 2) закрепляем стандарт именования типов `1–2` слова `snake_case` (с мягким `warning` для существующих дефисных типов и жёстким запретом для новых) и переносим реальную картину мира `AS-IS` в корневую папку `state/` (`doc_type: state_doc`); 3) вводим зарезервированный тип папки `archive` и скрываем всё внутри архива из всех поисковых и списочных выборок по умолчанию (`--scope active`).
> - **Зачем объединяем три идеи в один план:** все три идеи меняют одни и те же точки входа движка — обход дерева и отпечаток снимка (`scanner.py`, `fingerprint.py`, `service.py`), резолвер зарезервированных папок (`resolver.py`, `directory-rules.json`), фильтры коллекций (`filters.py`, `documents.py`, `search.py`, `query.py`, `cli.py`) и структуру `demo/`. Единый план исключает тройную переделку снапшота и CLI-флагов.
> - **Что получим на выходе:** чистый индекс без мусора скилов и сборочных артефактов (`bug-skills-noise-no-todocignore`), честную триаду `idea → plan → state` с живыми срезами в `demo/state/`, и чистый поиск по актуальным знаниям, где выполненные задачи, закрытые планы, реализованные идеи и старые репорты складываются в `archive/` и никогда не мешают поиску без явной опции архива (`--scope archive|all` или `--dir-type archive`).
> - **Утверждённые решения владельца (2026-11-28):** 1) без явной опции архива ни один документ и ни одна запись из `archive/` (включая `tasks/archive/`, `plan/archive/`, `ideas/archive/`, `changes/archive/`) не попадают в выборки и поиск; 2) старые дефисные типы получают `warning` (`config.legacy_type_id`), создание новых не-`snake_case` типов блокируется `error` (`config.invalid_type_id`); 3) `demo/references/state/*` переносятся в `demo/state/*` сразу в этом плане; 4) для `.todocignore` берём `pathspec>=1.0`, выдаём `warning` (`markdown.link.target_ignored`) на ссылки в заигноренные файлы вне `skills/` и добавляем команду `todoc ignore check`.

> **Исполнителю (агенту):** план самодостаточен — читай его, а не историю сессии.
> Работай по задачам сверху вниз; шаги отмечаются чекбоксами (`- [ ]`) в том же
> коммите, который делает шаг. Начинай всегда с первого неотмеченного.

**Цель:** реализовать каскадный `.todocignore` с командой `todoc ignore check`, валидацию `1–2`-словных `snake_case` типов в мягком режиме со слоем реальности `state/` (`doc_type: state_doc`, перенос `demo/references/state/` → `demo/state/`), а также зарезервированный `dir_type: archive`, мультизначные OR-фильтры (`|`, `--dir-type`) и дефолтное исключение архива (`--scope active`) во всех выборках документов, папок и записей.
**Спека:** [Идея: `.todocignore`](../ideas/todocignore.md) (`doc:ideas/todocignore.md`), [Идея: стандарт именования типов и папка `state`](../ideas/type-naming-and-state-dir.md) (`doc:ideas/type-naming-and-state-dir.md`), [Идея: тип папки `archive` и семантика поиска по архиву](../ideas/archive-dir-type.md) (`doc:ideas/archive-dir-type.md`), [Баг-репорт bug-skills-noise-no-todocignore](../../bugs/archive/bug-skills-noise-no-todocignore.md) (`doc:bugs/bug-skills-noise-no-todocignore.md`), [Конституция `todoc`](../../constitution/constitution.md) (`doc:constitution`), [Контракт CLI для агента](../../references/agent-contract.md) (`doc:note-agent-contract`).
**Стек:** Python 3.11+, `click>=8.1`, `jsonschema>=4.18`, `markdown-it-py>=3.0`, новая чистая Python-зависимость `pathspec>=1.0` (`GitIgnoreSpec`, `0` транзитивных зависимостей, MPL-2.0); `pytest` + `coverage` со `100%` branch coverage на всём `src/todoc/`.

## 1. Критерии успеха

1. **`.todocignore` и наблюдаемость границ:** каскад корневого и вложенных `.todocignore` через `pathspec.GitIgnoreSpec` исключает совпавшие файлы и поддеревья из `scan_dataset`, `load_folder_configs`, `scan_skills` и `observe_external_changes`; изменение любого `.todocignore` автоматически инвалидирует `source_fingerprint`; `todoc explain-path` и новая команда `todoc ignore check <paths...> [--stdin]` возвращают `ignored: true` с путём `.todocignore`, строкой и паттерном; запись в заигноренный путь через `docs new` / `records create` отклоняется кодом `write.path_ignored`; ссылки на физически существующие заигноренные файлы из `skills/` проходят тихо, а из документов вне `skills/` дают `warning` `markdown.link.target_ignored`; в `demo/` устранён шум 51 `unknown` и 15 `opaque` файлов скилов (`bug-skills-noise-no-todocignore`).
2. **Таксономия `snake_case` и реальность `state/`:** `check-config` выдаёт `warning` `config.legacy_type_id` (`ok: true`, exit `0`) на существующие двусловные дефисные типы (`bug-report`, `api-endpoint` и др.), `error` `config.invalid_type_id` / `config.type_dir_mismatch` (exit `3`) на невалидные имена (`3+` слова, регистр, кириллица, расхождение с именем папки) и жёстко блокирует создание любого нового не-`snake_case` типа в `_write_type_assets` и `todoc types create`; `state` входит в `RESERVED_DIR_TYPES`, зарегистрирован `doc_type: state_doc`, все 20 файлов состояния перенесены из `demo/references/state/` в `demo/state/`, а `python3 tools/refresh_demo_state.py --check` проходит с `up to date`.
3. **Архив `archive/` и дефолтный `--scope active`:** `archive` входит в `RESERVED_DIR_TYPES` (маска `**/archive` покрывает `archive/`, `ideas/archive/`, `plan/archive/`, `tasks/archive/`, `bugs/archive/`, `changes/archive/`, `projects/*/archive/`); без явной архивной опции ни один документ, папка или запись внутри `dir_type: archive` не отражаются в `docs search`, `docs list`, `docs tree`, `docs suggest`, `records list`, `records query` и `records aggregate`; `--scope archive` оставляет только архив, `--scope all` включает архив вместе с актуальными данными, `--dir-type "archive|state"` и `|`-списки работают по OR с явной диагностикой `usage.unknown_value` / `usage.empty_filter` / `usage.scope_conflict`; прямое чтение по `id` (`docs read`, `records read`), `validate --all`, `docs links` и `change list/show` продолжают видеть архив без ограничений.
4. **Гейты качества:** полный прогон `pytest` зелёный, покрытие `src/todoc/` — **`100%` инструкций и ветвей**, `todoc validate --root demo --all` — **`0` диагностик**, `todoc check-config --root demo` — `ok: true` (`0` ошибок), `python3 tools/linkcheck.py` — **`broken 0`**, `python3 tools/render_cli_reference.py --check` и `python3 tools/refresh_demo_state.py --check` — зелёные.

## 2. Вне скоупа

- **Массовое переименование существующих 21 дефисных типов в `demo/` (`bug-report` → `bug_report` и т.д.) и перевод однословных `dir_type` в единственное число (`bugs` → `bug`).** По решению пользователя от `2026-11-28` действует мягкий режим: старые двусловные дефисные типы работают и получают `warning` `config.legacy_type_id` в `check-config`, а жёсткий `error` блокирует создание новых не-`snake_case` типов.
- **Команда физического переноса документов в архив (`todoc docs move` / `docs archive`).** Перенос одиночного документа с пересчётом ссылок реализуется отдельным активным планом [docs-move-implementation](docs-move-implementation.md); данный план отвечает за типизацию `archive/` и семантику всех выборок/поиска.
- **Каскадная проекция дерева со схлопыванием промежуточных папок (`todoc tree`).** Остаётся в объёме идеи `doc:ideas/typed-tree-projection.md`; здесь общий парсер `parse_pipe_filter` и фильтр `--dir-type` внедряются в `docs search`, `docs list` и `docs tree` так, чтобы будущий `todoc tree` переиспользовал ту же функцию без переделок.
- **Автоматическое чтение `.gitignore` репозитория.** Движок читает только `.todocignore`: границы версионирования в Git и границы поискового индекса базы знаний различны (`scripts/` скила хранятся в Git, но исключаются из документного индекса `.todocignore`).
- **Отрицание внутри `--dir-type` (`--dir-type !archive`).** Роль исключения архива выполняет явный семантический переключатель `--scope active|archive|all` (дефолт `active`).

## 3. Глобальные ограничения

- Версия Python — `>=3.11`; единственная добавляемая runtime-зависимость в `pyproject.toml` — `pathspec>=1.0` (`GitIgnoreSpec`). Никаких других внешних пакетов, фоновых демонов, сетевых вызовов и `eval`.
- Безусловный системный инвариант сканера: директории `SYSTEM_RESERVED_DIRS = frozenset({".todoc", ".git"})` и служебные файлы `SYSTEM_CONTROL_FILES = frozenset({".todoc.json", ".config.json", ".todocignore"})` никогда не становятся документами индекса даже при правиле `!*` в `.todocignore`.
- Покрытие кода `src/todoc/` ветвями и строками обязано оставаться ровно **`100%`** (`coverage run --branch --source=src/todoc -m pytest -q && coverage report -m --fail-under=100`).
- На датасете `demo/` команда `todoc validate --root demo --all` обязана давать **`0` диагностик** (в том числе `0` предупреждений `markdown.link.target_ignored` — ссылки на заигноренные скрипты внутри `demo/` есть только у `SKILL.md` в `skills/`, где они разрешены без диагностик).
- Все новые коды ошибок и предупреждений заносятся в `src/todoc/data/guidance/ru.json` (принцип Конституции `P15`), а все новые CLI-команды и флаги используют единый конверт `schema_version: 2` (`UnifiedCommand` / `AttributeFilterCommand`).
- Прямые правки любых файлов датасета `demo/` завершаются командой `todoc sync --apply --root demo <path>`; поля `created` и `updated` во front matter вручную не редактируются.

## 4. Архитектура и файловая карта

Все три подсистемы стыкуются через единый конвейер индексации и выборок:
1. **`IgnoreMatcher` (`adapters/filesystem/ignore.py`)** отсекает посторонние файлы на входе всех обходчиков ФС и включает хеши всех `.todocignore` в `source_fingerprint`, гарантируя автоматическое перестроение индекса при правке правил игнорирования.
2. **`TypeRegistry` + `RESERVED_DIR_TYPES` (`typing_system/descriptors.py`, `resolver.py`)** валидируют `type_id` по `TYPE_ID_RE` / `LEGACY_TYPE_ID_RE` и классифицируют папки `**/state` → `dir_type: state` и `**/archive` → `dir_type: archive`.
3. **`DatasetContext.scan_and_validate` (`service.py`)** записывает на каждый документ и каждую запись вычисленные поля `dir_type` (тип родительской папки) и `archived: bool` (`True`, если родительская папка или любой её предок имеет `dir_type == "archive"`), а единый модуль `application/filters.py` (`parse_pipe_filter`, `resolve_archive_scope`, `matches_scope`) применяет дефолтный `--scope active` и `|`-фильтры до чтения текстов и до пагинации.

| Путь файла | Действие | Ответственность |
|---|---|---|
| `pyproject.toml` | Modify | Добавление `pathspec>=1.0` в `[project].dependencies` |
| `src/todoc/adapters/filesystem/ignore.py` | Create | `SYSTEM_RESERVED_DIRS`, `SYSTEM_CONTROL_FILES`, `DEFAULT_TODOCIGNORE_TEXT`, `IgnoreRuleHit`, `IgnoreMatcher`, `load_ignore_matcher` |
| `src/todoc/adapters/filesystem/scanner.py` | Modify | Переход с `HARD_EXCLUDE_DIRS` на `SYSTEM_RESERVED_*` + `IgnoreMatcher`, подсчёт заигноренных путей |
| `src/todoc/application/fingerprint.py` | Modify | Включение списка `(rel_path, sha256)` всех `.todocignore` в `source_fingerprint` |
| `src/todoc/application/folder_config.py` | Modify | Учёт `IgnoreMatcher` в `_folders_under` и фильтрация `--scope` в скоринге `docs suggest` |
| `src/todoc/application/skills.py` | Modify | Пропуск `SKILL.md` в заигноренных ветках при сохранении дисковых счётчиков ресурсов активных скилов |
| `src/todoc/application/history.py` | Modify | Игнорирование заигноренных файлов в `observe_external_changes` и `adopt_external_changes` |
| `src/todoc/application/validator.py` | Modify | Диагностика `ignore.unreadable`, тихие ссылки из `skills/` на заигноренные файлы на диске и `warning` `markdown.link.target_ignored` вне `skills/` |
| `src/todoc/typing_system/descriptors.py` | Modify | `TYPE_ID_RE`, `LEGACY_TYPE_ID_RE`, `TYPE_ID_MAX`, `validate_type_id_for_create`, `config.legacy_type_id` (warning), `config.invalid_type_id` и `config.type_dir_mismatch` (error) |
| `src/todoc/typing_system/resolver.py` | Modify | `RESERVED_DIR_TYPES["state"] = "state"` и `RESERVED_DIR_TYPES["archive"] = "archive"` |
| `src/todoc/config.py` | Modify | Генерация `.todocignore`, `state`, `archive`, `state_doc`, `glossary_entry`, `research_note` в `init_dataset`; проверка `validate_type_id_for_create` в `_write_type_assets` |
| `src/todoc/service.py` | Modify | Проброс `IgnoreMatcher`, запись `dir_type` и `archived` в строки `documents` и `records`, счётчик `ignored` |
| `src/todoc/application/filters.py` | Modify | `SCOPES`, `parse_pipe_filter`, `resolve_archive_scope`, `matches_scope` |
| `src/todoc/application/documents.py` | Modify | Фильтрация `dir_types`, `within_list` и `scope` в `matching_documents` / `list_documents`, включение в `selection` курсора |
| `src/todoc/application/search.py` | Modify | Поддержка `doc_types`, `dir_types`, `within_list`, `tags_any`, `scope` в `search_documents` до чтения файлов |
| `src/todoc/application/query.py` | Modify | Поддержка `scope` (`active` по умолчанию) в `query_records` и `aggregate_records` |
| `src/todoc/cli.py` | Modify | Команды `todoc ignore check`, `todoc types create`; расширение `explain-path`, `status`, `docs new`, `records create`; флаги `--scope` и `--dir-type` (и `|`-списки) в `docs search/list/tree/suggest` и `records list/query/aggregate` |
| `src/todoc/data/guidance/ru.json` | Modify | Подсказки `guidance` (`P15`) для всех 9 новых кодов диагностик и ошибок |
| `tools/linkcheck.py` | Modify | Подключение `IgnoreMatcher` для проверки ссылок в датасетах с `.todocignore` |
| `tools/refresh_demo_state.py` | Modify | Переключение зеркала на `demo/state/`, сохранение `tags`/`status`/`doc_type: state_doc`, пересчёт относительных ссылок |
| `demo/.todocignore`, `demo/skills/process/superpowers/.todocignore` | Create | Исключение скриптов и вспомогательных файлов чужого пака из индекса `demo/` (`bug-skills-noise-no-todocignore`) |
| `demo/.todoc/doc_types/state_doc/*`, `demo/.todoc/dir_types/archive/type.json` | Create | Дескрипторы `state_doc` (с шаблоном и 4 CRUD-промптами) и `archive` |
| `demo/state/*`, `demo/archive/.config.json`, `demo/HOME.md` | Create / Modify | Переезд 20 срезов состояния из `demo/references/state/` в `demo/state/`, паспорта `state/` и `archive/`, синхронизация всех ссылок и счётчиков |

## 5. Задачи

### Задача 1: Зависимость `pathspec>=1.0` и каскадный матчер `ignore.py`

**Файлы:**
- Modify: `pyproject.toml:15-20`
- Create: `src/todoc/adapters/filesystem/ignore.py`
- Test: `tests/unit/test_ignore_matcher.py`

**Интерфейсы:**
- Consumes: `pathspec.GitIgnoreSpec` из пакета `pathspec>=1.0`; `todoc.domain.models.Diagnostic`
- Produces:
  - `SYSTEM_RESERVED_DIRS: frozenset[str]` (`{".todoc", ".git"}`)
  - `SYSTEM_CONTROL_FILES: frozenset[str]` (`{".todoc.json", ".config.json", ".todocignore"}`)
  - `DEFAULT_TODOCIGNORE_TEXT: str`
  - `@dataclass(frozen=True) class IgnoreRuleHit: ignored: bool; source_path: str; line: int; pattern: str`
  - `class IgnoreMatcher`:
    - `ignore_files: tuple[tuple[str, str], ...]` — отсортированные пары `(rel_path, "sha256:...")`
    - `is_ignored(self, rel_path: str, *, is_dir: bool = False) -> bool`
    - `explain(self, rel_path: str, *, is_dir: bool = False) -> IgnoreRuleHit | None`
    - `can_prune_dir(self, rel_dir: str) -> bool`
  - `load_ignore_matcher(root: Path) -> tuple[IgnoreMatcher, list[dict[str, Any]]]` (нечитаемый / не-UTF-8 `.todocignore` даёт диагностику `code="ignore.unreadable"`, `severity="error"`, не роняя загрузку)

- [x] **Шаг 1: написать падающий тест** в `tests/unit/test_ignore_matcher.py`

```python
from __future__ import annotations

from pathlib import Path

from todoc.adapters.filesystem.ignore import (
    DEFAULT_TODOCIGNORE_TEXT,
    SYSTEM_CONTROL_FILES,
    SYSTEM_RESERVED_DIRS,
    IgnoreRuleHit,
    load_ignore_matcher,
)


def test_root_and_nested_cascade_with_negation_and_explain(tmp_path: Path) -> None:
    (tmp_path / ".todocignore").write_text(
        "# comment\n"
        "node_modules/\n"
        "/root-only.md\n"
        "skills/**/scripts/\n",
        encoding="utf-8",
    )
    pkg = tmp_path / "skills" / "pack"
    pkg.mkdir(parents=True)
    (pkg / ".todocignore").write_text(
        "**\n"
        "!/*/\n"
        "!/*/SKILL.md\n"
        "!/.config.json\n",
        encoding="utf-8",
    )
    matcher, diags = load_ignore_matcher(tmp_path)
    assert diags == []
    assert len(matcher.ignore_files) == 2

    assert matcher.is_ignored("node_modules", is_dir=True) is True
    assert matcher.is_ignored("root-only.md") is True
    assert matcher.is_ignored("notes/root-only.md") is False
    assert matcher.is_ignored("skills/coding/scripts/run.sh") is True
    assert matcher.is_ignored("skills/pack/sub/helper.md") is True
    assert matcher.is_ignored("skills/pack/sub/prompts/p1.md") is True
    assert matcher.is_ignored("skills/pack/sub/SKILL.md") is False

    hit = matcher.explain("skills/pack/sub/prompts/p1.md")
    assert hit == IgnoreRuleHit(
        ignored=True,
        source_path="skills/pack/.todocignore",
        line=1,
        pattern="**",
    )
    unmuted = matcher.explain("skills/pack/sub/SKILL.md")
    assert unmuted == IgnoreRuleHit(
        ignored=False,
        source_path="skills/pack/.todocignore",
        line=3,
        pattern="!/*/SKILL.md",
    )
    assert matcher.explain("notes/clean.md") is None


def test_can_prune_dir_respects_negations_and_system_invariants(tmp_path: Path) -> None:
    (tmp_path / ".todocignore").write_text("vendor/\n", encoding="utf-8")
    matcher, _ = load_ignore_matcher(tmp_path)
    assert matcher.can_prune_dir("vendor") is True
    assert matcher.can_prune_dir("notes") is False

    (tmp_path / ".todocignore").write_text("vendor/*\n!vendor/keep.md\n", encoding="utf-8")
    matcher_neg, _ = load_ignore_matcher(tmp_path)
    assert matcher_neg.can_prune_dir("vendor") is False

    assert ".todoc" in SYSTEM_RESERVED_DIRS
    assert ".git" in SYSTEM_RESERVED_DIRS
    assert ".todocignore" in SYSTEM_CONTROL_FILES
    assert "__pycache__/" in DEFAULT_TODOCIGNORE_TEXT


def test_invalid_utf8_todocignore_reports_diagnostic_without_crash(tmp_path: Path) -> None:
    (tmp_path / ".todocignore").write_bytes(b"\xff\xfeinvalid")
    matcher, diags = load_ignore_matcher(tmp_path)
    assert len(diags) == 1
    assert diags[0]["code"] == "ignore.unreadable"
    assert diags[0]["path"] == ".todocignore"
    assert matcher.is_ignored("notes/a.md") is False
```

- [x] **Шаг 2: убедиться, что тест падает**

Run: `.venv/bin/python -m pytest tests/unit/test_ignore_matcher.py -v`
Expected: FAIL с `ModuleNotFoundError: No module named 'todoc.adapters.filesystem.ignore'`

- [x] **Шаг 3: добавить `pathspec>=1.0` в `pyproject.toml`, установить в `.venv` и реализовать `src/todoc/adapters/filesystem/ignore.py`**

В `pyproject.toml` добавить `"pathspec>=1.0"` в `dependencies` и выполнить `.venv/bin/pip install -e ".[dev]"`. В `src/todoc/adapters/filesystem/ignore.py` реализовать детерминированный обход `os.scandir` от `root`, компиляцию каждого непустого/некомментарного правила с сохранением номера строки и экранированных `\#`/`\!`, каскад от корня к подпапкам (`rel_to_base`), `explain` (последнее сработавшее правило в стеке), `can_prune_dir` (`True` только если директория заигнорена и ни один загруженный `.todocignore` вдоль префикса или в корне не содержит `!`-правил, способных размьютить вложенный путь) и возврат `ignore.unreadable` при `OSError`/`UnicodeDecodeError`.

- [x] **Шаг 4: убедиться, что тест проходит со 100% покрытием `ignore.py`**

Run: `.venv/bin/python -m coverage run --branch --source=src/todoc/adapters/filesystem/ignore -m pytest tests/unit/test_ignore_matcher.py -v && .venv/bin/python -m coverage report -m --fail-under=100`
Expected: PASS и `100%` по `src/todoc/adapters/filesystem/ignore.py`

- [x] **Шаг 5: коммит**

```bash
git add pyproject.toml src/todoc/adapters/filesystem/ignore.py tests/unit/test_ignore_matcher.py
git commit -m "feat(ignore): add pathspec-based cascading IgnoreMatcher"
```

### Задача 2: Интеграция `IgnoreMatcher` в сканер, отпечаток корпуса, конфиги папок, скилы и историю

**Файлы:**
- Modify: `src/todoc/adapters/filesystem/scanner.py:12-163`
- Modify: `src/todoc/application/fingerprint.py:25-68`
- Modify: `src/todoc/application/folder_config.py:18-130`
- Modify: `src/todoc/application/skills.py:76-160`
- Modify: `src/todoc/application/history.py:450-605`
- Modify: `src/todoc/service.py:44-160`
- Test: `tests/unit/test_ignore_integration.py`

**Интерфейсы:**
- Consumes: `IgnoreMatcher`, `load_ignore_matcher`, `SYSTEM_RESERVED_DIRS`, `SYSTEM_CONTROL_FILES` из Задачи 1
- Produces:
  - `scan_dataset(root: Path, follow_symlinks: bool = False, max_file_bytes: int = 10485760, hash_cache: dict[str, dict[str, object]] | None = None, *, strict: bool = False, ignore_matcher: IgnoreMatcher | None = None, stats: dict[str, int] | None = None) -> tuple[list[ScannedFolder], list[ScannedFile]]` (при отсутствии `.todocignore` на диске дефолтные окруженческие директории `.obsidian`, `__pycache__`, `node_modules`, `.venv`, `venv`, `tmp_kb_skills_audit` остаются в fallback-исключении для обратной совместимости старых тестовых фикстур без `.todocignore`; при наличии `.todocignore` работает `SYSTEM_RESERVED_*` + `IgnoreMatcher`, а `stats["ignored"]` считает пропущенные по `.todocignore` входы)
  - `source_fingerprint(root: Path, folders: list[Any], files: list[Any], *, ignore_files: tuple[tuple[str, str], ...] = ()) -> str`
  - `load_folder_configs(root: Path, *, ignore_matcher: IgnoreMatcher | None = None) -> tuple[dict[str, FolderConfig], list[dict[str, Any]]]`
  - `scan_skills(vault_root: Path, *, ignore_matcher: IgnoreMatcher | None = None, vault_rel: str = "skills") -> tuple[list[SkillInfo], list[dict[str, Any]]]` (принимает `vault_root = root / "skills"`, возвращает `(skills, diags)`, пропуская `SKILL.md`, где `ignore_matcher.is_ignored(f"{vault_rel}/{rel_md}")`, но сохраняя `_count_dir` ресурсов активных скилов)

- [x] **Шаг 1: написать падающий тест** в `tests/unit/test_ignore_integration.py`

```python
from __future__ import annotations

import json
from pathlib import Path

from todoc.application.folder_config import load_folder_configs
from todoc.application.skills import scan_skills
from todoc.service import DatasetContext


def test_todocignore_excludes_files_invalidates_index_and_keeps_skill_script_counts(root: Path) -> None:
    # Документ в обычной папке и мусорная фикстура в tmp_dump/
    (root / "notes").mkdir(exist_ok=True)
    (root / "notes" / "keep.md").write_text("---\ntitle: Keep\n---\n\n# Keep\n\n## Суть\n\nOk.\n", encoding="utf-8")
    dump = root / "tmp_dump"
    dump.mkdir()
    (dump / ".config.json").write_text(json.dumps({"schema_version": 1, "title": "Dump"}), encoding="utf-8")
    (dump / "broken.json").write_text("{not-json", encoding="utf-8")

    # Активный скил со скриптом + заигноренный фикстурный скил
    skill_dir = root / "skills" / "coding" / "demo-skill"
    (skill_dir / "scripts").mkdir(parents=True)
    (skill_dir / "SKILL.md").write_text(
        "---\nname: demo-skill\ndescription: Demo skill.\n---\n\n# Demo\n",
        encoding="utf-8",
    )
    (skill_dir / "scripts" / "run.sh").write_text("#!/bin/sh\necho ok\n", encoding="utf-8")
    fixture_skill = root / "tmp_dump" / "fixture-skill"
    fixture_skill.mkdir(parents=True)
    (fixture_skill / "SKILL.md").write_text(
        "---\nname: fixture-skill\ndescription: Ignored.\n---\n\n# Ignored\n",
        encoding="utf-8",
    )

    ctx = DatasetContext(root)
    res1 = ctx.ensure_index()
    # До .todocignore tmp_dump/broken.json попадает в документы и даёт ошибку
    assert any(d["path"] == "tmp_dump/broken.json" for d in ctx.scan_and_validate()[4])

    (root / ".todocignore").write_text("tmp_dump/\nskills/**/scripts/\n", encoding="utf-8")
    ctx2 = DatasetContext(root)
    res2 = ctx2.ensure_index()
    assert res2["generation_id"] != res1["generation_id"]
    _folders, docs, _records, _rels, diags = ctx2.scan_and_validate()
    paths = {d["path"] for d in docs}
    assert "notes/keep.md" in paths
    assert "tmp_dump/broken.json" not in paths
    assert "skills/coding/demo-skill/scripts/run.sh" not in paths
    assert diags == []

    configs, cfg_diags = load_folder_configs(root, ignore_matcher=ctx2.ignore_matcher)
    assert "tmp_dump" not in configs and cfg_diags == []

    skills, skill_diags = scan_skills(root / "skills", ignore_matcher=ctx2.ignore_matcher)
    assert skill_diags == []
    by_name = {s.name: s for s in skills}
    assert "demo-skill" in by_name
    assert by_name["demo-skill"].scripts == 1
```

- [x] **Шаг 2: убедиться, что тест падает**

Run: `.venv/bin/python -m pytest tests/unit/test_ignore_integration.py -v`
Expected: FAIL (`res2["generation_id"] == res1["generation_id"]` и `tmp_dump/broken.json` остаётся в индексе)

- [x] **Шаг 3: подключить `IgnoreMatcher` в `scanner.py`, `fingerprint.py`, `folder_config.py`, `skills.py`, `history.py` и `service.py`**

Пробросить `self.ignore_matcher, self.ignore_diagnostics = load_ignore_matcher(self.root)` в `DatasetContext`, добавлять диагностики `ignore.unreadable` в `scan_and_validate`, передавать `ignore_files` в `source_fingerprint`, отсекать заигноренные папки и файлы во всех обходчиках (`scanner.py`, `folder_config.py`, `skills.py` при вызове из `validator.py` и `cli.py`) и убедиться, что `adopt` / `observe_external_changes` в `history.py` работают поверх уже отфильтрованного `scan_dataset` без ложных событий удаления для свежезаигноренных файлов на диске.

- [x] **Шаг 4: убедиться, что тесты проходят**

Run: `.venv/bin/python -m pytest tests/unit/test_ignore_integration.py tests/unit/test_scanner_registry.py tests/unit/test_skills_scan.py tests/unit/test_folder_config.py tests/cli/test_cli_skills_tree.py -v`
Expected: PASS

- [x] **Шаг 5: коммит**

```bash
git add src/todoc/adapters/filesystem/scanner.py src/todoc/application/fingerprint.py \
  src/todoc/application/folder_config.py src/todoc/application/skills.py \
  src/todoc/application/history.py src/todoc/service.py tests/unit/test_ignore_integration.py
git commit -m "feat(ignore): wire IgnoreMatcher across scanner, fingerprint, skills, and history"
```

### Задача 3: Ссылки на заигноренные файлы (`warning` вне `skills/`), защита записи, `explain-path`, `todoc ignore check` и `linkcheck`

**Файлы:**
- Modify: `src/todoc/application/validator.py:310-430`
- Modify: `src/todoc/cli.py:1598-1815`, `src/todoc/cli.py:2854-2888`, `src/todoc/cli.py:3918-3946`
- Modify: `tools/linkcheck.py:40-120`
- Test: `tests/cli/test_ignore_cli.py`

**Интерфейсы:**
- Consumes: `IgnoreMatcher.explain`, `IgnoreMatcher.is_ignored` из Задачи 1; `DatasetContext` из Задачи 2
- Produces:
  - В `validator.py`: при относительной Markdown-ссылке на путь внутри `DATA_ROOT`, отсутствующий в `all_paths`, но физически существующий на диске и совпадающий с `ignore_matcher.is_ignored(...)`:
    - если исходный документ лежит в `skills/` или `skill/` (или его `doc_type` равен `agent-skill` / `agent_skill` / `skill`) — `0` диагностик;
    - иначе — диагностика `code="markdown.link.target_ignored"`, `severity="warning"`, `evidence="<source_path>:<line> (<pattern>)"` (без `markdown.link.target_missing` и без построения mention-рёбер и проверки `#anchor`).
  - В `cli.py`:
    - группа `@cli.group()` `def ignore() -> None:` с листовой командой `@ignore.command("check", cls=UnifiedCommand)` (`--root`, `--output`, `--no-input`, `--stdin`, `[PATHS...]`, полностью совместимой с `K47`/`K48` и discovery в `tests/cli/test_cli_contract.py`) → `result.items = [{"path": ..., "ignored": bool, "source": str | None, "line": int | None, "pattern": str | None}]`, `result.ignored_count: int`
    - `todoc explain-path` для заигноренного пути (в плоском формате `data.result`, без вложенного `matches[]`, как в `src/todoc/cli.py:1625-1636`) → `ok: true`, `data.result = {"path": rel, "ignored": true, "rule_source": f"{hit.source_path}:{hit.line}", "pattern": hit.pattern}`
    - `todoc status` → поле `"ignored": int` в каждом объекте `datasets[]`
    - `docs new` и `records create` на заигноренный целевой путь → `ValidationError(..., "write.path_ignored")` (exit `3`)
  - В `tools/linkcheck.py`: уважение `.todocignore` внутри проверяемого дерева (не проверять ссылки внутри заигноренных `.md`, но считать валидными относительные ссылки из индексируемых `.md` на физически существующие заигноренные файлы).

- [x] **Шаг 1: написать падающий тест** в `tests/cli/test_ignore_cli.py`

```python
from __future__ import annotations

import json
from pathlib import Path
from click.testing import CliRunner

from todoc.cli import cli


def test_links_to_ignored_files_silent_in_skills_and_warn_outside(root: Path) -> None:
    (root / ".todocignore").write_text("dumps/\nskills/**/scripts/\n", encoding="utf-8")
    (root / "dumps").mkdir()
    (root / "dumps" / "raw.txt").write_text("raw", encoding="utf-8")
    (root / "notes").mkdir(exist_ok=True)
    (root / "notes" / "report.md").write_text(
        "---\ntitle: Report\ndoc_type: note\n---\n\n# Report\n\n## Суть\n\nSee [raw](../../dumps/raw.txt).\n",
        encoding="utf-8",
    )
    skill_dir = root / "skills" / "ops" / "runner"
    (skill_dir / "scripts").mkdir(parents=True)
    (skill_dir / "scripts" / "go.sh").write_text("#!/bin/sh\n", encoding="utf-8")
    (skill_dir / "SKILL.md").write_text(
        "---\nname: runner\ndescription: Runner.\n---\n\n# Runner\n\nRun [script](../../plan/scripts/go.sh).\n",
        encoding="utf-8",
    )

    runner = CliRunner()
    res = runner.invoke(cli, ["--root", str(root), "validate", "--all", "--output", "json"])
    assert res.exit_code == 0, res.output
    payload = json.loads(res.output)
    assert payload["ok"] is True
    assert len(payload["diagnostics"]) == 1
    diag = payload["diagnostics"][0]
    assert diag["code"] == "markdown.link.target_ignored"
    assert diag["severity"] == "warning"
    assert diag["path"] == "notes/report.md"


def test_ignore_check_explain_path_status_and_write_guard(root: Path) -> None:
    (root / ".todocignore").write_text("scratch/\n", encoding="utf-8")
    (root / "scratch").mkdir()
    (root / "scratch" / "draft.md").write_text("# Draft\n", encoding="utf-8")
    runner = CliRunner()

    chk = json.loads(runner.invoke(
        cli, ["--root", str(root), "ignore", "check", "scratch/draft.md", "notes/ok.md"]
    ).output)
    assert chk["ok"] is True
    assert chk["data"]["result"]["ignored_count"] == 1
    assert chk["data"]["result"]["items"][0]["ignored"] is True
    assert chk["data"]["result"]["items"][0]["source"] == ".todocignore"
    assert chk["data"]["result"]["items"][0]["line"] == 1

    exp = json.loads(runner.invoke(
        cli, ["--root", str(root), "explain-path", "scratch/draft.md"]
    ).output)
    assert exp["ok"] is True
    assert exp["data"]["result"]["ignored"] is True
    assert exp["data"]["result"]["rule_source"] == ".todocignore:1"
    assert exp["data"]["result"]["pattern"] == "scratch/"

    blocked = runner.invoke(
        cli, ["--root", str(root), "docs", "new", "--apply", "--type", "note", "--title", "X", "--path", "scratch/x.md"]
    )
    assert blocked.exit_code == 3
    assert json.loads(blocked.output)["diagnostics"][0]["code"] == "write.path_ignored"
```

- [x] **Шаг 2: убедиться, что тест падает**

Run: `.venv/bin/python -m pytest tests/cli/test_ignore_cli.py -v`
Expected: FAIL (`No such command 'ignore'`, `markdown.link.target_missing` вместо `markdown.link.target_ignored`)

- [x] **Шаг 3: реализовать обработку ссылок в `validator.py`, команды `ignore check` / `explain-path` / `status` / write-guard в `cli.py` и интеграцию в `tools/linkcheck.py`**

Учесть также системные пути (`.todoc/...`, `.git/...`, `.config.json`, `.todocignore`) в `todoc ignore check` и `explain-path` с `source="system"`. Для `todoc ignore check --stdin` читать пути построчно из `click.get_text_stream("stdin")`; без путей и без `--stdin` возвращать `usage.error` (exit `2`).

- [x] **Шаг 4: убедиться, что тесты и контрактные проверки CLI проходят**

Run: `.venv/bin/python -m pytest tests/cli/test_ignore_cli.py tests/cli/test_cli_contract.py -v`
Expected: PASS

- [x] **Шаг 5: коммит**

```bash
git add src/todoc/application/validator.py src/todoc/cli.py tools/linkcheck.py tests/cli/test_ignore_cli.py
git commit -m "feat(cli): add todoc ignore check, write.path_ignored, and target_ignored warnings"
```

### Задача 4: Генерация `.todocignore` в `todoc init` и устранение шума скилов в `demo/` (`bug-skills-noise-no-todocignore`)

**Файлы:**
- Modify: `src/todoc/config.py:118-220`
- Create: `demo/.todocignore`
- Create: `demo/skills/process/superpowers/.todocignore`
- Test: `tests/unit/test_demo_todocignore.py`

**Интерфейсы:**
- Consumes: `DEFAULT_TODOCIGNORE_TEXT`, `IgnoreMatcher` из Задач 1–3
- Produces:
  - В `init_dataset(root, ...)`: если `root / ".todocignore"` отсутствует, атомарно создаёт стартовый `.todocignore` из `DEFAULT_TODOCIGNORE_TEXT` (существующий пользовательский `.todocignore` никогда не перезаписывает).
  - В `demo/.todocignore` и `demo/skills/process/superpowers/.todocignore`: исключены окруженческие кэши, `skills/**/scripts/`, `skills/**/evals/` и вспомогательные файлы пакета `superpowers` на любой глубине (`**` + `!/*/` + `!/*/SKILL.md` + `!/.config.json`), так что все 30 активных `SKILL.md` и каноничный справочник `skills/docs/todoc-docs/references/query-cheatsheet.md` (`doc_type: reference`) остаются в индексе, а 50 `unknown`-файлов и 15 `opaque`-скриптов `superpowers` уходят из документного индекса `demo/`.

- [x] **Шаг 1: написать падающий тест** в `tests/unit/test_demo_todocignore.py`

```python
from __future__ import annotations

from pathlib import Path

from todoc.config import init_dataset
from todoc.service import DatasetContext

DEMO = Path(__file__).resolve().parents[2] / "demo"


def test_init_creates_todocignore_without_clobbering_existing(tmp_path: Path) -> None:
    kb = tmp_path / "kb"
    kb.mkdir()
    init_dataset(kb)
    assert (kb / ".todocignore").is_file()

    kb2 = tmp_path / "kb2"
    kb2.mkdir()
    (kb2 / ".todocignore").write_text("custom/\n", encoding="utf-8")
    init_dataset(kb2)
    assert (kb2 / ".todocignore").read_text(encoding="utf-8") == "custom/\n"


def test_demo_todocignore_removes_superpowers_unknown_and_script_noise() -> None:
    ctx = DatasetContext(DEMO)
    _folders, docs, _records, _rels, diags = ctx.scan_and_validate(write_cache=False)
    assert diags == []
    skill_docs = [d for d in docs if d["path"].startswith("skills/")]
    assert not any(d["doc_type"] == "unknown" or d["format"] == "opaque" for d in skill_docs)
    superpowers_docs = [d for d in skill_docs if d["path"].startswith("skills/process/superpowers/")]
    assert len(superpowers_docs) == 15
    assert all(d["path"].endswith("/SKILL.md") for d in superpowers_docs)
    assert any(d["path"] == "skills/docs/todoc-docs/references/query-cheatsheet.md" for d in skill_docs)
```

- [x] **Шаг 2: убедиться, что тест падает**

Run: `.venv/bin/python -m pytest tests/unit/test_demo_todocignore.py -v`
Expected: FAIL (`(kb / ".todocignore").is_file()` is `False`, а в `demo/skills/` есть вспомогательные `.md` и `scripts/*`)

- [x] **Шаг 3: обновить `init_dataset` в `src/todoc/config.py`, создать `demo/.todocignore` и `demo/skills/process/superpowers/.todocignore`, пересобрать индекс `demo/`**

Проверить, что ни один документ `demo/` вне `skills/` не ссылается на заигноренные вспомогательные файлы `superpowers` (чтобы `todoc validate --root demo --all` оставался с `0` диагностик и `tools/linkcheck.py` давал `broken 0`).

- [x] **Шаг 4: убедиться, что тест и валидация `demo/` проходят**

Run: `.venv/bin/python -m pytest tests/unit/test_demo_todocignore.py -v && .venv/bin/todoc validate --root demo --all && .venv/bin/python tools/linkcheck.py`
Expected: PASS, `diagnostic_count: 0`, `broken 0`

- [x] **Шаг 5: коммит**

```bash
git add src/todoc/config.py demo/.todocignore demo/skills/process/superpowers/.todocignore tests/unit/test_demo_todocignore.py
git commit -m "feat(ignore): ship default .todocignore in init and clean demo skill noise (bug-skills-noise-no-todocignore)"
```

### Задача 5: Валидация именования типов `1–2` слова `snake_case` (мягкий режим) и команда `todoc types create`

**Файлы:**
- Modify: `src/todoc/typing_system/descriptors.py:40-90`, `src/todoc/typing_system/descriptors.py:175-295`
- Modify: `src/todoc/config.py:68-120`
- Modify: `src/todoc/cli.py:281-318`, `src/todoc/cli.py:3558-3780`
- Test: `tests/unit/test_type_naming.py`

**Интерфейсы:**
- Consumes: `ValidationError` из `todoc.errors`
- Produces:
  - `TYPE_ID_MAX: int = 40`
  - `TYPE_ID_RE: re.Pattern[str] = re.compile(r"^[a-z][a-z0-9]*(?:_[a-z0-9]+)?$")`
  - `LEGACY_TYPE_ID_RE: re.Pattern[str] = re.compile(r"^[a-z][a-z0-9]*(?:-[a-z0-9]+)$")`
  - `validate_type_id_for_create(type_id: str) -> None` — при нарушении `len <= 40` или `TYPE_ID_RE` бросает `ValidationError(..., "config.invalid_type_id")` (вызывается в `_write_type_assets` и в `todoc types create`)
  - В `descriptor_diagnostics(..., dir_name: str | None = None)`:
    - если `dir_name is not None and dir_name != type_id` → `{"code": "config.type_dir_mismatch", "severity": "error", ...}`
    - если `len(type_id) > TYPE_ID_MAX` или не совпали ни `TYPE_ID_RE`, ни `LEGACY_TYPE_ID_RE` (`BugReport`, `three_word_type`, `three-word-type`, кириллица, `_lead`, `a__b`) → `{"code": "config.invalid_type_id", "severity": "error", ...}`
    - если совпал `LEGACY_TYPE_ID_RE` (`bug-report`, `api-endpoint`) → `{"code": "config.legacy_type_id", "severity": "warning", "suggested_fixes": [type_id.replace("-", "_")], ...}`
  - В `config.py`: `DEFAULT_DOC_TYPES` свежего `init_dataset` использует `glossary_entry` и `research_note` (вместо дефисных), поэтому `check-config` на новом датасете даёт `issues: 0, warnings: 0`.
  - В `cli.py`: листовая команда `@types.command("create", cls=UnifiedCommand)` (`--root`, `--output`, `--no-input`, `--kind <dir_type|doc_type|entity_type|relation_type>`, `--id <type_id>`, `--description <text>`, `--preview`, `--apply`, `--if-plan-hash`), которая вызывает `_check_action_flags(preview, apply_)` **до** `_single_context(roots, "types")`, проверяет `validate_type_id_for_create(type_id)` и `--if-plan-hash` (`write.hash_mismatch`) до записи (под контракт `tests/cli/test_cli_contract.py`).

- [x] **Шаг 1: написать падающий тест** в `tests/unit/test_type_naming.py`

```python
from __future__ import annotations

import json
from pathlib import Path
import pytest
from click.testing import CliRunner

from todoc.cli import cli
from todoc.errors import ValidationError
from todoc.typing_system.descriptors import TYPE_ID_RE, validate_type_id_for_create


@pytest.mark.parametrize("valid_id", ["state", "state_doc", "bug_report", "api_v2", "a1_b2"])
def test_valid_snake_case_type_ids_accepted(valid_id: str) -> None:
    assert TYPE_ID_RE.fullmatch(valid_id)
    validate_type_id_for_create(valid_id)


@pytest.mark.parametrize(
    "bad_id",
    ["bug-report", "three_word_type", "BugReport", "отчёт", "_state", "state_", "a__b", "a" * 41, ""],
)
def test_create_rejects_non_snake_case_and_hyphenated_ids(bad_id: str) -> None:
    with pytest.raises(ValidationError) as exc:
        validate_type_id_for_create(bad_id)
    assert exc.value.code == "config.invalid_type_id"


def test_check_config_warns_on_legacy_kebab_and_errors_on_invalid_or_dir_mismatch(root: Path) -> None:
    runner = CliRunner()
    # Чистый свежий датасет — 0 проблем и 0 предупреждений
    clean = json.loads(runner.invoke(cli, ["--root", str(root), "check-config"]).output)
    assert clean["ok"] is True
    assert clean["data"]["result"]["datasets"][0]["issues"] == 0

    # Старый двусловный kebab-тип на диске → warning (ok остаётся True!)
    legacy_dir = root / ".todoc" / "doc_types" / "bug-report"
    legacy_dir.mkdir(parents=True)
    (legacy_dir / "type.json").write_text(
        json.dumps({"schema_version": 1, "type_id": "bug-report", "version": "0.1", "kind": "doc_type", "description": "Legacy."}),
        encoding="utf-8",
    )
    warn_res = runner.invoke(cli, ["--root", str(root), "check-config"])
    assert warn_res.exit_code == 0
    warn_payload = json.loads(warn_res.output)
    assert warn_payload["ok"] is True
    assert warn_payload["diagnostics"][0]["code"] == "config.legacy_type_id"
    assert warn_payload["diagnostics"][0]["severity"] == "warning"

    # Попытка создать новый дефисный тип через CLI блокируется error (exit 3)
    blocked = runner.invoke(
        cli,
        ["--root", str(root), "types", "create", "--apply", "--kind", "doc_type", "--id", "new-bad", "--description", "No"],
    )
    assert blocked.exit_code == 3
    assert json.loads(blocked.output)["diagnostics"][0]["code"] == "config.invalid_type_id"

    # Создание валидного snake_case типа проходит
    created = runner.invoke(
        cli,
        ["--root", str(root), "types", "create", "--apply", "--kind", "doc_type", "--id", "state_doc", "--description", "State AS-IS"],
    )
    assert created.exit_code == 0, created.output

    # Несовпадение папки и type_id → error config.type_dir_mismatch
    mismatch = root / ".todoc" / "dir_types" / "wrong_folder"
    mismatch.mkdir(parents=True)
    (mismatch / "type.json").write_text(
        json.dumps({"schema_version": 1, "type_id": "other_id", "version": "0.1", "kind": "dir_type", "description": "Mismatch."}),
        encoding="utf-8",
    )
    err_res = runner.invoke(cli, ["--root", str(root), "check-config"])
    assert err_res.exit_code == 3
    assert any(d["code"] == "config.type_dir_mismatch" for d in json.loads(err_res.output)["diagnostics"])
```

- [x] **Шаг 2: убедиться, что тест падает**

Run: `.venv/bin/python -m pytest tests/unit/test_type_naming.py -v`
Expected: FAIL с `ImportError: cannot import name 'TYPE_ID_RE'`

- [x] **Шаг 3: реализовать валидацию `TYPE_ID_RE` / `LEGACY_TYPE_ID_RE`, обновить `DEFAULT_DOC_TYPES` в `config.py` и добавить `todoc types create` в `cli.py`**

В `TypeRegistry._load_dir` сохранять фактическое имя папки дескриптора (например, через внутреннюю карту `self._dir_names[(kind, type_id)]` или обход каталогов `base.iterdir()` в `check-config`), чтобы несовпадение `wrong_folder/type.json` с `"type_id": "other_id"` гарантированно ловилось как `config.type_dir_mismatch`.

- [x] **Шаг 4: убедиться, что новые и существующие тесты конфигурации проходят**

Run: `.venv/bin/python -m pytest tests/unit/test_type_naming.py tests/unit/test_type_assets.py tests/cli/test_type_assets_cli.py -v`
Expected: PASS

- [x] **Шаг 5: коммит**

```bash
git add src/todoc/typing_system/descriptors.py src/todoc/config.py src/todoc/cli.py tests/unit/test_type_naming.py
git commit -m "feat(types): enforce snake_case on new types and warn on legacy kebab type_ids"
```

### Задача 6: Зарезервированный `dir_type: state` и тип документа `doc_type: state_doc`

**Файлы:**
- Modify: `src/todoc/typing_system/resolver.py:18-26`
- Modify: `src/todoc/config.py:52-100`, `src/todoc/config.py:155-205`
- Modify: `demo/.todoc/rules/directory-rules.json:145-160`
- Modify: `demo/.todoc/rules/document-rules.json`
- Create: `demo/.todoc/doc_types/state_doc/type.json`
- Create: `demo/.todoc/doc_types/state_doc/template.md`
- Create: `demo/.todoc/doc_types/state_doc/prompts/read.md`
- Create: `demo/.todoc/doc_types/state_doc/prompts/create.md`
- Create: `demo/.todoc/doc_types/state_doc/prompts/edit.md`
- Create: `demo/.todoc/doc_types/state_doc/prompts/delete.md`
- Modify: `tests/unit/test_demo_prompts_policy.py:8-24` (увеличение ожидаемого числа типов с `56` до `57` и соблюдение правила `todoc sync` без `--patch-file` в `state_doc/prompts/edit.md`)
- Test: `tests/unit/test_state_taxonomy.py`

**Интерфейсы:**
- Consumes: `TYPE_ID_RE`, `validate_type_id_for_create` из Задачи 5
- Produces:
  - `RESERVED_DIR_TYPES["state"] == "state"` в `resolver.py`
  - Правило `{"id": "reserved-state", "match": {"kind": "directory", "glob": "**/state"}, "assign": {"dir_type": "state"}, "priority": 100}` в `default_directory_rules()` и в `demo/.todoc/rules/directory-rules.json`
  - Дескриптор `doc_type: state_doc` (`format: "markdown"`, `template: "template.md"`, `allowed_statuses: ["active", "deprecated", "superseded"]`, шаблон с секциями `## Назначение`, `## Реализованное поведение`, `## Контракты и инварианты`, без жёсткого `required_sections` в `type.json`, чтобы гетерогенные срезы `docs/state/*.md` проходили без ложных ошибок секций) в `demo/.todoc/doc_types/state_doc/` и в `init_dataset`.

- [x] **Шаг 1: написать падающий тест** в `tests/unit/test_state_taxonomy.py`

```python
from __future__ import annotations

import json
from pathlib import Path
from click.testing import CliRunner

from todoc.cli import cli
from todoc.typing_system.resolver import RESERVED_DIR_TYPES

DEMO = Path(__file__).resolve().parents[2] / "demo"


def test_state_is_reserved_at_any_depth_and_state_doc_is_registered(root: Path) -> None:
    assert RESERVED_DIR_TYPES.get("state") == "state"
    (root / "state").mkdir()
    (root / "projects" / "shop" / "state").mkdir(parents=True)

    runner = CliRunner()
    top = json.loads(runner.invoke(cli, ["--root", str(root), "explain-path", "state"]).output)
    nested = json.loads(runner.invoke(cli, ["--root", str(root), "explain-path", "projects/shop/state"]).output)
    assert top["data"]["result"]["dir_type"] == "state"
    assert nested["data"]["result"]["dir_type"] == "state"

    created = runner.invoke(
        cli,
        ["--root", str(root), "docs", "new", "--apply", "--type", "state_doc", "--title", "Срез авторизации", "--path", "state/auth.md"],
    )
    assert created.exit_code == 0, created.output
    demo_show = json.loads(runner.invoke(cli, ["--root", str(DEMO), "types", "show", "state_doc"]).output)
    assert demo_show["ok"] is True
    assert demo_show["data"]["result"]["type"]["allowed_statuses"] == ["active", "deprecated", "superseded"]
```

- [x] **Шаг 2: убедиться, что тест падает**

Run: `.venv/bin/python -m pytest tests/unit/test_state_taxonomy.py -v`
Expected: FAIL (`RESERVED_DIR_TYPES.get("state") is None`, `state_doc` не найден)

- [x] **Шаг 3: добавить `state` в `RESERVED_DIR_TYPES` и `init_dataset`, создать `state_doc` в `config.py` и `demo/.todoc/doc_types/state_doc/`, обновить `tests/unit/test_demo_prompts_policy.py`**

В промптах `demo/.todoc/doc_types/state_doc/prompts/{read,create,edit,delete}.md` описать правило триады `idea → plan → state` («в `state/` хранится только то, что реально работает сегодня `AS-IS`»), прямую правку с `todoc sync --apply` (без `--patch-file`) и конвенцию латинских kebab-имён файлов с русским `title`.

- [x] **Шаг 4: убедиться, что тест и валидация `demo/` проходят**

Run: `.venv/bin/python -m pytest tests/unit/test_state_taxonomy.py tests/unit/test_demo_prompts_policy.py -v && .venv/bin/todoc check-config --root demo && .venv/bin/todoc validate --root demo --all`
Expected: PASS, `ok: true`, `diagnostic_count: 0`

- [x] **Шаг 5: коммит**

```bash
git add src/todoc/typing_system/resolver.py src/todoc/config.py \
  demo/.todoc/rules/directory-rules.json demo/.todoc/rules/document-rules.json \
  demo/.todoc/doc_types/state_doc tests/unit/test_demo_prompts_policy.py tests/unit/test_state_taxonomy.py
git commit -m "feat(state): register reserved dir_type state and doc_type state_doc"
```

### Задача 7: Перенос `demo/references/state/*` → `demo/state/*`, обновление `refresh_demo_state.py` и скилов кристаллизации

**Файлы:**
- Modify: `tools/refresh_demo_state.py:1-164`
- Create: `demo/state/.config.json`
- Move / Modify: `demo/references/state/*.md` → `demo/state/*.md` (`20` файлов)
- Modify: `demo/records/documents/*.json` (`16` зеркал с `source_path: "references/state/..."` → `"state/..."`), `demo/attachments/docs-inventory.csv`
- Modify: входящие ссылки в `demo/HOME.md`, `demo/skills/docs/todoc-docs/SKILL.md`, `demo/notes/unified-cli-release.md`, `demo/ideas/*.md`, `demo/plan/*.md`, `demo/bugs/*.md`
- Modify: `demo/skills/process/todoc-execute/SKILL.md`, `demo/skills/process/todoc-transitions/SKILL.md`
- Modify / Test: `tests/unit/test_refresh_demo_state.py:16-108` (сохранить все 6 контрактных тестов `bug-refresh-demo-state-broken`, обновив в них `dst = tmp_path / "demo" / "state"`, `doc_type: state_doc` и глубину пересчитанных ссылок `../README.md` / `../plan/...`, и дописать в конец интеграционный тест `demo/state/`)

**Интерфейсы:**
- Consumes: `dir_type: state` и `doc_type: state_doc` из Задачи 6
- Produces:
  - `tools/refresh_demo_state.py` синхронизирует `docs/state/*.md` → `demo/state/*.md` (`DST = REPO / "demo" / "state"`), пересчитывает относительные ссылки для глубины `demo/state/` (`../plan/...`, `../README.md`, `../references/workflow.md`), сохраняет `created`, `updated`, `status` (дефолт `active`) и `tags` во front matter и выставляет `doc_type: state_doc` (для `README.md` — `state_doc`).
  - `demo/state/.config.json` описывает раздел (`title: "Состояние системы (AS-IS)"`, `aliases: "состояние|реальность|as-is|state|текущее устройство"`, `order: 2`, `tags: ["state", "as-is"]`).
  - Каталог `demo/references/state/` полностью удалён, все внутренние ссылки в `demo/` переключены на `state/*.md`, а скилы `todoc-execute` и `todoc-transitions` содержат шаг актуализации `state/` при переводе плана в `done`.

- [x] **Шаг 1: расширить существующий `tests/unit/test_refresh_demo_state.py` падающим тестом и ожиданиями глубины `demo/state/`**

Обновить в `tests/unit/test_refresh_demo_state.py` фикстуру `layout` (`dst = tmp_path / "demo" / "state"`, `(dst.parent / "ideas").mkdir(...)`), ожидания `test_link_remap_delink_and_after_plan` (`"[asset](../../README.md)"`, `"[after](../../plan/after/foo.after.md)"`, `"[plan](../../constitution/constitution.md)"`) и дописать в конец файла:

```python
def test_demo_state_lives_at_root_with_state_doc_and_refresh_check_passes() -> None:
    from todoc.service import DatasetContext

    demo = REPO / "demo"
    assert not (demo / "references" / "state").exists()
    assert (demo / "state" / ".config.json").is_file()
    assert (demo / "state" / "01-overview.md").is_file()
    assert refresh.main(["--check"]) == 0

    ctx = DatasetContext(demo)
    folders, docs, _records, _rels, diags = ctx.scan_and_validate(write_cache=False)
    assert diags == []
    state_folder = next(f for f in folders if f["path"] == "state")
    assert state_folder["dir_type"] == "state"
    overview = next(d for d in docs if d["path"] == "state/01-overview.md")
    assert overview["doc_type"] == "state_doc"
```

- [x] **Шаг 2: убедиться, что тест падает**

Run: `.venv/bin/python -m pytest tests/unit/test_refresh_demo_state.py -v`
Expected: FAIL (`(DEMO / "references" / "state").exists()` is `True`)

- [x] **Шаг 3: перенести 20 файлов в `demo/state/`, обновить `tools/refresh_demo_state.py`, зеркала записей, CSV, все относительные ссылки в `demo/`, скилы `todoc-execute` / `todoc-transitions` и выполнить `todoc sync`**

В `tools/refresh_demo_state.py` обновить `REMAP` под глубину `demo/state/` (`"../plan/constitution.md"` остаётся `"../plan/constitution.md"`, `"../../SKILL.md"` → `"../skill/SKILL.md"`, `"../../demo/README.md"` → `"../README.md"`, `"../../demo/competitors/basic-memory.md"` → `"../competitors/basic-memory.md"`, `"../../references/workflow.md"` → `"../references/workflow.md"`, `AFTER` → `"../plan/after/{name}"`, `DEMO_ASSET` → `"../{rest_path}"`), сохранять `tags` и `status: active` при генерации front matter и прогнать `tools/refresh_demo_state.py` без `--check`, а затем `todoc index rebuild --apply --root demo`.

- [x] **Шаг 4: убедиться, что тест, валидатор, `stale` и `linkcheck` проходят**

Run: `.venv/bin/python -m pytest tests/unit/test_refresh_demo_state.py -v && .venv/bin/todoc validate --root demo --all && .venv/bin/python tools/linkcheck.py`
Expected: PASS, `diagnostic_count: 0`, `broken 0`

- [x] **Шаг 5: коммит**

```bash
git add tools/refresh_demo_state.py demo/ tests/unit/test_refresh_demo_state.py
git commit -m "feat(demo): move state AS-IS docs from references/state to root demo/state"
```

### Задача 8: Зарезервированный `dir_type: archive` и проекция `dir_type` / `archived` в снапшот

**Файлы:**
- Modify: `src/todoc/typing_system/resolver.py:18-28`
- Modify: `src/todoc/config.py:52-70`, `src/todoc/config.py:155-180`
- Modify: `src/todoc/service.py:70-155`
- Modify: `src/todoc/application/fingerprint.py:55-68` (бамп версии формата в `corpus_digest`, чтобы старый снапшот в `.todoc/index/current/` получал статус `"stale"` в `RegistryStore.inspect` и бесшовно пересобирался через `ensure_index()`)
- Modify: `demo/.todoc/rules/directory-rules.json`
- Create: `demo/.todoc/dir_types/archive/type.json`
- Create: `demo/archive/.config.json`
- Test: `tests/unit/test_archive_snapshot.py`

**Интерфейсы:**
- Consumes: `RESERVED_DIR_TYPES` из `resolver.py`
- Produces:
  - `RESERVED_DIR_TYPES["archive"] == "archive"`
  - Правило `{"id": "reserved-archive", "match": {"kind": "directory", "glob": "**/archive"}, "assign": {"dir_type": "archive"}, "priority": 100}` в `default_directory_rules()` и `demo/.todoc/rules/directory-rules.json`
  - `is_archived_path(rel_path: str, folder_types: Mapping[str, str]) -> bool` в `src/todoc/service.py`: возвращает `True`, если родительская папка `rel_path` (или сама папка, если проверяется путь папки) либо любой её предок имеет `folder_types.get(anc) == "archive"` (покрывает `archive/x.md`, `ideas/archive/old.md`, `tasks/archive/t1.json`, `changes/archive/2026-11-28-c1/proposal.md`)
  - Каждая запись в `documents` и каждая запись в `records` из `DatasetContext.scan_and_validate()` содержит `"dir_type": str` и `"archived": bool`.

- [x] **Шаг 1: написать падающий тест** в `tests/unit/test_archive_snapshot.py`

```python
from __future__ import annotations

import json
from pathlib import Path

from todoc.service import DatasetContext, is_archived_path
from todoc.typing_system.resolver import RESERVED_DIR_TYPES


def test_archive_dir_type_propagates_to_documents_and_records_at_any_depth(root: Path) -> None:
    assert RESERVED_DIR_TYPES.get("archive") == "archive"
    (root / "notes").mkdir(exist_ok=True)
    (root / "notes" / "active.md").write_text("---\ntitle: Active\n---\n\n# Active\n", encoding="utf-8")
    (root / "archive" / "plans").mkdir(parents=True)
    (root / "archive" / "plans" / "done-plan.md").write_text("---\ntitle: Done\n---\n\n# Done\n", encoding="utf-8")
    (root / "changes" / "archive" / "2026-11-28-old").mkdir(parents=True)
    (root / "changes" / "archive" / "2026-11-28-old" / "proposal.md").write_text("# Old\n", encoding="utf-8")
    (root / "records" / "workouts" / "archive").mkdir(parents=True)
    (root / "records" / "workouts" / "archive" / "w-old.json").write_text(
        json.dumps({"schema_version": 1, "record_id": "workout:old", "entity_type": "workout", "date": "2026-11-01"}) + "\n",
        encoding="utf-8",
    )

    ctx = DatasetContext(root)
    folders, docs, records, _rels, diags = ctx.scan_and_validate()
    assert diags == []
    ftypes = {f["path"]: f["dir_type"] for f in folders}
    assert ftypes["archive"] == "archive"
    assert ftypes["changes/archive"] == "archive"
    assert ftypes["records/workouts/archive"] == "archive"
    assert is_archived_path("archive/plans/done-plan.md", ftypes) is True
    assert is_archived_path("changes/archive/2026-11-28-old/proposal.md", ftypes) is True
    assert is_archived_path("notes/active.md", ftypes) is False

    by_path = {d["path"]: d for d in docs}
    assert by_path["notes/active.md"]["archived"] is False
    assert by_path["archive/plans/done-plan.md"]["archived"] is True
    assert by_path["changes/archive/2026-11-28-old/proposal.md"]["archived"] is True
    rec = next(r for r in records if r["record_id"] == "workout:old")
    assert rec["archived"] is True
    assert rec["dir_type"] == "archive"
```

- [x] **Шаг 2: убедиться, что тест падает**

Run: `.venv/bin/python -m pytest tests/unit/test_archive_snapshot.py -v`
Expected: FAIL с `ImportError: cannot import name 'is_archived_path'`

- [x] **Шаг 3: добавить `archive` в `RESERVED_DIR_TYPES`, `config.py`, `demo/.todoc/`, создать `demo/archive/.config.json` и пробросить `dir_type` + `archived` в `service.py`**

Проверить, что `todoc change archive` и `todoc change list` продолжают корректно читать заархивированные изменения в `changes/archive/`.

- [x] **Шаг 4: убедиться, что тесты проходят**

Run: `.venv/bin/python -m pytest tests/unit/test_archive_snapshot.py tests/unit/test_changes.py tests/cli/test_cli_changes.py -v`
Expected: PASS

- [x] **Шаг 5: коммит**

```bash
git add src/todoc/typing_system/resolver.py src/todoc/config.py src/todoc/service.py \
  src/todoc/application/fingerprint.py demo/.todoc/rules/directory-rules.json \
  demo/.todoc/dir_types/archive/type.json demo/archive/.config.json tests/unit/test_archive_snapshot.py
git commit -m "feat(archive): add reserved dir_type archive and propagate archived flag in snapshot"
```

### Задача 9: Мультизначные OR-фильтры (`|`, `--dir-type`) и скрытие архива по умолчанию (`--scope active`) в выборках документов и папок

**Файлы:**
- Modify: `src/todoc/application/filters.py:18-60`
- Modify: `src/todoc/application/documents.py:12-90`
- Modify: `src/todoc/application/search.py:125-210`
- Modify: `src/todoc/application/folder_config.py:210-278`
- Modify: `src/todoc/cli.py:1818-2520` (`docs list`, `docs search`, `docs suggest`, `docs tree`)
- Modify: `tests/cli/test_unified_docs.py:60-76` (`test_tree_depth_and_scope`: фикстура глубины `notes/sub` + явная проверка скрытия `notes/archive` при дефолтном `--scope active` и возврата при `--scope all`)
- Test: `tests/cli/test_archive_and_dir_type_docs.py`

**Интерфейсы:**
- Consumes: поля `dir_type` и `archived` в строках `documents` из Задачи 8
- Produces:
  - В `src/todoc/application/filters.py`:
    - `SCOPES: tuple[str, ...] = ("active", "archive", "all")`
    - `parse_pipe_filter(values: Iterable[str], *, allowed: Collection[str] | None = None, unknown_code: str = "usage.unknown_value") -> tuple[str, ...]` (пустой элемент `""` / `"a|"` бросает `TodocError(..., EXIT_USAGE, "usage.empty_filter")`; значение вне `allowed` бросает `TodocError(..., EXIT_USAGE, unknown_code)`)
    - `resolve_archive_scope(scope: str | None, *, explicit_scope: bool, dir_types: tuple[str, ...] = (), within_paths: tuple[str, ...] = (), folder_types: Mapping[str, str] | None = None) -> str`:
      - без явного `--scope`: если `"archive"` явно указан в `dir_types`, возвращает `"archive"` (при `dir_types == ("archive",)`) или `"all"` (при комбинации `"archive|state"`); если любой путь в `within_paths` указывает внутрь папки с `dir_type == "archive"`, бросает `TodocError(..., EXIT_USAGE, "usage.scope_conflict")` (чтобы запрос `--within archive` без `--scope` не молчал нулём, а подсказывал `--scope archive|all`); иначе возвращает `"active"`;
      - при явном `--scope active` одновременно с `"archive"` в `dir_types` или путём `within_paths` внутри `archive` бросает `TodocError(..., EXIT_USAGE, "usage.scope_conflict")`.
    - `matches_scope(is_archived: bool, scope: str) -> bool`
  - Флаги `--scope [active|archive|all]` (default `"active"`) и `--dir-type TEXT` (через `|`, с валидацией против `ctx.registry_types.dir_types`) добавлены в `docs search`, `docs list`, `docs tree` и `--scope` в `docs suggest`; `|`-списки работают также для `--type`, `--within`, `--tag`. Поле `"dir_type"` и `"archived"` доступны в `--fields` у `docs list`. Прямое чтение `docs read --id` читает архивные документы всегда без ограничений.

- [x] **Шаг 1: написать падающий тест** в `tests/cli/test_archive_and_dir_type_docs.py`

```python
from __future__ import annotations

import json
from pathlib import Path
from click.testing import CliRunner

from todoc.cli import cli


def test_archive_hidden_by_default_across_docs_search_list_tree_and_suggest(root: Path) -> None:
    (root / "notes").mkdir(exist_ok=True)
    (root / "notes" / "live.md").write_text(
        "---\ntitle: Live token\ndoc_type: note\ntags: [auth]\n---\n\n# Live\n\n## Суть\n\nRefresh token rotation.\n",
        encoding="utf-8",
    )
    (root / "state").mkdir(exist_ok=True)
    (root / "state" / "auth-state.md").write_text(
        "---\ntitle: Auth state\ndoc_type: state_doc\ntags: [state]\n---\n\n# Auth\n\nRefresh token rotation AS-IS.\n",
        encoding="utf-8",
    )
    (root / "archive" / "ideas").mkdir(parents=True)
    (root / "archive" / ".config.json").write_text(
        json.dumps({"schema_version": 1, "title": "Архив", "aliases": "token|архив"}),
        encoding="utf-8",
    )
    (root / "archive" / "ideas" / "old-idea.md").write_text(
        "---\nid: doc:old-idea\ntitle: Old token idea\ndoc_type: note\ntags: [auth]\n---\n\n# Old\n\n## Суть\n\nRefresh token rotation old.\n",
        encoding="utf-8",
    )

    runner = CliRunner()
    # 1. По умолчанию (без опции архива) архив НЕ виден ни в search, ни в list, ни в tree, ни в suggest
    s_default = json.loads(runner.invoke(cli, ["--root", str(root), "docs", "search", "--query", "rotation"]).output)
    assert {i["path"] for i in s_default["data"]["result"]["items"]} == {"notes/live.md", "state/auth-state.md"}

    l_default = json.loads(runner.invoke(cli, ["--root", str(root), "docs", "list"]).output)
    assert "archive/ideas/old-idea.md" not in {i["path"] for i in l_default["data"]["result"]["items"]}

    t_default = json.loads(runner.invoke(cli, ["--root", str(root), "docs", "tree", "--view", "flat", "--limit", "200"]).output)
    assert not any(i["path"].startswith("archive") for i in t_default["data"]["result"]["items"])

    sug_default = json.loads(runner.invoke(cli, ["--root", str(root), "docs", "suggest", "--query", "token"]).output)
    assert "archive" not in {i["path"] for i in sug_default["data"]["result"]["items"]}

    # 2. --scope archive и --scope all
    s_arch = json.loads(runner.invoke(cli, ["--root", str(root), "docs", "search", "--query", "rotation", "--scope", "archive"]).output)
    assert [i["path"] for i in s_arch["data"]["result"]["items"]] == ["archive/ideas/old-idea.md"]

    s_all = json.loads(runner.invoke(cli, ["--root", str(root), "docs", "search", "--query", "rotation", "--scope", "all"]).output)
    assert len(s_all["data"]["result"]["items"]) == 3

    # 3. OR-фильтр --dir-type "archive|state" и прямое чтение docs read --id
    s_or = json.loads(runner.invoke(
        cli, ["--root", str(root), "docs", "search", "--query", "rotation", "--dir-type", "archive|state"]
    ).output)
    assert {i["path"] for i in s_or["data"]["result"]["items"]} == {"archive/ideas/old-idea.md", "state/auth-state.md"}

    read_arch = json.loads(runner.invoke(cli, ["--root", str(root), "docs", "read", "--id", "doc:old-idea"]).output)
    assert read_arch["ok"] is True

    # 4. Ошибки использования на неизвестный dir_type, пустой фильтр и конфликт scope
    bad_dir = runner.invoke(cli, ["--root", str(root), "docs", "search", "--query", "rotation", "--dir-type", "nonexistent"])
    assert bad_dir.exit_code == 2
    assert json.loads(bad_dir.output)["diagnostics"][0]["code"] == "usage.unknown_value"

    conflict = runner.invoke(cli, ["--root", str(root), "docs", "list", "--within", "archive"])
    assert conflict.exit_code == 2
    assert json.loads(conflict.output)["diagnostics"][0]["code"] == "usage.scope_conflict"
```

- [x] **Шаг 2: убедиться, что тест падает**

Run: `.venv/bin/python -m pytest tests/cli/test_archive_and_dir_type_docs.py -v`
Expected: FAIL (`No such option: --scope` / `No such option: --dir-type`, архивный документ попадает в дефолтный `docs search`)

- [x] **Шаг 3: реализовать `parse_pipe_filter`, `resolve_archive_scope` и подключить `--scope` + `--dir-type` + `|`-списки в `filters.py`, `documents.py`, `search.py`, `folder_config.py` и `cli.py`**

Проверить, что в `docs search` при наследовании типа папки у вложенного пути `archive/ideas/old-idea.md` фильтр `--dir-type archive` срабатывает по предкам с `dir_type == "archive"` (не только по непосредственному родителю `archive/ideas`), а `selection`-список курсоров пагинации в `docs list` / `docs search` / `docs tree` включает `scope` и `dir_types`.

- [x] **Шаг 4: убедиться, что новые и все существующие тесты документов и поиска проходят**

Run: `.venv/bin/python -m pytest tests/cli/test_archive_and_dir_type_docs.py tests/cli/test_unified_docs.py tests/cli/test_cli_docs_suggest.py tests/unit/test_search_write.py tests/unit/test_search_folder_boost.py -v`
Expected: PASS

- [x] **Шаг 5: коммит**

```bash
git add src/todoc/application/filters.py src/todoc/application/documents.py \
  src/todoc/application/search.py src/todoc/application/folder_config.py \
  src/todoc/cli.py tests/cli/test_unified_docs.py tests/cli/test_archive_and_dir_type_docs.py
git commit -m "feat(search): exclude archive by default (--scope active) and add --dir-type pipe filters"
```

### Задача 10: Скрытие архива в выборках записей (`records`), каталог `guidance`, скилы, документация и финальные гейты

**Файлы:**
- Modify: `src/todoc/application/query.py:35-95`
- Modify: `src/todoc/cli.py:2927-3270` (`records list`, `records query`, `records aggregate`)
- Modify: `src/todoc/data/guidance/ru.json`
- Modify: `demo/bugs/bug-skills-noise-no-todocignore.md`, `demo/bugs/bug-refresh-demo-state-broken.md` (заметки о реализации `.todocignore` и переноса `demo/state/`, согласованные с `plan/open-bug-backlog-closure.md` §3.9 и §4.1, без смены статуса в терминальный без команды пользователя)
- Modify: `demo/skills/docs/todoc-docs/SKILL.md`, `demo/skills/process/todoc-backlog/SKILL.md`, `demo/skills/process/todoc-transitions/SKILL.md`
- Modify: `README.md`, `SKILL.md`, `demo/README.md`, `demo/HOME.md`, `docs/state/03-cli-reference.md`, `docs/state/04-config-and-types.md`, `docs/state/06-validation-and-diagnostics.md`, `docs/state/07-search-and-read.md`, `docs/state/13-demo-dataset.md`
- Test: `tests/cli/test_archive_records_and_guidance.py`

**Интерфейсы:**
- Consumes: `matches_scope`, `SCOPES` из Задачи 9; поле `archived` у `records` из Задачи 8
- Produces:
  - `--scope [active|archive|all]` (default `"active"`) в `records list`, `records query` (также поддержка `"scope": "active"|"archive"|"all"` в JSON-файле запроса, с приоритетом явного CLI-флага) и `records aggregate`: закрытые записи `task` или метрики, перенесённые в `tasks/archive/` или `archive/tasks/`, не отражаются в выборках и суммах без явной опции архива, тогда как `records read --id` и `relations graph/tree` продолжают читать их по `record_id`.
  - В `src/todoc/data/guidance/ru.json` зарегистрированы все новые коды с понятными рекомендациями и ссылками на скилы/доки:
    `ignore.unreadable`, `write.path_ignored`, `markdown.link.target_ignored`, `config.invalid_type_id`, `config.legacy_type_id`, `config.type_dir_mismatch`, `usage.unknown_value`, `usage.empty_filter`, `usage.scope_conflict`.

- [x] **Шаг 1: написать падающий тест** в `tests/cli/test_archive_records_and_guidance.py`

```python
from __future__ import annotations

import json
from pathlib import Path
from click.testing import CliRunner

from todoc.cli import cli
from todoc.output.guidance import guidance_for


def test_archived_records_excluded_by_default_in_list_query_and_aggregate(root: Path) -> None:
    (root / "records" / "workouts").mkdir(parents=True)
    (root / "records" / "workouts" / "w-active.json").write_text(
        json.dumps({
            "schema_version": 1,
            "record_id": "workout:active",
            "entity_type": "workout",
            "date": "2026-11-28",
            "volume": {"value": 100, "unit": "kg"},
        }) + "\n",
        encoding="utf-8",
    )
    (root / "records" / "workouts" / "archive").mkdir(parents=True)
    (root / "records" / "workouts" / "archive" / "w-done.json").write_text(
        json.dumps({
            "schema_version": 1,
            "record_id": "workout:done",
            "entity_type": "workout",
            "date": "2026-11-20",
            "volume": {"value": 250, "unit": "kg"},
        }) + "\n",
        encoding="utf-8",
    )

    runner = CliRunner()
    lst = json.loads(runner.invoke(cli, ["--root", str(root), "records", "list", "--type", "workout"]).output)
    assert [r["record_id"] for r in lst["data"]["result"]["items"]] == ["workout:active"]

    lst_arch = json.loads(
        runner.invoke(cli, ["--root", str(root), "records", "list", "--type", "workout", "--scope", "archive"]).output
    )
    assert [r["record_id"] for r in lst_arch["data"]["result"]["items"]] == ["workout:done"]

    agg_active = json.loads(
        runner.invoke(cli, ["--root", str(root), "records", "aggregate", "--type", "workout", "--metric", "volume"]).output
    )
    assert agg_active["data"]["result"]["groups"]["all"] == 100.0

    agg_all = json.loads(
        runner.invoke(
            cli, ["--root", str(root), "records", "aggregate", "--type", "workout", "--metric", "volume", "--scope", "all"]
        ).output
    )
    assert agg_all["data"]["result"]["groups"]["all"] == 350.0

    direct = json.loads(runner.invoke(cli, ["--root", str(root), "records", "read", "--id", "workout:done"]).output)
    assert direct["ok"] is True


def test_all_new_diagnostic_codes_have_dedicated_guidance() -> None:
    codes = [
        "ignore.unreadable",
        "write.path_ignored",
        "markdown.link.target_ignored",
        "config.invalid_type_id",
        "config.legacy_type_id",
        "config.type_dir_mismatch",
        "usage.unknown_value",
        "usage.empty_filter",
        "usage.scope_conflict",
    ]
    catalog_default = guidance_for([{"code": "usage.error", "severity": "error"}])["items"][0]["hint"]
    for code in codes:
        res = guidance_for([{"code": code, "severity": "error"}])
        assert res["items"][0]["code"] == code
        assert res["items"][0]["hint"] != catalog_default, code
```

- [x] **Шаг 2: убедиться, что тест падает**

Run: `.venv/bin/python -m pytest tests/cli/test_archive_records_and_guidance.py -v`
Expected: FAIL (`workout:done` попадает в дефолтный `records list` и сумму `350.0`, новые коды падают в fallback `usage.error`)

- [x] **Шаг 3: добавить `--scope` в `query.py` и `records list/query/aggregate`, заполнить `src/todoc/data/guidance/ru.json`, обновить скилы и документацию, регенерировать справочник CLI и зеркала `demo/state/`**

Выполнить `env PYTHONPATH=src .venv/bin/python tools/render_cli_reference.py`, `.venv/bin/python tools/refresh_demo_state.py`, обновить фактические счётчики типов, команд и документов в `README.md`, `demo/README.md`, `demo/HOME.md` и финализировать изменённые файлы датасета через `todoc sync --apply --root demo`.

- [x] **Шаг 4: пройти полный набор обязательных гейтов проекта**

Run:
```bash
env PYTHONPATH=src .venv/bin/python -m coverage run --branch --source=src/todoc -m pytest -q
.venv/bin/python -m coverage report -m --fail-under=100
.venv/bin/todoc check-config --root demo
.venv/bin/todoc validate --root demo --all
.venv/bin/python tools/linkcheck.py
env PYTHONPATH=src .venv/bin/python tools/render_cli_reference.py --check
.venv/bin/python tools/refresh_demo_state.py --check
```
Expected: все тесты PASS, `TOTAL 100%` (0 пропусков строк и ветвей), `check-config` `ok: true`, `validate --all` `diagnostic_count: 0`, `linkcheck` `broken 0`, оба `--check` — exit `0`.

- [x] **Шаг 5: коммит**

```bash
git add src/ tests/ docs/ demo/ tools/ README.md SKILL.md
git commit -m "feat(scope): add archive scope to records, guidance catalog, and docs"
```

## 6. Definition of Done

- [x] `pyproject.toml` содержит `pathspec>=1.0`; каскадный `IgnoreMatcher` покрыт unit- и CLI-тестами, `todoc ignore check` и `todoc explain-path` диагностируют правила `.todocignore`, `write.path_ignored` защищает запись, ссылки вне `skills/` дают `warning` `markdown.link.target_ignored`, а в `demo/` убран мусор скилов (`bug-skills-noise-no-todocignore`).
- [x] `TYPE_ID_RE` (`1–2` слова `snake_case`) блокирует создание новых невалидных типов в `_write_type_assets` и `todoc types create`, а существующие двусловные дефисные типы на диске дают `warning` `config.legacy_type_id` при `ok: true` в `check-config`.
- [x] `state` и `archive` входят в `RESERVED_DIR_TYPES` с правилами `**/state` и `**/archive`; создан `doc_type: state_doc`; 20 файлов состояния перенесены из `demo/references/state/` в `demo/state/` с прохождением `tools/refresh_demo_state.py --check`.
- [x] Без явной опции архива (`--scope archive|all` или `--dir-type` с `archive`) ни один документ, папка или запись внутри `dir_type: archive` не возвращаются в `docs search`, `docs list`, `docs tree`, `docs suggest`, `records list`, `records query` и `records aggregate`, а `docs read --id` и `records read --id` работают без ограничений.
- [x] Покрытие `src/todoc/` — ровно **`100%`** инструкций и ветвей (`--fail-under=100`), `todoc validate --root demo --all` — **`0` диагностик**, `tools/linkcheck.py` — **`broken 0`**, `tools/render_cli_reference.py --check` — exit `0`, счётчики в `README.md` и `demo/HOME.md` сверены с фактическим выводом CLI.

## 7. Риски и митигации

| Риск | В × В | Митигация | Владелец |
|---|---|---|---|
| Переключение дефолта `--scope active` ломает старые тесты на `changes/archive/` и `notes/archive` | С × В | `change list/show/validate` читают `changes/archive/` напрямую через `changes.py`; в Задаче 8 прогоняются `tests/unit/test_changes.py` и `tests/cli/test_cli_changes.py`, а в Задаче 9 адаптируется `tests/cli/test_unified_docs.py:60-76` (`notes/sub` + явная проверка скрытия `notes/archive`). | Исполнитель Задач 8–9 |
| Стайл-предупреждение `config.legacy_type_id` роняет `test_check_config_is_clean_on_a_fresh_dataset` | В × С | В Задаче 5 дефолтные типы свежего `init_dataset` (`DEFAULT_DOC_TYPES`) переводятся на `glossary_entry` и `research_note`, поэтому новый датасет имеет `0` предупреждений, а `demo/` сохраняет `ok: true` с честным числом `warnings`. | Исполнитель Задачи 5 |
| Потеря `tags` или битые ссылки при переносе `demo/references/state/` → `demo/state/` | С × В | В Задаче 7 `tools/refresh_demo_state.py` учится сохранять `tags` и `status` во front matter и пересчитывает глубину относительных ссылок на один уровень выше; обязательный гейт — `validate --all = 0` + `linkcheck.py = broken 0` + `refresh_demo_state.py --check`. | Исполнитель Задачи 7 |
| Ссылки из `SKILL.md` на `scripts/*` после добавления `demo/.todocignore` вызовут предупреждения в `demo/` | С × С | По решению владельца (Задача 3) ссылки из `skills/`/`skill/` на физически существующие заигноренные файлы проходят без диагностик, а `warning` `markdown.link.target_ignored` выдаётся только для обычных документов KB вне `skills/`. | Исполнитель Задач 3–4 |
| Кэш старого поколения индекса не содержит полей `dir_type` и `archived` | С × С | В Задаче 8 бампится версия формата снапшота / `selection` курсоров, чтобы `ensure_index()` автоматически пересобрал индекс при первом обращении. | Исполнитель Задачи 8 |

## 8. Прогресс и отклонения

- `2026-11-28`: открытые вопросы всех трёх идей закрыты решениями пользователя:
  1. **Архив (`archive`):** без явной опции архива ни один объект в `archive/` (выполненные задачи, реализованные планы, закрытые идеи и репорты, включая `changes/archive/`) не отражается в поиске и выборках (`--scope active` по умолчанию и для `docs`, и для `records`).
  2. **Именование типов (`snake_case`):** мягкий режим — `warning` `config.legacy_type_id` на существующие дефисные типы и жёсткий `error` `config.invalid_type_id` при создании новых типов; число однословных `dir_type` не меняем.
  3. **Папка `state/`:** перенос `demo/references/state/*` → `demo/state/*` с `doc_type: state_doc` выполняется сразу в рамках этого плана (Задача 7).
  4. **`.todocignore`:** зависимость `pathspec>=1.0`, `warning` `markdown.link.target_ignored` для ссылок на заигноренные файлы вне `skills/`, плюс отдельная команда `todoc ignore check`.
- `2026-11-28`: создан объединённый план из 10 задач (3 фазы); код ещё не начинался. Идеи `doc:ideas/todocignore.md`, `doc:ideas/type-naming-and-state-dir.md`, `doc:ideas/archive-dir-type.md` переведены в `status: planned`.
- `2026-11-28` (предреализационный аудит и подготовка к исполнению): проведён построчный аудит плана против кодовой базы `src/todoc/`, `tests/`, `tools/` и соседних активных планов (`docs-move-implementation.md`, `open-bug-backlog-closure.md`, `multi-project-workspace.md`, `bmad-wave-planning-skills.md`). До начала кода исправлены 10 находок аудита:
  1. **А1 (Задачи 1, 4):** шаблон `superpowers/.todocignore` заменён с одноуровневого `*/*` на многоуровневый якорный `**` + `!/*/` + `!/*/SKILL.md` + `!/.config.json` (покрывает подпапки глубины 3: `prompts/`, `references/`, `templates/`, `scripts/`).
  2. **А2 (Задача 2):** сигнатура `scan_skills` приведена к фактической в `src/todoc/application/skills.py:76` (`vault_root: Path` → `tuple[list[SkillInfo], list[dict[str, Any]]]`).
  3. **А3 (Задача 4):** учтён легитимный справочник `demo/skills/docs/todoc-docs/references/query-cheatsheet.md` (`doc_type: reference`), остающийся в индексе `demo/`.
  4. **А4 (Задачи 3, 6):** ожидания `todoc explain-path` приведены к фактической плоской схеме `data.result` (`src/todoc/cli.py:1625-1636`) вместо несуществующего `matches[0]`.
  5. **А5 (Задачи 3, 5):** закреплены контракты `UnifiedCommand`, `_check_action_flags` до открытия датасета и `--if-plan-hash` для `todoc ignore check` и `todoc types create` под `tests/cli/test_cli_contract.py`.
  6. **А6 (Задача 6):** добавлена правка `tests/unit/test_demo_prompts_policy.py:8-24` (`56` → `57` типов и проверка `todoc sync` в `state_doc/prompts/edit.md`).
  7. **А7 (Задача 7):** учтён уже существующий `tests/unit/test_refresh_demo_state.py` (6 контрактных тестов `bug-refresh-demo-state-broken` переводятся на `demo/state` и дополняются интеграционным тестом вместо перезаписи).
  8. **А8 (Задача 8):** инвалидация старого снапшота привязана к `corpus_digest` в `src/todoc/application/fingerprint.py` (`"stale"` + автопересборка вместо `"corrupt"`).
  9. **А9 (Задача 9):** выявлена и включена в скоуп адаптация существующего теста `tests/cli/test_unified_docs.py:60-76`, использующего фикстурное имя `notes/archive`.
  10. **А10 (Задачи 2, 8, 9):** сверены и выправлены реальные имена файлов тестов (`test_scanner_registry.py`, `test_skills_scan.py`, `test_cli_changes.py`, `test_search_write.py`, `test_cli_docs_suggest.py`).
  Созданы зеркальная запись плана `document:plan-todocignore-state-archive` и 10 трекерных задач `task:tsa-01-ignore-matcher` … `task:tsa-10-records-scope-and-docs` (`status: open`, рёбра `implements`). Доступность пакета `pathspec 1.1.1` (`>=1.0`) проверена. План полностью готов к старту с Задачи 1.
- `2026-11-28` (исполнение Задач 1–10, Фазы 1–3): все 10 задач плана реализованы по TDD с отдельными коммитами (`b1259a0`, `0ec7b66`, `f3c03e5`, `e6014e4`, `4709cca`, `1e83c5e`, `7c865d1`, `d0b7d21`, `9dd326a`, `6cb2ad0`). Все пункты DoD 5/5 выполнены; покрытие `src/todoc/` — `100%` инструкций и ветвей, `validate --root demo --all` — `0` диагностик, `linkcheck.py` — `broken 0`, `render_cli_reference.py --check` и `refresh_demo_state.py --check` — exit `0`.
- `2026-11-28` (закрытие по явному подтверждению пользователя): план `doc:plan/todocignore-state-and-archive-taxonomy.md`, три идеи (`doc:ideas/todocignore.md`, `doc:ideas/type-naming-and-state-dir.md`, `doc:ideas/archive-dir-type.md`) и задачи `task:tsa-01..10` переведены в `done`, репорт `bug-skills-noise-no-todocignore` (`doc:bugs/bug-skills-noise-no-todocignore.md`) — в `fixed`.
- `2026-11-29` (решение пользователя «старые названия типов исправь», отменяет мягкий режим п. 2 «Вне скоупа»): все 21 дефисных типа демо переименованы в `snake_case` — 17 `doc_type` (`after_plan`, `agent_skill`, `api_contract`, `architecture_doc`, `audit_report`, `bug_report`, `competitive_analysis`, `competitor_card`, `demo_readme`, `flow_doc`, `glossary_entry`, `implementation_plan`, `release_note`, `research_note`, `research_report`, `spec_doc`, `task_report`) и 4 `entity_type` (`api_endpoint`, `bounded_context`, `domain_event`, `task_snapshot`; префиксы `record_id` `api_endpoint:`/`task_snapshot:` — записей этих типов нет). Переименованы папки `.todoc/doc_types|entity_types`, `type_id`, правила, `dir_types`, связи, front matter/`entity_type` документов и записей, команды в документации и скилах; теги (валидатор допускает только дефисы) и `category` карточек конкурентов не менялись. Текст этого плана и идеи `type-naming-and-state-dir` сохранён как исторический. Движок: `plan portfolio` по умолчанию `plan|idea|after_plan` и сопоставляет дефисное написание с `snake_case`; `sync` распознаёт генерируемый `flow_doc` и старый `flow-doc`. Итог: `check-config` — 0 предупреждений (было 21 `config.legacy_type_id`), распределение 496 документов / 216 записей по типам совпало до и после. Переименование однословных `dir_type` в единственное число не делалось.
- `2026-11-29` (решение пользователя после переименования типов): 5 планов с дрейфом `derived_from`, вызванным только новым написанием типов и датой `updated` в источниках (проверено нормализацией текста), перепривязаны `stale --reanchor --apply`: `agent-flow-queue-implementation`, `bmad-wave-planning-skills`, `direct-edit-and-sync`, `metadata-overview-and-harness-efficiency`, этот план. `stale` = 0.
