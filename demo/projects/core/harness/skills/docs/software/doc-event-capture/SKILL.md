---
id: "doc:projects/core/harness/skills/docs/software/doc-event-capture/SKILL.md"
title: "Захват доменного события"
name: doc-event-capture
description: >
  Use when a process emits or reacts to a domain fact (OrderPlaced, PaymentFailed): records a domain_event with a past-tense name, producer, consumers, payload schema reference and the flow it belongs to; versions it as -vN+1 when the payload changes. Not for commands or reactions (a reaction is a rule, doc-rule-capture).
doc_type: agent_skill
lang: ru
created: 2026-12-12
updated: 2026-12-12
tags: [skill, documentation, agent]
---

# Захват доменного события

## When to Use

- В процессе появился факт, который фиксирует одна система и читают другие (event storming);
- изменилась схема полезной нагрузки события — нужна новая версия.
- Не использовать для команды (это поле `command` события) и для реакции «когда событие → действие» (запись `rule`).

## Procedure

1. Эталон: `todoc types prompt domain_event --root KB --kind entity_type --op create`.
2. Дедуп: `todoc records list --root KB --entity-type domain_event --output json` — то же событие уже есть?
3. Черновик в пределах лимитов схемы:
   - `record_id` — префикс `event:` (не `domain_event:`) и версия: `event:<имя>-v<N>`; `title` — 3–300 символов;
   - `past_tense_name` — имя факта в прошедшем времени, ≥ 3 символа (`OrderPlaced`, не `PlaceOrder`);
   - `producer` — кто публикует; `consumers` — кто читает (необязательно);
   - `payload_ref` — ссылка на схему полезной нагрузки в репозитории (обязательна: без схемы поля выдумываются);
   - `command` — команда, породившая событие (необязательно); `origin` обязателен (неизвестное — `null`);
   - ребро `belongs_to` на флоу. В проекте id получают префикс проекта: бери итоговый id флоу из
     `records list` или из `record_id` превью (`flow:<проект>-<slug>`).
4. Review-first: `todoc records create --root KB --entity-type domain_event --input-file draft.json --preview`
   → проверь поле `record_id` превью (итоговый id с префиксом проекта) → `--apply --if-hash <plan_hash>`.
5. Изменилась схема нагрузки — новая запись `-vN+1` с ребром `supersedes` на прежнюю; прежнюю не править.

## Example

```json
{"schema_version": 1, "record_id": "event:refund-issued-v1", "entity_type": "domain_event",
 "title": "Деньги возвращены", "past_tense_name": "RefundIssued", "producer": "payment-gateway",
 "consumers": ["notifications"], "payload_ref": "repo://services/payments/schemas/RefundIssued.json",
 "command": "IssueRefund", "origin": {"task": null, "project": null, "external_id": null},
 "relations": [{"type_id": "belongs_to", "target": {"id": "flow:shop-demo-refund"}}]}
```

## Pitfalls

- Нет схемы нагрузки (`payload_ref`) — остановись и спроси, где она лежит; не сочиняй поля.
- Имя в повелительном наклонении — это команда, а не событие.
- `relation.dangling_target` с подсказкой «did you mean …» — id флоу без префикса проекта.

## Verification

- `todoc validate --root KB --all` — 0 диагностик.
- `todoc relations graph --root KB --from <record_id> --depth 1` — событие связано с флоу.
