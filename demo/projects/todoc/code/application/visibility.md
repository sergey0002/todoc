---
id: doc:projects/todoc/code/application/visibility.md
title: "Модуль todoc.application.visibility"
doc_type: module_doc
lang: ru
created: 2026-12-07
updated: 2026-12-07
diataxis: explanation
audience: ["developer", "agent"]
tags: ["code", "module-doc", "application"]
derived_from: ["projects/todoc/records/code_modules/application-visibility.json#/facts@sha256:d19338ceb2b1179fa5cccf3a729d045041f22ae034fe0e32968826384b657bf0"]
---

# Модуль `todoc.application.visibility`

## Ответственность

Выключенные элементы в выборках: мьют `!`, `enabled: false` папки, профиль, поле-переключатель записи.

Файл `src/todoc/application/visibility.py` (строк кода: 81), слой `application`.

## Устройство

Публичные символы (первая строка докстроки):

- `disabled_mode` — Mode of the two selection flags (the caller rejects both together).
- `disabled_reason_for_path` — ``mute``, ``folder``, ``profile`` or ``None`` for a DATA_ROOT-relative path.
- `disabled_reason_for_record` — Path marks first, then ``field`` when the type's ``toggle_field`` is ``false``.
- `disabled_folders` — Folders whose passport says ``"enabled": false``.
- `select` — Items kept by ``mode`` and the number ``hide`` left out.

Модулей todoc не импортирует.

## Инварианты

- Модуль чистый: вызывающие собирают признаки, он отвечает «выключено и почему».
- Выборки по умолчанию скрывают выключенное; прямое чтение не фильтрует, а сообщает признак.

## Подводные камни

- Специфичных для модуля подводных камней не выявлено; общие риски — в [arc42](../../architecture/arc42.md).

## Связи

- Запись: [`code_module:todoc-application-visibility`](../../records/code_modules/application-visibility.json) — факты генератора (`facts`), от них зависит этот текст через `derived_from`.
- Используется в: [`todoc.application.documents`](../../code/application/documents.md), [`todoc.application.search`](../../code/application/search.md), [`todoc.cli`](../../code/root/cli.md).
- Тесты: `tests/unit/test_visibility.py`.
- Архитектура: [arc42](../../architecture/arc42.md), [слои и адаптеры](../../architecture/system-architecture.md).
