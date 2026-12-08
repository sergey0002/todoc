---
id: doc:projects/todoc/archive/refactoring-cli/09-logic-out-of-cli-admin.md
title: "Этап 9: P1 — Вынос логики администрирования из cli.py"
doc_type: research_report
lang: ru
created: 2026-12-07
updated: 2026-12-07
repo_source: "docs/refactoring-cli/09-logic-out-of-cli-admin.md"
status: "done"
tags: ["imported", "research-report", "refactoring-cli"]
---

# Этап 9: P1 — Вынос логики администрирования из cli.py

**Цель:** перенести логику администрирования (validate, scan, status, doctor,
capabilities, discover) из `cli.py` в слой приложения. `cli.py` остаётся
тонким: разбор аргументов + вызов use-case + вывод ответа.

**Входные условия:** Этап 7 (единый конструктор ответа), Этап 4 (golden-тесты —
защита поведения). Этап 8 (guidance) — желательно.

## Задачи

1. **Определить use-cases администрирования.**
   - Для каждой admin-команды (validate, scan, status, doctor, capabilities,
     discover, index rebuild): определить use-case в `application/admin/`
     (или расширить существующие: validator, staleness, state).
   - Use-case: принимает чистые входные данные → возвращает результат
     (без IO).

2. **Пусти CLI-обработчики только разбирать и выводить.**
   - В `cli.py`: оставить Click-дерево и ввызов use-case.
   - Логику (сканирование, валидацию, диагностика) — в use-case.
   - Не дублировать в use-case и в cli.py.

3. **Написать characterization-тесты для admin-семейства (до или во время
   миграции).**
   - Golden-тесты (Этап 4) — уже есть.
   - Добавить unit-тесты use-cases (без CLI-контекста).

4. **Сверить поведение (characterization).**
   - Провести тесты — ответы, exit-codes не изменились.

5. **Удалить старые пути (после миграции).**
   - После successful миграции и прохождения тестов — удалить дублированную
     логику из cli.py.

## Обратная совместимость

- **Вынос логики — не изменение поведения.** Use-cases воспроизводят
  прежнее поведение admin-команд: ответы, exit-codes, diagnostics — как
  в baseline.
- **Все команды, ключи, aliases** (`docs mv`-style aliases в этом семействе
  и другие) — без изменений.
- **Characterization-тесты (golden)** — обязательные до удаления старого
  пути; если тесты падают — миграция отменена, логика остаётся в cli.py.
- **Семантика:** validate/scan/status/doctor — одни и те же правила;
  вынос только в слой приложения.

## Проверки (гейт этапа)

- `cli.py` admin-handlers — только разбор аргументов + вызов use-case.
- Use-cases проверяются unit-тестами (без CLI-контекста).
- Golden-тесты и exit-codes не изменились.
- `cli.py` уменьшился (честный показатель выноса логики).
- Гейты (tests, coverage 100 %, validate, linkcheck) проходят.

## Чек-лист завершения

- [x] Use-cases admin-логики в application-layer (документ-проекция `project_document`, разбор диапазонов `parse_line_range`/`check_line_start`, containment `resolve_output_within`).
- [x] cli.py admin-handlers тонкие (project_document/parse_line_range/resolve_output_within вынесены).
- [x] Unit-тесты use-cases (test_unified_docs, test_cli_helpers, test_policy).
- [x] Golden-тесты не сломаны. (contract/golden-тесты в full suite проходят — 2189 тестов, 0 провалов.)
- [x] `cli.py` уменьшился (4259 → 4125 строк на момент этапа).
- [x] Гейты проходят (tests, coverage 100%, validate 0, linkcheck 0).

**Состояние:** реализована частица этапа — проекция документов, парсер диапазонов, политика вывода; оставшийся admin-блок перенесён на этапы 10–12.

## Что не делать

- Не выносить логику без characterization-тестов — миграция должна быть
  видимой и проверяемой.
- Не дублировать логику между cli.py и use-case — вынос, а не копия.
