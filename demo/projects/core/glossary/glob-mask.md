---
id: glossary:glob-mask
title: "Маска (glob v1)"
doc_type: glossary_entry
lang: ru
created: 2026-12-09
updated: 2026-12-09
tags: [glossary, glossary-entry, glob-mask]
---

# Маска (glob v1)

Запись термина: [[term:todoc-glob-mask]].

Шаблон пути в правилах типов: `*` и `?` не пересекают `/`, `**/` — ноль или более сегментов, ведущий `/` привязывает маску к корню. Внутри `projects/<slug>/` маска без `/` применяется и к пути относительно проекта.

Где в коде: `glob_match` в `src/todoc/typing_system/resolver.py` (`code:todoc-typing-system-resolver::glob_match`).

Другие названия: `glob`, `маска`.

## Связи

- [04. Конфигурация и типы](../../todoc/state/04-config-and-types.md)
