---
id: "doc:projects/core/harness/skills/process/agent-flow-author/SKILL.md"
title: "Скил: авторинг агентного флоу"
doc_type: agent_skill
lang: ru
created: 2026-12-12
updated: 2026-12-12
name: "agent-flow-author"
description: "Use when the user wants a new or changed agent process («сделай флоу», «добавь шаг в флоу»): drafts an agent_flow within its limits from scratch or by flows clone, previews and applies with permission. Not for walking a flow (process/flow-runner)."
tags: ["skill", "agent-skill", "agent-flow", "flows"]
---

# Скил: авторинг агентного флоу

## When to Use

- «Сделай флоу для …», «добавь шаг/развилку», «склонируй флоу и поправь».
- Не для прохождения флоу (`process/flow-runner`) и бизнес-флоу продукта (`docs/software/doc-flow-capture`).

## Procedure

1. Правила типа: `todoc types prompt agent_flow --root KB --kind entity_type --op create` (и `edit`).
2. Выяснить цель, шаги, развилки и что проверяет финал. Чего нет — спросить, не выдумывать.
3. Основа: с нуля — черновик JSON; из готового — `todoc flows clone --root KB --from <flow|agent_flow> --to agent_flow:<slug>`
   (у бизнес-флоу должно быть дерево, иначе `flows.source_no_tree`).
4. Черновик в пределах лимитов:
   - `record_id` — `agent_flow:<slug>`; `title` — 3–300 символов; `description` — 10–1024 символа, строка оглавления «что делает и когда применять»;
   - `tree.nodes` — не меньше 1, первый — старт; `type` — `action | question | subflow | terminal`; `id` — латиница, цифры, `_`, `-`;
   - у `question` с `props.mode: ask-user` — 2–4 исходящих ребра с короткими `when` и `hint`, `props.default_branch` — цель одного из них;
   - «проверить молча и спросить при проблеме» — два узла подряд: `question (auto)` → `question (ask-user)`;
   - у каждого не-терминального узла есть выход; из старта достижим `terminal`; у терминала — `props.check`;
   - `props.skill` — путь существующего скила хранилища; `subflow` — `props.flow_id` существующего `agent_flow:*`, не сам флоу.
5. Превью: `todoc records create --root KB --entity-type agent_flow --input-file draft.json --preview`.
   Структурные ошибки графа (`agent_flow.*`) отказывают уже здесь — исправь по `message`.
   Итоговый id (с префиксом проекта) — поле `record_id` превью.
6. Apply — только с разрешения пользователя: `--apply --if-hash <plan_hash>`.
   Правка существующего флоу — прямая правка JSON + `todoc sync --apply --root KB <путь>`.

## Example

```json
{"schema_version": 1, "record_id": "agent_flow:refund-review", "entity_type": "agent_flow",
 "title": "Разбор запроса на возврат", "description": "Проверяет запрос на возврат по правилам и спрашивает человека при спорном случае.",
 "tree": {"nodes": [
   {"id": "gather", "type": "action", "prompt": "Собери факты запроса", "props": {"skill": "process/context/context-gather"}},
   {"id": "q-clear", "type": "question", "prompt": "Случай однозначен?", "props": {"mode": "auto"}},
   {"id": "q-human", "type": "question", "prompt": "Как поступить?", "props": {"mode": "ask-user", "default_branch": "done"}},
   {"id": "done", "type": "terminal", "prompt": "Решение записано", "props": {"check": "todoc validate --all"}}],
  "edges": [{"from": "gather", "to": "q-clear"},
   {"from": "q-clear", "when": "да", "to": "done", "priority": 1},
   {"from": "q-clear", "when": "нет", "to": "q-human", "priority": 2},
   {"from": "q-human", "when": "одобрить", "to": "done", "hint": "[Рекомендуется] правило соблюдено", "priority": 1},
   {"from": "q-human", "when": "собрать ещё факты", "to": "gather", "priority": 2}]}}
```

## Pitfalls

- Квиз из 1 или 5+ вариантов — предупреждение `agent_flow.quiz_options` в `validate`: склей или разбей развилку.
- Несуществующий скил шага или вложенный флоу ловит только `validate --all`: проверь пути до записи.

## Verification

- `todoc validate --root KB --all` — 0 ошибок по записи.
- `todoc docs flow walk --root KB --id <record_id>` доходит до терминала.
