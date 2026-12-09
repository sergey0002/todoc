---
id: glossary:containment
title: "Проверка области (containment)"
doc_type: glossary_entry
lang: ru
created: 2026-12-09
updated: 2026-12-09
tags: [glossary, glossary-entry, containment]
---

# Проверка области (containment)

Запись термина: [[term:todoc-containment]].

Проверка, что путь файловой операции лежит внутри DATA_ROOT (или явно разрешённой внешней цели); выход за пределы отклоняется до записи.

Где в коде: `assert_within_root` в `src/todoc/application/policy.py` (`code:todoc-application-policy::assert_within_root`).

Другие названия: `containment`, `within_root`.

## Связи

- [11. Известные проблемы](../../todoc/state/11-known-issues.md)
