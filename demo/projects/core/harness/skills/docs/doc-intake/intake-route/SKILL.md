---
id: doc:skill-intake-route
title: "Скил: разложить утверждения по типам"
doc_type: agent_skill
lang: ru
name: intake-route
description: "Узлы route и place-whole флоу doc-intake-one: разложить проверенные утверждения по таблице маршрутизации — дубль дополнить, новое создать по бланку типа через CLI, у каждой строки журнала записать, куда легло. Use when verified claims of an ingested document must land in state, specs, records, ADR, notes, ideas, glossary or user docs."
created: 2026-12-09
updated: 2026-12-09
tags: [skill, agent-skill, docs-intake, routing]
---

# Скил: разложить утверждения по типам

## When to Use

- Узел `route`: проверенные утверждения документа.
- Узел `place-whole`: исследование или карточка конкурента целиком.

## Procedure

1. Для каждой строки «Находок» найди строку [таблицы маршрутизации](references/routing.md) по
   виду и вердикту.
2. **Сначала дубль.** `todoc docs search --query "<суть>" --limit 5`, `todoc records list
   --entity-type <тип> --fields record_id,title --limit 1000`. Есть — дополни существующий документ или запись.
3. **Новое — по бланку типа.** `todoc types prompt <тип> --op create` → `todoc docs new
   --doc-type <тип> …` или `todoc records create …` (предпросмотр, затем `--apply --if-hash`).
   Ручная правка файла — затем `todoc sync --apply <путь>`.
4. Источник в базе и утверждение опровергнуто и описательное — поправь источник; нормативное —
   по ответу узла `q-resolve`.
5. В колонке «куда легло» — путь или `record_id`; для отброшенного — причина («история»,
   «справочник генерируется», «устарело: <доказательство>»).
6. Требование или решение сверь с действующими ADR (`todoc docs list --doc-type adr`) и
   конституцией; противоречие — вопрос `q-contra`, молча не сохраняй.

## Pitfalls

- Не копируй справочники (команды, опции, коды): они генерируются из кода.
- Типа ещё нет (`system_process`, `requirement` v2 и т. п.) — утверждение в `note` с пометкой
  «ждёт типа: <тип>».
- Одно знание — одно место: решение только в `adr`, замер только в `metric`.

## Verification

- `todoc validate --all` без ошибок; у каждой строки «Находок» заполнено «куда легло».
