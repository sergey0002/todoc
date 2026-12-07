---
id: "doc:projects/todoc/archive/ideas/interop-exports.md"
title: "Идея: интероп-экспорты — DMN, ASL, Rasa"
doc_type: idea
lang: ru
created: 2026-11-26
updated: 2026-12-07
status: done
status_basis: "Подтверждено пользователем до введения поля status_basis (2026-12-03); основание — в истории PR и сессий"
tags: [ideas, idea, интероп, экспорт, dmn, asl, rasa]
---

# Идея: интероп-экспорты — DMN, ASL, Rasa

- Тип: `idea`
- Создан: 2026-11-26
- Идентификатор: `doc:projects/todoc/archive/ideas/interop-exports.md`
- Статус: captured (fm)
- Реализация: выполнена (2026-11-26) — план [интероп-экспорты](../plan/interop-exports-dmn-asl-rasa.md)
  исполнен (Задачи 1–2, DoD 3/3) и закрыт (`done`): конвертеры DMN 1.3 / ASL / Rasa NLU,
  `todoc interop export`, 5 витрин демо в `exports/`; вне скоупа (§2): импорт, runtime, чужие датасеты.

## Суть

Единый интероп-слой: экспорт витрин демо-датасета во внешние исполняемые форматы — DMN (таблицы решений правил), ASL (Amazon States Language, дерево флоу), Rasa NLU (термины глоссария как интенты).

## Проблема

Витрины живут только внутри KB (md + mermaid): внешние системы (Camunda, Step Functions, чат-боты) не могут потребить таблицу решений или дерево флоу без ручной перерисовки; формат-контракты дрейфуют, витрина и внешняя копия расходятся.

## Предложение

Три чистых конвертера над существующими записями: flow/tree → ASL, rule (examples + таблица решений) → DMN 1.3, term → Rasa NLU YML. Экспорт — derived-артефакт с fm derived_from на записи (дрейф ловит stale); без новых зависимостей (шаблоны строк); validate = 0 до и после экспорта.

## Открытые вопросы

- Формат якоря derived_from экспорта: файл или запись?
- Куда складывать экспорты: `exports/` или `derived/`?

## Связь с выпуском единого CLI

Сохранены ASL, DMN и Rasa, ссылки на исходники и защита производных файлов. Для записи предусмотрен явный apply.
[Сводка выпуска единого CLI](../../reports/unified-cli-release.md).
