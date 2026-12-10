---
id: doc:projects/todoc/adr/adr-strict-json.md
title: "Строгий JSON"
doc_type: adr
status: accepted
lang: ru
created: 2026-12-07
updated: 2026-12-09
diataxis: explanation
audience: ["developer", "agent"]
tags: ["adr", "architecture", "formats", "validation"]
legacy_id: "ADR-0010"
---

# Строгий JSON

- Статус: accepted
- Дата: 2026-12-07

## Контекст и проблема

Глубоко вложенный JSON ронял процесс `RecursionError`, а дубли ключей молча теряли данные (P0 аудита). Запись [`decision:strict-json`](../records/decisions/strict-json.json).

## Варианты

1. Стандартный `json.loads`: совместимо; но последний дубль ключа побеждает молча, `NaN`/`Infinity` проходят, глубина ограничена стеком.
2. Строгий разбор: дубли ключей, `NaN`/`Infinity` и превышение глубины — ошибки; глубина считается итеративно.

## Решение

Выбран вариант 2: потеря данных и падение процесса недопустимы для источника истины.

## Последствия

- Хорошо: ошибка с координатами вместо молчаливой потери.
- Плохо: часть «живого» JSON из внешних инструментов придётся чинить перед индексацией.

Обзор архитектуры — [arc42](../architecture/arc42.md).
