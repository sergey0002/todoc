---
id: doc:projects/todoc/specs/dataset-health/spec.md
title: "Спека: инициализация и здоровье датасета"
doc_type: spec_doc
lang: ru
created: 2026-12-10
updated: 2026-12-10
status: active
status_basis: "владелец: «да делай» — ревью 9 черновиков (PR #222)"
audience: [agent, developer]
diataxis: reference
tags: ["specs", "spec-doc", "capability", "dataset-health"]
---

# Спека: инициализация и здоровье датасета

**Capability:** `capability:todoc-dataset-health` · **Изменение:** — (спека текущего поведения)
**Источники:** [справочник CLI](../../state/03-cli-reference.md), [спека storage-index](../storage-index/spec.md), [модуль `filesystem.init`](../../code/adapters/filesystem-init.md).

## Пользовательские истории

- **P1.** Как пользователь, я превращаю папку в датасет, не рискуя её содержимым.
- **P1.** Как агент, я одной командой узнаю, здоров ли датасет и что увидит todoc при обходе.
- **P2.** Как сопровождающий, я диагностирую окружение и чиню производный индекс по плану.

## Требования

### Requirement: req-001 — инициализация без затирания

`init [--dataset-id ID]` SHALL создавать управляющую папку `.todoc/` (`dataset.json`, ассеты типов внутри папок типов, `.todocignore` без затирания существующего) и не трогать данные; без `--apply` — только план; повторный `init` — `config.already_initialized`, пустой `--dataset-id` — `config.invalid_schema`, символическая ссылка на месте `.todoc/` — `access.outside_data_root`, устаревший план — `write.hash_mismatch`.

- **Проверка:** `test_init_command`, `test_init_accepts_an_explicit_dataset_id`, `test_init_rejects_an_empty_dataset_id` и ещё 5 (`tests/cli/test_cli_extra.py`, `tests/cli/test_unified_failures.py`, `tests/cli/test_cli_contract.py`, `tests/unit/test_demo_todocignore.py`, `tests/cli/test_type_assets_cli.py`).

### Requirement: req-002 — сводка и обход без записи

`check` SHALL отдавать короткую сводку здоровья (`documents`, `errors`, `warnings`, `status`) и общие диагностики; `scan` SHALL обходить датасет детерминированно без записи индекса и сообщать число папок, документов и диагностик, пропуская символические ссылки наружу и слишком большие файлы; нечитаемый обход — неполный результат с кодом выхода 6, а не частичный ответ.

- **Проверка:** `test_init_check_scan`, `test_unreadable_scan_is_returned_as_an_incomplete_result`, `test_scan_failure_becomes_incomplete_result` и ещё 3 (`tests/cli/test_cli.py`, `tests/cli/test_unified_failures.py`, `tests/cli/test_unified_docs.py`, `tests/unit/test_coverage_extra.py`).

### Requirement: req-003 — состояние индекса

`index status` SHALL сообщать поколение производного индекса — `current`, `state` (действующий, устаревший, повреждённый, недоступный различаются), `corpus_digest` и `created_at` — ничего не перестраивая.

- **Проверка:** `test_index_status_rebuild`, `test_index_status_reports_digest_and_created_at`, `test_index_status_distinguishes_corrupt_from_inaccessible` (`tests/cli/test_cli.py`, `tests/cli/test_cli_stale.py`, `tests/unit/test_storage_contracts.py`).

### Requirement: req-004 — doctor: окружение, датасет, починка индекса

`doctor [--scope environment|dataset] [--check ID …]` SHALL выполнять проверки окружения (`entrypoint`, `python`, `venv`, `encoding`, `data_root`) и датасета (`config`, `index`) со статусами `pass|warn|fail`, работать без корня в режиме окружения и сообщать устаревший `TODOC_ROOT` предупреждением; неизвестная группа — `usage.error`; починка индекса `--fix` — сначала предпросмотр, затем `--apply --if-hash` (иначе `write.hash_mismatch`), `--apply` без починки — `usage.error`.

- **Проверка:** `test_doctor_status`, `test_doctor_reports_deprecated_todoc_root`, `test_doctor_scope_selects_check_group` и ещё 5 (`tests/cli/test_cli.py`, `tests/cli/test_cli_extra.py`).

## Сценарии

#### Scenario: здоровый датасет

- **WHEN** `check`, `scan` и `index status` на учебном датасете
- **THEN** `status: ok`, `errors: 0`; обход называет число папок и документов без записи индекса; индекс `current: true`, `state: valid`.

#### Scenario: проверки датасета

- **WHEN** `doctor --scope dataset`
- **THEN** две проверки `config` и `index`, обе `pass`, `repair: null`.

#### Scenario: повторная инициализация

- **WHEN** `init --apply` в уже инициализированной папке
- **THEN** отказ `config.already_initialized`, файлы `.todoc/` не изменены.

## Критерии успеха

- Каждое требование req-001…req-004 — запись `requirement` с ребром `verifies` от `test_suite`; `gen_code_docs.py coverage` не показывает требований без проверки.

## Открытые вопросы

- `init`, `check`, `scan`, `index status` и `doctor` работают на весь датасет и не принимают `--project`; сводка здоровья по одному проекту не предусмотрена. Решение владельца (2026-12-10): `--project` — во все команды; исправление — по репорту [bug-scope-flags-inconsistent](../../bugs/bug-scope-flags-inconsistent.md).
