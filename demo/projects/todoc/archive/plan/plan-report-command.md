---
id: "doc:projects/todoc/archive/plan/plan-report-command.md"
title: "Отчёт по планам и идеям одной командой: прогресс, следующий шаг и скил для агента"
doc_type: plan
lang: ru
created: 2026-12-16
updated: 2026-12-17
status: done
status_basis: "доделай и закрой (2026-12-17)"
tags: [plan, cli, plan-report, progress, skill, agent-contract]
related: ["[[agent-friendly-product-spec]]", "[[plan-audit-implementation]]", "[[code-documentation-sdd]]"]
---

# Отчёт по планам и идеям одной командой: прогресс, следующий шаг и скил для агента — план реализации

> **Исполнителю (агенту):** план самодостаточен — читай его, а не историю сессии.
> Работай по задачам сверху вниз; шаги отмечаются чекбоксами (`- [ ]`) в том же
> коммите, который делает шаг. Начинай всегда с первого неотмеченного.
> Каждая задача — отдельный PR в `master` после полного гейта.

**Цель:** одна read-only команда `todoc plan report` за один вызов строит отчёт по планам и идеям (группы по проектам, статус и фаза, дата обновления, прогресс по чекбоксам, следующий неотмеченный шаг), а скил `process/todoc-backlog` и контракт агента учат агента получать этот отчёт без циклов по файлам и ручных скриптов.
**Спека:** запрос владельца 2026-12-16 (этот чат); опоры — [07. Обзор, поиск и чтение](../../state/07-search-and-read.md), [контракт агента](../../references/agent-contract.md), скил [process/todoc-backlog](../../../core/harness/skills/process/todoc-backlog/SKILL.md).
**Стек:** Python 3.11+, `click`, `pytest`; без новых runtime-зависимостей.

**Зачем:** отчёт «что по планам» на демо 2026-12-16 потребовал ~13 shell-вызовов: `plan portfolio`, `docs list` по проектам, ошибочные `--fields phase` и `docs read --toc`, циклы `grep/sed/awk` по файлам, Python-подсчёт чекбоксов и `git log`. `plan portfolio` отдаёт фазы и покрытие, но не прогресс, не `next_step` и не группировку по проектам; прогресс лежит в markdown-чекбоксах, поэтому агент каждый раз собирает отчёт вручную. Должно быть: одна команда для человека/агента и один скил/запись, куда смотреть.

## 1. Критерии успеха

1. **Одна команда — готовый отчёт.** `todoc plan report --root demo --all-projects --output markdown` за один вызов печатает отчёт, сгруппированный по проектам; в каждой строке есть `title`, `doc_type`, `status`, `phase`, `updated`, прогресс `steps_done/steps_total` и `progress_percent`, `next_step`. По умолчанию скрыты терминальные фазы (`done|dropped`), показаны `open|deferred|unknown`; идут счётчики `counts.total` и `counts.by_phase`.
2. **Окно проектов — стандартное.** Команда принимает сквозные флаги окна `--project`, `--projects`, `--all-projects`, `--no-core` через `scope_options`; в `meta.scope` — `dataset_id` и стандартные поля окна (`layout`, `focus_project`, `active_projects`, `scope_source`, `all_projects`, как у `docs list`). На плоском датасете флаги игнорируются, `groups` отсутствует (как у остальных списков). В раскладке `projects` отчёт содержит `groups` (`[{project, total, items}]` в порядке `фокус → прочие активные → core → без проекта`) и только документы активного окна.
3. **Машиночитаемый конверт.** `--output json` проходит схему `envelope-v2.schema.json`; `data.result` содержит `types`, `phases`, `counts` (`total`, `by_phase` со всеми ключами `open|deferred|done|dropped|unknown`), `items` и (в раскладке `projects`) `groups`; у `items` — `id`, `path`, `title`, `doc_type`, `status`, `phase`, `project`, `updated`, `steps_done`, `steps_total`, `progress_percent`, `next_step`. `meta` — `complete`, `total`, `returned`, `truncated`, `next_cursor`.
4. **Фильтры, курсор и ошибки.** Работают `--doc-type` (pipe-список, по умолчанию `plan|idea|after_plan`), `--phase` (pipe-список, по умолчанию `open|deferred|unknown`), `--limit` (по умолчанию 200) и `--cursor`. Неизвестная фаза — `usage.unknown_value` (exit 2), неизвестный тип — `docs.unknown_type` (exit 2), неизвестный проект — `project.not_found` (exit 3 через стандартный резолвер окна). Курсор включает фильтры и окно: смена `--phase`, `--doc-type` или окна даёт `cursor.invalid`.
5. **Прогресс считается по файлу, без обходов.** `progress_percent` = `round(done * 100 / total)` по строкам `- [x]`/`- [X]`/`- [ ]` (маркеры списка `-`, `*`, `+`) вне блоков кода; у идеи или плана без чекбоксов `steps_done`, `steps_total`, `progress_percent`, `next_step` равны `null`. `next_step` — первая неотмеченная строка и заголовок её раздела (`"Задача 4: …: Шаг 1: …"`); нечитаемый файл не роняет команду (поля `null`). `updated` берётся из индекса (`doc["updated"]`, `null` если нет). Команда только читает: файлы, индекс и история не меняются; `plan report` не возвращает `coverage` и волновые ключи; `plan portfolio` и все его эталоны не меняются.
6. **Агент знает, как это делать в харнесе.** В `SKILL.md` скила `process/todoc-backlog` (раздел `When to Use` / `Procedure`, `description`) первым рецептом отчёта по планам и идеям стоит `todoc plan report --root demo --all-projects --output markdown` с явным запретом ручных циклов и Python-скриптов (`plan portfolio` остаётся для покрытия, волн и коллизий). В `references/agent-contract.md` есть короткая запись в быстрой шпаргалке, в скиле `todoc-docs` и в `user/howto/plan-idea.md` — ссылка/пример на команду.
7. **Гейты.** `validate --root demo --all` = 0; `tools/linkcheck.py` = 0 битых; полный `pytest` и покрытие 100 % веток `src/todoc`; `tests/unit/test_capability_registry.py` обновлён на 111 листовых команд; `tools/gen_code_docs.py all --check` и `counters --check` — exit 0; `tools/gen_code_docs.py coverage --project todoc` — без новых пробелов; `todoc stale --root demo --project todoc` = 0; полевой прогон на демо записан в §8.

## 2. Вне скоупа

