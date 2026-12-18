---
id: "doc:projects/core/harness/skills/process/queue-builder/SKILL.md"
title: "Скил: построение и адаптация очереди работ"
doc_type: agent_skill
lang: ru
created: 2026-11-30
updated: 2026-12-12
tags: [skill, agent-skill, queue, work-queue]
name: queue-builder
description: "Use when the user wants a work queue («очередь работ», «составь очередь», «добавь этапы», «повтори этап», «что делать после ошибки»): clarifies goal and acceptance, builds a work_queue from scratch, from source documents or from a flow, proposes error policies with a safe ask_user default, previews and applies only with permission, adapts a live queue (append steps, repeat_of, retry with effect reconciliation, incident decisions, cancel). Not for executing steps or editing tasks."
---
# Скил: построение и адаптация очереди работ

## When to Use

- «Составь очередь», «разложи на этапы», «добавь этап», «повтори проверку», «что делать после ошибки».
- Не использовать для: плана с задачами (`todoc-plan`), исполнения самих этапов, правки task-записей.

## Procedure

Форматы JSON: `todoc docs read --root KB --id doc:projects/core/harness/skills/process/queue-builder/references/requests.md --budget 8000`.

0. Тип: `todoc queues types install --root KB` (если не установлен — apply из `next_actions`); правила: `todoc types prompt work_queue --root KB --kind entity_type --op create` (и `edit`/`read`/`delete`).
1. Выяснить `goal`, этапы, `acceptance` каждого, обязательность и `actor`. Чего нет — спросить, не выдумывать.
2. Режим (выбирает пользователь): **с нуля**; **по источникам** — `todoc docs search --root KB --query "<тема>"` → `based_on` с `hash`; **по flow** — узлы с `origin`, циклы — новыми узлами `repeat_of`. Процедура этапа — скил с `hash` из `todoc skills read`.
3. Предложить `on_error`: `route` на этап `entry: on_error`, `ask_user`, `retry`, `stop`; безопасный default — `ask_user`. Политика команды не запускает.
4. Черновик → `todoc queues create --root KB --input-file <draft.json>`; разобрать `diagnostics` (там же `queue.binding_*` и `queue.conformance_unverified`), исправить, повторить preview.
5. Apply — только с разрешения пользователя: `--apply --if-hash <plan_hash>` из `next_actions`, тот же файл.
6. Адаптация (preview → разрешение → apply): этапы/рёбра/политика — `todoc queues edit --root KB --id <Q> --input-file <edit.json>`; повтор успешного — новый узел `repeat_of`; failed/cancelled — `todoc queues steps retry --root KB --queue <Q> --id <S> --input-file <f>` со сверкой `effect_state` (`effect_resolution`); инцидент — `todoc queues steps decide --root KB --queue <Q> --id <S> --input-file <f>`; пауза/отмена — `todoc queues status --root KB --id <Q> --set cancelled --input-file <f>` с `confirmation` человека.

## Pitfalls

- Flow не обязателен. Task не менять: `task_ref` только читает статус.
- Не `records`/`docs edit`/ручная правка JSON: ответ `queue.semantic_write_required`.
- `based_on` ≠ `conforms_to`; checker нет — `unverified`, `mandatory: true` блокирует `done`: включать только объяснив.
- Обязательный гейт не снимать молча: `required → false` движок отвергает, удаления этапов нет; `remove_edge` обязательного этапа — только по решению пользователя, причина в `reason`.
- Exit 6 с `committed: true` — не повторять apply: `todoc index rebuild --root KB --apply`.
- Очередь растёт попытками; выше `limits.max_file_bytes` (10 MiB) — отказ `queue.file_too_large`: историю не чистить, завести очередь-продолжение.
- Тест скила проверяет текст и argv, не поведение модели.

## Verification

- `todoc queues validate --root KB --id <Q>` — `valid: true`; `todoc queues next --root KB --id <Q>` — этапы или `empty_reason`.
- `todoc queues history --root KB --id <Q>` — переходы с actor; `todoc validate --root KB --all` — 0 ошибок.
