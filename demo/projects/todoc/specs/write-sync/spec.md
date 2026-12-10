---
id: doc:projects/todoc/specs/write-sync/spec.md
title: "Спека: запись по контракту review-first и прямая правка с sync"
doc_type: spec_doc
lang: ru
created: 2026-12-06
updated: 2026-12-10
status: active
status_basis: "владелец: «переводи все» (ревью 14 спек, PR #219)"
audience: [agent, developer]
diataxis: reference
tags: ["specs", "spec-doc", "capability", "write-sync"]
---

# Спека: запись по контракту review-first и прямая правка с sync

**Capability:** `capability:todoc-write-sync` · **Изменение:** — (спека текущего поведения)
**Источники:** [03. Контракт CLI](../../state/03-cli-reference.md), [12. Работа агента](../../state/12-agent-operations.md).

## Пользовательские истории

- **P1.** Как агент, я вижу план записи и применяю ровно его, а не устаревшую версию.
- **P1.** Как агент, я правлю файл штатным редактором и одной командой регистрирую правку.
- **P2.** Как человек, я утверждаю сохранённый план, а агент применяет его позже.

## Требования

### Requirement: req-001 — предпросмотр по умолчанию

Пишущие команды SHALL без `--apply` возвращать предпросмотр с `plan_hash` или `expected_hash` и ничего не менять.

- **Проверка:** `test_preview_of_a_change_offers_apply`, `test_preview_without_changes_is_silent`, `test_execute_metadata_patch_preview` (`tests/cli/test_sync_preview_guidance.py`, `tests/unit/test_write_usecases.py`).

### Requirement: req-002 — применение только по хешу

`--apply` SHALL проверять `--if-hash` (устаревший синоним — `--if-plan-hash`) против текущего состояния и отказывать `write.hash_mismatch`, если источник или план изменились.

- **Проверка:** `test_execute_metadata_patch_requires_hash`, `test_execute_metadata_patch_stale_hash` (`tests/unit/test_write_usecases.py`, `tests/cli/test_cli_sync.py`).

### Requirement: req-003 — сохранённый план

`--save-plan FILE` SHALL сохранять командную строку, каталог, хеш и ответ предпросмотра; `plan apply --plan-file FILE` повторяет её с `--apply --if-hash`.

- **Проверка:** `test_save_then_apply_exactly_the_preview`, `test_expected_hash_previews_and_root_before_command`, `test_unsavable_previews_warn_and_write_nothing` и ещё 4 (`tests/cli/test_saved_plan.py`).

### Requirement: req-004 — прямая правка и sync

`sync --apply PATH…` SHALL регистрировать прямую правку: обновлять `updated`, индекс и историю и проверять валидность; без `--apply` — предпросмотр, а запрет на `created`/`updated` вручную сохраняется.

- **Проверка:** `test_normalize_sync_path_accepts_root_relative_cwd_relative_and_guards_bounds`, `test_sync_files_bumps_updated_records_ranges_and_is_idempotent`, `test_sync_blocks_generated_views_unless_allow_derived_and_allows_plan_with_derived_from` и ещё 3 (`tests/unit/test_sync.py`, `tests/cli/test_cli_sync.py`).

### Requirement: req-005 — docs new из шаблона типа

`docs new` SHALL создавать документ из шаблона типа (create-only), проверять шаблон против обязательных разделов (`types.template_invalid`) и атрибуты из `--attributes-file` против схем (`metadata.invalid_patch` с перечнем полей).

- **Проверка:** `test_docs_new_does_not_replace_a_dangling_alias`, `test_docs_new_checks_attributes_without_common_schema`, `test_docs_new_invalid_patch_names_the_lost_attribute` и ещё 1 (`tests/cli/test_unified_failures.py`, `tests/cli/test_unified_docs.py`).

### Requirement: req-006 — структурированная правка и expect

`docs edit` SHALL применять патч `{ops}` с нумерацией результата в предпросмотре; операция с `expect` при несовпадении строки отклоняется `edit.expect_mismatch` без изменения файла.

- **Проверка:** `test_apply_edit_ops`, `test_apply_edit_ops_out_of_range`, `test_apply_edit_ops_hash_mismatch` и ещё 6 (`tests/unit/test_search_write.py`, `tests/cli/test_cli_extra.py`).

## Сценарии

#### Scenario: устаревший план

- **WHEN** между предпросмотром и `--apply` файл изменился
- **THEN** `write.hash_mismatch`, файл не тронут.

#### Scenario: прямая правка

- **WHEN** агент меняет тело документа и вызывает `sync --apply --root demo <путь>`
- **THEN** `ok: true`, `diagnostics: []`, в истории одно событие.

## Критерии успеха

- Каждое требование req-001…req-006 — запись `requirement` с ребром `verifies` от `test_suite`; `gen_code_docs.py coverage` не показывает требований без проверки.

## Открытые вопросы

- Нет.
