---
id: glossary:diagnostic
title: Диагностика
doc_type: glossary_entry
lang: ru
created: 2026-11-26
updated: 2026-12-09
tags: [glossary, glossary-entry, диагностика]
---

# Диагностика

Запись термина: [[term:diagnostic]].

Найденная проблема: `code`, `severity`, `path`, `location`, `evidence`, `suggested_fixes`. `location` — `{line, column, end_column, is_wikilink}` для текста или `{pointer}` (JSON Pointer) для схем; `evidence` — фрагмент источника, например `[текст](цель)`; исправление — `{kind, replacement, basis, autofixable, requires_review}`. Идентификатор `diag_*` стабилен только внутри одного запуска.

## Связи

- [Конституция](../../todoc/constitution/constitution.md) — нормативные определения и требования.
- [Справка: типы и валидация](../harness/skill/references/types-and-validation.md) — машинный контракт типов.