---
id: doc:projects/todoc/notes/deprecation-window-open.md
title: "Окно миграции устаревших опций CLI не определено"
doc_type: note
lang: ru
created: 2026-12-09
updated: 2026-12-09
claim: "Устаревшие синонимы опций CLI снимаются после окна миграции (например, 2 релиза)"
source: "docs/refactoring-cli/16-cruft-and-removal.md@1a2d5bc#8. Вопросы; docs/refactoring-cli/README.md@1a2d5bc#Политика удаления legacy-остатков"
verify_by: "ADR или запись реестра возможностей с полями since/removal у каждого синонима; todoc docs move --help"
scope: "cli"
tags: ["notes", "note", "cli", "deprecation", "синонимы"]
status: "open"
---

# Окно миграции устаревших опций CLI не определено

- Тип: `note`
- Создан: 2026-12-09
- Идентификатор: `doc:projects/todoc/notes/deprecation-window-open.md`

## Утверждение

План рефакторинга CLI обещал: устаревшая форма живёт «окно миграции» (пример — 2 релиза), затем
снимается с диагностикой. Решение о синонимах — [adr-deprecated-synonyms](../adr/adr-deprecated-synonyms.md).

## Почему не подтверждено

- Длина окна не записана ни в ADR, ни в коде; вопрос остался в §8 этапа 16 «после квиза».
- Синонимы `--type`, `--if-plan-hash`, `--expected-hash` работают с пометкой `DEPRECATED`
  (`todoc docs move --help`). Политика README плана рефакторинга требовала у каждого устаревшего
  элемента метаданные `deprecated, since, removal` в реестре возможностей — в
  `output/capabilities.py` полей `since` и `removal` нет (поиск по модулю — 0).

## Как проверить

Решение владельца о длине окна (в релизах или датах) → дополнить [[adr-deprecated-synonyms]] и реестр возможностей
полями `since`/`removal`; исход заметки — `promoted` со ссылкой.

## Итог

Открыта (2026-12-09).
