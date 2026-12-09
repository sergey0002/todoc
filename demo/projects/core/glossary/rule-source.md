---
id: glossary:rule-source
title: "rule_source"
doc_type: glossary_entry
lang: ru
created: 2026-12-09
updated: 2026-12-09
tags: [glossary, glossary-entry, rule-source]
---

# rule_source

Запись термина: [[term:todoc-rule-source]].

Откуда у файла или папки тип: `rule:<id>` (сработало правило), `reserved` (зарезервированное имя), `default` (ничего не сработало), `ambiguous` (равные правила спорят). Видно в `explain-path` и `docs read`.

Где в коде: `resolve_type` в `src/todoc/typing_system/resolver.py` (`code:todoc-typing-system-resolver::resolve_type`).

Другие названия: `rule_source`.

## Связи

- [04. Конфигурация и типы](../../todoc/state/04-config-and-types.md)
