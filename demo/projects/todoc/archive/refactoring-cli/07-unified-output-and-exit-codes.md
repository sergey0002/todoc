---
id: doc:projects/todoc/archive/refactoring-cli/07-unified-output-and-exit-codes.md
title: "Этап 7: P1/P2 — Единый выход: конструктор ответа и таблица exit-codes"
doc_type: research_report
lang: ru
created: 2026-12-07
updated: 2026-12-07
repo_source: "docs/refactoring-cli/07-unified-output-and-exit-codes.md"
status: "done"
tags: ["imported", "research-report", "refactoring-cli"]
---

# Этап 7: P1/P2 — Единый выход: конструктор ответа и таблица exit-codes

**Цель:** чтобы все команды отвечали **одним конструктором** envelope
и одним набором exit-codes, с явной таблицей «причина → код выхода»;
не было heterogeneous envelopes и расходится exit-codes.

**Входные условия:** Этап 4 (golden-тесты), Этап 6 (порты, если нужно).

## Задачи

1. **Создать единый конструктор ответа.**
   - Единая функция `emit_result(meta, data, diagnostics, next_actions,
     guidance, schema_version, ok)` (или `Envelope` + `emit` —
     расширить, не дублировать).
   - Все команды вызывают единый конструктор — не писать envelope
     руками в каждом handler.

2. **Определить таблицу «причина → exit-code».**
   - В `src/todoc/errors.py`: явная таблица error-code → exit-code
     (0–6, как в AGENTS.md/errors.py).
   - Для каждой команды: успешный и ошибочные случаи соответствуют таблице.

3. **Пусти все команды использовать единый конструктор.**
   - Заменить ручные `emit(Envelope(...))` в cli.py — оставить только
     конструктор + настройку.
   - Не нарушать контракт (golden-тесты должны проходить без изменений).

4. **Добавить тесты на exit-codes.**
   - Table-test: каждая команда + scenario → ожидаемый exit-code.
   - Тесты ошибок: unknown-root, bad-args, permission — exit-code
     соответствует таблице.

5. **Зафиксировать контракт envelope.**
   - `{schema_version, ok, data, diagnostics, next_actions, guidance}`
   - `guidance` — для этого этапа остаётся опциональным; в Этап 8
     становится обязательным (P15).

## Обратная совместимость

- **Envelope-структура не меняется.** Единый конструктор — то же, что и
  прежний `emit(Envelope(...))`; golden-тесты (Этап 4) должны проходить
  без изменений snapshot.
- **Exit-codes 0–6** — без изменений; таблица «причина → exit-code»
  описывает прежние коды, а не меняет их.
- **Ответы, параметры, атрибуты** — без изменений.

## Проверки (гейт этапа)

- Единый конструктор ответа (не дублирован в handlers).
- Таблица «причина → exit-code» существует и соблюдается.
- Exit-code тесты проходят.
- Golden-тесты (Этап 4) проходят без изменений snapshot.
- Гейты (tests, coverage, validate, linkcheck) проходят.

## Чек-лист завершения

- [x] Единый конструктор ответа.
- [x] Таблица exit-codes.
- [x] Exit-code tests.
- [x] Все команды через единый конструктор.
- [x] Golden-тесты не сломаны.
- [x] Гейты проходят.

**Состояние:** реализовано в repo — единый конструктор envelope (output/envelope.py), таблица exit-codes (errors.py).

## Что не делать

- Не дублировать envelope-конструкцию в handlers (это причина
  heterogeneity).
- Не нарушать exit-code contract — скрипты/агенты читают exit-code.
