---
id: doc:projects/todoc/specs/history-ops/spec.md
title: "Спека: ревизии, метки и обслуживание истории"
doc_type: spec_doc
lang: ru
created: 2026-12-10
updated: 2026-12-10
status: active
status_basis: "владелец: «да делай» — ревью 9 черновиков (PR #222)"
audience: [agent, developer]
diataxis: reference
tags: ["specs", "spec-doc", "capability", "history-ops"]
---

# Спека: ревизии, метки и обслуживание истории

**Capability:** `capability:todoc-history-ops` · **Изменение:** — (спека текущего поведения)
**Источники:** [справочник CLI](../../state/03-cli-reference.md), [спека history](../history/spec.md), [модуль `history`](../../code/application/history.md).

## Пользовательские истории

- **P1.** Как агент, я читаю файл на прошлой ревизии и сравниваю версии, не восстанавливая их на диск.
- **P2.** Как владелец, я ставлю метку релиза и знаю, что очистка истории её не сотрёт.
- **P2.** Как сопровождающий, я беру старый датасет под журнал, выгружаю резервную копию и уплотняю историю по плану.

## Требования

### Requirement: req-001 — содержимое на ревизии

`show REV --path P [--budget N]` SHALL возвращать текст файла на ревизии журнала (без ревизии — текущие байты); `--budget` режет вывод; неизвестная ревизия или путь — `history.revision_unknown`, потерянный снимок — `history.object_missing`, нечитаемое как UTF-8 содержимое — `history.journal_unreadable`; ответ никогда не подменяется другой версией файла.

- **Проверка:** `test_show_returns_content`, `test_show_budget_limits_output`, `test_show_unknown_revision_envelope` и ещё 5 (`tests/cli/test_cli_history.py`, `tests/unit/test_history.py`).

### Requirement: req-002 — сравнение ревизий

`diff REV_A [REV_B] --path P [--context N] [--budget N]` SHALL сравнивать две ревизии файла или ревизию с текущим состоянием: одинаковые версии — `changed: false`, иначе строки унифицированного диффа и их число; `--budget` обрезает дифф с `truncated: true`; недоступная сторона — `history.revision_unknown`.

- **Проверка:** `test_diff_detects_change`, `test_diff_identical_is_empty`, `test_diff_unavailable_side` и ещё 2 (`tests/cli/test_cli_history.py`).

### Requirement: req-003 — хронология событий и фактов

`timeline [--as-of T] [--path P] [--limit N]` SHALL сливать события журнала и интервалы фактов (записей с интервалом действия) в хронологическом порядке; `--as-of` срезает оба времени (закрытый к моменту факт скрыт), `--path` фильтрует, усечение по `--limit` видно в `meta`; нераспознаваемый `--as-of` — `temporal.invalid_instant` (exit 3), а не пустой ответ.

- **Проверка:** `test_timeline_lists_facts_and_events`, `test_timeline_as_of_hides_closed_fact`, `test_timeline_path_filter` и ещё 4 (`tests/cli/test_cli_temporal.py`, `tests/unit/test_temporal.py`).

### Requirement: req-004 — метки релиза

`tag NAME [--rev R] [--message M]` SHALL без `--apply` показывать план (метка на последнее событие, `applied: false`, `refs.json` не создаётся), а с `--apply --if-hash` записывать метку в `.todoc/history/refs.json`; в пустом журнале — `history.revision_unknown`; событие с меткой `history gc` не удаляет (`history.tagged_revision`).

- **Проверка:** `test_tag_on_last_event`, `test_tag_on_empty_journal`, `test_history_gc_preserves_tagged_events` и ещё 1 (`tests/cli/test_cli_history.py`, `tests/unit/test_history.py`).

### Requirement: req-005 — базовая линия, выгрузка и очистка

`history adopt` SHALL брать текущее состояние файлов базовой линией (событие `snapshot`): предпросмотр ничего не публикует, изменение файлов после плана — `write.hash_mismatch`. `history export --to DIR` SHALL копировать журнал и снимки в новую папку внутри DATA_ROOT (вне — `access.outside_data_root`, exit 4), предпросмотр называет число файлов. `history gc` с `--dry-run` или без `--apply` только считает; `--purge-before T` удаляет события раньше момента, `--keep-objects N` ограничивает снимки, битый журнал не трогается (`history.journal_truncated_line`).

- **Проверка:** `test_history_adopt`, `test_history_adopt_preview_does_not_publish_and_detects_changes`, `test_history_export` и ещё 5 (`tests/cli/test_cli_history.py`).

## Сценарии

#### Scenario: метка без записи

- **WHEN** `tag rel-1 --message "первый"` без `--apply`
- **THEN** план с `rev` последнего события, `applied: false`, `.todoc/history/refs.json` не создан; повтор с `--apply --if-hash <plan_hash>` записывает метку.

#### Scenario: выгрузка наружу

- **WHEN** `history export --to /tmp/x`
- **THEN** отказ `access.outside_data_root`, exit 4; `--to backup` внутри датасета без `--apply` — план с числом файлов и `applied: false`.

#### Scenario: сухая очистка

- **WHEN** `history gc --dry-run` на учебном датасете
- **THEN** `dry_run: true`, `removed_events: 0`, все события и снимки на месте.

## Критерии успеха

- Каждое требование req-001…req-005 — запись `requirement` с ребром `verifies` от `test_suite`; `gen_code_docs.py coverage` не показывает требований без проверки.

## Открытые вопросы

- `show`, `diff`, `tag`, `timeline` и `history gc` не принимают `--project`: журнал общий на датасет (проверено вживую); нужен ли срез по проекту — не решено. Решение владельца (2026-12-10): `--project` — во все команды; исправление — по репорту [bug-scope-flags-inconsistent](../../bugs/bug-scope-flags-inconsistent.md).
