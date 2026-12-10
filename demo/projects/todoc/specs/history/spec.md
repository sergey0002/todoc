---
id: doc:projects/todoc/specs/history/spec.md
title: "Спека: история изменений"
doc_type: spec_doc
lang: ru
created: 2026-12-07
updated: 2026-12-10
status: active
status_basis: "владелец: «переводи все» (ревью 14 спек, PR #219)"
audience: [agent, developer]
diataxis: reference
tags: ["specs", "spec-doc", "capability", "history"]
---

# Спека: история изменений

**Capability:** `capability:todoc-history` · **Изменение:** — (спека текущего поведения)
**Источники:** [09. Хранилище](../../state/09-storage-and-index.md#журнал-истории).

## Пользовательские истории

- **P1.** Как агент, я откатываю ошибочную правку файла по ревизии.
- **P2.** Как владелец, я вижу правки, сделанные вне todoc, и ограничиваю объём истории.

## Требования

### Requirement: req-001 — событие на запись файла

Журнал SHALL получать одно событие на запись файла (не на запуск команды) с образом «до» в `objects/`, дедуплицированным по содержимому; чтение и пересборка индекса событий не добавляют.

- **Проверка:** `test_append_event_returns_stable_rev`, `test_different_events_get_different_revs`, `test_iter_events_skips_broken_line` и ещё 27 (`tests/unit/test_history.py`).

### Requirement: req-002 — откат ревизии

`revert` SHALL готовить план отката по ревизии и пути и применять его по хешу; затёртый снимок даёт `history.object_missing`.

- **Проверка:** `test_revert_plan_and_byte_exact_restore`, `test_revert_plan_reports_missing`, `test_remove_object_missing` и ещё 15 (`tests/unit/test_history.py`, `tests/cli/test_cli_history.py`).

### Requirement: req-003 — внешние правки

В режиме `observed` публикация SHALL записывать `external.change` для пути, чей хеш разошёлся с журналом, и не дописывать повторно без новых расхождений.

- **Проверка:** `test_observed_records_external_change`, `test_observed_is_idempotent`, `test_observed_without_journal_stays_silent` и ещё 7 (`tests/unit/test_history.py`, `tests/cli/test_cli_history.py`).

### Requirement: req-004 — многопутевые события переноса

Перенос и `folderize` SHALL писать одно событие на набор путей с `before_exists`/`after_exists` и снимками «до» для существовавших файлов.

- **Проверка:** `test_event_exact_exists_and_legacy_reads`, `test_journal_failed_atomic_publish_keeps_prefix`, `test_move_revert_exact_bytes_and_no_overwrite` и ещё 4 (`tests/unit/test_history_move.py`).

### Requirement: req-005 — пустой ответ отличим от опечатки

`blame` и `log --path` SHALL сопровождать пустой ответ предупреждением, когда фильтр не может ничего найти: путь, которого нет ни в датасете, ни в журнале, — `history.path_not_found` (с подсказкой пути от DATA_ROOT, если путь без первого сегмента существует), раздел, которого нет в текущем файле, — `history.section_not_found`; ответ остаётся `ok: true`. Удалённый файл с событиями в журнале — законный ответ без предупреждения.

- **Проверка:** `test_scope_diagnostics_missing_path_without_history`, `test_scope_diagnostics_deleted_file_with_history`, `test_blame_missing_path_warns` и ещё 6 (`tests/unit/test_history.py`, `tests/cli/test_cli_history.py`).

## Сценарии

#### Scenario: откат

- **WHEN** `revert REV --path P` после правки
- **THEN** предпросмотр показывает дифф, `--apply` с хешем возвращает прежний текст и пишет событие.

#### Scenario: опечатка в пути

- **WHEN** `log --path demo/projects/todoc/HOME.md` (путь от cwd) при корне `demo`
- **THEN** `ok: true`, `items: []`, предупреждение `history.path_not_found` предлагает путь от DATA_ROOT `projects/todoc/HOME.md`.

## Критерии успеха

- Каждое требование req-001…req-005 — запись `requirement` с ребром `verifies` от `test_suite`; `gen_code_docs.py coverage` не показывает требований без проверки.

## Открытые вопросы

- Нет.
