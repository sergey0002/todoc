---
id: doc:projects/todoc/archive/refactoring-cli/13-filters-search-ranking-modules.md
title: "Этап 13: P1/P3 — Фильтры, поиск и ранжирование как модули"
doc_type: research_report
lang: ru
created: 2026-12-07
updated: 2026-12-07
repo_source: "docs/refactoring-cli/13-filters-search-ranking-modules.md"
status: "done"
tags: ["imported", "research-report", "refactoring-cli"]
---

# Этап 13: P1/P3 — Фильтры, поиск и ранжирование как модули

**Цель:** сделать фильтры (OR/AND явно) и ранжирование подключаемыми модулями,
а поиск — через единый `Retriever`-порт; без правки кода добавлять/отключать
ранжеры.

**Входные условия:** Этап 10 (вынос логики чтения), Этап 6 (порты).

## Задачи

1. **Унифицировать грамматику фильтров.**
   - `filters.py`: определить operator-tree (AND/OR/NOT) — явный AST.
   - `|`-разделение (`value1|value2`) остаётся (OR **внутри** поля),
     но добавить явный OR **между** условиями (operator-tree).
   - `has_any`/`has_all`/`in`/`eq`/`gte`/`lte`/`exists` — без изменений
     в semantics (characterization).

2. **Сделать ранжирование подключаемым модулем.**
   - `Ranker`-интерфейс: `score(hit, query, ctx) -> float`.
   - Registry ранкеров:
     - `lexical` (базовый — сегодняшний: title ×10 + len(matched));
     - `tag_boost` (теги: exact ×8, partial ×3);
     - `folder_config_boost` (cfg-буст, уже есть как bonus).
   - Composition: ранкеры суммируются.

3. **Внедрить `Retriever`-порт.**
   - `Retriever`: `search(query, filters, ...) -> hits`.
   - Lexical как baseline; ranker-chain подключается через composition root.

4. **Добавить тесты на ранжирование.**
   - Contract-тест: дефолтная конфигурация (lexical) — результат прежний
     (characterization).
   - Тест: включение/выключение ranker-модуля — поведение корректное.
   - Тест: OR/AND явно — результат корректен.

5. **Зафиксировать контракт поиска.**
   - `docs search --query` + `--attr-NAME value` — semantics сохранён.
   - `relations graph` и `docs search` — через единый `Retriever`-порт
     (E5, если согласовано).

## Обратная совместимость

- **Семантика фильтров не меняется.** `|`-OR внутри значения (`a|b`)
  и ops (`eq/in/has_any/has_all/exists/gte/lte`) — прежние.
- **Operator-tree (AND/OR/NOT) — аддитивная грамматика:** новый OR
  между условиями добавляется, прежний `all()`-AND — default.
- **Ranker-registry — opt-in:** дефолтная конфигурация (lexical) —
  прежний результат; новые ранжеры (tag_boost, folder_config) —
  только если явно включены; contract-тест фиксирует baseline.
- **Ключи, атрибуты, exit-codes** — без изменений.

## Проверки (гейт этапа)

- `Ranker`-интерфейс и registry существуют.
- Operator-tree (AND/OR/NOT) — явная грамматика.
- Contract-тест дефолтного ранжирования проходит (поведение прежнее).
- Retriever-порт используется search-командой.
- Гейты (tests, coverage, validate, linkcheck) проходят.

## Чек-лист завершения

- [x] Operator-tree фильтров. (`filters.py`: `Condition`/`And`/`Or`/`Not` AST, `compile_expression`/`matches_expression`, filter-файл с ключом `expression`; прежний `conditions`-список — implicit AND, обратная совместимость сохранена.)
- [x] `Ranker`-интерфейс + registry (lexical, tag_boost, folder_config). (`application/ranker.py`.)
- [x] `Retriever`-порт. (`Retriever` Protocol + `LexicalRetriever` в `application/read.py`; `docs search` и SDK-поиск идут через порт.)
- [x] Contract-тест дефолтного поведения. (`tests/unit/test_operator_tree.py`, `test_ranker.py` — дефолт lexical не меняется.)
- [x] Гейты проходят.

**Состояние:** реализовано.

**Аудит (финальный):** operator-tree добавлен явно — AND/OR/NOT AST, аддитивная грамматика. OR-внутри-поля (`value1|value2`) и ops не changed. Гейты: 2189 тестов, coverage 100%, validate 0, linkcheck 1556/0, render-check ok, mypy SDK 0.

## Что не делать

- Не ломать semantics `--attr`/`--tag` — есть characterizing-тесты.
- Не добавлять ranker без теста на дефолтное поведение (регрессия).
