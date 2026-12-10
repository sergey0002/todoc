---
id: doc:projects/todoc/bugs/bug-scope-flags-inconsistent.md
title: "флаги окна проектов есть не у всех команд чтения — tags list и plan portfolio молча читают весь датасет"
doc_type: bug_report
lang: ru
created: 2026-12-06
updated: 2026-12-09
legacy_id: "BUG-097"
status: "open"
severity: "minor"
agent_impact: ["friction"]
component: "engine"
found: "2026-12-06"
tags: ["bugs", "bug-report", "projects", "scope", "cli"]
---

# флаги окна проектов есть не у всех команд чтения — tags list и plan portfolio молча читают весь датасет

| Поле | Значение |
|---|---|
| Bug ID | bug-scope-flags-inconsistent |
| Компонент | engine: CLI (`tags list`, `plan portfolio`, `skills attach`, `status`, `docs flow render/walk`, `docs links/suggest`) |
| Обнаружено | 2026-12-06 — правка примеров AGENTS.md под раскладку projects |
| Окружение | todoc 0.1.0, Python 3.11.2, Linux; демо в раскладке projects (5 проектов, ~560 документов); ветка `arena/cb2cea85-todoc` |

## Сводка

В раскладке `projects` окно по умолчанию — только `core`; `docs`/`records`/`skills`
принимают `--project/--projects/--all-projects`. `tags list` и `plan portfolio` таких флагов
не имеют и молча читают **весь** датасет (503 тега всех проектов при окне `core`), без
`meta.scope` в ответе. Агент не может ни сузить их до проекта, ни понять, что окно не
применилось; пример `tags list --root demo --project todoc` падает `No such option`.

## Шаги воспроизведения

1. `todoc tags list --root demo --project todoc` → exit 2, `No such option '--project'`.
2. `todoc tags list --root demo` → 503 тега, хотя окно — `core`.

## Ожидаемое поведение

Единый набор флагов окна у всех команд чтения проектного содержимого и `meta.scope` в ответе
(или явная пометка «команда работает по всему датасету» в `--help`).

## Фактическое поведение

Флагов нет; в ответе нет признака, какое окно применено.

## Доказательства

- Падение `tests/unit/test_published_examples.py::test_published_examples_run[AGENTS.md]` после
  добавления `--project todoc` к примерам (2026-12-06).

## Воздействие

Непредсказуемые срезы данных в мульти-проектном датасете. `agent_impact: friction`.

## Предложение по исправлению

Добавить флаги окна к `tags list`, `plan portfolio` (и сверить остальные команды чтения
тестом по дереву Click: команда читает документы → у неё есть флаги окна).

## Заметки

- 2026-12-06 — найден; в AGENTS.md флаг у этих команд убран.
- 2026-12-06 — то же у `status`: `status --root demo --all-projects` → `usage.error` (`No such option`); счётчики `status` всегда по всему датасету.
- 2026-12-07 — обратный вариант того же разрыва у `docs flow render`/`docs flow walk`: флагов окна нет,
  а окно по умолчанию (`core`) применяется — запись проекта не видна. Шаги:
  `todoc docs flow render --root demo --id agent_flow:todoc-doc-sync` → `docs.flow_not_found`;
  с `--project todoc` → `usage.error` (`No such option '--project'`); работает только
  `TODOC_PROJECT=todoc todoc docs flow render …`. Так же без флагов окна `docs links` и
  `docs suggest` (сужение — только `--within`). Список команд для теста по дереву Click из
  «Предложения» дополняется этими четырьмя.
- 2026-12-07 — добавлена проба `probe_bug_097` в `tools/bug_acceptance.py` (живой демо-датасет, только чтение): статус `open` — `--project` отклоняют `tags list`, `plan portfolio`, `status`, `docs links`, `docs flow walk`.
