---
id: doc:projects/todoc/specs/flows-queues/spec.md
title: "Спека: агентные флоу и очереди работ"
doc_type: spec_doc
lang: ru
created: 2026-12-07
updated: 2026-12-10
status: active
status_basis: "владелец: «переводи все» (ревью 14 спек, PR #219)"
audience: [agent, developer]
diataxis: reference
tags: ["specs", "spec-doc", "capability", "flows-queues"]
---

# Спека: агентные флоу и очереди работ

**Capability:** `capability:todoc-flows-queues` · **Изменение:** — (спека текущего поведения)
**Источники:** [03. Контракт CLI](../../state/03-cli-reference.md#очереди-работ-todoc-queues), [17. Скилы](../../state/17-skills-and-vault.md#агентные-флоу).

## Пользовательские истории

- **P1.** Как агент, я прохожу длинный процесс по одному шагу и держу в контексте один скил.
- **P1.** Как агент, я веду очередь работ с попытками и не теряю их при параллельной правке.
- **P2.** Как человек, я подтверждаю закрытие очереди.

## Требования

### Requirement: req-001 — шаг флоу

`flows step` SHALL отдавать текущий узел со скилом и проверкой, варианты из рёбер и `quiz` для узла `ask-user`; `--save-cursor` сохраняет позицию в `flow.active`.

- **Проверка:** `test_cursor_stack_rules`, `test_step_quiz_subflow_stack_and_return`, `test_step_refusals` (`tests/unit/test_agent_flows.py`, `tests/cli/test_flows_cli.py`).

### Requirement: req-002 — проверка графа флоу

`validate` SHALL проверять граф `agent_flow`: `node_duplicate`, `edge_dangling`, `dead_end`, `no_terminal`, `default_branch_invalid`, `subflow_target`.

- **Проверка:** `test_validate_reports_flow_codes_with_pointers`, `test_validate_cross_checks_skills_subflows_and_type_flows` (`tests/unit/test_agent_flows.py`).

### Requirement: req-003 — CAS и replay переходов очереди

Переход очереди SHALL проверять `expected_revision` и хеш (`queue.plan_stale`, exit 5); повтор того же `request_id` — replay без изменения файла.

- **Проверка:** `test_invalid_snapshot_and_requests_are_rejected`, `test_queue_index_failure_replay` (`tests/unit/test_queue_execution.py`, `tests/integration/test_queue_lifecycle.py`).

### Requirement: req-004 — ошибки этапа и incidents

Этап `failed` SHALL сверяться с `on_error`: совпавшее правило активирует обработчик, иначе создаётся incident `awaiting_user`, который решает `steps decide`.

- **Проверка:** `test_attempt_lifecycle_preserves_actor_time_error`, `test_cli_error_routes_to_recovery`, `test_error_rule_order_and_exact_match` и ещё 10 (`tests/unit/test_queue_execution.py`, `tests/unit/test_queue_model.py`).

### Requirement: req-005 — подтверждение закрытия

`status --set done|cancelled` SHALL требовать `confirmation{actor,reason}` (`queue.confirmation_required`, exit 4), а `done` — пустых `finish_blockers`.

- **Проверка:** `test_action_done_requires_resolved_local_evidence`, `test_report_closes_open_attempt_while_paused`, `test_paused_report_done_and_resume_to_open` и ещё 2 (`tests/unit/test_queue_execution.py`, `tests/integration/test_queue_lifecycle.py`).

## Сценарии

#### Scenario: параллельная правка очереди

- **WHEN** два агента применяют переход с одним `expected_revision`
- **THEN** второй получает `queue.plan_stale`, его попытка не записана.

## Критерии успеха

- Каждое требование req-001…req-005 — запись `requirement` с ребром `verifies` от `test_suite`; `gen_code_docs.py coverage` не показывает требований без проверки.

## Открытые вопросы

- Очередь — данные, а не исполнитель: exactly-once для внешних эффектов не обещается.
