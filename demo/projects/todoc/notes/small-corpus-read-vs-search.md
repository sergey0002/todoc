---
id: doc:projects/todoc/notes/small-corpus-read-vs-search.md
title: "Для маленького корпуса одно чтение дешевле циклов поиска"
doc_type: note
lang: ru
created: 2026-12-07
updated: 2026-12-07
claim: "На корпусе из нескольких документов одно чтение документа целиком тратит меньше токенов, чем цикл docs search + docs read по разделам."
source: "projects/todoc/references/token-economy.md#Правила чтения"
verify_by: "Замер токенов o200k_base на копии демо: docs read целиком против docs search --limit 3 + docs read --section для корпусов из 3, 10 и 50 документов."
scope: "capability:todoc-search-read"
tags: ["notes", "note", "token-economy", "search"]
status: "open"
---

# Для маленького корпуса одно чтение дешевле циклов поиска

- Тип: `note`
- Создан: 2026-12-07
- Идентификатор: `doc:projects/todoc/notes/small-corpus-read-vs-search.md`

> Одна заметка = одно непроверенное утверждение. Front matter: `claim` (утверждение одной
> фразой), `source` (откуда взято), `verify_by` (чем проверить); по желанию `scope`
> (capability / команда / модуль) и `found_in` (где встречается сейчас). Статус
> `open` → `verified` | `refuted` | `promoted`; исход требует `status_basis` и
> `evidence` (или `promoted_to` для `promoted`).

## Утверждение

[Дисциплина token economy → «Правила чтения»](../references/token-economy.md#правила-чтения):
«Retrieval не всегда экономит: для маленького корпуса одно чтение дешевле нескольких циклов поиска».

## Почему не подтверждено

Замера нет. Критерии бенчмарка K17–K21 (`bench/criteria.md`, «Ограниченное чтение») проверяют
`--budget` и `--limit`, но не сравнивают «чтение целиком» с «поиском + чтением раздела», а порог
«маленького корпуса» в источнике не назван.

## Как проверить

1. На копии демо собрать три корпуса: 3, 10 и 50 документов одного проекта.
2. Для одного вопроса на корпус посчитать токены `o200k_base` полного ответа CLI:
   - `todoc docs read --id doc:<путь>` (документ целиком);
   - `todoc docs search --query "<вопрос>" --limit 3` + `todoc docs read --id … --section "<раздел>"`.
3. Утверждение подтверждено, если на малом корпусе первый путь дешевле, а порог перелома
   найден; итог — в `evidence`, порог — в «Правила чтения» справочника.

## Итог

Не проверено.
