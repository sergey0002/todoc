---
id: doc:projects/todoc/code/application/temporal.md
title: "Модуль todoc.application.temporal"
doc_type: module_doc
lang: ru
created: 2026-12-07
updated: 2026-12-10
diataxis: explanation
audience: ["developer", "agent"]
tags: ["code", "module-doc", "application"]
derived_from: ["projects/todoc/records/code_modules/application-temporal.json#/facts@sha256:c7d5023bb778c13303c0a85d94031aed51a69c45f308d4aa4ba81181a36c8529"]
---

# Модуль `todoc.application.temporal`

## Ответственность

Би-темпоральные факты: время правды (`valid_from/valid_to`) и время знания (`observed_at/superseded_at`).

Файл `src/todoc/application/temporal.py` (строк кода: 244), слой `application`.

## Устройство

Публичные символы (первая строка докстроки):

- `InvalidInstant` (класс) — Значение не разбирается как дата или момент ISO-8601.
- `normalize_instant` — Приводит дату/момент к сравниваемой строке.
- `interval_defect` — Дефект интервала: ``(код, сообщение, виновное поле)`` либо ``None``.
- `is_valid_at` — Был ли факт правдой в момент ``as_of`` (время правды).
- `is_superseded` — Закрыт ли факт к моменту ``as_of`` (время знания).
- `visible_at` — Виден ли факт в выборке «на момент ``as_of``».
- `temporal_of` — Темпоральные поля объекта (записи или отношения).
- `records_as_of` — Записи, видимые на момент ``as_of``.
- `relations_as_of` — Рёбра графа, видимые на момент ``as_of``.
- `timeline` — Единая лента: события журнала (время знания) + интервалы фактов (время правды).

Импортирует модули todoc: [`todoc.composition`](../../code/root/composition.md).

## Инварианты

- Оба интервала необязательны и обратно совместимы.
- Даты и моменты ISO-8601 нормализуются в сравнимые строки.

## Подводные камни

- Неразбираемая дата — `temporal.invalid_instant`.

Коды отказа, которые испускает модуль (причина и исправление — в записях диагностик):

[`temporal.invalid_instant`](../../records/diagnostics/temporal-invalid-instant.json).

## Связи

- Запись: [`code_module:todoc-application-temporal`](../../records/code_modules/application-temporal.json) — факты генератора (`facts`), от них зависит этот текст через `derived_from`.
- Возможность: [`capability:todoc-records-relations`](../../records/capabilities/todoc-records-relations.json), спека — [records-relations](../../specs/records-relations/spec.md); [`capability:todoc-history-ops`](../../records/capabilities/todoc-history-ops.json), спека — [history-ops](../../specs/history-ops/spec.md).
- Используется в: [`todoc.application.query`](../../code/application/query.md), [`todoc.application.validator`](../../code/application/validator.md), [`todoc.cli`](../../code/root/cli.md), [`todoc.service`](../../code/root/service.md).
- Тесты: `tests/unit/test_temporal.py`.
- Архитектура: [arc42](../../architecture/arc42.md), [слои и адаптеры](../../architecture/system-architecture.md).
