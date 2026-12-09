---
id: glossary:derived-artifact
title: "Производный документ"
doc_type: glossary_entry
lang: ru
created: 2026-12-09
updated: 2026-12-09
tags: [glossary, glossary-entry, derived-artifact]
---

# Производный документ

Запись термина: [[term:todoc-derived-artifact]].

Документ, собранный из источника и держащий в шапке `derived_from` с хэшем фрагмента источника (например, витрина `docs flow render --write`); при изменении источника `stale` показывает его устаревшим. Выгрузки `interop export` в базе не хранятся.

Где в коде: `check_owner` в `src/todoc/application/staleness.py` (`code:todoc-application-staleness::check_owner`).

Другие названия: `derived-артефакт`, `derived_from`.

## Связи

- [09. Хранение и индекс](../../todoc/state/09-storage-and-index.md)
