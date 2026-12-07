---
id: doc:projects/todoc/specs/interop-trace/spec.md
title: "Спека: интероп-экспорты и операционный лог"
doc_type: spec_doc
lang: ru
created: 2026-12-07
updated: 2026-12-07
status: "draft"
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

### Requirement: req-002 — запись экспорта только в exports/

`--write` SHALL писать документ `doc_type: export` только внутри `exports/` (`interop.write_outside_exports`) и перезаписывать только derived-цели (`interop.target_not_derived`).

- **Проверка:** `test_build_export_doc_front_matter_and_body`, `test_asl_export_to_stdout`, `test_dmn_export_to_stdout` и ещё 10 (`tests/unit/test_interop.py`, `tests/cli/test_cli_interop.py`).

### Requirement: req-003 — журнал вызовов

Вызовы CLI уровня не ниже `notice` SHALL записываться по строке JSONL в `$XDG_STATE_HOME/todoc/logs/<dataset_id>.jsonl`; `trace tail|stats` читают его с фильтрами, `trace clear` — по контракту preview.

- **Проверка:** `test_sanitize_argv_truncates_and_hashes_payload_files`, `test_classify_event_level_and_inclusion_matrix`, `test_rotating_jsonl_writer_stderr_suppress_and_fail_open` и ещё 2 (`tests/unit/test_action_log_writer.py`, `tests/cli/test_cli_trace.py`).

## Сценарии

#### Scenario: дрейф экспорта

- **WHEN** правка записи flow после `interop export --write`
- **THEN** `todoc stale` показывает дрейф якоря `derived_from` экспорта.

## Критерии успеха

- Каждое требование req-001…req-003 — запись `requirement` с ребром `verifies` от `test_suite`; `gen_code_docs.py coverage` не показывает требований без проверки.

## Открытые вопросы

- Нет.
