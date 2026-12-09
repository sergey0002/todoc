---
id: glossary:entry-skill
title: "Входной скил"
doc_type: glossary_entry
lang: ru
created: 2026-12-09
updated: 2026-12-09
tags: [glossary, glossary-entry, entry-skill]
---

# Входной скил

Запись термина: [[term:todoc-entry-skill]].

Скил `todoc` с путём к базе, который `skills attach` ставит в каталог скилов агентской платформы (например, `.claude/skills/todoc/`); остальные скилы агент находит через `skills tree`.

Где в коде: `plan_attach` в `src/todoc/application/skills.py` (`code:todoc-application-skills::plan_attach`).

Другие названия: `диспетчер-скил`, `skills attach`.

## Связи

- [17. Скилы и хранилище](../../todoc/state/17-skills-and-vault.md)
