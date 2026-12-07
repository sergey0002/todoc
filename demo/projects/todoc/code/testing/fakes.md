---
id: doc:projects/todoc/code/testing/fakes.md
title: "Модуль todoc.testing.fakes"
doc_type: module_doc
lang: ru
created: 2026-12-07
updated: 2026-12-07
diataxis: explanation
audience: ["developer", "agent"]
tags: ["code", "module-doc", "testing"]
derived_from: ["projects/todoc/records/code_modules/testing-fakes.json#/facts@sha256:e19d2160dae2c9116ba26be6d9d4bbe8b8bf69ff3293451ead5ffeec7149c950"]
---

# Модуль `todoc.testing.fakes`

## Ответственность

Фейки портов хранилища в памяти: `FakeIndexStore`, `FakeParseCache`, `FakeHistoryStore`.

Файл `src/todoc/testing/fakes.py` (строк кода: 169), слой `testing`.

## Устройство

Публичные символы (первая строка докстроки):

- `FakeIndexStore` (класс) — In-memory ``IndexStore``.
- `FakeParseCache` (класс) — In-memory ``ParseCache``.
- `FakeHistoryStore` (класс) — In-memory ``HistoryStore``.

Импортирует модули todoc: [`todoc.application.storage`](../../code/application/storage.md).

## Инварианты

- Контракт тот же, что у файловых адаптеров; контрактные тесты прогоняют обе реализации.

## Подводные камни

- Специфичных для модуля подводных камней не выявлено; общие риски — в [arc42](../../architecture/arc42.md).

## Связи

- Запись: [`code_module:todoc-testing-fakes`](../../records/code_modules/testing-fakes.json) — факты генератора (`facts`), от них зависит этот текст через `derived_from`.
- Тесты: `tests/unit/test_storage_fakes.py`.
- Архитектура: [arc42](../../architecture/arc42.md), [слои и адаптеры](../../architecture/system-architecture.md).
