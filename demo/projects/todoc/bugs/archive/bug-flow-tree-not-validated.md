---
id: doc:projects/todoc/bugs/archive/bug-flow-tree-not-validated.md
title: "Дерево решений tree бизнес-флоу не описано в схеме flow и не проверяется"
doc_type: bug_report
lang: ru
created: 2026-12-12
updated: 2026-12-12
status: fixed
severity: major
agent_impact: [friction, token_overrun]
component: types
found: "2026-12-12"
tokens_extra_est: 2000
tags: [bugs, bug-report, flows, schema, validator, tree]
---

# Дерево решений tree бизнес-флоу не описано в схеме flow и не проверяется

| Поле | Значение |
|---|---|
| Bug ID | bug-flow-tree-not-validated |
| Компонент | types: `.todoc/entity_types/flow/schema.json`; engine: `src/todoc/application/validator.py` |
| Обнаружено | 2026-12-12 — [аудит лимитов процесса софта](../../audits/process-skills-limits.md), находка 6 |
| Окружение | todoc 0.1.0, Python 3.11.2, Linux (песочница Arena); копия `demo` в раскладке projects, проект `shop-demo` |

## Сводка

Витрина бизнес-флоу строит таблицу решений и диаграмму из `tree`, `flows clone` копирует его в `agent_flow`, но в схеме `flow` поля `tree` нет и граф не проверяется ни при записи, ни в `validate`: битое дерево молча даёт пустые или неверные секции.

## Шаги воспроизведения

1. Флоу с `tree.edges: [{from: q, to: ghost}]` и узлом без `type`.
2. `todoc records create --entity-type flow …` → `ok: true`.
3. `todoc validate --all` → без диагностик; `flows render` рисует обрывающуюся диаграмму.

## Ожидаемое поведение

`tree` описан в схеме `flow` (узлы `question | action | terminal`, рёбра `from/to`), граф проверяется теми же правилами, что `agent_flow`.

## Фактическое поведение

Схема пропускает любое `tree`; проверок графа для `flow` нет.

## Доказательства

Проба `probe_flow_tree_checked`: на базе `schema_tree=False`, превью принимает битое дерево; после исправления — `schema_tree=True`, отказ `agent_flow.edge_dangling`.

## Воздействие

Ошибка в дереве видна только глазами в витрине; агент не получает кода и правит наугад.

## Предложение по исправлению

1. Добавить `tree` в `flow/schema.json`.
2. `validator`: прогонять `graph_findings` и для `flow`.
3. Описать `tree` и лимиты в промпте `flow` и скиле `doc-flow-capture`.

## Заметки

- Поиск перед созданием (2026-12-12): `docs search --doc-type bug_report --scope all` по ключевым словам сводки — совпадений по сути нет.
- Проба `tools/bug_acceptance.py --only bug-flow-tree-not-validated`: на базе `7cdcd8b` — `open`, после исправления — `fixed`.
- Порядок по правилу владельца «сначала баг-репорты»: репорт заведён до исправления, исправление — в том же PR по команде владельца «Чини».
- 2026-12-12 — закрыт автоматически: проба `tools/bug_acceptance.py` (bug-flow-tree-not-validated) → `fixed` (schema_tree=True flow preview refusal=agent_flow.edge_dangling); перенесён в `bugs/archive/` (`--close-fixed --apply`).
