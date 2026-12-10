---
id: doc:projects/todoc/specs/search-read/spec.md
title: "Спека: обзор, поиск и чтение"
doc_type: spec_doc
lang: ru
created: 2026-12-06
updated: 2026-12-10
status: active
status_basis: "владелец: «переводи все» (ревью 14 спек, PR #219)"
audience: [agent, developer]
diataxis: reference
tags: ["specs", "spec-doc", "capability", "search-read"]
---

# Спека: обзор, поиск и чтение

**Capability:** `capability:todoc-search-read` · **Изменение:** — (спека текущего поведения)
**Источники:** [07. Обзор, поиск и чтение](../../state/07-search-and-read.md).

## Пользовательские истории

- **P1.** Как агент, я нахожу нужный документ поиском и читаю только нужную секцию в пределах бюджета.
- **P1.** Как агент, я фильтрую выборку по типу, статусу, тегам и полям без чтения файлов.
- **P2.** Как владелец, я одним вызовом вижу портфель планов и идей с расхождениями покрытия.

## Требования

### Requirement: req-001 — ранжированный лексический поиск

`docs search` SHALL ранжировать лексические совпадения с учётом структуры Markdown и тегов и возвращать сниппет с путём и координатами; без запроса при наличии фильтров возвращать отфильтрованную выборку.

- **Проверка:** `test_search_finds`, `test_search_no_match`, `test_search_empty_query` и ещё 11 (`tests/unit/test_search_write.py`, `tests/unit/test_ranker.py`).

### Requirement: req-002 — архив скрыт по умолчанию

Команды выборки SHALL выполняться со `--scope active` и скрывать всё внутри `dir_type: archive`; `--scope archive|all` открывает архив, `--within` в архиве без `--scope` даёт `usage.scope_conflict`, прямое чтение по id работает всегда.

- **Проверка:** `test_archive_hidden_by_default_across_docs_search_list_tree_and_suggest`, `test_archived_records_excluded_by_default_in_list_query_and_aggregate` (`tests/cli/test_archive_and_dir_type_docs.py`, `tests/cli/test_archive_records_and_guidance.py`).

### Requirement: req-003 — фильтры метаданных и operator-tree

Система SHALL фильтровать по `--attr-<поле>` (альтернативы через `|`, разные поля пересекаются) и по `--filter-file` с `conditions` или деревом `and/or/not`; неизвестный узел или оператор — `filter.invalid` (exit 2).

- **Проверка:** `test_and_tree_matches_all`, `test_or_tree_matches_any`, `test_not_tree_negates` и ещё 20 (`tests/unit/test_operator_tree.py`, `tests/unit/test_metadata_predicates.py`).

### Requirement: req-004 — чтение фрагмента и текстовый бюджет

`docs read` SHALL выдавать секцию, якорь или диапазон строк с координатами и хешем; явный `--budget N` ограничивает текст в символах Unicode, опускает объёмные поля и сообщает `data.meta.budget` с подсказкой `docs.read.metadata_budget`.

- **Проверка:** `test_document_read_failures_filters_by_code_and_scope`, `test_trim_first_search_item_too_small_budget`, `test_fit_search_items_drops_tail_when_budget_exhausted` (`tests/unit/test_read.py`).

### Requirement: req-005 — чтение не пишет

Команды чтения и предпросмотра SHALL не публиковать индекс, не обновлять кэш и не дописывать журнал истории.

- **Проверка:** `test_read_command_does_not_write` (`tests/unit/test_read_no_write.py`).

### Requirement: req-006 — портфель планов

`plan portfolio` SHALL только читать и возвращать фазы `open|deferred|done|dropped|unknown` по `status_phases` типа, `counts.by_phase` и `coverage` (`orphan_ideas`, `planned_without_plan`, `duplicate_assignments`, `dangling_covers`) по явному полю `covers`.

- **Проверка:** `test_items_phases_and_mirrors`, `test_coverage_findings`, `test_type_without_phases_and_empty_coverage` и ещё 7 (`tests/unit/test_portfolio.py`, `tests/cli/test_plan_portfolio_cli.py`).

### Requirement: req-007 — каталог и правка тегов

`tags list` SHALL считать теги по сущностям (документ, запись, папка), относя зеркала в `mirrors`; `tags set` SHALL нормализовать набор, проверять его правилом `validate_tag_list` и писать только с `--apply --if-hash`.

- **Проверка:** `test_plan_tags_modes`, `test_validate_tag_list`, `test_tags_list_catalog` и ещё 5 (`tests/unit/test_tags_catalog.py`, `tests/cli/test_tags_cli.py`).

## Сценарии

#### Scenario: компактное чтение

- **WHEN** агент вызывает `docs read --id doc:… --budget 120`
- **THEN** ответ содержит не больше 120 символов текста, `omitted_fields` и `next_actions` на чтение метаданных; `ok: true`.

#### Scenario: курсор после изменения корпуса

- **WHEN** между страницами `docs list` изменился файл
- **THEN** курсор отклоняется `cursor.invalid`, выборку начинают с первой страницы.

## Критерии успеха

- Каждое требование req-001…req-007 — запись `requirement` с ребром `verifies` от `test_suite`; `gen_code_docs.py coverage` не показывает требований без проверки.

## Открытые вопросы

- Нет.
