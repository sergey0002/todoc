---
id: doc:projects/todoc/archive/refactoring-cli/10-logic-out-of-cli-read.md
title: "Этап 10: P1 — Вынос логики чтения документов из cli.py"
doc_type: research_report
lang: ru
created: 2026-12-07
updated: 2026-12-07
repo_source: "docs/refactoring-cli/10-logic-out-of-cli-read.md"
status: "done"
tags: ["imported", "research-report", "refactoring-cli"]
---

# Этап 10: P1 — Вынос логики чтения документов из cli.py

**Цель:** перенести логику чтения (docs search, docs read, docs list, docs
walk, explain, relations graph, skills tree) из `cli.py` в слой приложения.

**Входные условия:** Этап 9 (admin — pattern established), Этап 7,
Этап 4 (golden-тесты).

## Задачи

1. **Определить use-cases чтения.**
   - `search_documents`, `read_document`, `list_documents`, `walk_documents`,
     `explain_path`, `relations_graph`, `skills_tree` — в `application/read/`
     (или существующие `search.py`/`documents.py`).
   - Use-case: чистые входные данные → результат (поиск/чтение без IO в
     CLI).

2. **Внедрить Retriever-порт для поиска (F19/§4 discussion).**
   - `Retriever` (или `SearchService`): lexical + будущие ranker/bm25.
   - В этом этапе — lexical как baseline; порты определены.

3. **Пусти CLI-обработчики тонкими.**
   - `docs_search`, `docs_read`, `docs_list` — оставить разбор аргументов,
     ввызов use-case, вывести результат через единый конструктор.

4. **Characterization-тесты.**
   - Golden-тесты (Этап 4) + unit-тесты use-cases (search/read/list).
   - Проверить: budget, cursor, projection, truncated — поведение не изменилось.

5. **Сверить и удалить старый путь.**
   - Подтвердить, что ответы/exit-codes прежние, удалить дублированную
     логику из cli.py.

## Обратная совместимость

- **Поиск и чтение — прежнее поведение.** `Retriever`-порт с lexical
  baseline воспроизводит прежний результат; budget/cursor/projection/
  truncated — одни и те же значения (golden-тесты, Этап 4).
- **Атрибуты (`--attr-NAME`), ключевые опции (`--query`, `--path`,
  `--within`, `--view`), aliases** — без изменений.
- **Exit-codes** — без изменений.
- **Characterization-тесты** обязательны: если ответ search/read/list
  расходится — миграция не завершается.

## Проверки (гейт этапа)

- `cli.py` read-handlers — только разбор + вызов + вывод.
- Use-cases read проверяются unit-тестами.
- `Retriever`-порт определен (lexical как baseline).
- Golden-тесты (budget/cursor/projection/truncated) не сломаны.
- `cli.py` уменьшился.
- Гейты (tests, coverage, validate, linkcheck) проходят.

## Чек-лист завершения

- [x] Use-cases чтения в application-layer (`application/read.py`: tree, explain, links, budget-подгонка, relations-text).
- [x] `Retriever`-порт (Protocol, lexical как baseline).
- [x] cli.py read-handlers тонкие (docs tree/links/search budget, explain-path, relations tree).
- [x] Unit-тесты чтения (`tests/unit/test_read.py`, 24 теста).
- [x] Golden-тесты не сломаны. (contract/golden-тесты в full suite проходят — 2189 тестов, 0 провалов.)
- [x] `cli.py` уменьшился (4125 → 3981 строк).
- [x] Гейты проходят (tests, coverage 100%, validate 0, linkcheck 0).

**Состояние:** реализовано.

## Что не делать

- Не разрушать budget/cursor/projection-contract — это ключевые
  машиночитаемые поля.
- Не править поиск без characterization-тестов.
