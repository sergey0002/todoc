---
id: doc:projects/todoc/archive/refactoring-cli/11-logic-out-of-cli-write.md
title: "Этап 11: P1 — Вынос логики записи из cli.py"
doc_type: research_report
lang: ru
created: 2026-12-07
updated: 2026-12-07
repo_source: "docs/refactoring-cli/11-logic-out-of-cli-write.md"
status: "done"
tags: ["imported", "research-report", "refactoring-cli"]
---

# Этап 11: P1 — Вынос логики записи из cli.py

**Цель:** перенести логику записи (docs new/edit, metadata-patch, move,
undo, records create/edit, sync) из `cli.py` в слой приложения.
Запись остаётся через план+apply (preview/apply), CAS-хеши.

**Входные условия:** Этап 9/10 (pattern established), Этап 7, Этап 3
(политика путей), Этап 4.

## Задачи

1. **Определить use-cases записи.**
   - `create_document`, `edit_document`, `metadata_patch`, `move_documents`,
     `undo_relation`, `create_record`, `edit_record`, `sync` — в
     `application/write/` (или существующие `write.py`/`changes.py`/`move.py`).
   - Use-case: план → apply, с проверкой CAS (hash-конфликт).

2. **Зафиксировать contract записи.**
   - `--preview` / `--apply` + `--if-plan-hash` — без изменений.
   - hash-check, create-only — сохранёны.

3. **Пусти CLI-обработчики тонкими.**
   - `docs_new`, `docs_edit`, `records_create`, `records_edit`, `docs_move` —
     разбор аргументов + вызов use-case + вывод результата.

4. **Characterization-тесты.**
   - Golden-тесты (preview/apply, hash-conflict).
   - Unit-тесты use-cases: create-only, hash-check, atomic-write.

5. **Удалить старый путь.**
   - После successful миграции и тестов — удалить дублированную логику.

## Обратная совместимость

- **Контракт записи не меняется:** `--preview`/`--apply` + `--if-plan-hash`
  — прежние ключи и semantics; create-only, hash-check, atomic-write —
  прежние гарантии.
- **План и результат** — прежний формат; golden-тесты (preview/apply)
  проходят без изменений.
- **Characterization-тесты (hash-conflict, create-only)** — обязательные;
  если миграция меняет поведение — отменена.
- **Aтрибуты, ключи, exit-codes** — без изменений.

## Проверки (гейт этапа)

- `cli.py` write-handlers — только разбор + вызов + вывод.
- Use-cases записи проверяются unit-тестами (preview/apply/hash-check).
- Contract записи не нарушен (preview/apply, CAS-хеши).
- Golden-тесты не сломаны.
- `cli.py` уменьшился.
- Гейты (tests, coverage, validate, linkcheck) проходят.

## Чек-лист завершения

- [x] Use-cases записи в application-layer (`application/write.py`: plan_document_creation, execute_metadata_patch, load_patch_file, slugify/utc_date/resolve_document_template).
- [x] cli.py write-handlers тонкие (docs new/edit, records edit — разбор + use-case + вывод; move/sync уже делегировали).
- [x] Unit-тесты записи (`tests/unit/test_write_usecases.py`, 35 тестов: preview/apply/hash-check).
- [x] Golden-тесты не сломаны. (contract/golden-тесты в full suite проходят — 2189 тестов, 0 провалов.)
- [x] `cli.py` уменьшился (3981 → 3860 строк).
- [x] Гейты проходят (tests, coverage 100%, validate 0, linkcheck 0).

**Состояние:** реализовано.

## Что не делать

- Не ломать preview/apply-контракт — это гарантия atomic-записи.
- Не опускать hash-check — безопасность записи.
