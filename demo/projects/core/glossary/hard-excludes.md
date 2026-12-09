---
id: glossary:hard-excludes
title: "Жёсткие исключения обхода"
doc_type: glossary_entry
lang: ru
created: 2026-12-09
updated: 2026-12-09
tags: [glossary, glossary-entry, hard-excludes]
---

# Жёсткие исключения обхода

Запись термина: [[term:todoc-hard-excludes]].

Папки, которые обход датасета пропускает всегда, независимо от `.todocignore`: `.todoc`, `.git`, `__pycache__`, `node_modules`, `.obsidian`, `.venv`, `venv`, `tmp_kb_skills_audit`.

Где в коде: `scan_dataset` в `src/todoc/adapters/filesystem/scanner.py` (`code:todoc-adapters-filesystem-scanner::scan_dataset`).

Другие названия: `hard-excludes`, `HARD_EXCLUDE_DIRS`.

## Связи

- [02. Архитектура CLI](../../todoc/state/02-cli-architecture.md)
