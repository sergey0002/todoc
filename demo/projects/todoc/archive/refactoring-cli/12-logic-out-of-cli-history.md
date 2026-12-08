---
id: doc:projects/todoc/archive/refactoring-cli/12-logic-out-of-cli-history.md
title: "Этап 12: P1 — Вынос логики истории из cli.py"
doc_type: research_report
lang: ru
created: 2026-12-07
updated: 2026-12-07
repo_source: "docs/refactoring-cli/12-logic-out-of-cli-history.md"
status: "done"
tags: ["imported", "research-report", "refactoring-cli"]
---

# Этап 12: P1 — Вынос логики истории из cli.py

**Цель:** перенести логику истории (blame, change, undo, history, temporal)
из `cli.py` в слой приложения. Исторические контракты: раздельные контракты
«образ до» и «хранение событий».

**Входные условия:** Этап 9–11 (pattern established), Этап 6
(порты хранения — `BeforeImageSource`, `HistoryStore`), Этап 7, Этап 4.

## Задачи

1. **Определить use-cases истории.**
   - `blame`, `change`, `undo`, `history`, `temporal_query` — в
     `application/history/` (или существующие `history.py`/`temporal.py`).
   - Use-case: чистые входные данные → результат (без прямого IO в CLI).

2. **Зафиксировать отдельный контракт истории.**
   - `BeforeImageSource` (где взять «образ до») и `HistoryStore`
     (хранение событий) — разделённые контракты (Этап 6).
   - Не смешивать: before-image ≠ event-store.

3. **Пусти CLI-обработчики тонкими.**
   - `blame`, `change`, `undo`, `history` — разбор аргументов + вызов
     use-case + вывод.

4. **Characterization-тесты.**
   - Golden-тесты (blame/change/undo).
   - Unit-тесты use-cases (before-image, event-store).
   - Тесты на повреждённый JSONL (если требуется, P2.16).

5. **Удалить старый путь.**
   - После успешной миграции и тестов — удалить дублированную логику.

## Обратная совместимость

- **Формат истории и semantics** — прежние: JSONL-журнал, before-image,
  event-store; контракты (blame/change/undo) — без изменений.
- **Отдельные контракты истории** (BeforeImageSource / HistoryStore) —
  не меняют физический формат; только описывают его.
- **Characterization-тесты** (blame/change/undo + повреждённый JSONL) —
  обязательные; если миграция меняет поведение — отменена.
- **Ключи, атрибуты, exit-codes** — без изменений.

## Проверки (гейт этапа)

- `cli.py` history-handlers — только разбор + вызов + вывод.
- Use-cases истории проверяются unit-тестами.
- Отдельные контракты истории (before-image, event-store) соблюдаются.
- Golden-тесты не сломаны.
- `cli.py` уменьшился (после этапов 9–12 — сильно).
- Гейты (tests, coverage, validate, linkcheck) проходят.

## Чек-лист завершения

- [x] Use-cases истории в application-layer (blame/change/undo/history/temporal — уже делегировали; добавлены revert_warnings/history_unavailable_error).
- [x] Отдельные контракты истории (BeforeImageSource/HistoryStore разделены — Этап 6).
- [x] cli.py history-handlers тонкие (blame/timeline/revert/gc/adopt/export — разбор + use-case + вывод).
- [x] Unit-тесты истории (test_history.py: error-mapping + revert-warnings).
- [x] Golden-тесты не сломаны. (contract/golden-тесты в full suite проходят — 2189 тестов, 0 провалов.)
- [x] `cli.py` уменьшился. (Этапы 9–12: 4259 → 3837 строк; аддитивные доработки 13–17 — финально 4014 строк, логика в `application/`.)
- [x] Гейты проходят (tests, coverage 100%, validate 0, linkcheck 0).

**Состояние:** реализовано.

## Что не делать

- Не смешивать before-image и event-store — разные семантики.
- Не ломать контракты history (blame/change/undo — машиночитаемые).
