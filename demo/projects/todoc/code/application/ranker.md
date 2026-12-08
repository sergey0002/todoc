---
id: doc:projects/todoc/code/application/ranker.md
title: "Модуль todoc.application.ranker"
doc_type: module_doc
lang: ru
created: 2026-12-07
updated: 2026-12-07
diataxis: explanation
audience: ["developer", "agent"]
tags: ["code", "module-doc", "application"]
derived_from: ["projects/todoc/records/code_modules/application-ranker.json#/facts@sha256:8dd9eb05c56744178889d8956706b4b54cb733c069cf20d089f2ce5f556d9e0b"]
---

# Модуль `todoc.application.ranker`

## Ответственность

Компонуемое ранжирование документов: лексическая база и аддитивные бусты тегов и конфигов папок.

Файл `src/todoc/application/ranker.py` (строк кода: 92), слой `application`.

## Устройство

Публичные символы (первая строка докстроки):

- `RankingContext` (класс) — Everything a ranker needs to score one candidate document.
- `Ranker` (класс) — A single additive ranking contribution.
- `LexicalRanker` (класс) — Baseline lexical score: title hits × 10 + number of matched terms.
- `TagBoostRanker` (класс) — Tag boost: exact tag × 8, kebab-part match × 3 (additive).
- `FolderConfigBoostRanker` (класс) — Folder-config boost: +2 per matching ancestor config token.
- `RankerRegistry` (класс) — Ordered, composable chain of rankers.

Модулей todoc не импортирует.

## Инварианты

- Базовый счёт: попадания в заголовок × 10 + число совпавших терминов.
- Цепочка по умолчанию воспроизводит историческое ранжирование точно.

## Подводные камни

- Специфичных для модуля подводных камней не выявлено; общие риски — в [arc42](../../architecture/arc42.md).

## Связи

- Запись: [`code_module:todoc-application-ranker`](../../records/code_modules/application-ranker.json) — факты генератора (`facts`), от них зависит этот текст через `derived_from`.
- Возможность: [`capability:todoc-search-read`](../../records/capabilities/todoc-search-read.json), спека — [search-read](../../specs/search-read/spec.md).
- Используется в: [`todoc.application.search`](../../code/application/search.md).
- Тесты: `tests/unit/test_ranker.py`.
- Архитектура: [arc42](../../architecture/arc42.md), [слои и адаптеры](../../architecture/system-architecture.md).