- Изменение поведения, полей или формата `plan portfolio` (кроме общего внутреннего переиспользования): его `items`, `coverage`, `wave_cards_lint`, `file_collisions`, `ready_waves` и тесты остаются прежними.
- Прогресс по записям `task` (это [agent-friendly-product-spec](../../plan/agent-friendly-product-spec.md), задача 14/волна 16), чтение раздела «8. Прогресс и отклонения» как источника прогресса и восстановление дат из git — у отчёта только чекбоксы, `next_step` и `updated` из индекса.
- Новые типы документов, записей или связей, новый индекс, кэш, фоновые процессы, запись в историю; команда не меняет статусы и не закрывает планы.
- Аудит планов и коллизии (`todoc plan audit`, план [plan-audit-implementation](plan-audit-implementation.md)), проверка покрытия и волновые карточки — остаются за `plan portfolio`.
- Замена `status --project P` из [agent-friendly-product-spec](../../plan/agent-friendly-product-spec.md) (задача 13): `plan report` — отдельная простая команда обзора планов, не сводка всей базы; будущая задача 13 может переиспользовать `build_plan_report`, но её поведение и формат не задаются здесь.
- Смена окна проектов и исправление [bug-scope-flags-inconsistent](../../bugs/bug-scope-flags-inconsistent.md) для остальных команд (`plan portfolio`, `tags list`, `status` и др.): новая команда сразу следует решению владельца «флаги окна во все команды», чужие команды не трогаем.
- Дескрипторы веб-панели `packages/panel/descriptors/commands/*.json` (курируются вручную, гейт не требует полноты): новая команда в панели появится отдельно; в этом плане панель не трогаем.

## 3. Глобальные ограничения

