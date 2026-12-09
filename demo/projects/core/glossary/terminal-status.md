---
id: glossary:terminal-status
title: "Терминальный статус"
doc_type: glossary_entry
lang: ru
created: 2026-12-09
updated: 2026-12-09
tags: [glossary, glossary-entry, terminal-status]
---

# Терминальный статус

Запись термина: [[term:todoc-terminal-status]].

Статус, закрывающий план, задачу или идею (`done`, `rejected`, `superseded`); ставится только по явной фразе пользователя, записанной в `status_basis`. Исключение — баг-репорт, закрываемый пробой `bug_acceptance --close-fixed`.

Где в коде: `terminal_statuses` в `src/todoc/typing_system/descriptors.py` (`code:todoc-typing-system-descriptors::terminal_statuses`).

Другие названия: `done`, `терминальный`.

## Связи

- [12. Работа агента](../../todoc/state/12-agent-operations.md)
