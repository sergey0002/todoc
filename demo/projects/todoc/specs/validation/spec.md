---
id: doc:projects/todoc/specs/validation/spec.md
title: "Спека: валидация и диагностики"
doc_type: spec_doc
lang: ru
created: 2026-12-06
updated: 2026-12-10
status: active
status_basis: "владелец: «переводи все» (ревью 14 спек, PR #219)"
audience: [agent, developer]
diataxis: reference
tags: ["specs", "spec-doc", "capability", "validation"]
---

# Спека: валидация и диагностики

**Capability:** `capability:todoc-validation` · **Изменение:** — (спека текущего поведения)
**Источники:** [06. Валидация и диагностики](../../state/06-validation-and-diagnostics.md), [04. Конфигурация и типы](../../state/04-config-and-types.md).

## Пользовательские истории

- **P1.** Как агент, после правки я одной командой получаю все нарушения с координатами и кодами.
- **P1.** Как владелец, я проверяю конфигурацию типов отдельно от данных.
- **P2.** Как агент, я применяю предложенное исправление по ID диагностики с предпросмотром.

## Требования

### Requirement: req-001 — check-config проверяет конфигурацию и имена типов

Система SHALL проверять загрузку `dataset.json`, правил и типов командой `check-config` отдельно от данных: имя нового типа вне `snake_case` — `config.invalid_type_id`, легаси дефисное — предупреждение `config.legacy_type_id`, расхождение папки и `type_id` — `config.type_dir_mismatch`.

- **Проверка:** `test_valid_snake_case_type_ids_accepted`, `test_check_config_warns_on_legacy_kebab_and_errors_on_invalid_or_dir_mismatch` (`tests/unit/test_type_naming.py`).

### Requirement: req-002 — validate --all читает исходники

Система SHALL в `validate --all` читать исходные файлы, применять правила, проверять обязательные разделы типа, схемы метаданных и записей, локальные ссылки и отношения.

- **Проверка:** `test_validate_clean`, `test_validate_broken_link`, `test_validate_broken_link_with_candidate_fix` и ещё 12 (`tests/unit/test_validator.py`).

### Requirement: req-003 — форма диагностики

Каждая диагностика SHALL содержать `code`, `severity`, `path`, `message`; диагностика валидатора дополнительно — `dataset_id`, стабильный `id`, `location` (строка и колонка или JSON Pointer) и `evidence`.

- **Проверка:** `test_pointer_key_takes_last_named_segment`, `test_validate_relations_reports_lines_when_texts_given`, `test_validate_relations_without_texts_keeps_pointer_only` (`tests/unit/test_validator.py`).

### Requirement: req-004 — отношения проверяются по типу и цели

Система SHALL сообщать `relation.unknown_type` для незарегистрированного `type_id` и `relation.dangling_target` для цели, которой нет среди `record_id`; `records create` отказывает в таких отношениях до записи ([[bug-records-create-skips-relation-targets]]).

- **Проверка:** `test_validate_relations_dangling`, `test_validate_relations_ok`, `test_validate_relations_reports_lines_when_texts_given` и ещё 4 (`tests/unit/test_validator.py`, `tests/unit/test_search_write.py`).

### Requirement: req-005 — подсказки guidance по каталогу кодов

Ответ с ошибкой SHALL содержать `guidance` из поставляемого каталога `ru.json` с подсказками по кодам и ссылками на скилы и документы; у каждого кода, который выпускает код skills/project, есть запись каталога.

- **Проверка:** `test_every_project_code_has_own_guidance`, `test_migration_guidance_names_the_command`, `test_every_skills_code_has_own_guidance` (`tests/unit/test_guidance_project_codes.py`, `tests/unit/test_guidance_skills_codes.py`).

### Requirement: req-006 — fix по предложенному исправлению

`fix --diagnostic ID` SHALL строить план из `suggested_fixes` диагностики, отказывать при неоднозначном доказательстве и применять план только с хешем предпросмотра.

- **Проверка:** `test_apply_fix`, `test_apply_fix_hash_mismatch`, `test_apply_fix_target_not_found` и ещё 1 (`tests/unit/test_search_write.py`).

### Requirement: req-007 — проверки хранилища скилов в validate

Система SHALL проверять хранилища скилов (`skills/`, `harness/skills` проектов) проверками пакета skill-manager: стандарт `SKILL.md`, дубликаты имён, роли и наборы оценок; `validate --lint` добавляет предупреждения `skills.lint_*`.

- **Проверка:** `test_all_skill_codes`, `test_validate_dataset_merges_skills_vault` (`tests/unit/test_validator_skills.py`).

## Сценарии

#### Scenario: висячее отношение

- **WHEN** запись ссылается на `doc:…` в `relations` и выполняется `validate --all`
- **THEN** ответ содержит `relation.dangling_target` с `location.pointer` `/relations/N/target/id`, exit ненулевой.

#### Scenario: неизвестный код

- **WHEN** команда выпускает код, которого нет в каталоге
- **THEN** `guidance` возвращает общую подсказку, а тест каталога падает до релиза.

## Критерии успеха

- Каждое требование req-001…req-007 — запись `requirement` с ребром `verifies` от `test_suite`; `gen_code_docs.py coverage` не показывает требований без проверки.
- `validate --root demo --all` — 0 диагностик на демо.

## Открытые вопросы

- Нет.
