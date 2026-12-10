---
id: doc:projects/todoc/specs/interop-trace/spec.md
title: "Спека: интероп-экспорты и операционный лог"
doc_type: spec_doc
lang: ru
created: 2026-12-07
updated: 2026-12-10
status: active
status_basis: "владелец: «переводи все» (ревью 14 спек, PR #219)"
audience: [agent, developer]
diataxis: reference
tags: ["specs", "spec-doc", "capability", "interop-trace"]
---

# Спека: интероп-экспорты и операционный лог

**Capability:** `capability:todoc-interop-trace` · **Изменение:** — (спека текущего поведения)
**Источники:** [19. Интероп-экспорты](../../state/19-interop-exports.md), [03. Контракт CLI](../../state/03-cli-reference.md#операционный-лог-вызовов-todoc-trace).

## Пользовательские истории

- **P2.** Как интегратор, я выгружаю флоу, правило и глоссарий в стандартные форматы.
- **P2.** Как владелец, я вижу ошибки и урезанные ответы агента по журналу вызовов.

## Требования

### Requirement: req-001 — чистые генераторы экспорта

`interop export --kind dmn|asl|rasa --id ID` SHALL строить артефакт чистой функцией из записи (flow → ASL, rule → DMN 1.3, term → Rasa NLU) без новых зависимостей.

- **Проверка:** `test_first_node_is_node_without_incoming_edges`, `test_first_node_falls_back_to_first_node_when_cycle`, `test_ordered_branches_sort_by_priority_stable` и ещё 46 (`tests/unit/test_interop.py`, `tests/cli/test_cli_interop.py`).

### Requirement: req-002 — запись выгрузки только вне базы

`--write` SHALL писать сырой артефакт (без front matter) только в файл вне корня базы знаний, после предпросмотра с `plan_hash` и `--apply --if-hash`; путь внутри базы SHALL отклоняться кодом `interop.write_inside_dataset`.

- **Проверка:** `test_write_inside_dataset_refused`, `test_write_outside_dataset_preview_then_apply`, `test_write_outside_overwrites_with_cas` и ещё 4 (`tests/cli/test_cli_interop.py`).

### Requirement: req-003 — журнал вызовов

Вызовы CLI уровня не ниже `notice` SHALL записываться по строке JSONL в `$XDG_STATE_HOME/todoc/logs/<dataset_id>.jsonl`; `trace tail|stats` читают его с фильтрами, `trace clear` — по контракту preview.

- **Проверка:** `test_sanitize_argv_truncates_and_hashes_payload_files`, `test_classify_event_level_and_inclusion_matrix`, `test_rotating_jsonl_writer_stderr_suppress_and_fail_open` и ещё 2 (`tests/unit/test_action_log_writer.py`, `tests/cli/test_cli_trace.py`).

## Сценарии

#### Scenario: запись выгрузки внутрь базы

- **WHEN** `interop export --write` указывает путь внутри корня базы знаний
- **THEN** команда завершается с выходом 2 и кодом `interop.write_inside_dataset`, файл не создаётся.

#### Scenario: запись выгрузки вне базы

- **WHEN** `interop export --write /tmp/x.json` без `--apply`, затем с `--apply --if-hash <plan_hash>`
- **THEN** предпросмотр файла не создаёт, применение пишет сырой артефакт, равный `data.result.artifact`.

## Критерии успеха

- Каждое требование req-001…req-003 — запись `requirement` с ребром `verifies` от `test_suite`; `gen_code_docs.py coverage` не показывает требований без проверки.

## Открытые вопросы

- Нет.
