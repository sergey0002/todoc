---
id: "doc:projects/todoc/reports/unified-cli-release.md"
title: "Единый CLI: выпуск и результаты приёмки"
doc_type: task_report
lang: ru
created: 2026-11-28
updated: 2026-12-17
tags: [reports, task-report, cli, release]
---

# Единый CLI: выпуск и результаты приёмки

- Тип: `task_report`
- Создан: 2026-11-28
- Идентификатор: `doc:projects/todoc/notes/unified-cli-release.md`

## Задача

Выпуск единого CLI (2026-11-28): что вошло в выпуск — конверт v2, обзор и поиск по метаданным, проекции, проверяемые планы записи и слой хранения, — как он принят и какие соседние работы в него не вошли.

## Зачем

Один контракт вывода для всех команд: агент читает `data.meta` / `data.result` / `diagnostics` / `next_actions` одинаково, без разбора каждой команды отдельно, и тратит меньше токенов на обзор корпуса (BUG‑022).

## Что изменилось

- Конверт v2 с `data.meta`, `data.result`, `diagnostics`, `next_actions` и `guidance`. Виды `flat`, `tree` и `graph` зависят от команды. Форматы `json`, `table` и `markdown` выбираются независимо.
- Обзор и поиск по типу и общим метаданным. Markdown и JSON-документы используют одну схему в `.todoc/document-metadata.schema.json`. Текстовый `--budget` считает символы Unicode.
- Проекции и курсоры, проверяемые планы записи и чтение без публикации производных данных.
- `IndexRead`/`IndexWrite`, `ParseCache` и `HistoryStore`. Индекс читает нужные коллекции. JSON/JSONL и in-memory реализации проверены в четырёх комбинациях.

## Как проверялось

Слияние `2c0085a`. 1699 тестов прошли со 100% покрытия строк и ветвей.
Все 30 критериев бенчмарка прошли. Строгая проверка демо дала 509 документов
и 0 диагностик. Для BUG‑022 обзор 20 идей занял 3654 байта и 1077 токенов
`o200k_base`. Путь PowerShell → WSL проверен.

- [Исходная идея](../archive/ideas/unified-cli-output.md)
- [BUG‑022 и доказательства](../bugs/archive/bug-no-type-overview-query.md)
- [Справочник CLI](../state/03-cli-reference.md)
- [Закрытый план в истории Git](https://github.com/sergey0002/todoc/blob/2c0085a0440f06148e9edc574e274c686e5b0259/demo/plan/unified-cli-output-implementation.md)

## Риски и уроки

Соседние работы в выпуск не вошли и сохраняют собственные условия приёмки:

- [Подсказки](../archive/ideas/cli-model-guidance-and-hint-catalog.md): русский каталог
  и автоматический режим ошибок работают. Переключение профилей остаётся в идее.
- [Логирование действий](../archive/ideas/action-logging.md): в выпуск не входит и
  отложено до отдельного плана; идея сохраняет статус `captured` и собственные
  критерии приёмки.
- [Драйвер SQLite](../ideas/sqlite-storage-drivers.md): порты готовы. SQLite и FTS
  остаются отдельной реализацией.
- [Граф тегов](../archive/ideas/unified-tags-and-tag-graph.md): отбор по тегам работает.
  Каталог и граф тегов остаются открытыми.
- [Волновое планирование](../archive/ideas/wave-planning-cli-helpers.md),
  [агентные флоу](../archive/ideas/agent-flows.md), [жизненный цикл разработки](../archive/ideas/dev-lifecycle-flow.md),
  [мультипроектность](../archive/ideas/multi-project-workspace.md) и [отключаемые правила](../archive/ideas/toggleable-rules.md)
  используют общий контракт CLI и сохраняют собственные условия приёмки.
