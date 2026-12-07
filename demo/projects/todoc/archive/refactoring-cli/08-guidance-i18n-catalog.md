---
id: doc:projects/todoc/archive/refactoring-cli/08-guidance-i18n-catalog.md
title: "Этап 8: P15 — Стандартные поля и i18n-подсказки (guidance)"
doc_type: research_report
lang: ru
created: 2026-12-07
updated: 2026-12-07
repo_source: "docs/refactoring-cli/08-guidance-i18n-catalog.md"
status: "done"
tags: ["imported", "research-report", "refactoring-cli"]
---

# Этап 8: P15 — Стандартные поля и i18n-подсказки (guidance)

**Цель:** реализовать P15 конституции: стандартное поле `guidance`
в **любом** выводе (всех форматов, успешных и ошибочных ответов) и
declarative i18n-каталог подсказок, не вменяя кода в Python.

**Входные условия:** Этап 7 (единый конструктор ответа).

## Задачи

1. **Определить, что такое `code` и что такое текст.**
   - В коде эмитировать только **стабильный machine-code** ситуации.
   - Текст подсказок, списки skills/docs — в каталоге, не в коде.

2. **Создать `src/todoc/resources/guidance/<profile>.json`.**
   - Профили: `ru` / `en`; `compact` / `guided`.
   - Состав: `code → {message, skills[], docs[], next_actions[]}`.
   - Declarative JSON (не код). Tabular export/import (CSV) — MAY.

3. **Сделать `guidance` обязательным во всех ответах.**
   - При `ok: true` — минимальный (compact).
   - При `ok: false`/warning — развёрнутый (guided), по кодам ситуаций.
   - Все три формата (`json`, `table`, `markdown`) — `guidance` присутствует.

4. **Заменить гибриды текстом в коде.**
   - Если в cli.py/application есть ручные сообщения-подсказки —
     перенести в каталог.

5. **Добавить автотест самодокументации.**
   - Тест: `guidance` присутствует в всех типах ответов (ошибочные +
     неошибочные).
   - Тест: все `code`, которые code может эмитировать, есть в каталоге.
   - Тест: ссылки на skills/docs — валидны (linkcheck-style).

6. **Добавить проверку каталога.**
   - Если code не найден в каталоге — тесть падает (not silent).

## Обратная совместимость

- **`guidance` — аддитивное поле.** Existing поля envelope
  (`schema_version`, `ok`, `data`, `diagnostics`, `next_actions`) — без
  изменений; добавляется только `guidance`.
- **Формат `--output json/table/markdown`** — не меняется; `guidance`
  присутствует во всех трёх, но машинно-читаемое ядро ответа прежнее.
- **Exit-codes, ключи, атрибуты** — без изменений.
- Профили ru/en — опциональные; default (ru/compact) соответствует
  прежнему поведению, но не засоряет контекст.

## Проверки (гейт этапа)

- Каталог `resources/guidance/<profile>.json` существует.
- `guidance` в every ответ (golden-тесты обновлён с учётом поля).
- Автотест самодокументации проходит (presence + coverage + links).
- Профили (ru/en, compact/guided) работают.
- Гейты (tests, coverage, validate, linkcheck) проходят.

## Чек-лист завершения

- [x] Каталог подсказок (profiles).
- [x] `guidance` обязательное в ответах.
- [x] Профили ru/en, compact/guided.
- [x] Гибридные текст в коде убраны в каталог.
- [x] Автотест самодокументации.
- [x] Гейты проходят.

**Состояние:** реализовано в repo — каталог guidance (data/guidance/ru.json), guidance_for() в output/guidance.py.

## Что не делать

- Не вписывать текст подсказок в Python — это противоречит P15 и
  поддержке (перевод, изменение формулировки без правки кода).
- Не оставлять `guidance` опциональным — P15 требует во всех ответах.
