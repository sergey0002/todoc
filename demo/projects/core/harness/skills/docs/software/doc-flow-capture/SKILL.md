---
id: "doc:projects/core/harness/skills/docs/software/doc-flow-capture/SKILL.md"
title: "Захват флоу-документа"
name: doc-flow-capture
description: >
  Use when a business process changed or a new one must be described: captures the flow record (actor, states, outcomes, decision tree) and renders its flow_doc showcase with 4 sections (lifecycle, decision table, outcome flowchart, lineage); rules stay separate records. Not for agent flows (process/agent-flow-author).
doc_type: agent_skill
lang: ru
created: 2026-11-26
updated: 2026-12-12
tags: [skill, documentation, agent]
---

# Захват флоу-документа

## When to Use

- Изменение (`change:<slug>`) или задача затронула бизнес-процесс;
- появился новый процесс, который нужно описать как флоу.

## Procedure

1. Эталоны типов: `todoc types prompt flow --root KB --kind entity_type --op create` (запись) и
   `todoc types prompt flow_doc --root KB --op create` (витрина).
2. Собрать факты: актор, состояния, исходы, развилки процесса, затронутые `rule:*` и `change:<slug>` (зачем).
3. Черновик записи `flow` в пределах лимитов схемы:
   - `record_id` — `flow:<slug>` (латиница, дефисы); `title` — 3–300 символов; `actor` — роль (≥ 2 символа);
   - `states` — не меньше 2, первое — старт; `outcomes` — не меньше 1, успех и коды отказов;
   - `tree` — дерево решений, из него строятся таблица решений и диаграмма: `nodes` (`id`, `type` —
     `question | action | terminal`, `prompt`, `props.mode` `auto | ask-user`, у терминала-отказа
     `props.error_code`) и `edges` (`from`, `to`, `when`, `priority`). Первый узел — старт; из него должен быть
     достижим `terminal`; у не-терминального узла есть выход; `default_branch` — цель одного из его рёбер;
     у `ask-user` — 2–4 исходящих ребра.
4. Review-first: `todoc records create --root KB --entity-type flow --input-file draft.json --preview`.
   В проекте движок добавляет к id префикс проекта (`flow:refund` → `flow:<проект>-refund`): итоговый id —
   поле `record_id` превью. Именно его ставь в рёбра `belongs_to` правил и в имя витрины.
   Отказ `agent_flow.*`/`record.schema_violation` — исправь по `message`; затем `--apply --if-hash <plan_hash>`.
5. Правила флоу — скил `docs/software/doc-rule-capture` (ребро `belongs_to` на итоговый id флоу).
6. Витрина: `todoc docs flow render --root KB --id <record_id> --write flows/<имя>.md` (превью) →
   `--apply --if-hash <plan_hash>`. Витрину руками не правят: правь запись `flow`,
   `todoc sync --apply --root KB <путь-к-записи>` и перерисуй.

## Example

```json
{"schema_version": 1, "record_id": "flow:refund", "entity_type": "flow", "title": "Возврат денег",
 "actor": "Покупатель", "states": ["requested", "refunded"], "outcomes": ["refunded", "REFUND_DENIED"],
 "tree": {"nodes": [
   {"id": "start", "type": "action", "prompt": "Покупатель запрашивает возврат"},
   {"id": "q-window", "type": "question", "prompt": "Прошло больше 14 дней?"},
   {"id": "out-denied", "type": "terminal", "prompt": "Отказ", "props": {"error_code": "REFUND_DENIED"}},
   {"id": "out-ok", "type": "terminal", "prompt": "Деньги возвращены"}],
  "edges": [{"from": "start", "to": "q-window"},
   {"from": "q-window", "when": "да", "to": "out-denied", "priority": 1},
   {"from": "q-window", "when": "нет", "to": "out-ok", "priority": 2}]},
 "relations": []}
```

## Pitfalls

- Флоу без `tree` проходит схему, но витрина выйдет с пометками «нет» в таблице и диаграмме, а
  `flows clone` откажет `flows.source_no_tree`. Дерево — часть захвата, не опция.
- Условий переходов нет в данных — остановись и спроси, не выдумывай.
- Ссылки на несуществующие записи не ставить (`relation.dangling_target`; подсказка покажет id с префиксом проекта).

## Verification

- `todoc validate --root KB --all` — 0 диагностик; `todoc docs flow walk --root KB --id <record_id>` доходит до терминала.
- `docs read --section` по каждой секции витрины; скан заглушек (TBD/TODO) пуст.
