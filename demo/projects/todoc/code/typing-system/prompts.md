---
id: doc:projects/todoc/code/typing-system/prompts.md
title: "Модуль todoc.typing_system.prompts"
doc_type: module_doc
lang: ru
created: 2026-12-07
updated: 2026-12-10
diataxis: explanation
audience: ["developer", "agent"]
tags: ["code", "module-doc", "typing-system"]
derived_from: ["projects/todoc/records/code_modules/typing-system-prompts.json#/facts@sha256:cb84d2928549380822ec2aeb5d35797b71b66d78ab9772218ddfb9bcbbccd7cb"]
---

# Модуль `todoc.typing_system.prompts`

## Ответственность

Стартовые шаблоны и CRUD-промпты типа (`prompts/read|create|edit|delete.md`).

Файл `src/todoc/typing_system/prompts.py` (строк кода: 312), слой `typing_system`.

## Устройство

Публичные символы (первая строка докстроки):

- `read_prompt` — `prompts/read.md` — how to read one item of this type.
- `create_prompt` — `prompts/create.md` — how to create one item of this type.
- `edit_prompt` — `prompts/edit.md` — how to change one item directly and finalize with `todoc sync`.
- `delete_prompt` — `prompts/delete.md` — how to retire one item without breaking references.
- `build_prompts` — All four CRUD prompt texts for one type, keyed by operation.
- `build_template` — Starter file for a type: required sections present, fill-in notes inline.

Импортирует модули todoc: [`todoc.typing_system.descriptors`](../../code/typing-system/descriptors.md).

## Инварианты

- Тип несёт свою инструкцию рядом с `type.json`; тексты собираются из дескриптора: описание, обязательные разделы, шаблон.

## Подводные камни

- Специфичных для модуля подводных камней не выявлено; общие риски — в [arc42](../../architecture/arc42.md).

## Связи

- Запись: [`code_module:todoc-typing-system-prompts`](../../records/code_modules/typing-system-prompts.json) — факты генератора (`facts`), от них зависит этот текст через `derived_from`.
- Возможность: [`capability:todoc-types-config`](../../records/capabilities/todoc-types-config.json), спека — [types-config](../../specs/types-config/spec.md); [`capability:todoc-type-guidance`](../../records/capabilities/todoc-type-guidance.json), спека — [type-guidance](../../specs/type-guidance/spec.md).
- Используется в: [`todoc.config`](../../code/root/config.md).
- Тесты: `tests/unit/test_type_assets.py`.
- Архитектура: [arc42](../../architecture/arc42.md), [слои и адаптеры](../../architecture/system-architecture.md).
