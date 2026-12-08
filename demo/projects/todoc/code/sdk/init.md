---
id: doc:projects/todoc/code/sdk/init.md
title: "Модуль todoc.sdk.__init__"
doc_type: module_doc
lang: ru
created: 2026-12-07
updated: 2026-12-07
diataxis: explanation
audience: ["developer", "agent"]
tags: ["code", "module-doc", "sdk"]
derived_from: ["projects/todoc/records/code_modules/sdk-init.json#/facts@sha256:fd5acbb1fc0b351b688cff3deed0e3bcc0db46ab145287356d39bea7214b4ee2"]
---

# Модуль `todoc.sdk.__init__`

## Ответственность

Публичный Python Agent API: реэкспорт `open_session` и типов.

Файл `src/todoc/sdk/__init__.py` (строк кода: 36), слой `sdk`.

## Устройство

Публичных функций и классов нет.

Импортирует модули todoc: [`todoc.sdk.session`](../../code/sdk/session.md), [`todoc.sdk.types`](../../code/sdk/types.md).

## Инварианты

- Импорт SDK не тянет CLI.

## Подводные камни

- Специфичных для модуля подводных камней не выявлено; общие риски — в [arc42](../../architecture/arc42.md).

## Связи

- Запись: [`code_module:todoc-sdk-init`](../../records/code_modules/sdk-init.json) — факты генератора (`facts`), от них зависит этот текст через `derived_from`.
- Используется в: [`todoc.cli`](../../code/root/cli.md).
- Тесты: `tests/unit/test_sdk.py`.
- Архитектура: [arc42](../../architecture/arc42.md), [слои и адаптеры](../../architecture/system-architecture.md).
