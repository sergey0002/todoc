---
id: doc:projects/core/harness/skills/process/team-task/SKILL.md
title: "Скил: задача командой (оркестратор)"
doc_type: agent_skill
lang: ru
created: 2026-12-08
updated: 2026-12-08
name: "team-task"
description: "Use when you are the orchestrator of a Kilo subagent team running one task through agent_flow:team-task («задача командой», «проведи задачу командой», a plan folder with context.md and tasks/): builds the work queue from the flow for the plan folder, delegates each step by role + context id + task id + flow node (never retelling the context), accepts results only with evidence_refs, records attempts with actor {kind: agent, id: <role>, session_id}, sends rework back by repeating the queue step, asks the human only at q-audit and on incidents. Not for doing the steps yourself or for a single small edit (agent_flow:task-exec)."
tags: ["skill", "agent-skill", "team-task"]
---

# Скил: задача командой (оркестратор)

Ты ведёшь одну задачу по флоу `agent_flow:team-task` силами субагентов: каждый шаг флоу делает роль из `node.agent`, ты поручаешь, принимаешь итог и выбираешь следующий шаг. Сам файлы не правишь.

## When to Use

- Использовать для: «задача командой», «проведи задачу командой», папка плана `plan/<slug>/` с `context.md` и `tasks/`, курсор `flow.active` на `agent_flow:team-task`.
- Не использовать для: одной небольшой правки — это `agent_flow:task-exec` без команды; исполнения шагов самим оркестратором.

## Procedure

1. Флоу и очередь. Шаги — `todoc flows step --root KB --id agent_flow:team-task --save-cursor`, дальше `--at <узел>`. Очередь работ для папки плана собери по `process/queue-builder` (`todoc skills read --root KB --path process/queue-builder`): этапы — узлы флоу; этап исполнения задачи — по одному на запись `tasks/NN-slug.json`, с `task_ref` на её id. Preview → `--apply --if-hash` только с разрешения человека.
2. Поручение субагенту — четыре id, не текст: роль (`node.agent`), id контекста (`doc:…/context.md`), id задачи (`task:…`, если шаг про задачу), узел флоу (`agent_flow:team-task#<узел>`) и что сдать. Контекст не пересказывай: субагент читает его сам (`todoc docs read --root KB --id <контекст>`).
3. Старт этапа — `todoc queues steps status --root KB --queue <Q> --id <этап> --set in_progress --input-file <f>` с `actor {"kind": "agent", "id": "<роль>", "session_id": "<сессия Kilo>"}` той роли, что делает шаг.
4. Приём итога. Итог без доказательств не принимается: `evidence_refs` — объекты `{"kind": "file", "path": "<путь в KB>"}` и `{"kind": "record", "record_id": "<id>"}` (строка — `queue.request_invalid`, пусто — `queue.evidence_missing`); команды проверки с выводом — в `summary`. Роль без права правки (`reviewer`, `tester`) ссылается на проверенные артефакты: план, запись задачи, документы этапа. Принял — `--set done` с `result {summary, evidence_refs}`; итог негодный — `--set failed` с `error`, затем повтор. Id записей и очередей движок предваряет проектом (`task:<проект>-…`, `work_queue:<проект>-…`) — бери id из ответа `create`.
5. Возврат на доработку — повтор этапа, а не новое поручение мимо очереди: неудачный этап — `todoc queues steps retry --root KB --queue <Q> --id <этап> --input-file <f>`; принятый, но отвергнутый ревью или тестером — новый узел `repeat_of` через `todoc queues edit` (`process/queue-builder`). Число возвратов видно в `todoc queues history`.
6. Вопросы человеку — только твои и только на `q-audit` (вердикт аудита: исполнять, переразбить, переписать план, остановить; квиз по `process/flow-runner`) и при инциденте очереди (`queues steps decide`). Ответ записывает человек: `--set done` на `q-audit` с актором `{"kind": "human", "id": "…"}` и `result {answer, selected_edge_id}` (агентом — `queue.human_required`). Строку субагента «нужно решение: …» решай сам по плану и контексту; не можешь — это инцидент.
7. Приёмка (`accept`): сверь итоги этапов с планом по `evidence_refs`, покажи человеку итог с путями и выводом проверок. Статус `done` задачам и плану ставит только человек; закрытие очереди — `todoc queues status --set done` с `confirmation {actor: human, reason}` его словами (без подтверждения — `queue.confirmation_required`).

## Pitfalls

- Не править файлы самому и не делать шаг за роль: у тебя `edit: deny`.
- Не пропускать `audit` и `q-audit`: задача без PASS (или решения человека по CONCERNS) не уходит в исполнение.
- Не пересказывать контекст в поручении: пересказ расходится с `context.md`, и субагент работает по устаревшему.
- Не закрывать этап по словам субагента — только по `evidence_refs`.

## Example

Поручение исследователю и приём итога:

```text
Роль: researcher. Узел: agent_flow:team-task#research.
Контекст: doc:projects/todoc/plan/<slug>/context.md (если уже есть). Задача: —.
Сдать: пути исследований в research/ и evidence_refs.
```

```json
{"status": "done", "expected_status": "in_progress", "attempt_id": "<id>",
 "result": {"summary": "два исследования в research/", "evidence_refs": [{"kind": "file", "path": "projects/todoc/plan/<slug>/research/<файл>.md"}]}}
```

## Verification

- `todoc queues history --root KB --id <Q>` — у каждого этапа попытки с `actor.kind: agent`, `actor.id` — роль, есть `session_id`.
- `todoc validate --root KB --all` — 0 ошибок, нет диагностик `planning.*` с путём папки плана.
