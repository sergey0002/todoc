---
id: doc:projects/todoc/specs/records-relations/spec.md
title: "Спека: записи, отношения и время"
doc_type: spec_doc
lang: ru
created: 2026-12-06
updated: 2026-12-10
status: active
status_basis: "владелец: «переводи все» (ревью 14 спек, PR #219)"
audience: [agent, developer]
diataxis: reference
tags: ["specs", "spec-doc", "capability", "records-relations"]
---

# Спека: записи, отношения и время

**Capability:** `capability:todoc-records-relations` · **Изменение:** — (спека текущего поведения)
**Источники:** [08. Записи, отношения и история фактов](../../state/08-records-and-relations.md).

## Пользовательские истории

- **P1.** Как агент, я создаю типизированную запись по схеме и не могу создать дубликат.
- **P1.** Как агент, я выбираю записи по типу, полям, тегам и папке до пагинации.
- **P2.** Как аналитик, я вижу связанные сущности одним графом и состояние фактов на дату.

## Требования

### Requirement: req-001 — создание записи по схеме

`records create` SHALL проверять схему типа, обязательные поля и отношения до записи, класть файл по `path_template` (или `--path`) и отказывать при повторном `record_id` (`record.duplicate_id`) или занятом пути.

- **Проверка:** `test_create_record_plan`, `test_create_record_plan_rejects_schema_violation`, `test_create_record_plan_accepts_schema_conformant_record` и ещё 12 (`tests/unit/test_search_write.py`, `tests/cli/test_records_create_path.py`).

### Requirement: req-002 — выборка до пагинации

`records list` и `records query` SHALL применять фильтры типа, дат, отношения `TYPE=ID`, тегов, атрибутов и `--within` до лимита; неизвестный тип — `query.unknown_type`, тип другого пространства имён — `query.namespace_mismatch`.

- **Проверка:** `test_records_list_within_subtree_and_union`, `test_records_list_within_archive_needs_explicit_scope`, `test_records_query_within_with_filters_and_spec_scope` и ещё 4 (`tests/unit/test_records_within.py`, `tests/unit/test_query.py`).

### Requirement: req-003 — QuerySpec

QuerySpec SHALL принимать `schema_version: 1`, `entity_type`, `filters` с операторами `$in`, `$gte`, `$lte` и `limit`; неизвестный оператор или лишний ключ — `query.invalid_file` до чтения индекса.

- **Проверка:** `test_query_by_type`, `test_query_filter`, `test_query_filter_in` и ещё 2 (`tests/unit/test_query.py`).

### Requirement: req-004 — граф и дерево отношений

`relations graph|tree` SHALL сохранять направление и происхождение рёбер (путь и JSON Pointer), показывать циклы и сохранять контекст предков при пагинации.

- **Проверка:** `test_tree_groups_directions_mentions`, `test_tree_depth_limit_markdown`, `test_graph_retains_edge_direction_multiplicity_and_pagination` (`tests/unit/test_relations_tree.py`, `tests/cli/test_unified_relations.py`).

### Requirement: req-005 — поиск связанных из четырёх источников

`relations search` SHALL строить один граф из типизированных связей, упоминаний в тексте, `related` и `covers` с однозначной вершиной на сущность и списком `unresolved` для неразрешённых ссылок.

- **Проверка:** `test_canonical_nodes`, `test_edges_from_every_source_are_merged`, `test_unresolved_links_are_reported` и ещё 17 (`tests/unit/test_related_search.py`, `tests/cli/test_relations_search_cli.py`).

### Requirement: req-006 — время правды

`records query --as-of` SHALL учитывать интервалы `valid_from`/`valid_to`/`superseded_at`; `records undo-relation` SHALL восстанавливать отношение по истории с `--if-hash`.

- **Проверка:** `test_interval_defect_absent_when_no_fields`, `test_interval_defect_on_inverted_interval`, `test_interval_defect_on_equal_bounds` и ещё 22 (`tests/unit/test_temporal.py`, `tests/unit/test_records_undo.py`).

### Requirement: req-007 — записи с семантическим владельцем

Система SHALL отклонять generic-создание, правку и удаление записи `work_queue` кодом `queue.semantic_write_required` (exit 4) с подсказкой команды `queues`.

- **Проверка:** `test_generic_record_routes_cannot_bypass_transition` (`tests/cli/test_cli_queues.py`).

## Сценарии

#### Scenario: дубликат записи

- **WHEN** `records create --apply` повторно с тем же `record_id`
- **THEN** отказ `record.duplicate_id`, файл не создан.

#### Scenario: тип другого пространства

- **WHEN** `records list --entity-type bug_report`
- **THEN** `query.namespace_mismatch` сообщение направляет к `todoc docs list` / `docs search` и `types list`.

## Критерии успеха

- Каждое требование req-001…req-007 — запись `requirement` с ребром `verifies` от `test_suite`; `gen_code_docs.py coverage` не показывает требований без проверки.

## Открытые вопросы

- Нет.
