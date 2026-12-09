---
id: glossary:cas
title: "CAS (проверка хэша перед записью)"
doc_type: glossary_entry
lang: ru
created: 2026-12-09
updated: 2026-12-09
tags: [glossary, glossary-entry, cas]
---

# CAS (проверка хэша перед записью)

Запись термина: [[term:todoc-cas]].

Запись применяется, только если хэш плана или цели совпал с показанным в предпросмотре (`--apply --if-hash <hash>`); иначе `write.hash_mismatch` и ничего не меняется.

Где в коде: `WritePlan` в `src/todoc/domain/models.py` (`code:todoc-domain-models::WritePlan`).

Другие названия: `CAS`, `--if-hash`, `expected_hash`.

## Связи

- [12. Работа агента](../../todoc/state/12-agent-operations.md)
