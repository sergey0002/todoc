---
id: glossary:generation
title: Поколение индекса
doc_type: glossary_entry
lang: ru
created: 2026-11-26
updated: 2026-12-09
tags: [glossary, glossary-entry, поколение, индекса]
---

# Поколение индекса

Запись термина: [[term:generation]].

Атомарно публикуемый снимок индекса в `.todoc/index/current/`: коллекции folders, documents, records, relations, diagnostics, mentions. Новое поколение собирается во временной папке и подменяет `current/` целиком; `CURRENT.json` хранит `generation_id`, `config_digest`, `corpus_digest` и хэши коллекций. Старый формат `generations/<id>/` читается только для миграции.

Где в коде: `RegistryStore` в `src/todoc/application/registry.py` (`code:todoc-application-registry::RegistryStore`).

## Связи

- [Конституция](../../todoc/constitution/constitution.md) — нормативные определения и требования.
- [Справка: типы и валидация](../harness/skill/references/types-and-validation.md) — машинный контракт типов.