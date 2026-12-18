---
id: "doc:projects/core/harness/skills/process/flow-runner/SKILL.md"
title: "Скил: прохождение агентного флоу"
doc_type: agent_skill
lang: ru
created: 2026-12-02
updated: 2026-12-16
name: "flow-runner"
description: "Use when the user asks to walk a process step by step («проведи по флоу», «пройди ТРИЗ», «agent_flow:...», «подготовь идею»), when todoc read guidance offers flows.available, or when state flow.active holds an unfinished cursor: walks any agent_flow with todoc flows step, runs auto steps silently, turns ask-user forks into a 2–4 option quiz marked [Рекомендуется], enters subflows and returns, never skips terminal checks. Not for authoring business flow records or work queues."
tags: ["skill", "agent-skill", "agent-flow", "flows"]
---

# Скил: прохождение агентного флоу

Агентный флоу (`agent_flow`) — граф шагов работы агента: узлы `action`, `question`, `subflow`, `terminal` и рёбра с вариантами. Движок не исполняет шаги — он выдаёт **один текущий шаг**; работу делает агент по этому скилу.

## When to Use

- «Проведи по флоу», «пройди ТРИЗ», ссылка на `agent_flow:<slug>` или файл флоу; `guidance` чтения содержит `flows.available`; в стейте `flow.active` есть незаконченный курсор.
- Не использовать для: описания бизнес-процесса внешней системы (запись `flow`, `docs flow render|walk`), очередей работ (`process/queue-builder`), плана с задачами (`todoc-plan`).

## Procedure

1. Выбор флоу: `todoc flows tree --root KB [--for-type <type>] [--query "<тема>"]` — оглавление включённых флоу с описаниями; или флоу из `guidance` `flows.available`. Не уверен — спроси пользователя квизом из 2–4 строк оглавления.
2. Продолжение: `todoc state get flow.active --root KB` — если курсор есть, спроси «продолжить с того же шага?» и продолжай `todoc flows step --root KB --save-cursor` (без `--id`).
3. Старт: `todoc flows step --root KB --id agent_flow:<slug> --save-cursor`. Каждый следующий шаг — `todoc flows step --root KB --id <flow> --at <to> --save-cursor`, где `<to>` — выбранный вариант из `options`.
4. Узел по типу:
   - `action` — выполни `node.prompt`; если есть `node.skill`, прочитай только его: `todoc skills read --root KB --path <skill>/SKILL.md`. Переход — по единственному варианту.
   - `question` с `mode: auto` — реши сам по фактам, вопрос пользователю не задавай.
   - `question` с `mode: ask-user` — задай вопрос из `quiz`: варианты ровно из `quiz.options` (2–4), рекомендованный первым с пометкой «[Рекомендуется]», `hint` — пояснение, свой ответ разрешён. Один квиз за ход.
   - `subflow` — шагни в `subflow.id` с `--at subflow.start`; стек курсора сохранит родителя.
   - `terminal` — выполни `node.check` (например `todoc validate --root KB --all`) и покажи результат. Если в ответе есть `return_to`, продолжай родительский флоу по `return_to.options`; иначе флоу завершён — сними курсор: `todoc state unset flow.active --root KB` (preview, затем `--apply --if-hash` из `next_actions`).
5. Любая запись в базу — по правилам своего скила: preview → разрешение пользователя, где оно нужно → `--apply --if-hash`.

## Pitfalls

- Не срезать углы: не перепрыгивать узлы и не пропускать `check` терминала, даже если «и так ясно».
- Не спрашивать на `auto` и не решать молча на `ask-user`; не добавлять в квиз варианты, которых нет в рёбрах (кроме свободного ответа).
- Не грузить все скилы и весь граф: на шаге нужен один узел и один скил. Граф целиком — только по просьбе: `todoc docs flow render --root KB --id <flow>` или готовая витрина (`docs list --root KB --doc-type agentflow_doc`).
- Отказы: `flows.disabled` — флоу выключен (`enabled: false`, `!`-путь или `enabled: false` у его папки), предложи другой; посмотреть доступные и выключенные: `todoc flows tree --include-disabled` (ревизия — `--disabled-only`). `flows.node_not_found` — проверь `--at`; `flows.no_cursor` — начни с `--id`. Не правь запись флоу ради прохождения.
- Сквозной флоу разработки `agent_flow:dev-lifecycle` (идея → план → проверка свежести → задачи → выполнение → сверка полноты) внутри цикла ставит задачам только `stage: verified`; `done` задачам, плану и идее — один раз на узле `close`, после фразы пользователя на `q-close`, с `--basis "<фраза>"`. Отдельно доступны `agent_flow:plan-audit` (свежесть плана) и `agent_flow:task-exec` (одна задача или хотфикс).
- Свой флоу на основе готового: `todoc flows clone --root KB --from <flow|agent_flow> --to agent_flow:<slug>` (preview → `--apply --if-hash`).

## Verification

- Последний шаг — `terminal: true` с выполненным `check`; курсор `flow.active` снят или указывает на родителя.
- `todoc validate --root KB --all` — 0 ошибок, если флоу что-то записывал.
