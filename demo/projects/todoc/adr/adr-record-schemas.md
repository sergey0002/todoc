---
id: doc:projects/todoc/adr/adr-record-schemas.md
title: "Валидация записей по JSON Schema 2020-12"
doc_type: adr
status: accepted
lang: ru
created: 2026-12-07
updated: 2026-12-09
diataxis: explanation
audience: ["developer", "agent"]
tags: ["adr", "architecture", "records", "validation"]
legacy_id: "ADR-0009"
---

# Валидация записей по JSON Schema 2020-12

- Статус: accepted
- Дата: 2026-12-07

## Контекст и проблема

Типизированные JSON-записи нужно проверять по полям, а зависимость `jsonschema` была заявлена, но не использовалась. Запись [`decision:record-schemas`](../records/decisions/record-schemas.json).

## Варианты

1. Проверка обязательных полей кодом: просто; но правила зашиты в Python и не настраиваются пользователем.
2. JSON Schema Draft 2020-12 в папке типа (`.todoc/entity_types/<тип>/schema.json`).

## Решение

Выбран вариант 2: схема — декларативные данные (P3), стандарт понятен людям и инструментам.

## Последствия

- Хорошо: нарушение даёт `record.schema_violation` с JSON Pointer поля.
- Хорошо: тот же механизм проверяет front matter документов (общая схема метаданных).
- Плохо: менять схему типа приходится правкой JSON — отдельной команды правки схем нет.

Обзор архитектуры — [arc42](../architecture/arc42.md).
