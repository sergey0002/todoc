---
id: doc:projects/todoc/specs/work-queues/spec.md
title: "Спека: очереди работ: команды"
doc_type: spec_doc
lang: ru
created: 2026-12-10
updated: 2026-12-10
status: active
status_basis: "владелец: «да делай» — ревью 9 черновиков (PR #222)"
audience: [agent, developer]
diataxis: reference
tags: ["specs", "spec-doc", "capability", "work-queues"]
---

# Спека: очереди работ: команды

**Capability:** `capability:todoc-work-queues` · **Изменение:** — (спека текущего поведения)
**Источники:** [справочник CLI](../../state/03-cli-reference.md), [спека flows-queues](../flows-queues/spec.md), [модуль `queues`](../../code/application/queues.md).

## Пользовательские истории

- **P1.** Как оркестратор, я создаю очередь из черновика, меняю её структуру одной ревизией и не теряю уже сделанные попытки.
- **P1.** Как исполнитель, я спрашиваю, что готово к старту, и получаю либо этапы, либо причину, почему готовых нет.
- **P2.** Как владелец, я читаю историю очереди и знаю, что её нельзя тихо поправить в обход переходов.

## Требования

### Requirement: req-001 — создание и правка структуры

`queues create --input-file F` SHALL без `--apply` показывать план с `plan_hash`, а с `--apply --if-hash` создавать запись `work_queue` ревизии 1; файл, которого нет или который не JSON-объект, — `queue.request_invalid`, `--preview` вместе с `--apply` — `usage.error`. `queues edit --id Q --input-file F` SHALL применять операции над структурой одной ревизией, сохраняя попытки, квитанции и гейты пройденных этапов; граф, невалидный после правки, отклоняется до записи.

- **Проверка:** `test_mutation_usage_and_request_errors`, `test_edit_retry_decide_report_commands`, `test_create_validation_and_preview_slots` и ещё 5 (`tests/cli/test_cli_queues.py`, `tests/unit/test_queue_execution.py`, `tests/unit/test_queue_write.py`, `tests/integration/test_queue_lifecycle.py`).

### Requirement: req-002 — чтение очереди и этапов

`queues list` SHALL перечислять очереди со статусом, ревизией и счётчиками этапов, фильтровать по `--status`, `--actor` (исполнитель этапа или попытки) и `--within`, а битую очередь показывать строкой с `invalid: queue.schema_invalid`, не роняя список; `queues read --id Q` — сводку с `--fields`/`--exclude-fields` и `--budget` (обрезанные поля — в `truncated_fields`, `complete: false`); неизвестное поле — `fields.unknown`, неизвестная очередь или этап — `queue.not_found` (exit 3); `queues steps list|read` и `steps status` без `--set` — этапы с вычисленным статусом, блокерами, попытками и инцидентами. Курсор коллекции привязан к снимку источника.

- **Проверка:** `test_list_reports_invalid_queue_rows`, `test_read_fields_budget_and_filters`, `test_collection_cursor_binds_source_snapshot` и ещё 2 (`tests/cli/test_cli_queues.py`).

### Requirement: req-003 — готовность к старту

`queues next --id Q` SHALL только читать (байты файла очереди и журнал не меняются) и возвращать готовые этапы; при пустом ответе `meta.empty_reason` называет причину: `terminal` (с `queue_status`), `paused`, `awaiting_user` (с открытыми инцидентами), `in_progress` (с этапами в работе), `can_finish` или `blocked_by_conditions`. Статус задачи, на которую ссылается этап, читается насквозь без записи в очередь.

- **Проверка:** `test_next_readonly`, `test_explain_next_reasons`, `test_queue_no_available_step_explains_block` и ещё 1 (`tests/cli/test_cli_queues.py`, `tests/integration/test_queue_lifecycle.py`).

### Requirement: req-004 — переходы этапа, повтор и поздний отчёт

`queues steps status --set` SHALL проводить этап только по разрешённой матрице переходов (старт создаёт попытку; ожидание, `done`, `failed`, отмена) и отклонять остальные, как и матрица статусов самой очереди (`queues status --set`); `queues steps retry` повторяет только упавший или отменённый этап, не переоткрывает успешный и не обходит инцидент `awaiting_user` или остановку; `queues steps report` закрывает попытку, начатую до паузы или отмены, сохраняя исход `cancelled` и записывая опоздавший результат в `late_reports`; отмена очереди сохраняет завершённые попытки байт в байт.

