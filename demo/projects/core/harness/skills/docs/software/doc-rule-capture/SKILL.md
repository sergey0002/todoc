---
id: "doc:projects/core/harness/skills/docs/software/doc-rule-capture/SKILL.md"
title: "Захват правила"
name: doc-rule-capture
description: >
  Use when the user states a business rule or an existing rule changes: records it as a rule with given/when/then examples, dedupes by statement, versions it as -vN+1 with a supersedes edge and retires the previous version. Not for normative product specs (doc-spec-write).
doc_type: agent_skill
lang: ru
created: 2026-11-26
updated: 2026-12-12
tags: [skill, documentation, agent]
---

# Захват правила

## When to Use

- Пользователь сформулировал правило («если X, то Y SHALL Z»);
- правило изменилось — нужна новая версия.

## Procedure

1. Эталон: `todoc types prompt rule --root KB --kind entity_type --op create`.
2. Дедуп: `todoc records list --root KB --entity-type rule --output json` — тот же смысл?
   Активная версия существует и меняется → новая версия, не правка.
3. Черновик в пределах лимитов схемы:
   - `record_id` — `rule:<имя>-v<N>`; `title` — 3–300 символов;
   - `statement` — проверяемая формулировка SHALL, 10–1000 символов;
   - `examples` — минимум один `{given, when, then}` (будущие fixture-тесты); при отказе — код ошибки в `then`;
   - `status` — `active | superseded | rejected` (новая версия — `active`); `origin` обязателен
     (`task`, `project`, `external_id`; неизвестное — `null`);
   - ребро `belongs_to` на флоу. В проекте id получают префикс проекта: бери итоговый id флоу из
     `records list` или из `record_id` превью его создания (`flow:<проект>-<slug>`).
4. Новая версия: `rule:<имя>-vN+1` + `relations: [{type_id: supersedes, target: {id: <итоговый id vN>}}]`.
   Содержимое прежней версии не меняется; единственная допустимая правка — её `status: superseded`
   (прямая правка поля + `todoc sync --apply --root KB <путь>`). Иначе `validate` предупредит
   `relation.superseded_target_active`, а витрина флоу покажет обе версии.
5. Review-first: `todoc records create --root KB --entity-type rule --input-file draft.json --preview`
   → `--apply --if-hash <plan_hash>` → `todoc validate --root KB --all` — 0 диагностик.

## Example

```json
{"schema_version": 1, "record_id": "rule:refund-window-v2", "entity_type": "rule", "title": "Окно возврата",
 "statement": "Возврат SHALL быть отклонён позже 30 дней после доставки",
 "examples": [{"given": "доставка 40 дней назад", "when": "запрос возврата", "then": "REFUND_DENIED"}],
 "status": "active", "origin": {"task": null, "project": null, "external_id": null},
 "relations": [{"type_id": "belongs_to", "target": {"id": "flow:shop-demo-refund"}},
               {"type_id": "supersedes", "target": {"id": "rule:shop-demo-refund-window-v1"}}]}
```

## Pitfalls

- Нет ни одного примера {given/when/then} — остановись и спроси.
- Правило формулируется не проверяемо («держи консистентно») — переформулируй с пользователем.
- `relation.dangling_target` с подсказкой «did you mean …» — id цели без префикса проекта.

## Verification

- `todoc validate --root KB --all` — 0 диагностик, без `relation.superseded_target_active`.
- `todoc docs flow render --root KB --id <flow> --section lineage` — прежняя версия помечена `(superseded)`.
