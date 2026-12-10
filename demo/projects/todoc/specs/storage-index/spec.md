---
id: doc:projects/todoc/specs/storage-index/spec.md
title: "Спека: хранилище, индекс и кэш"
doc_type: spec_doc
lang: ru
created: 2026-12-06
updated: 2026-12-10
status: active
status_basis: "владелец: «переводи все» (ревью 14 спек, PR #219)"
audience: [agent, developer]
diataxis: reference
tags: ["specs", "spec-doc", "capability", "storage-index"]
---

# Спека: хранилище, индекс и кэш

**Capability:** `capability:todoc-storage-index` · **Изменение:** — (спека текущего поведения)
**Источники:** [09. Хранилище: индекс, снимок, кэш](../../state/09-storage-and-index.md).

## Пользовательские истории

- **P1.** Как агент, я читаю свежие данные даже при устаревшем или повреждённом индексе.
- **P1.** Как владелец, я могу удалить индекс и кэш без потери данных.

## Требования

### Requirement: req-001 — индекс и кэш — производные

Система SHALL держать индекс в `.todoc/index/` и кэш в `.todoc/cache/parse/` как пересобираемые данные; `index rebuild --apply` восстанавливает их из источников.

- **Проверка:** `test_index_contract_reads_current_source_without_publishing`, `test_index_status_distinguishes_corrupt_from_inaccessible`, `test_history_cleanup_uses_store_and_only_removes_snapshots_after_apply` и ещё 8 (`tests/unit/test_storage_contracts.py`, `tests/unit/test_archive_snapshot.py`).

### Requirement: req-002 — проверка частей снимка

Чтение SHALL парсить только запрошенные части снимка, проверять их хеши и сверять указатель повторно; устаревший или недоступный снимок допускает сборку проекции в памяти.

- **Проверка:** `test_index_contract_reads_current_source_without_publishing`, `test_history_contract_reads_back_verified_before_image`, `test_verified_range_source_read_rejects_stale_hash` и ещё 8 (`tests/unit/test_storage_contracts.py`).

### Requirement: req-003 — атомарная публикация

Запись SHALL идти через временный файл и `os.replace` (перезапись) или `os.link` (create-only, отклоняет занятую цель); сбой публикации указателя индекса восстанавливает прежний каталог.

- **Проверка:** `test_index_contract_reads_current_source_without_publishing`, `test_atomic_write_plan_keeps_a_competing_creation`, `test_published_index_failure_matrix` и ещё 4 (`tests/unit/test_storage_contracts.py`, `tests/unit/test_storage_fakes.py`).

### Requirement: req-004 — блокировка параллельной записи

Параллельные публикации SHALL защищаться блокировкой; второй писатель получает `write.busy`.

- **Проверка:** `test_concurrent_writers_leave_a_published_index_and_history_intact` (`tests/unit/test_storage_contracts.py`, `tests/unit/test_sync_foundations.py`).

## Сценарии

#### Scenario: удалён индекс

- **WHEN** удалить `.todoc/index/` и выполнить `docs list`
- **THEN** ответ строится из источников; `index rebuild --apply` публикует новый снимок.

## Критерии успеха

- Каждое требование req-001…req-004 — запись `requirement` с ребром `verifies` от `test_suite`; `gen_code_docs.py coverage` не показывает требований без проверки.

## Открытые вопросы

- Нет.
