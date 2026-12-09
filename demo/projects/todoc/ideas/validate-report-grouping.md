---
id: doc:projects/todoc/ideas/validate-report-grouping.md
title: "Идея: группировка и пагинация выдачи validate"
doc_type: idea
lang: ru
created: 2026-12-09
updated: 2026-12-09
status: "captured"
tags: ["idea", "validate", "диагностики", "пагинация"]
---

# Идея: группировка и пагинация выдачи validate

- Тип: `idea`
- Идентификатор: `doc:projects/todoc/ideas/validate-report-grouping.md`
- Статус: идея (не перешла в план)

## Суть

`todoc validate` отдаёт диагностики сплошным списком по датасету. Предлагается группировать
их по коду и файлу и отдавать честные `total` / `shown` / `truncated`, как у списков.

## Проблема

- Аудит реализации MVP (2026-11-24, находка P1-11) отметил: `data.datasets[]` — плоский список
  без `total/shown/truncated`. Повтор 2026-12-09: `todoc validate` → `data.result.datasets[]`
  с полями `dataset_id`, `root`, `documents`, `diagnostic_count` — группировки и пагинации нет.
- На датасете с сотнями ошибок (миграция, импорт) агент получает весь список одним ответом и
  тратит бюджет на повторы одного и того же кода.

## Предложение

1. Сводка `by_code: {code: count}` и `by_path` (топ-N файлов) в `data.result`.
2. Список диагностик — по правилам пагинации списков (`--limit`, `--cursor`, `meta.total`,
   `meta.truncated`, `next_cursor`), как у `docs list`.
3. Коды выхода не меняются: `3` при любой ошибке валидации.

## Открытые вопросы

- Нужен ли режим «только сводка» (`--summary`) для гейта?
- Ломает ли новая форма скрипты, читающие `diagnostics` верхнего уровня, — конверт трогать нельзя.

## Связанные документы

- [Валидация и диагностики](../state/06-validation-and-diagnostics.md)
- Источник: снимок `docs/state/audit-implementation-2026-11-24.md`, находка P1-11
  ([GitHub](https://github.com/sergey0002/todoc/blob/master/docs/state/audit-implementation-2026-11-24.md)).
