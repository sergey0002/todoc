---
id: doc:projects/todoc/code/application/agent-flows.md
title: "Модуль todoc.application.agent_flows"
doc_type: module_doc
lang: ru
created: 2026-12-07
updated: 2026-12-10
diataxis: explanation
audience: ["developer", "agent"]
tags: ["code", "module-doc", "application"]
derived_from: ["projects/todoc/records/code_modules/application-agent-flows.json#/facts@sha256:c40f747b9cad3df961cdc7fcd61421b8f03ca744a49a102b25cb6347b7510544"]
---

# Модуль `todoc.application.agent_flows`

## Ответственность

Агентские флоу (`agent_flow`): пакет типа, проверки графа, навигатор шагов с квизом, стек курсоров подфлоу, оглавление и клонирование.

Файл `src/todoc/application/agent_flows.py` (строк кода: 333), слой `application`.

## Устройство

Публичные символы (первая строка докстроки):

- `agent_flow_assets` — The immutable ``agent_flow`` bundle: the same bytes for ``init`` and the installer.
- `node_mode`
- `outgoing` — Edges leaving ``node_id`` in priority order (then target id), as the business flow walks them.
- `graph_findings` — Structural findings of one agent flow (§4.2); cross-record checks are separate.
- `reference_findings` — Cross-record findings: subflow targets and step skills.
- `agent_findings` — Roles of flow steps (wave 18, AD-25): ``agent_flow.agent_unknown`` and ``agent_flow.ask_user_subagent``.
- `declared_flows` — ``(kind, type_id, descriptor_path, flow_id)`` for every ``flows`` entry of ``(kind, path, descriptor)``.
- `start_node` — The first node of ``tree.nodes`` is the start, as in ``flow``.
- `find_node`
- `parse_cursor` — ``"agent_flow:a@sub > agent_flow:b@q"`` → frames; a malformed value is an empty stack.
- `format_cursor`
- `next_stack` — Cursor stack after stepping to ``flow_id@node_id``.
- `step_options` — Outgoing choices of a node; the recommended one is ``default_branch`` or the first by priority.
- `build_step` — One step: the node, its options and, for an ``ask-user`` question, a ready quiz.
- `toc_row`
- `matches_query` — Every word of ``query`` occurs in the id, title, description or tags (case-insensitive).
- `clone_record` — An ``agent_flow`` copy of a ``flow`` or ``agent_flow``: graph, states and outcomes, new identity.

Модулей todoc не импортирует.

## Инварианты

- Всё чистое: CLI читает индекс и стейт сессии, модуль только вычисляет.
- Граф совместим с бизнес-`flow`; добавлены узлы `subflow` и режимы `auto | ask-user`.
- Стартовый узел — первый в `tree.nodes`; рёбра обходятся по `priority`, затем по id цели.
- Роль шага — `props.agent` (волна 18): флоу видит роли `core` и своего проекта, роль проекта перекрывает роль ядра с тем же именем; узел `ask-user` — только у роли с `mode: primary`; узел без `agent` не проверяется. `build_step` отдаёт роль в `node.agent`.

## Подводные камни

- Граф без терминала или с тупиком отклоняется (`agent_flow.no_terminal`, `agent_flow.dead_end`).
- Проверки ссылок на подфлоу и скилы — отдельный проход (`reference_findings`), не часть `graph_findings`.

Коды отказа, которые испускает модуль (причина и исправление — в записях диагностик):

[`agent_flow.agent_unknown`](../../records/diagnostics/agent-flow-agent-unknown.json), [`agent_flow.ask_user_subagent`](../../records/diagnostics/agent-flow-ask-user-subagent.json), [`agent_flow.dead_end`](../../records/diagnostics/agent-flow-dead-end.json), [`agent_flow.default_branch_invalid`](../../records/diagnostics/agent-flow-default-branch-invalid.json), [`agent_flow.edge_dangling`](../../records/diagnostics/agent-flow-edge-dangling.json), [`agent_flow.no_terminal`](../../records/diagnostics/agent-flow-no-terminal.json), [`agent_flow.node_duplicate`](../../records/diagnostics/agent-flow-node-duplicate.json), [`agent_flow.subflow_target`](../../records/diagnostics/agent-flow-subflow-target.json).

## Связи

- Запись: [`code_module:todoc-application-agent-flows`](../../records/code_modules/application-agent-flows.json) — факты генератора (`facts`), от них зависит этот текст через `derived_from`.
- Возможность: [`capability:todoc-flows-queues`](../../records/capabilities/todoc-flows-queues.json), спека — [flows-queues](../../specs/flows-queues/spec.md); [`capability:todoc-flows-authoring`](../../records/capabilities/todoc-flows-authoring.json), спека — [flows-authoring](../../specs/flows-authoring/spec.md).
- Используется в: [`todoc.application.queues`](../../code/application/queues.md), [`todoc.application.validator`](../../code/application/validator.md), [`todoc.cli`](../../code/root/cli.md), [`todoc.config`](../../code/root/config.md).
- Тесты: `tests/unit/test_agent_flows.py`, `tests/unit/test_demo_team_task_flow.py`, `tests/unit/test_flow_runner_skill.py`.
- Архитектура: [arc42](../../architecture/arc42.md), [слои и адаптеры](../../architecture/system-architecture.md).
