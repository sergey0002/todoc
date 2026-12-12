---
id: doc:projects/todoc/bugs/bug-flow-step-skills-exceed-read-budget.md
title: "Скилы шагов агентных флоу длиннее бюджета skills read — шаг получает обрезанную инструкцию"
doc_type: bug_report
lang: ru
created: 2026-12-12
updated: 2026-12-12
status: triaged
severity: minor
agent_impact: [friction, token_overrun]
component: demo
found: "2026-12-12"
tokens_extra_est: 800
tags: [bugs, bug-report, process-audit, agent-flow, skills, budget]
---

# Скилы шагов агентных флоу длиннее бюджета skills read — шаг получает обрезанную инструкцию

| Поле | Значение |
|---|---|
| Bug ID | bug-flow-step-skills-exceed-read-budget |
| Компонент | demo: скилы шагов флоу; `process/flow-runner` |
| Обнаружено | 2026-12-12 — [аудит процессов](../audits/process-registry-audit.md), находка P4; план [[process-registry-and-audit]] |
| Окружение | todoc 0.1.0, master `bc33157`, Linux (песочница Arena), демо в раскладке projects |

## Сводка

`skills read` по умолчанию отдаёт 4000 символов. Скилы, на которые ссылаются узлы флоу, длиннее: свои — `process/context/context-write`, `docs/todoc-docs`, `process/todoc-plan`, `docs/code-docs-maintainer`, `process/team-task`; сторонние — `process/bmad/bmad-forge-idea`, `bmad-wave-plan`, `superpowers/brainstorming`, `test-driven-development`, `systematic-debugging`. `flow-runner` не говорит читать скил шага с большим бюджетом — шаг процесса выполняется по обрезанной инструкции.

## Шаги воспроизведения

1. `todoc flows step --root demo --project todoc --id agent_flow:task-exec --at implement` → `skill: process/superpowers/test-driven-development`.
2. `todoc skills read --root demo --path process/superpowers/test-driven-development/SKILL.md` → `truncated: true`.

## Ожидаемое поведение

Свои скилы шагов укладываются в бюджет (подробности — в `references/`); для сторонних `flow-runner` велит `skills read --budget <N>` или дочитывать по `next_cursor`.

## Фактическое поведение

Из 10 обрезанных скилов шагов 5 — свои; правила дочитывания в `flow-runner` нет.

## Доказательства

Механическая сверка `.cache/procaudit.py`: 14 флоу, 10 обрезанных скилов шагов. Проба `probe_step_skills_budget`.

## Воздействие

Агент выполняет шаг по началу скила; второй вызов — если заметит `truncated`.

## Предложение по исправлению

1. Сжать 5 своих скилов до 4000 символов (вынести детали в `references/`).
2. `flow-runner`: «скил шага с `truncated: true` — дочитай `--budget 12000`».

## Заметки

- Поиск перед созданием (2026-12-12): `docs search --doc-type bug_report --scope all` по симптому — дубля нет.
- Проба `tools/bug_acceptance.py --only bug-flow-step-skills-exceed-read-budget`: `open`. Исправление — по команде владельца (правило «сначала баг-репорты»).
