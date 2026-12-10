---
id: doc:projects/todoc/specs/types-config/spec.md
title: "Спека: конфигурация, типы и общая схема метаданных"
doc_type: spec_doc
lang: ru
created: 2026-12-07
updated: 2026-12-10
status: active
status_basis: "владелец: «переводи все» (ревью 14 спек, PR #219)"
audience: [agent, developer]
diataxis: reference
tags: ["specs", "spec-doc", "capability", "types-config"]
---

# Спека: конфигурация, типы и общая схема метаданных

**Capability:** `capability:todoc-types-config` · **Изменение:** — (спека текущего поведения)
**Источники:** [04. Конфигурация и типы](../../state/04-config-and-types.md).

## Пользовательские истории

- **P1.** Как владелец, я описываю свои типы документов и записей и получаю проверку по ним.
- **P1.** Как агент, я узнаю тип файла по пути и правила его создания из prompt типа.

## Требования

### Requirement: req-001 — резолв типа по правилам пути

Система SHALL вычислять `doc_type` и `dir_type` по правилам `rules/*.json` и front matter; неоднозначные правила дают предупреждение `config.ambiguous_rule`.

- **Проверка:** `test_resolve_by_glob_rule`, `test_resolve_by_front_matter`, `test_resolve_front_matter_miss` и ещё 9 (`tests/unit/test_resolver.py`).

### Requirement: req-002 — закрытый набор статусов

`allowed_statuses` типа SHALL ограничивать статус: `validate` даёт `docs.status_not_allowed`, `docs status --set` и `docs new` отказывают до записи.

- **Проверка:** `test_status_outside_set_is_diagnostic`, `test_status_inside_set_is_clean`, `test_doc_without_status_is_valid` и ещё 4 (`tests/unit/test_status_validation.py`).

### Requirement: req-003 — фазы статусов

`status_phases` SHALL отображать статусы типа на фазы `open|deferred|done|dropped`, по которым сравниваются разные типы.

- **Проверка:** `test_phases_constant`, `test_status_phase_lookup` (`tests/unit/test_status_phases.py`).

### Requirement: req-004 — основание терминального статуса

При `status_basis` смена на терминальный статус SHALL записывать основание `--basis`; смена без него убирает прежнее основание.

- **Проверка:** `test_status_basis_descriptor_shape`, `test_doc_terminal_without_basis_warns_but_applies`, `test_doc_basis_written_replaced_and_dropped` и ещё 4 (`tests/cli/test_cli_status_basis.py`).

### Requirement: req-005 — ассеты типа

Тип SHALL иметь папку с `type.json`, необязательными `schema.json`, шаблоном и `prompts/`; `check-config` сообщает об объявленном, но отсутствующем ассете (`config.template_missing`, `config.schema_missing`, `config.prompt_missing`).

- **Проверка:** `test_template_file_undeclared_and_malformed`, `test_template_file_relative_and_absolute`, `test_prompt_files_defaults_to_prompts_dir` и ещё 57 (`tests/unit/test_type_assets.py`, `tests/cli/test_type_assets_cli.py`).

### Requirement: req-006 — общая схема метаданных

Общая JSON Schema `.todoc/document-metadata.schema.json` и схема типа SHALL проверять front matter Markdown и `/meta` JSON-документов; значения YAML-lite нормализуются по объявленным типам.

- **Проверка:** `test_common_schema_reports_invalid_definition_and_disables_remote_references`, `test_metadata_schema_requires_object_and_reports_escaped_nested_pointer`, `test_docs_new_checks_attributes_without_common_schema` (`tests/unit/test_metadata_predicates.py`, `tests/cli/test_unified_failures.py`).

## Сценарии

#### Scenario: недопустимый статус

- **WHEN** `docs status --id doc:… --set wip` для типа без `wip` в `allowed_statuses`
- **THEN** отказ `docs.status_not_allowed`, файл не меняется.

## Критерии успеха

- Каждое требование req-001…req-006 — запись `requirement` с ребром `verifies` от `test_suite`; `gen_code_docs.py coverage` не показывает требований без проверки.

## Открытые вопросы

- Нет.
