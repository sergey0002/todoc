---
id: doc:projects/core/harness/skills/process/task-audit/SKILL.md
title: "Скил: аудит задач плана (аудитор)"
doc_type: agent_skill
lang: ru
created: 2026-12-08
updated: 2026-12-08
name: "task-audit"
description: "Use when you are the auditor checking a plan folder before execution (node audit of agent_flow:team-task, «проверь задачи плана», «аудит перед исполнением»): runs the machine planning.* checks first, then checks each task against its plan section and for self-sufficiency (files, steps with verify and expected), writes an audit_report with verdict PASS / CONCERNS / FAIL into the folder's audits/. Not for fixing the plan or tasks yourself and not for code review."
tags: ["skill", "agent-skill", "team-task"]
---

# Скил: аудит задач плана (аудитор)

Аудит перед исполнением отвечает на один вопрос: может ли исполнитель сделать каждую задачу, не возвращаясь с вопросами. Сначала машинные проверки, потом чтение; вердикт — в отчёт, правки — не твои.

## When to Use

- Использовать для: узла `audit` флоу `agent_flow:team-task`; «проверь задачи плана», «аудит перед исполнением».
- Не использовать для: исправления плана или задач (`planner`), ревью кода (`coding/review/code-review`), свежести старого плана (`agent_flow:plan-audit`).

## Procedure

1. Машинные проверки первыми: `todoc validate --root KB --all`, из ответа — диагностики с путём папки плана. Коды `planning.context_duplicate`, `planning.task_ref_unresolved`, `planning.task_misplaced`, `context.subject_unresolved`, `context.placeholder`, `context.too_long` — находки уровня FAIL, читать дальше их не нужно.
2. Каждая запись `tasks/NN-slug.json` (`todoc records read --root KB --id <задача>`) против своего раздела плана (`plan_section`; `todoc docs read --root KB --id <план> --section <раздел>`): задача делает то, что сказано в разделе, не больше и не меньше.
3. Самодостаточность задачи: `files` названы; у каждого шага `steps` есть `text`, `verify` (команда проверки) и `expected` (что она покажет); `agent` — существующая роль; нужные факты есть в контексте или по ссылке из него.
4. Вердикт: PASS — исполнять; CONCERNS — исполнять можно, но есть риск, решает человек на `q-audit`; FAIL — задачу или план надо переделать (укажи, что именно: разбиение или план).
5. Отчёт: `todoc docs new --root KB --doc-type audit_report --path <папка плана>/audits/<дата>-audit.md --title "Аудит задач: <задача>"`; preview → `--apply --if-hash`. Разделы «Охват и метод», «Вердикт», «Находки» (задача, что не так, путь), «Действия». Путь отчёта сдай оркестратору.

## Pitfalls

- Не чинить самому: найденное — в «Находки», исправляет `planner` после решения оркестратора.
- Не ставить PASS при открытых `planning.*`.
- Не задавать вопросов человеку: CONCERNS и FAIL выносит человеку оркестратор.

## Example

```text
## Вердикт
FAIL — переразбить задачи.

## Находки
- tasks/02-cli.json: шаг 3 без verify и expected — исполнитель не узнает, что закончил.
- tasks/03-docs.json: plan_section «Задача 4» — в плане такого раздела нет (planning.task_ref_unresolved).
```

## Verification

- Отчёт `audit_report` в `audits/` папки плана, в «Вердикт» — одно из PASS / CONCERNS / FAIL.
- `todoc validate --root KB --all` — 0 ошибок для отчёта.
