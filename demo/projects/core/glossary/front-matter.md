---
id: glossary:front-matter
title: "Front matter"
doc_type: glossary_entry
lang: ru
created: 2026-12-09
updated: 2026-12-09
tags: [glossary, glossary-entry, front-matter]
---

# Front matter

Запись термина: [[term:todoc-front-matter]].

Блок метаданных между `---` в начале Markdown: подмножество YAML (`key: value`, булевы, числа, инлайновые списки). Задаёт `id`, `title`, `doc_type`, `status` и поля типа.

Где в коде: `parse_markdown` в `src/todoc/adapters/formats/markdown.py` (`code:todoc-adapters-formats-markdown::parse_markdown`).

Другие названия: `front matter`, `шапка`, `фронтматтер`.

## Связи

- [05. Форматы источников](../../todoc/state/05-formats.md)
