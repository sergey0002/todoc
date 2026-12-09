---
id: glossary:agent-state
title: "Стейт агента"
doc_type: glossary_entry
lang: ru
created: 2026-12-09
updated: 2026-12-09
tags: [glossary, glossary-entry, agent-state]
---

# Стейт агента

Запись термина: [[term:todoc-agent-state]].

Файл `.todoc/state.json` вне данных: переменные сессии агента, в том числе проект-фокус `context.current_project`; меняется `state set` и `project use`.

Где в коде: `load_state` в `src/todoc/application/state.py` (`code:todoc-application-state::load_state`).

Другие названия: `state.json`.

## Связи

- [18. Стейт агента и контекст](../../todoc/state/18-agent-state-and-context.md)
