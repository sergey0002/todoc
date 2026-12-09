---
id: glossary:trusted-workflow
title: "Доверенный процесс"
doc_type: glossary_entry
lang: ru
created: 2026-12-09
updated: 2026-12-09
tags: [glossary, glossary-entry, trusted-workflow]
---

# Доверенный процесс

Запись термина: [[term:todoc-trusted-workflow]].

Установленный навык или процесс, на который тип может сослаться по `workflow_id`; не код и не подсказка из базы. `init` пишет в `dataset.json` ключ `trusted_workflows` с процессом `record-capture-v1`; движок этот ключ пока не читает.

Где в коде: `default_dataset` в `src/todoc/config.py` (`code:todoc-config::default_dataset`).

Другие названия: `trusted workflow`, `trusted_workflows`, `workflow_id`.

## Связи

- [Конституция §15](../../todoc/constitution/constitution.md)
- [17. Скилы и хранилище](../../todoc/state/17-skills-and-vault.md)
