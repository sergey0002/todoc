---
id: "doc:projects/core/harness/skills/process/queue-builder/references/requests.md"
title: "Справочник: запросы queue-builder"
doc_type: reference
lang: ru
created: 2026-11-30
updated: 2026-12-07
tags: [skill, reference, queue, work-queue]
---

# Справочник: запросы queue-builder

- Тип: `reference`
- Создан: 2026-11-30
- Идентификатор: `doc:projects/core/harness/skills/process/queue-builder/references/requests.md`

## Суть

Форматы JSON-запросов для `todoc queues` из скила `queue-builder`. Каждый запрос —
файл вне `DATA_ROOT`: `{"request_id", "actor", "expected_revision", "payload"}`.
`request_id` уникален для смысла запроса (повтор того же файла — безопасный replay),
`expected_revision` — текущая `revision` из `todoc queues read --root KB --id <Q>`
(для create — `0`). `actor`: `{"kind": "agent|human|service", "id": "..."}`.

## Ссылки на источники, процедуры и flow

- Hash документа — поле `hash` из `todoc docs read --root KB --id doc:<путь>`; hash
  скила — из `todoc skills read --root KB --path <путь>`.
- Источник: `based_on: [{"ref": {"kind": "file", "path": "<путь>"}, "hash": "<hash>"}]`.
- Обязательство: `conforms_to: [{"ref": ..., "hash": "<hash>", "mandatory": false}]` —
  всегда `unverified` (checker нет); `mandatory: true` блокирует `done`.
- Процедура этапа: `procedure: {"ref": {"kind": "skill", "vault": "skills", "path": "<путь>", "hash": "<hash>"}, "hash": "<hash>"}` —
  у ссылки на скил `hash` обязателен и внутри `ref`.
- Узел из flow: `origin: {"ref": {"kind": "file", "path": "<flow>"}, "hash": "<hash>", "node_id": "<узел>"}`.
- Входы этапа: `input_refs: [{"kind": "file", "path": "..."}, {"kind": "record", "record_id": "..."}]`.
- Доказательства `result.evidence_refs` — те же объекты, только `file`/`record`; строка — `queue.request_invalid`,
  пустой список у `action` — `queue.evidence_missing`. Команды проверки с выводом — в `result.summary`.
- `record_id` очереди движок предваряет проектом: `work_queue:<slug>` → `work_queue:<проект>-<slug>`; дальше — id из ответа.

## Create

```json
{"request_id": "create-<slug>-1", "actor": {"kind": "agent", "id": "<agent>"}, "expected_revision": 0,
 "payload": {"record_id": "work_queue:<slug>", "title": "...", "goal": "...",
   "on_error": {"rules": [{"id": "schema", "match": {"source": "cli", "code": "record.schema_invalid"},
                           "action": {"kind": "route", "target": "fix-schema"}}],
                "default": {"kind": "ask_user", "prompt": "Что делать с ошибкой?"}},
   "tree": {"nodes": [{"id": "build", "type": "action", "prompt": "...", "entry": "normal",
                       "props": {"required": true, "acceptance": "..."}},
                      {"id": "fix-schema", "type": "action", "prompt": "...", "entry": "on_error",
                       "props": {"required": false, "acceptance": "..."}},
                      {"id": "ship", "type": "action", "prompt": "...", "props": {"acceptance": "..."}}],
            "edges": [{"id": "build-ship", "from": "build", "to": "ship", "kind": "requires"}]}}}
```

- Корни — `entry: "normal"` (без входящих рёбер); обработчики ошибок — `entry: "on_error"`.
- `type: "question"` + рёбра `kind: "branch"` — выбор ветки ответом пользователя. Очередь по флоу переносит
  все ветки узла-вопроса, а не только «исполнять/стоп». Ответ — `steps status --set done` с
  `result {"answer": "...", "selected_edge_id": "<ребро>", "evidence_refs": []}`; у `mode: ask_user` — только
  актором `human` (иначе `queue.human_required`).
- `match`: любые из `source` (`cli|external|human`), `code`, `exit_code`, `effect_state`
  (`not_applied|applied|unknown`); `action`: `route` + `target`, `ask_user` + `prompt`,
  `retry`, `stop` + `reason`.
- `created`/`updated`/`revision`/attempts/receipts назначает движок.

## Edit

`payload: {"reason": "...", "ops": [...]}`, операции:

- `{"op": "add_node", "node": {...}}` — новый этап; повтор успешной работы — с `"repeat_of": "<id>"`;
- `{"op": "add_edge", "edge": {"id", "from", "to", "kind"}}`, `{"op": "remove_edge", "id": "..."}`;
- `{"op": "edit_pending_node", "id": "...", "set": {"prompt"|"props"|"input_refs"|"procedure"|"origin"|"on_error"}}` —
  только этап без попыток; `required: true → false` отвергается;
- `{"op": "set_policy", "target": "queue|<id>", "on_error": {...}|null}`;
- `{"op": "set_bindings", "based_on": [...], "conforms_to": [...]}` — только добавление.

## Этапы и очередь

| Команда | payload |
|---|---|
| `queues steps status --set in_progress` | `{"status": "in_progress", "expected_status": "pending"}` |
| `queues steps status --set done` | `{"status": "done", "expected_status": "in_progress", "attempt_id": "...", "result": {"summary": "...", "evidence_refs": [...]}}` |
| `queues steps status --set failed` | `{"status": "failed", "expected_status": "in_progress", "attempt_id": "...", "error": {"source": "cli", "code": "...", "message": "...", "effect_state": "not_applied", "exit_code": 3}}` |
| `queues steps retry` | `{"expected_status": "failed", "reason": "...", "effect_resolution": {...}}` |
| `queues steps decide` | `{"incident_id": "...", "decision": "route|retry|stop", "reason": "...", "target": "<id для route>"}` |
| `queues steps report` | `{"attempt_id": "...", "observed_at": "<ISO UTC>", "result": {...}}` или `"error": {...}` |
| `queues status --set paused` | `{"status": "paused", "expected_status": "in_progress", "reason": {"code": "...", "message": "..."}}` |
| `queues status --set done/cancelled` | `{..., "confirmation": {"actor": {"kind": "human", "id": "..."}, "reason": "..."}}` |

`effect_resolution` (при `effect_state` `applied`/`unknown`):
`{"decision": "not_applied|repeat_authorized", "reason": "...", "evidence_refs": [...], "actor": {"kind": "human", "id": "..."}}`.
