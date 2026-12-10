---
id: doc:projects/todoc/specs/type-guidance/spec.md
title: "Спека: справка по типам и создание типа"
doc_type: spec_doc
lang: ru
created: 2026-12-10
updated: 2026-12-10
status: active
status_basis: "владелец: «да делай» — ревью 9 черновиков (PR #222)"
audience: [agent, developer]
diataxis: reference
tags: ["specs", "spec-doc", "capability", "type-guidance"]
---

# Спека: справка по типам и создание типа

**Capability:** `capability:todoc-type-guidance` · **Изменение:** — (спека текущего поведения)
**Источники:** [справочник CLI](../../state/03-cli-reference.md), [спека types-config](../types-config/spec.md), [модуль `typing_system.prompts`](../../code/typing-system/prompts.md).

## Пользовательские истории

- **P1.** Как агент, перед созданием документа я читаю инструкцию его типа для нужной операции.
- **P2.** Как владелец, я получаю справочник всех типов и проверяю, что даст подключение общей схемы метаданных.
- **P2.** Как владелец, я создаю новый тип с шаблоном и инструкциями одной командой.

## Требования

### Requirement: req-001 — дескриптор типа и его ассеты

`types show TYPE [--kind K]` SHALL возвращать дескриптор типа с расположением и наличием ассетов — шаблона (`template: {path, exists}`), схемы записи (`schema`) и инструкций CRUD (`prompts.read|create|edit|delete`); у вида папки ассетов нет (`template: null`, `prompts: {}`); путь ассета вне DATA_ROOT показывается как есть; неизвестный тип — `types.unknown` (exit 3); следующим действием предлагается `types prompt … --op create`.

- **Проверка:** `test_types_show_reports_template_and_prompt_locations`, `test_types_show_for_a_dir_type_has_no_assets`, `test_types_show_for_a_type_without_a_declared_template` и ещё 4 (`tests/cli/test_type_assets_cli.py`, `tests/cli/test_cli.py`).

### Requirement: req-002 — инструкция типа для операции

`types prompt TYPE --op read|create|edit|delete [--kind K]` SHALL отдавать текст инструкции типа для операции с путём файла и числом символов; для типа записи инструкция учит `records create`; нет файла инструкции — `types.prompt_missing`, неизвестный тип — `types.unknown` (оба exit 3), другая операция — ошибка синтаксиса (exit 2).

- **Проверка:** `test_types_prompt_returns_each_crud_instruction`, `test_types_prompt_works_for_entity_types`, `test_types_prompt_missing_file_and_unknown_type` и ещё 1 (`tests/cli/test_type_assets_cli.py`).

### Requirement: req-003 — справочник типов и общая схема

`types guide [--format markdown] [--out F]` SHALL генерировать справочник по всем видам типов датасета (`dir_type`, `doc_type`, `entity_type`, `relation_type`); файл пишется только по плану, путь вне DATA_ROOT — `access.outside_data_root` (exit 4). `types metadata` SHALL предпросматривать подключение общей схемы метаданных: число проверенных управляемых документов (`inspected`), нарушения по каждому и признак `installed`; документы без управляемого типа не проверяются, изменившийся или нечитаемый источник отклоняет предпросмотр.

- **Проверка:** `test_types_guide_absolute_out`, `test_types_guide_out_outside_root_refused`, `test_types_guide_out_relative_escape_refused` и ещё 5 (`tests/cli/test_cli_extra.py`, `tests/cli/test_unified_failures.py`, `tests/unit/test_metadata_predicates.py`).

### Requirement: req-004 — создание типа

`types create --kind K --id ID --description D` SHALL создавать дескриптор нового типа с шаблоном и четырьмя инструкциями CRUD (для `doc_type`: `type.json`, `template.md`, `prompts/{create,delete,edit,read}.md`) по схеме предпросмотр → `--apply --if-plan-hash`; идентификатор вне `snake_case` — `config.invalid_type_id`, занятый — `types.exists`, устаревший план — `write.hash_mismatch`.

- **Проверка:** `test_create_rejects_non_snake_case_and_hyphenated_ids`, `test_check_config_warns_on_legacy_kebab_and_errors_on_invalid_or_dir_mismatch` (`tests/unit/test_type_naming.py`).

## Сценарии

#### Scenario: инструкция для спеки

- **WHEN** `types show spec_doc --kind doc_type`, затем `types prompt spec_doc --kind doc_type --op create`
- **THEN** дескриптор с ассетами и действие `types prompt … --op create`; текст инструкции из `.todoc/doc_types/spec_doc/prompts/create.md`.

#### Scenario: новый тип

- **WHEN** `types create --kind doc_type --id probe_note --description "Проба"` без `--apply`
- **THEN** план из шести файлов (`type.json`, `template.md`, четыре инструкции) с `plan_hash`; `--id Probe-Note` — `config.invalid_type_id`, exit 3.

## Критерии успеха

- Каждое требование req-001…req-004 — запись `requirement` с ребром `verifies` от `test_suite`; `gen_code_docs.py coverage` не показывает требований без проверки.

## Открытые вопросы

- `types create` принимает только `--if-plan-hash`, а не канонический `--if-hash` (проверено по справке команды); `types *` не принимают `--project`. Решение владельца (2026-12-10): оставить как есть и задокументировать — [bug-cas-token-differs-docs-status-tags-set](../../bugs/bug-cas-token-differs-docs-status-tags-set.md). Решение владельца (2026-12-10): `--project` — во все команды; исправление — по репорту [bug-scope-flags-inconsistent](../../bugs/bug-scope-flags-inconsistent.md).