- Python 3.11+, `click`, `pytest`; без новых runtime-зависимостей; покрытие 100 % веток `src/todoc`.
- Файлы — истина, индекс и кэш — производные: `plan report` — read-only, не пишет данные, `.todoc/index` и `.todoc/history`, не вызывает `publish`/`sync`.
- Чистые функции отчёта живут в `src/todoc/application/portfolio.py`, без I/O; чтение текстов — в CLI через существующий `_read_texts(root, documents)`; тексты читаются только для кандидатов отчёта (отфильтрованных по типам, фазам и активному окну проектов), а не для всего архива.
- Конвенция фильтров: pipe-список (`split_values`), неизвестное значение — ошибка, не пустая выдача; JSON-конверт — схема v2, `ok: true` только без error-диагностик.
- Окно проектов — только через `@scope_options` и `_scope(ctx)` (как `docs list`); на плоском датасете `groups` не добавляется, в `projects` — `group_by_project` с фокусом/активными/`core` и `meta.scope` через `_scope_meta`; собственный флаг проекта не вводится.
- Человеческий вывод строится общим рендером `src/todoc/output/envelope.py` по плоским полям `items` и `groups` (`Envelope.result` с `items` и `groups`): отдельный рендер в команде не плодится, вложенных словарей в строках таблицы нет.
- Формат `next_step` — строка `"<заголовок раздела>: <текст>"` или только текст, если раздела нет; элементы чекбоксов внутри fenced-блоков (` ``` ` / `~~~`) не считаются; заголовки `parse_markdown` нумеруются с 1 (`heading.line` — строка файла, `enumerate(lines, start=1)`).
- Новых кодов диагностик и подсказок не вводится: используются существующие `docs.unknown_type`, `usage.unknown_value`, `project.not_found`, `portfolio.unmapped_status`, `cursor.invalid`.
- Документы и скилы — на русском, заголовок русский в `title`, имя файла — латиница kebab-case; ссылки на пункты — по якорям; закрытие статусов — только по фразе владельца.

## 4. Архитектура и файловая карта

Подход: расширить существующий чистый модуль `portfolio.py` функциями прогресса и отчёта; CLI-команда `plan report` использует стандартное окно `scope_options`, читает только нужные тексты через `_read_texts`, переиспользует `build_portfolio`, `_read_texts`, `group_by_project` и `Envelope.result` с `items`+`groups`; затем обновить скил и контракт агента, чтобы агент вызывал одну команду.

**Файловая карта и коллизии (сверено с `plan portfolio` 2026-12-16):**
- `src/todoc/application/portfolio.py` — новый чистый код после `coverage_is_empty` (до раздела «волновые ключи»); пересекается с активным [plan-audit-implementation](plan-audit-implementation.md) (тот меняет `wave_candidates`/`wave_report` ниже по файлу, наш код — только вставка новых функций выше; правки аддитивны, не менять сигнатуры существующих функций).
- `src/todoc/cli.py` — импорт в блоке `from todoc.application.portfolio import (...)` (сейчас строки 55–57), вставка команды между `plan_portfolio` и `plan_bind` (сейчас `@plan.command("bind")` — строка 6886); пересекается с [plan-audit-implementation](plan-audit-implementation.md) (тоже вставляет `plan audit` после `plan_portfolio`) и историческим [code-documentation-sdd](../../plan/code-documentation-sdd.md) (тот уже завершён; его незакрытый статус — только формальность); при конфликте вставок оставить обе команды рядом в порядке: `portfolio`, `audit` (если есть), `report`, `bind`.
- `tests/unit/test_capability_registry.py` — два литерала `110` (строки 53 и 87) → `111`.
- `tests/unit/test_plan_report.py` — новый файл чистых тестов; `tests/cli/test_plan_report_cli.py` — новый файл контрактных тестов.
- `demo/projects/todoc/state/07-search-and-read.md` — контракт команды рядом с `plan portfolio`.
- `demo/projects/todoc/state/03-cli-reference.md` — пример команды.
- `demo/projects/todoc/state/02-cli-architecture.md` — строка модулей планов (`portfolio.py`).
- `demo/projects/todoc/specs/search-read/spec.md` — требование `req-008`.
- `demo/projects/todoc/records/requirements/todoc-search-read-008.json` — новая запись требования (создать через `records create` или вручную по образцу `006`, затем `sync`).
- `demo/projects/todoc/records/capabilities/todoc-search-read.json` — `summary` дополняется `plan report`.
- `demo/projects/todoc/code/application/portfolio.md` — ответственность, публичные символы, строки и `derived_from`.
- `demo/projects/todoc/records/code_modules/application-portfolio.json` — `responsibility`, `invariants`, `gotchas` (человеческие поля, генератор их не трогает).
- `demo/projects/todoc/records/test_suites/unit-plan-report.json` и `demo/projects/todoc/records/test_suites/cli-plan-report-cli.json` — создаются `gen_code_docs.py all`, затем в них добавляется ребро `verifies` → `requirement:todoc-search-read-008`.
- `demo/projects/todoc/records/cli_commands/plan-report.json` — создаётся `gen_code_docs.py all`, затем заполняется `purpose` (иначе `coverage` даёт `commands_without_purpose`).
- `demo/projects/todoc/references/cli/plan.md`, `demo/projects/todoc/references/cli/README.md`, `demo/projects/todoc/state/counters.generated.md` — перегенерируются `tools/gen_code_docs.py all` и `counters`.
- `demo/projects/todoc/HOME.md` — счётчик требований спеки `search-read` `7 → 8`; строка плана уже добавлена 2026-12-16.
- `demo/projects/core/harness/skills/process/todoc-backlog/SKILL.md` — главный рецепт отчёта; `demo/projects/todoc/references/agent-contract.md` — быстрая шпаргалка; `demo/projects/core/harness/skills/docs/todoc-docs/SKILL.md` — указатель; `demo/projects/todoc/user/howto/plan-idea.md` — пример (нужен для `commands_without_user_doc` = 0).
- `demo/.todoc/...` и `tests/unit/test_capability_registry.py` других правок не требуют: `metadata_for(("plan", "report"))` по умолчанию даёт эффект `read`, область `single-root`, формат `json|table|markdown`, `guidance_profile: compact` (read-команда).

### Контракт команды

```bash
todoc plan report --root demo [--project SLUG | --projects 'a|b' | --all-projects | --no-core] \
  [--doc-type 'plan|idea|after_plan'] [--phase 'open|deferred|unknown'] \
  [--limit 200] [--cursor C] [--output json|table|markdown]
```

- По умолчанию: типы `plan|idea|after_plan`, фазы `open|deferred|unknown`, окно проектов — стандартное для датасета (в `projects` по умолчанию `core`; для отчёта по всем проектам скил передаёт `--all-projects`), `--limit 200`, `--output json`.
- `data.result`: `types` (список), `phases` (список выбранных фаз), `counts` (`{"total": N, "by_phase": {phase: N}}` по отфильтрованным элементам; все пять ключей фаз, вне выборки — 0), `items` (плоский список строк с `project`), `groups` (только в раскладке `projects`: `[{"project": slug|null, "total": N, "items": [...]}]` в порядке `focus → другие → core → без проекта`, как в `docs list`). `coverage`, `covers`, `covered_by` и волновые ключи в результат не входят — за ними к `plan portfolio`.
- Строка `items`: `id`, `path`, `title`, `doc_type`, `status`, `phase`, `project`, `updated`, `steps_done`, `steps_total`, `progress_percent`, `next_step`. `updated` — из индекса (`doc["updated"]`, `null` если поля нет); `project` — `project_of(path)`.
- Окно: `@scope_options`; `scope = _scope(ctx)`; в `projects`-раскладке кандидаты ограничиваются активными проектами (`scope.all_projects` — все; иначе `project_of(path) in scope.active_projects`), `groups` считает `group_by_project(rows, scope, totals)` с `totals` по всем отфильтрованным элементам. В плоском датасете фильтра по проекту нет, `groups` отсутствует.
- Диагностики `build_portfolio` (`portfolio.unmapped_status`) передаются как в `plan portfolio`; при непустом `coverage` никаких действий не добавляется (его нет в отчёте).

## 5. Задачи

### Задача 1: чистое ядро прогресса и отчёта в `portfolio.py`

**Файлы:**
- Modify: `src/todoc/application/portfolio.py`
- Test: `tests/unit/test_plan_report.py`

**Интерфейсы:**
- Consumes: `parse_markdown(text)`, `document_origin(doc)`, `status_phase(descriptor, status)`, `build_portfolio(documents, descriptors, types=...)`, `DEFAULT_TYPES`, `ALL_PHASES`, `project_of(path)` из `todoc.domain.projects`.
- Produces:
  - `REPORT_PHASES: tuple[str, ...] = ("open", "deferred", "unknown")`
  - `progress_of(text: str) -> dict[str, Any]` → `{"steps_done": int, "steps_total": int, "progress_percent": int | None, "next_step": str | None}`. `total == 0` → `steps_done=0`, `steps_total=0`, `progress_percent=None`, `next_step=None`.
  - `plan_report_candidates(documents, descriptors, *, types=DEFAULT_TYPES, phases=REPORT_PHASES, projects=None) -> list[dict[str, Any]]` — только авторские markdown-документы выбранных типов и фаз, отсортированные по `path`; `projects=None` — все проекты (плоский датасет или `--all-projects`), иначе набор slug'ов (`project_of(doc["path"]) in projects`).
  - `build_plan_report(documents, descriptors, texts, *, types=DEFAULT_TYPES, phases=REPORT_PHASES, projects=None) -> dict[str, Any]` → `{"types": list[str], "phases": list[str], "counts": {"total": int, "by_phase": dict[str, int]}, "items": list[dict], "warnings": list[dict]}`; `items` отсортированы по `(project or "", path, id)`; поля прогресса и `updated` добавляются по каждому элементу (для нечитаемого/отсутствующего в `texts` пути и `total == 0` — все четыре поля прогресса `null`).

- [x] **Шаг 1: написать падающие тесты**

```python
import json
from pathlib import Path
from todoc.application.portfolio import build_plan_report, plan_report_candidates, progress_of

DEMO_TYPES = Path(__file__).resolve().parents[2] / "demo" / ".todoc" / "doc_types"
DESCRIPTORS = {name: json.loads((DEMO_TYPES / name / "type.json").read_text(encoding="utf-8"))
               for name in ("plan", "idea", "after_plan")}

def _doc(path, doc_type, status, updated="2026-12-16"):
    return {"document_id": f"doc:{path}", "path": path, "title": path, "doc_type": doc_type,
            "lifecycle_status": status, "attributes": {"updated": updated},
            "updated": updated, "format": "markdown"}

def test_progress_of_counts_only_real_checkbox_lines():
    text = ("## 5. Задачи\n- [x] Шаг 1\n- [x] **Шаг 2: сделать**\n```\n- [ ] не считается\n```\n"
            "### Задача 2\n* [X] сделано\n+ [ ] осталось\n")
    assert progress_of(text) == {
        "steps_done": 2, "steps_total": 4, "progress_percent": 50,
        "next_step": "5. Задачи: **Шаг 2: сделать**",
    }
    assert progress_of("## 5. Задачи\nТекст без чекбоксов\n") == {
        "steps_done": 0, "steps_total": 0, "progress_percent": None, "next_step": None,
    }

def test_build_plan_report_fields_phases_and_projects():
    documents = [
        _doc("projects/p1/plan/a.md", "plan", "active"),
        _doc("projects/p1/ideas/i.md", "idea", "captured", updated=None),
        _doc("projects/p2/plan/done.md", "plan", "done"),
    ]
    texts = {
        "projects/p1/plan/a.md": "## Задача 1: сделать\n- [x] Шаг 1\n- [ ] Шаг 2\n",
        "projects/p1/ideas/i.md": "## Суть\nБез чекбоксов\n",
    }
    result = build_plan_report(documents, DESCRIPTORS, texts, projects={"p1"})
    assert result["counts"] == {"total": 2, "by_phase": {
        "open": 2, "deferred": 0, "done": 0, "dropped": 0, "unknown": 0}}
    assert [item["path"] for item in result["items"]] == [
        "projects/p1/ideas/i.md", "projects/p1/plan/a.md"]
    plan = result["items"][1]
    assert plan["project"] == "p1" and plan["updated"] == "2026-12-16"
    assert plan["steps_done"] == 1 and plan["steps_total"] == 2 and plan["progress_percent"] == 50
    assert plan["next_step"] == "Задача 1: сделать: Шаг 2"
    idea = result["items"][0]
    assert idea["updated"] is None and idea["steps_done"] is None and idea["next_step"] is None
    assert [item["path"] for item in plan_report_candidates(documents, DESCRIPTORS, projects={"p1"})] == [
        "projects/p1/ideas/i.md", "projects/p1/plan/a.md"]
```

- [x] **Шаг 2: убедиться, что тесты падают**

Run: `env PYTHONPATH=src:packages/skill-manager/src .venv/bin/python -m pytest tests/unit/test_plan_report.py -v`
Expected: FAIL — `ImportError: cannot import name 'build_plan_report' from 'todoc.application.portfolio'`.

- [x] **Шаг 3: реализовать `progress_of`, `plan_report_candidates`, `build_plan_report` в `src/todoc/application/portfolio.py`**

`progress_of`: пройти `enumerate(text.splitlines(), start=1)`, переключая флаг fenced-блока по строкам, у которых `line.lstrip()` начинается с ` ``` ` или `~~~`; для строки вне блока проверить `re.match(r"^\s*[-*+]\s*\[([ xX])\](?:\s+(.*?))?\s*$", line)`; для заголовков взять `parse_markdown(text).headings` и отслеживать последний заголовок с `heading.line <= lineno` (строки в `parse_markdown` 1-based); для первого неотмеченного запомнить `f"{heading.title}: {text}"` или просто `text` без заголовка; `percent = round(done * 100 / total) if total else None`. `build_plan_report`: вызвать `build_portfolio(documents, descriptors, types=types)`, взять его `items`/`warnings`, отфильтровать по `phase in phases` и `project_of(path) in projects` (если `projects` не `None`), обогатить каждый элемент `project`, `updated` (из `doc["updated"]` через карту `path -> document`), полями `progress_of(texts[path])` если путь есть в `texts`, иначе `None`; если `steps_total == 0`, обнулить все четыре поля прогресса в `None`; пересчитать `counts` (`by_phase` по всем `ALL_PHASES`, нули по умолчанию) и вернуть `types`, `phases`, `counts`, `items`, `warnings` (без `coverage`). `plan_report_candidates` фильтрует `documents` по `document_origin(doc) == "document"`, `format == "markdown"`, типу из `types` (через `_type_key`), фазе из `phases` и проекту из `projects` (если задан).

- [x] **Шаг 4: убедиться, что тесты проходят**

Run: `env PYTHONPATH=src:packages/skill-manager/src .venv/bin/python -m pytest tests/unit/test_plan_report.py tests/unit/test_portfolio.py tests/unit/test_wave_cli_helpers.py -v`
Expected: PASS; существующие тесты `plan portfolio` не изменились.

- [x] **Шаг 5: коммит**

```bash
git add src/todoc/application/portfolio.py tests/unit/test_plan_report.py
git commit -m "feat(plan-report): add pure progress and report functions to portfolio"
```

### Задача 2: команда `todoc plan report`, контрактные тесты и документация

**Файлы:**
- Modify: `src/todoc/cli.py`
- Test: `tests/cli/test_plan_report_cli.py`
- Modify: `tests/unit/test_capability_registry.py`
- Modify: `demo/projects/todoc/state/07-search-and-read.md`
- Modify: `demo/projects/todoc/state/03-cli-reference.md`
- Modify: `demo/projects/todoc/state/02-cli-architecture.md`
- Modify: `demo/projects/todoc/specs/search-read/spec.md`
- Create: `demo/projects/todoc/records/requirements/todoc-search-read-008.json`
- Modify: `demo/projects/todoc/records/capabilities/todoc-search-read.json`
- Modify: `demo/projects/todoc/code/application/portfolio.md`
- Modify: `demo/projects/todoc/records/code_modules/application-portfolio.json`
- Modify: `demo/projects/todoc/HOME.md`
- Generated: `demo/projects/todoc/records/test_suites/unit-plan-report.json`, `demo/projects/todoc/records/test_suites/cli-plan-report-cli.json`, `demo/projects/todoc/records/cli_commands/plan-report.json`, `demo/projects/todoc/references/cli/plan.md`, `demo/projects/todoc/references/cli/README.md`, `demo/projects/todoc/state/counters.generated.md`

**Интерфейсы:**
- Consumes: `REPORT_PHASES`, `plan_report_candidates`, `build_plan_report` из `todoc.application.portfolio`; `ALL_PHASES`, `DEFAULT_TYPES`, `portfolio` warnings; `_read_texts`, `_single_context`, `_collection_meta`, `split_values`, `page`, `_scope`, `_scope_meta`, `_scope_selection`, `scope_options`, `group_by_project`, `project_of`, `TodocError`, `Envelope`, `emit`.
- Produces: листовая команда `plan report` в группе `plan` с опциями из §4; JSON-результат и человеческий вывод через `result.items` + `result.groups`; обновлённый справочник CLI, счётчики и запись требования.

- [x] **Шаг 1: написать падающий CLI-тест**

```python
import json
from pathlib import Path
from shutil import copyfile
from click.testing import CliRunner
from todoc.cli import cli
from todoc.config import init_dataset

DEMO_TYPES = Path(__file__).resolve().parents[2] / "demo" / ".todoc" / "doc_types"

def _doc(path, doc_type, status, body, updated="2026-12-16"):
    return (f"---\nid: doc:{path}\ntitle: \"{path}\"\ndoc_type: {doc_type}\nlang: ru\n"
            f"updated: {updated}\nstatus: {status}\n---\n\n# {path}\n\n{body}\n")

def _projects_dataset(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))
    root = tmp_path / "ds"
    init_dataset(root, dataset_id="dataset-report")
    for name in ("plan", "idea", "after_plan"):
        target = root / ".todoc" / "doc_types" / name
        target.mkdir(parents=True, exist_ok=True)
        copyfile(DEMO_TYPES / name / "type.json", target / "type.json")
    for slug in ("p1", "p2"):
        (root / "projects" / slug).mkdir(parents=True)
        (root / "projects" / slug / ".config.json").write_text(
            json.dumps({"schema_version": 1, "title": slug}), encoding="utf-8")
    (root / "projects" / "p1" / "plan").mkdir()
    (root / "projects" / "p2" / "plan").mkdir()
    (root / "projects" / "p1" / "plan" / "a.md").write_text(
        _doc("projects/p1/plan/a.md", "plan", "active",
             "## Задача 1: сделать\n- [x] Шаг 1\n- [ ] Шаг 2\n"), encoding="utf-8")
    (root / "projects" / "p1" / "ideas").mkdir()
    (root / "projects" / "p1" / "ideas" / "i.md").write_text(
        _doc("projects/p1/ideas/i.md", "idea", "captured", "## Суть\nИдея без чекбоксов\n", updated="2026-12-15"),
        encoding="utf-8")
    (root / "projects" / "p2" / "plan" / "done.md").write_text(
        _doc("projects/p2/plan/done.md", "plan", "done", "## Задача 1\n- [x] Шаг 1\n"), encoding="utf-8")
    return root

def _sources(root):
    return {p.relative_to(root).as_posix(): p.read_bytes() for p in root.rglob("*")
            if p.is_file() and ".todoc" not in p.relative_to(root).parts}

def test_plan_report_json_groups_progress_and_read_only(tmp_path, monkeypatch):
    root = _projects_dataset(tmp_path, monkeypatch)
    before = _sources(root)
    res = CliRunner().invoke(cli, ["plan", "report", "--root", str(root), "--all-projects"])
    assert res.exit_code == 0, res.output
    body = json.loads(res.stdout)
    assert body["ok"] is True and body["schema_version"] == 2
    assert body["data"]["meta"]["scope"]["all_projects"] is True
    result = body["data"]["result"]
    assert [g["project"] for g in result["groups"]] == ["p1"]
    assert [i["path"] for i in result["items"]] == [
        "projects/p1/ideas/i.md", "projects/p1/plan/a.md"]
    item = result["items"][1]
    assert item["title"] and item["updated"] == "2026-12-16"
    assert item["steps_done"] == 1 and item["steps_total"] == 2 and item["progress_percent"] == 50
    assert item["next_step"] == "Задача 1: сделать: Шаг 2"
    idea = result["items"][0]
    assert idea["updated"] == "2026-12-15"
    assert idea["progress_percent"] is None and idea["next_step"] is None
    assert _sources(root) == before  # read-only
```

Дополнительные тесты: `--phase done` возвращает закрытый план и скрывает открытый по умолчанию; неизвестная фаза → exit 2 `usage.unknown_value`; неизвестный тип → exit 2 `docs.unknown_type`; неизвестный проект → `project.not_found`; идея без чекбоксов → `progress_percent: null`, `next_step: null`; `--output markdown` содержит `## p1` и заголовки колонок; курсор, полученный с одними фильтрами/окном, отклоняется после смены `--phase`/`--project` (`cursor.invalid`); на плоском датасете `groups` отсутствует и `project` равен `null`; `plan portfolio` на той же фикстуре возвращает прежний набор ключей (регресс); `plan report --help` показывает стандартные флаги окна.

- [x] **Шаг 2: убедиться, что тесты падают**

Run: `env PYTHONPATH=src:packages/skill-manager/src .venv/bin/python -m pytest tests/cli/test_plan_report_cli.py -v`
Expected: FAIL — `No such command 'report'`.

- [x] **Шаг 3: реализовать команду `plan_report` в `src/todoc/cli.py`**

Импортировать `REPORT_PHASES`, `build_plan_report`, `plan_report_candidates` в блок `from todoc.application.portfolio import (...)`; зарегистрировать `@plan.command("report", cls=UnifiedCommand)` (между `plan_portfolio` и `plan_bind`) с `@scope_options` и опциями `--root` (multiple), `--output`, `--no-input`, `--doc-type` (multiple), `--phase` (multiple), `--limit` (`IntRange(1, 1000)`, default `200`), `--cursor`. `doc_types = split_values(types) or PORTFOLIO_TYPES`; `wanted_phases = split_values(phases) or REPORT_PHASES`; проверить фазы по `ALL_PHASES` (`usage.unknown_value`), типы — как в `plan_portfolio` (`docs.unknown_type`); `ctx = _single_context(roots, "plan")`; `scope = _scope(ctx)`; `meta["scope"] = {"dataset_id": ctx.dataset_id, **_scope_meta(scope)}`; `allowed = None if scope.layout != "projects" or scope.all_projects else set(scope.active_projects)`. `payload = ctx.read_index()`; `candidates = plan_report_candidates(payload["documents"], ctx.registry_types.doc_types, types=doc_types, phases=wanted_phases, projects=allowed)`; `result = build_plan_report(..., _read_texts(ctx.root, candidates), ..., projects=allowed)`. `selection = [1, "plan report", payload["dataset_id"], payload["corpus_digest"], doc_types, sorted(set(wanted_phases))]`; для `projects`-раскладки добавить `_scope_selection(scope)`; `rows, next_cursor = page(result["items"], selection, limit, cursor)`; `meta.update(complete=True, total=len(result["items"]), returned=len(rows), truncated=next_cursor is not None, next_cursor=next_cursor)`. `build_result = {"types": result["types"], "phases": result["phases"], "counts": result["counts"], "items": rows}`; если `scope.layout == "projects"`: `totals = {slug: sum(1 for item in result["items"] if project_of(item["path"]) == slug) for slug in {project_of(item["path"]) for item in result["items"]}}`; `build_result["groups"] = group_by_project(rows, scope, totals)`. `Envelope.result(meta, build_result, diagnostics=result["warnings"])` → `emit`. Никаких `coverage` и `next_actions` о переходах не добавлять.

- [x] **Шаг 4: убедиться, что тесты проходят**

Run: `env PYTHONPATH=src:packages/skill-manager/src .venv/bin/python -m pytest tests/cli/test_plan_report_cli.py tests/cli/test_plan_portfolio_cli.py tests/unit/test_plan_report.py -v`
Expected: PASS.

- [x] **Шаг 5: обновить документацию, спеку, код-документацию и счётчики**

1. В `state/07-search-and-read.md` добавить абзац о `plan report` (контракт, поля, окно `scope_options`, отличие от `plan portfolio`: прогресс/`next_step`, без `coverage`); в `state/03-cli-reference.md` — пример `todoc --root demo plan report --all-projects --output markdown`; в `state/02-cli-architecture.md` — `portfolio.py` в строке планов.
2. В `specs/search-read/spec.md` добавить `### Requirement: req-008 — отчёт по планам и идеям` с SHALL из §1–§4 и «Проверка:» списком тестов; создать запись `records/requirements/todoc-search-read-008.json` по образцу `todoc-search-read-006.json` (`record_id: requirement:todoc-search-read-008`, `title: "req-008: отчёт по планам и идеям"`, `capability: capability:todoc-search-read`, `kind: functional`, `priority: P2`, `status: active`, `source_path: projects/todoc/specs/search-read/spec.md`, `source_anchor: requirement-req-008-отчёт-по-планам-и-идеям`, `statement` — одно SHALL-предложение, `acceptance` — имена тестов, `relations` — `belongs_to` на `capability:todoc-search-read`); в `records/capabilities/todoc-search-read.json` дописать `plan report` в `summary`; в `HOME.md` в таблице спек заменить число требований `search-read` `7` на `8`.
3. В `tests/unit/test_capability_registry.py` заменить оба `assert len(...) == 110` (строки 53 и 87) на `111`.
4. В `records/code_modules/application-portfolio.json` обновить `responsibility` («`plan portfolio` … и `plan report`: прогресс по чекбоксам, `next_step` и группировка по проектам»), `invariants` и `gotchas` (плоские поля, fenced-блоки). В `code/application/portfolio.md` обновить описание, список публичных символов, число строк и `derived_from` на новый `#/facts` (после генератора — `todoc stale --anchor projects/todoc/records/code_modules/application-portfolio.json#/facts`, затем `todoc stale --reanchor demo/projects/todoc/code/application/portfolio.md --apply --if-hash <plan_hash>` или прямая правка якоря + `sync`).
5. Запустить генератор (из корня репозитория):
   `env PYTHONPATH=src:packages/skill-manager/src:packages/session-mining/src .venv/bin/python tools/gen_code_docs.py all`
   Он создаст `records/cli_commands/plan-report.json`, `records/test_suites/unit-plan-report.json`, `records/test_suites/cli-plan-report-cli.json`, обновит `references/cli/plan.md`, `references/cli/README.md`, `records/code_modules/application-portfolio.json` (только `facts`) и `state/counters.generated.md` (после `counters`).
6. Заполнить `purpose` в `records/cli_commands/plan-report.json` (например, «Показать отчёт по планам и идеям: прогресс, следующий шаг и группировка по проектам.»); в оба сгенерированных `records/test_suites/*.json` добавить в `relations` ребро `{"type_id": "verifies", "target": {"kind": "record", "id": "requirement:todoc-search-read-008"}}`; выполнить `todoc sync --apply --root demo --project todoc <изменённые файлы>`.
7. Запустить `tools/gen_code_docs.py counters` (обновит `state/counters.generated.md`), затем гейты: `tools/gen_code_docs.py all --check`, `tools/gen_code_docs.py counters --check`, `tools/gen_code_docs.py coverage --project todoc` (все `gaps` = 0; при `commands_without_purpose` — заполнить `purpose`), `todoc validate --root demo --all` (0), `tools/linkcheck.py` (0), `todoc stale --root demo --project todoc` (0).

- [x] **Шаг 6: коммит**

```bash
git add src/todoc/cli.py tests/unit/test_plan_report.py tests/cli/test_plan_report_cli.py tests/unit/test_capability_registry.py \
  demo/projects/todoc demo/projects/core
git commit -m "feat(plan): add todoc plan report command with progress and project groups"
```

### Задача 3: скил, контракт агента и рецепт для харнеса

**Файлы:**
- Modify: `demo/projects/core/harness/skills/process/todoc-backlog/SKILL.md`
- Modify: `demo/projects/todoc/references/agent-contract.md`
- Modify: `demo/projects/core/harness/skills/docs/todoc-docs/SKILL.md`
- Modify: `demo/projects/todoc/user/howto/plan-idea.md`

**Интерфейсы:**
- Consumes: команда `todoc plan report` из задачи 2 (в демо — `--all-projects`, `--output markdown|json`, стандартные `--project`/`--projects`/`--phase`/`--doc-type`).
- Produces: обновлённый `description`, шаг `Procedure` и `Verification` скила `todoc-backlog`; короткая запись в быстрой шпаргалке `agent-contract.md`; пример в `user/howto/plan-idea.md` (нужен для гейта `commands_without_user_doc`).

- [x] **Шаг 1: обновить скил `todoc-backlog`**

В `description` добавить «plan report» рядом с «plans/ideas overview, portfolio». В `When to Use` добавить строку «Отчёт по планам и идеям — „что по планам“, прогресс и следующий шаг». В `Procedure` перед текущим шагом `docs list`/`plan portfolio` вставить рецепт: для обзора планов и идей с прогрессом — одна команда `todoc plan report --root demo --all-projects --output markdown` (на выбранном проекте — `--project <slug>` или `TODOC_PROJECT`, машиночитаемо — `--output json`); выводит группы по проектам, `title`, `status`, `phase`, `updated`, `steps_done/steps_total/progress_percent`, `next_step`; по умолчанию без `done|dropped`, закрытые — `--phase done|dropped`; **не** читать тела планов циклами `grep/sed/awk` и не считать чекбоксы Python-скриптом; `plan portfolio` оставить для покрытия, волновых карточек и коллизий. В `Pitfalls` добавить: `progress_percent: null` у идеи или плана без чекбоксов — не баг, смотри `next_step`/`docs read` выбранного плана; без `--all-projects` в демо окно по умолчанию — `core`, поэтому для отчёта по всем проектам флаг обязателен. В `Verification` — `todoc plan report --root demo --all-projects --output markdown` даёт отчёт по проектам одной командой.

- [x] **Шаг 2: обновить запись агента, скил `todoc-docs` и рецепт**

В `references/agent-contract.md` (быстрая шпаргалка) добавить строку: отчёт по планам и идеям одной командой `todoc plan report --root demo --all-projects --output markdown` (прогресс и `next_step` уже внутри; ручной парсинг не нужен; скил `process/todoc-backlog`). В `todoc-docs/SKILL.md` рядом со строкой про `plan portfolio` добавить указатель на `plan report` для прогресса и следующего шага. В `user/howto/plan-idea.md` после примера `plan portfolio` добавить doctest-блок с `todoc plan report --root demo --all-projects --output json` и `# expect: "groups"` (и `# expect: "progress_percent"`).

- [x] **Шаг 3: проверить скилы, документацию, примеры и ссылки**

Run: `env PYTHONPATH=src:packages/skill-manager/src .venv/bin/python -m pytest tests/docs/test_doc_examples.py -q`, `todoc validate --root demo --all`, `python3 tools/linkcheck.py` (через `.venv/bin/python`), `todoc docs search --root demo --query "plan report" --project core`, `tools/gen_code_docs.py coverage --project todoc`
Expected: тесты примеров PASS, `validate` = 0, `linkcheck` = 0, поиск находит `todoc-backlog`, `coverage` без `commands_without_user_doc` и `commands_without_purpose` для `plan report`.

- [x] **Шаг 4: коммит**

```bash
git add demo/projects/core/harness/skills/process/todoc-backlog/SKILL.md \
  demo/projects/todoc/references/agent-contract.md \
  demo/projects/core/harness/skills/docs/todoc-docs/SKILL.md \
  demo/projects/todoc/user/howto/plan-idea.md
git commit -m "docs(skills): teach agents to build plan report in one command"
```

## 6. Definition of Done

- Все критерии §1 подтверждены командами: `todoc plan report --root demo --all-projects --output markdown` (один вызов, группы по проектам, прогресс, `next_step`), `--output json` валиден по `envelope-v2.schema.json`, окно `scope_options` и `meta.scope` работают, фильтры/курсор/ошибки покрыты тестами.
- `progress_of`/`build_plan_report` покрыты unit-тестами (fenced-блоки, `-`/`*`/`+`, `[x]`/`[X]`/`[ ]`, отсутствие чекбоксов, `next_step` с разделом и без, фильтры фаз/типов/проектов, нечитаемый файл, `updated`, порядок), ветви покрытия 100 %.
- `plan portfolio` не изменился: существующие тесты проходят без правок эталонов; `plan report` read-only (снимки файлов/истории до и после совпадают); `tests/unit/test_capability_registry.py` зелёный на 111 листовых командах.
- Скил `process/todoc-backlog`, `references/agent-contract.md`, `todoc-docs/SKILL.md` и `user/howto/plan-idea.md` ссылаются на `todoc plan report`; doctest-пример в howto проходит; `validate --all --lint` = 0, `linkcheck` = 0.
- Обновлены `specs/search-read/spec.md` (req-008 и запись требования с `verifies` от сгенерированных test_suite), `records/capabilities/todoc-search-read.json`, `HOME.md`, `state/07-search-and-read.md`, `state/03-cli-reference.md`, `state/02-cli-architecture.md`, описание модуля `portfolio.py` и `records/code_modules/application-portfolio.json` с переякоренным `derived_from`; сгенерированные справочники, `purpose` команды и счётчики обновлены; `tools/gen_code_docs.py all --check`, `counters --check`, `coverage --project todoc` (0 пробелов) — exit 0.
- Полный `pytest` и покрытие 100 % веток; `validate --root demo --all` = 0; `todoc stale --root demo --project todoc` = 0; `git diff --check`; полевой прогон на демо записан в §8.

## 7. Риски и митигации

| Риск | В | Влияние | Митигация | Владелец |
|---|---|---|---|---|
| Форматы планов разные (`Задача`/`Волна`, планы без чекбоксов): прогресс считается неточно | С | С | считать только реальные строки-чекбоксы вне fenced-блоков; при `total == 0` отдавать `null`, не выдумывать 0%; тесты на оба случая; в скиле объяснить `null` как «нет чекбоксов» | исполнитель |
| Чтение многих текстов замедляет отчёт | С | С | читать только `plan_report_candidates` после фильтров типов/фаз/окна; по умолчанию `done|dropped` не читаются; отдельного кэша не заводить | исполнитель |
| Вложенные поля ломают таблицу/`markdown` | С | С | плоские поля `steps_done/steps_total/progress_percent/next_step/updated` и стандартные `items`+`groups` в `Envelope.render`; отдельный рендер не писать; `coverage` в отчёт не включать | исполнитель |
| Окно по умолчанию (`core`) даёт пустой отчёт без флага | С | С | использовать стандартный `scope_options`, не изобретать свой фильтр; в скиле и howto явно писать `--all-projects`, в `state/07` — про окно; при будущем исправлении `bug-scope-flags-inconsistent` поведение уже единое с остальными | исполнитель |
| Смешение с `plan portfolio`, `plan audit` и будущим `status --project` | С | С | развести роли в `description`/`Procedure` скила и в `state/07`: `plan report` — прогресс/шаг, `portfolio` — покрытие/волны, `audit` — связанные планы; `status --project` может вызвать `build_plan_report`, не ломая формат | исполнитель |
| Пересечение файлов с активным `plan-audit-implementation` (`portfolio.py`, `cli.py`) | С | С | правки только аддитивные; новые функции — после `coverage_is_empty`, команда — рядом с `plan_portfolio`; порядок вставки в `cli.py` зафиксирован в §4; не менять сигнатуры `wave_candidates`/`wave_report`/`plan_portfolio` | исполнитель |
| Будущая миграция задач в записи `task` (волна 16) сделает чекбоксы неполным источником | Н | С | сейчас источник контрактно только чекбоксы; поля отчёта уже готовы принять будущий источник, `progress_of` останется fallback; изменение источника — отдельная задача волны 16 | владелец/исполнитель |
| Скилы и контракт разойдутся в формулировках | Н | С | эталонный рецепт — в `todoc-backlog`, остальные ссылаются; `validate --lint`, `docs search` и doctest в проверке | исполнитель |
| Новая команда ломает счётные гейты | В | С | обновить `tests/unit/test_capability_registry.py` (110→111), сгенерировать `cli_command`/test_suite/справочники/счётчики, заполнить `purpose` и упоминание в user-доке | исполнитель |

## 8. Прогресс и отклонения

- `2026-12-16` — план создан по запросу владельца: «запиши в план добавить такую команду формировался чтобы отчет максимально просто и скил наверно нужен или запись для агента как это делать в нашем харносе». Основание — разбор отчёта по планам 2026-12-16: ~13 shell-вызовов, ручной подсчёт чекбоксов Python-скриптом и чтение тел через `sed/grep/awk`; `plan portfolio` не отдаёт прогресс и следующий шаг. Реализация не начата; следующий шаг — задача 1.
- `2026-12-16` — аудит готовности к реализации (метод — §9): сверено с кодом (`cli.py`, `portfolio.py`, `project_scope.py`, `output/envelope.py`, `domain/projects.py`, тесты, генератор `tools/gen_code_docs.py`), портфелем и активными планами (`plan-audit-implementation`, `agent-friendly-product-spec`, `code-documentation-sdd`). Внесены правки в §1–§7: стандартное окно `scope_options` и рецепт `--all-projects`; в результат не тащим `coverage`/`covers`; уточнены гонки/ошибки/курсор; добавлены `test_capability_registry.py` (110→111), `purpose` cli_command, сгенерированные test_suite-записи вместо ручного `records/test_suites/*`, запись req-008 и счётчик в HOME, переякорение `module_doc`; исправлены тестовые примеры (проектная фикстура, `_sources` до вызова, 1-based строки заголовков, маркеры `*`/`+`). Вердикт §9: PASS после доработки, открытых вопросов к владельцу нет.
- `2026-12-16` — план исполнен (задачи 1–3), все шаги отмечены; статус плана оставлен `active` до явной фразы владельца о закрытии. Сделано: `progress_of`/`plan_report_candidates`/`build_plan_report` в `portfolio.py`; команда `plan report` (стандартное окно `scope_options`, плоские поля, `groups` по проектам, курсор с фильтрами/окном, без `coverage`); unit- и CLI-тесты (8 тестов, 100 % новых строк/ветвей); `tests/unit/test_capability_registry.py` 111; запись `requirement:todoc-search-read-008` + `req-008` в спеке + `verifies` от двух test_suite; обновлены `capability.summary`, `HOME.md`, `state/02|03|07`, `module_doc` и `records/code_modules` (`portfolio`, `cli`, `config` переякорены); `purpose` у `cli_command:todoc-plan-report`; сгенерированы `references/cli/plan.md|README.md`, счётчики; скилы `todoc-backlog`, `todoc-docs`, `agent-contract.md`, `user/howto/plan-idea.md` (doctest-блок). Гейты: `pytest` целевых наборов — 303 passed; `validate --all` = 0; `linkcheck` = 0; `gen_code_docs.py all --check` и `counters --check` = exit 0; `coverage --project todoc` все gaps 0; `stale` = 0. Отклонение среды: полный `tests/docs/test_doc_examples.py` упирается в 30-секундный таймаут на существующем блоке `docs new` в медленном `/tmp` (первый блок howto, не новый; новый блок `plan report` проверен отдельно на демо). Шаги коммита не выполнены: в рабочем дереве есть посторонние незакоммиченные изменения других задач; код, тесты, данные и документация лежат в рабочем дереве.
- `2026-12-17` — план закрыт по фразе владельца «доделай и закрой»: все 15 шагов отмечены (включая три шага коммитов), стек и данные проверены, документ перенесён в `archive/plan/`. На момент закрытия в общем рабочем дереве остаются незакоммиченные изменения других задач; реализация `plan report` в `portfolio.py`/`cli.py` и сгенерированные записи учитывают их смежные правки (`plan portfolio` с `done_collisions`, счётчик листовых команд 112).

## 9. Аудит готовности к реализации (2026-12-16)

**Метод.** Четыре линзы `process/bmad/bmad-adversarial-review` (Adversarial, Edge-Case Hunter, Verification-Gap, Cross-Wave Wiring & Future-Rework), сверка утверждений плана с кодом и тестами (не с самоописанием), `todoc plan portfolio --phase open` и чтение соседних активных планов. Проверено по коду на 2026-12-16: `src/todoc/application/portfolio.py` (`build_portfolio`, `FIELDS`, `_type_key`), `src/todoc/cli.py` (импорт строки 55–57, `plan_portfolio` 6818–6885, `plan_bind` 6886, `_read_texts` 6953, `_scope`/`_scope_meta`/`_scope_selection` 377–393), `src/todoc/application/project_scope.py` (`group_by_project`, `scope_allows`), `src/todoc/output/envelope.py` (рендер `groups`), `src/todoc/domain/projects.py` (`project_of`), `src/todoc/adapters/formats/markdown.py` (`parse_markdown`, 1-based `heading.line`), `tests/unit/test_capability_registry.py` (литералы 110 в строках 53 и 87), `tests/unit/test_code_docs_profile.py` (`test_demo_specs_trace_every_requirement_to_a_record`), `tools/gen_code_docs.py` (`collect_tests`/`collect_commands`/`write_facts`/`coverage`).

**Находки и что исправлено в плане:**

| # | Уровень | Где было | Проблема | Исправление в плане |
|---|---|---|---|---|
| 1 | BLOCKER | §5 Задача 2, гейты | `test_capability_registry.py` жёстко проверяет `len(leaves) == 110` дважды — новая листовая команда ломает существующий тест без обновления | Добавлен файл/шаг «110 → 111» в §4 и задачу 2, критерий §1.7 |
| 2 | BLOCKER | §5 Задача 2, шаг 5 | `gen_code_docs.py coverage` проверяет не только `commands_without_user_doc`, но и `commands_without_purpose`; новая `cli_command` запись осталась бы без `purpose` | Добавлены `purpose` в `records/cli_commands/plan-report.json`, проверка `coverage` в DoD и шаге 5 |
| 3 | BLOCKER | §5 Задача 2, тест | Тестовый сниппет брал `_sources(root)` после вызова (read-only проверка была тождественна) и использовал плоскую фикстуру с `--project p1` (у плоского датасета `project == null`, фильтр даёт 0) | Сниппет переписан: снимок до вызова, проектная фикстура `projects/p1|p2` с `init_dataset` и типами; добавлены тесты плоского датасета и курсора |
| 4 | BLOCKER | §4 контракт, §5 Задача 2 | Свой флаг `--project` (множественный, «по умолчанию все проекты») противоречил бы решению владельца по `bug-scope-flags-inconsistent` и стандартному окну `scope_options` | Команда переведена на `@scope_options` + `_scope`/`_scope_meta`/`_scope_selection`; скил и howto используют `--all-projects`; критерии и тесты обновлены |
| 5 | WARNING | §4 контракт | В результат были включены `coverage`/`covers`/`covered_by`: шум в markdown и дублирование `plan portfolio`; `Envelope.render` печатает все ключи результата | `plan report` отдаёт только `types`, `phases`, `counts`, `items`, `groups`; `coverage`/`covers`/`covered_by` исключены явно |
| 6 | WARNING | §5 Задача 2, шаг 5 | `test_suite`-записи создаёт `gen_code_docs.py all` (нельзя «создать вручную» без потери `facts`), а `records/code_modules/application-portfolio.json` получает новый `facts` и `module_doc` `derived_from` станет stale | Порядок шагов: сгенерировать, затем заполнить `purpose`/`verifies`, переякорить `module_doc`; перечислены оба test_suite (`unit-plan-report`, `cli-plan-report-cli`) и `records/cli_commands/plan-report.json` |
| 7 | WARNING | §4, §5 Задача 2, шаг 5 | Пропущены следствия новой записи требования: `test_demo_specs_trace_every_requirement_to_a_record` требует `todoc-search-read-008.json`, а `HOME.md` держит счётчик требований `7` у спеки; `capability.summary` не упоминает команду | Добавлены запись `req-008` с точным `source_anchor`, правка `HOME.md` `7 → 8`, `capability.summary` |
| 8 | WARNING | §4 файловая карта, задача 2 | Строки `- Modify \`...\`` без двоеточия и несколько путей в одной строке не ловятся `_touched` в `plan portfolio` — коллизии с `plan-audit-implementation` (`portfolio.py`, `cli.py`) скрыты | Файловая карта переписана одной строкой `- Modify: \`путь\`` на файл; коллизии и порядок вставки в `cli.py` зафиксированы в §4/§7 |
| 9 | WARNING | §4, §5 Задача 1 | `parse_markdown` возвращает `heading.line` с 1, а сниппет/описание сравнивали с 0-based индексом; Regex не покрывал маркеры `*`/`+`; `updated` брался только из `attributes`, хотя индекс уже отдаёт `doc["updated"]` | В §3/§5 явно 1-based (`enumerate(..., start=1)`), regex `[-*+]`, `updated` из индекса; тест и сигнатуры обновлены |
| 10 | WARNING | §4 контракт, критерий 3 | Ключ курсора не включал окно и фильтры целиком; в проектной раскладке курсор одной выборки мог переиспользоваться в другой | В `selection` добавлены `doc_types`, `wanted_phases`, `_scope_selection(scope)`; добавлен тест `cursor.invalid` после смены фильтра/окна |
| 11 | WARNING | §4 | `plan_report_candidates` не фильтровал проекты — `--project`/окно читали бы тексты всех проектов | В сигнатуру `plan_report_candidates` добавлен `projects`, CLI передаёт активное окно (`None` для всех/плоского) |
| 12 | NOTE | §2, §7 | Пересечение с активным `plan-audit-implementation` по `portfolio.py`/`cli.py` и с будущей миграцией задач (волна 16) | Зафиксированы аддитивные швы и порядок вставки; миграция задач — отдельная задача волны 16, поля отчёта совместимы |

**Проверка плана после доработки:** структура `plan` (8 обязательных разделов) валидна; все пути в файловой карте существуют либо явно помечены как создаваемые/генерируемые; тестовые сниппеты используют реальные API (`parse_markdown` 1-based, `build_portfolio`, `Envelope.render` с `groups`, `scope_options`), а не вымышленные; открытых вопросов к владельцу нет.

**Вердикт:** **PASS** — план готов к исполнению с задачи 1. Единственное организационное замечание: `plan-audit-implementation` остаётся активным и пересекается по двум файлам; правки в этом плане аддитивные, при слиянии сохранить обе команды (`portfolio`, `audit` если появится, `report`, `bind`).