- **Проверка:** `test_forbidden_step_transition_matrix`, `test_forbidden_queue_transition_matrix`, `test_retry_cannot_bypass_awaiting_user_or_stop` и ещё 6 (`tests/unit/test_queue_execution.py`, `tests/integration/test_queue_lifecycle.py`).

### Requirement: req-005 — история и проверка очереди

`queues history --id Q [--step N]` SHALL перечислять события файла очереди (семантические переходы с `operation`, `request_id`, `attempt_id`) с пагинацией; курсор другой выборки — `cursor.invalid`. `queues validate --id Q` SHALL проверять структуру, инварианты и привязки: недостающая привязка — предупреждение `queue.binding_missing`, обязательство соответствия без проверяющего — предупреждение `queue.conformance_unverified` при `valid: true`; статус `verified` без проверяющего не присваивается, а `based_on` не означает соответствия шаблону.

- **Проверка:** `test_queue_argv_roundtrip`, `test_collection_cursor_binds_source_snapshot`, `test_validate_reports_bindings_and_conformance` и ещё 3 (`tests/cli/test_cli_queues.py`, `tests/integration/test_queue_lifecycle.py`, `tests/unit/test_queue_bindings.py`).

### Requirement: req-006 — решение по инциденту

`queues steps decide --queue Q --id STEP --input-file F` SHALL записывать решение по инциденту упавшего этапа — `route` (в обработчик-этап с входом `on_error`), `retry` или `stop` — с причиной и исполнителем в журнале решений инцидента: `route` без цели или с целью не-обработчиком — `queue.request_invalid`, уже использованный обработчик — `queue.handler_unavailable`, решение до завершения назначенного обработчика — `queue.precondition_failed`, решение не человеком по инциденту `awaiting_user` или остановленному — `queue.human_required`, в паузе или по решённому инциденту — `queue.transition_invalid`, инцидент другого этапа — `queue.not_found`; пока инцидент ждёт человека, `queues next` отвечает `awaiting_user`.

- **Проверка:** `test_decide_route_rules_and_handler_progress`, `test_error_falls_back_to_user`, `test_edit_retry_decide_report_commands` (`tests/unit/test_queue_execution.py`, `tests/cli/test_cli_queues.py`).

### Requirement: req-007 — запись только переходами и установка типа

Запись `work_queue` SHALL меняться только командами `queues`: `records edit`, `records status --set`, `records create` с типом `work_queue`, правка JSON через `docs` и смена `entity_type` отклоняются `queue.semantic_write_required` (чтение `records status` разрешено), подсказка ведёт к отмене через статус `cancelled` и к `queues history`. `queues types install` SHALL показывать план установки пакета типа (`already_installed: true` и пустые `next_actions`, если он уже есть); `--apply` без `--if-hash` — `usage.error`, устаревший хеш — `queue.plan_stale`; изменённый или частичный пакет не перезаписывается.

- **Проверка:** `test_generic_record_routes_cannot_bypass_transition`, `test_docs_json_edit_cannot_bypass`, `test_entity_type_change_cannot_bypass` и ещё 4 (`tests/cli/test_cli_queues.py`, `tests/unit/test_queue_assets.py`).

## Сценарии

#### Scenario: закрытая очередь

- **WHEN** `queues next --id work_queue:todoc-specs-review` (очередь в статусе `done`)
- **THEN** `items: []`, `meta.empty_reason` = `{reason: terminal, queue_status: done}`; файл очереди не изменён.

#### Scenario: чтение с бюджетом

- **WHEN** `queues read --id work_queue:todoc-specs-review --fields record_id,status --budget 400`
- **THEN** `queue: {record_id, status: done}`, `complete: true`, `truncated_fields: []`; для `--id work_queue:nope` — `queue.not_found`, exit 3.

#### Scenario: обход через записи

- **WHEN** `records status --id <очередь> --set done`
- **THEN** отказ `queue.semantic_write_required`, байты очереди прежние; `records status --id <очередь>` без `--set` читает статус.

## Критерии успеха

- Каждое требование req-001…req-007 — запись `requirement` с ребром `verifies` от `test_suite`; `gen_code_docs.py coverage` не показывает требований без проверки.

## Открытые вопросы

- Пишущие команды (`queues create|edit|status`, `steps status|report|retry|decide`) принимают `--project`, а читающие (`queues list|read|next|history|validate`, `steps list|read`) и `queues types install` — нет, фокус для них задаётся `TODOC_PROJECT` или стейтом (проверено по справке команд); единообразие не решено. Решение владельца (2026-12-10): `--project` — во все команды; исправление — по репорту [bug-scope-flags-inconsistent](../../bugs/bug-scope-flags-inconsistent.md).
