---
id: "doc:projects/core/harness/skills/docs/software/doc-task-report/SKILL.md"
title: "Отчёт по задаче"
name: doc-task-report
description: >
  Use when a task or change is closed and needs a human-readable report in the KB: builds a task_report from facts only (task snapshot or statement, change proposal, diff, check output), each fact with its source. Not for release summaries (doc-release-notes).
doc_type: agent_skill
lang: ru
created: 2026-11-26
updated: 2026-12-12
tags: [skill, documentation, agent]
---

# Отчёт по задаче

## When to Use

- Задача/изменение закрыто и нужен человекочитаемый отчёт в KB.

## Procedure

1. Эталон: `todoc types prompt task_report --op create --root KB`.
2. Проект: `todoc state get context.current_project --root KB` (план agent-state).
3. Данные: задача (`task_snapshot:<KEY>` или постановка), `change:<slug>` → proposal.md
   («Зачем»), дифф файлов («Что изменилось»), команды и вывод («Как проверялось»).
4. Черновик: `docs new --root KB --doc-type task_report --title "<Название>" --path reports/<имя>.md`;
   секция «Риски и уроки» — только если есть фактические.
5. Проверка: `validate --all` — 0 диагностик; каждый факт со ссылкой на источник.

## Example

```bash
todoc state get context.current_project --root KB
todoc docs new --root KB --doc-type task_report --title "Окно возврата 30 дней" --path reports/refund-window.md
todoc validate --root KB --all
```

## Pitfalls

- «Что изменилось» без диффа — не пишется; остановись и собери факты.
