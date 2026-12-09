---
id: doc:projects/todoc/bugs/archive/bug-next-actions-drop-project-scope.md
title: "next_actions теряют --project — повтор команды из подсказки уходит в окно core и падает"
doc_type: bug_report
lang: ru
created: 2026-12-06
updated: 2026-12-09
legacy_id: "BUG-100"
status: fixed
severity: "major"
agent_impact: ["friction", "token_overrun"]
component: "engine"
found: "2026-12-06"
tags: ["bugs", "bug-report", "projects", "next-actions", "scope"]
---

# next_actions теряют --project — повтор команды из подсказки уходит в окно core и падает

| Поле | Значение |
|---|---|
| Bug ID | bug-next-actions-drop-project-scope |
| Компонент | engine: `cli.py` — `next_actions` всех команд со скоупом |
| Обнаружено | 2026-12-06 — регрессия пробы [[bug-docs-read-headings-bypass-budget]] после переноса демо в `projects/` |
| Окружение | todoc 0.1.0, Python 3.11.2, Linux; демо в раскладке projects; ветка `arena/cb2cea85-todoc` |

## Сводка

Команды собирают `next_actions[].argv` из своих аргументов, но без флагов окна
(`--project/--projects/--all-projects/--no-core`). В раскладке `projects` окно по умолчанию —
`core`, поэтому повтор подсказки (`docs read … --fields tags,related,headings`) ищет документ
только в `core` и падает `exit 4`, хотя исходный вызов с `--project todoc` прошёл.

## Шаги воспроизведения

1. `todoc docs read --root demo --project todoc --id doc:projects/todoc/archive/plan/bmad-wave-planning-skills.md --budget 120`
2. Выполнить `next_actions[0].argv` как есть.

## Ожидаемое поведение

Подсказки несут окно исходного вызова; повтор работает без правок.

## Фактическое поведение

В argv нет `--project todoc`; повтор → `exit 4` (документ вне окна). Проба [[bug-docs-read-headings-bypass-budget]] → `open`
(`retry_exit=4`).

## Доказательства

- Вывод сессии 2026-12-06 (argv подсказки без флага окна).
- Подсказки `flows step` из того же ответа — тоже без флага.

## Воздействие

Контракт «выполни next_action» ломается во всех мульти-проектных датасетах, если окно задано
флагом, а не `TODOC_PROJECT`. `agent_impact: friction, token_overrun`.

## Предложение по исправлению

Одна точка: при выводе конверта дописывать флаги окна текущего вызова в каждую подсказку
`todoc …`, если её команда принимает флаги скоупа и своих флагов окна в argv нет.

## Заметки

- 2026-12-06 — найден и исправлен в той же сессии: `cli.emit` → `_carry_scope`, тесты
  `tests/unit/test_scope_next_actions.py`, проба `probe_bug_100`.
- 2026-12-07 — закрыт автоматически: проба `tools/bug_acceptance.py` (bug-next-actions-drop-project-scope) → `fixed` (next_action carries --project=True retry_exit=0); перенесён в `bugs/archive/` (`--close-fixed --apply`).
