---
id: doc:projects/todoc/bugs/archive/bug-records-create-skips-agent-flow-graph.md
title: "records create agent_flow пропускает проверки графа — битый граф ловит только validate"
doc_type: bug_report
lang: ru
created: 2026-12-12
updated: 2026-12-12
status: fixed
severity: major
agent_impact: [friction, token_overrun]
component: engine
found: "2026-12-12"
tokens_extra_est: 2500
tags: [bugs, bug-report, agent-flow, records, validator, write]
---

# records create agent_flow пропускает проверки графа — битый граф ловит только validate

| Поле | Значение |
|---|---|
| Bug ID | bug-records-create-skips-agent-flow-graph |
| Компонент | engine: `records create` / `flows clone` (`src/todoc/application/write.py::create_record_plan`) |
| Обнаружено | 2026-12-12 — [аудит лимитов процесса софта](../../audits/process-skills-limits.md), находка 5 |
| Окружение | todoc 0.1.0, Python 3.11.2, Linux (песочница Arena); копия `demo` в раскладке projects, проект `shop-demo` |

## Сводка

`records create --entity-type agent_flow` проверяет только JSON-схему. Структурные ошибки графа (висячие рёбра, `default_branch` не на исходящее ребро, нет терминала) запись пропускает; их находит только последующий `validate`, когда битый флоу уже лежит в базе и доступен `flows start`.

## Шаги воспроизведения

1. Черновик `agent_flow` с ребром `q → ghost` (узла `ghost` нет) и `props.default_branch: zz`.
2. `todoc records create --entity-type agent_flow --input-file draft.json` → превью `ok: true`; `--apply` записывает.
3. `todoc validate --all` → `agent_flow.edge_dangling`, `agent_flow.default_branch_invalid`.

## Ожидаемое поведение

Превью отказывает кодом первой ошибки графа (`agent_flow.*` уровня error); предупреждения и межзаписные проверки (вложенные флоу, скилы шагов) остаются `validate`.

## Фактическое поведение

Превью и запись проходят; ошибка всплывает позже и в другом месте.

## Доказательства

Проба `probe_agent_flow_create_graph`: `create_record_plan` с битым графом — на базе `None` (принято), после исправления `agent_flow.edge_dangling`.

## Воздействие

Review-first теряет смысл для графа: агент применяет запись, потом чинит её отдельной правкой — плюс раунд `validate` и `records edit`.

## Предложение по исправлению

`write._check_graph`: для `flow`/`agent_flow` прогнать `agent_flows.graph_findings` в `create_record_plan` и отказать кодом первой ошибки.

## Заметки

- Поиск перед созданием (2026-12-12): `docs search --doc-type bug_report --scope all` по ключевым словам сводки — совпадений по сути нет.
- Проба `tools/bug_acceptance.py --only bug-records-create-skips-agent-flow-graph`: на базе `7cdcd8b` — `open`, после исправления — `fixed`.
- Порядок по правилу владельца «сначала баг-репорты»: репорт заведён до исправления, исправление — в том же PR по команде владельца «Чини».
- 2026-12-12 — закрыт автоматически: проба `tools/bug_acceptance.py` (bug-records-create-skips-agent-flow-graph) → `fixed` (agent_flow preview refusal=agent_flow.edge_dangling); перенесён в `bugs/archive/` (`--close-fixed --apply`).
