---
id: doc:projects/todoc/bugs/bug-agent-flows-skip-bug-report-step.md
title: "Флоу исполнения task-exec, team-task и dev-lifecycle не имеют шага баг-репорта — дефект чинится молча"
doc_type: bug_report
lang: ru
created: 2026-12-12
updated: 2026-12-12
status: triaged
severity: major
agent_impact: friction
component: demo
found: "2026-12-12"
tokens_extra_est: 300
tags: [bugs, bug-report, process-audit, agent-flow, bug-lifecycle]
---

# Флоу исполнения task-exec, team-task и dev-lifecycle не имеют шага баг-репорта — дефект чинится молча

| Поле | Значение |
|---|---|
| Bug ID | bug-agent-flows-skip-bug-report-step |
| Компонент | demo: `records/agent_flows/{task-exec,team-task,dev-lifecycle}.json` |
| Обнаружено | 2026-12-12 — [аудит процессов](../audits/process-registry-audit.md), находка P3; план [[process-registry-and-audit]] |
| Окружение | todoc 0.1.0, master `bc33157`, Linux (песочница Arena), демо в раскладке projects |

## Сводка

Правило 2 `AGENTS.md` («сломалось — фиксируй баг-репорт, чини») и правило владельца «сначала баг-репорты, исправления — отдельной командой» не отражены во флоу исполнения. В `task-exec` узел `fix` — «найди причину падения… и почини»; в `team-task` и `dev-lifecycle` шага баг-репорта нет вовсе. Агент, идущий по флоу, чинит дефект вне задачи молча — без репорта и пробы.

## Шаги воспроизведения

1. `todoc flows step --root demo --project todoc --id agent_flow:task-exec --at fix` → prompt без баг-репорта.
2. `grep -l "bug_report\|баг-репорт" demo/projects/todoc/records/agent_flows/*.json` → пусто.

## Ожидаемое поведение

Во флоу исполнения есть развилка «дефект вне задачи?» → узел баг-репорта (поиск дубля, `docs new --doc-type bug_report`, проба) → `ask-user` «чинить сейчас или отдельной командой».

## Фактическое поведение

Ни один из трёх флоу не упоминает баг-репорт; единственный флоу с ним — `doc-intake-one`.

## Доказательства

Проба `probe_flows_bug_report_step`: `flows without a bug-report step: [task-exec, team-task, dev-lifecycle]`.

## Воздействие

Дефекты, найденные по ходу задач, теряются или чинятся без следа; пробы для регрессии не появляются.

## Предложение по исправлению

Узел `defect` (вопрос) и `bug-report` (action, скил `process/bug-report` из волны 1 плана) в трёх флоу; ветка в узел `fix` только для дефектов самой задачи.

## Заметки

- Поиск перед созданием (2026-12-12): `docs search --doc-type bug_report --scope all` по симптому — дубля нет.
- Проба `tools/bug_acceptance.py --only bug-agent-flows-skip-bug-report-step`: `open`. Исправление — по команде владельца (правило «сначала баг-репорты»).
