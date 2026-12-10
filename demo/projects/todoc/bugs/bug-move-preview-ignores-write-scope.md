---
id: doc:projects/todoc/bugs/bug-move-preview-ignores-write-scope.md
title: "docs move — предпросмотр проходит в любом окне проектов, а apply отказывает; перенос в core не описан"
doc_type: bug_report
lang: ru
created: 2026-12-06
updated: 2026-12-09
legacy_id: "BUG-094"
status: "open"
severity: "major"
agent_impact: ["friction", "token_overrun"]
component: "engine"
found: "2026-12-06"
tokens_extra_est: 6000
tags: ["bugs", "bug-report", "move", "projects", "scope"]
---

# docs move — предпросмотр проходит в любом окне проектов, а apply отказывает; перенос в core не описан

| Поле | Значение |
|---|---|
| Bug ID | bug-move-preview-ignores-write-scope |
| Компонент | engine: `docs move`, окно проектов (`project_scope.ensure_writable`) |
| Обнаружено | 2026-12-06 — перенос `references/` скила из проекта todoc в core |
| Окружение | todoc 0.1.0, Python 3.11.2, Linux; демо в раскладке projects (5 проектов, ~560 документов); ветка `arena/cb2cea85-todoc` |

## Сводка

Перенос документа из проекта в `core` (или между проектами) требует, чтобы оба проекта были
**открыты на запись**. Предпросмотр этого не проверяет: он возвращает `plan_hash` с
`--all-projects`, `--project todoc` и `--project core`, а `--apply` с тем же хешем отказывает
(`project.all_projects_readonly`, `project.core_readonly`, `project.out_of_scope`).
Рабочий вариант — `--projects 'core|todoc'` (core назван явно) — нигде не подсказан:
guidance `project.core_readonly` предлагает `--project core`, который ломается на источнике.

## Шаги воспроизведения

1. `todoc docs move --root demo --project core --from projects/todoc/references/workflow.md --to projects/core/harness/skill/references/workflow.md` → ok, `plan_hash`.
2. То же с `--apply --if-hash <h>` → `project.out_of_scope` (todoc вне окна).
3. С `--project todoc` → предпросмотр ok, apply → `project.core_readonly`.

## Ожидаемое поведение

Предпросмотр проверяет окно записи для источника и цели и сразу отвечает тем же кодом,
что и apply; guidance для переноса между проектами называет `--projects '<цель>|<источник>'`.

## Фактическое поведение

Три пары «предпросмотр ok → apply отказ» по ~45 с каждая, прежде чем найден рабочий флаг.

## Доказательства

- `src/todoc/application/project_scope.py:232` (`ensure_writable`) вызывается только на записи.
- Вывод CLI сессии 2026-12-06 (коды выше).

## Воздействие

Лишние вызовы и минуты ожидания; агент делает вывод, что перенос в core невозможен.
`agent_impact: friction, token_overrun` (~6000 токенов).

## Предложение по исправлению

В `docs move` (и других plan-командах) применять `check_write_paths` к read-set/write-set
на предпросмотре; в guidance `project.core_readonly` и `project.out_of_scope` добавить вариант
`--projects 'core|<slug>'`.

## Заметки

- 2026-12-06 — найден; обход: `--projects 'core|todoc'`.
- 2026-12-07 — добавлена проба `probe_bug_094` в `tools/bug_acceptance.py` (временный датасет): статус `open` — preview `plan_hash`, apply → `project.out_of_scope`.
