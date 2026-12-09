---
id: glossary:re-anchor
title: "Перепривязка якоря"
doc_type: glossary_entry
lang: ru
created: 2026-12-09
updated: 2026-12-09
tags: [glossary, glossary-entry, re-anchor]
---

# Перепривязка якоря

Запись термина: [[term:todoc-re-anchor]].

Обновление хэша в якоре `derived_from` на текущее содержимое источника после сверки текста: `stale --reanchor <путь>` (предпросмотр → `--apply --if-hash`).

Где в коде: `plan_reanchor` в `src/todoc/application/staleness.py` (`code:todoc-application-staleness::plan_reanchor`).

Другие названия: `re-anchor`, `reanchor`.

## Связи

- [09. Хранение и индекс](../../todoc/state/09-storage-and-index.md)
