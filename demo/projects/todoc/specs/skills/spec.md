---
id: doc:projects/todoc/specs/skills/spec.md
title: "Спека: скилы и хранилище скилов"
doc_type: spec_doc
lang: ru
created: 2026-12-07
updated: 2026-12-10
status: active
status_basis: "владелец: «переводи все» (ревью 14 спек, PR #219)"
audience: [agent, developer]
diataxis: reference
tags: ["specs", "spec-doc", "capability", "skills"]
---

# Спека: скилы и хранилище скилов

**Capability:** `capability:todoc-skills` · **Изменение:** — (спека текущего поведения)
**Источники:** [17. Скилы и хранилище](../../state/17-skills-and-vault.md).

## Пользовательские истории

- **P1.** Как агент, я вижу оглавление скилов и читаю один скил целиком в пределах бюджета.
- **P2.** Как владелец, я ставлю диспетчер скилов во внешнего агента и импортирую скил.

## Требования

### Requirement: req-001 — оглавление без индекса

`skills tree` SHALL обходить хранилище живьём, поддерживать `--query`, `--within`, `--depth` с каскадным `count` и `collapsed`, а папку с префиксом `!` скрывать до `--all`.

- **Проверка:** `test_tree_json_bounded`, `test_tree_table_query_within_all`, `test_tree_sections_from_config_order_and_titles` и ещё 7 (`tests/cli/test_cli_skills_tree.py`).

### Requirement: req-002 — проверенное чтение

`skills read --path P` SHALL возвращать проверенное содержимое с бюджетом в символах Unicode; режим `guided` доклеивает `references/worked-example.md`.

- **Проверка:** `test_read_budget`, `test_read_range`, `test_read_missing` (`tests/unit/test_skills_usecases.py`, `tests/cli/test_skills_characterization.py`).

### Requirement: req-003 — единственная точка импорта пакета

Только `application/skills.py` SHALL импортировать пакет `skill_manager`; ошибки пакета переводятся в ошибки todoc с тем же кодом и классом выхода.

- **Проверка:** `test_single_copy_of_skill_logic`, `test_error_mapping_keeps_code` (`tests/unit/test_skills_adapter.py`).

### Requirement: req-004 — установка диспетчера и импорт

`skills attach --to DIR` и `skills import --src PATH --into SECTION` SHALL работать по контракту preview → `--apply`; существующая цель обновляется только с `--force`.

- **Проверка:** `test_attach_copies_and_embeds_root`, `test_import_whole_package_copies_only_skills`, `test_import_no_overwrite_and_skill_filter_and_dry_run` и ещё 3 (`tests/cli/test_cli_skills_attach.py`, `tests/cli/test_cli_skills_import.py`).

## Сценарии

#### Scenario: мьют

- **WHEN** раздел `!draft/` в хранилище и `skills tree` без `--all`
- **THEN** скилы раздела и потомков отсутствуют в ответе.

## Критерии успеха

- Каждое требование req-001…req-004 — запись `requirement` с ребром `verifies` от `test_suite`; `gen_code_docs.py coverage` не показывает требований без проверки.

## Открытые вопросы

- Функции пакета без CLI todoc (`lock.json`, `install --update`, `place`) описываются в проекте `skill-manager`.
