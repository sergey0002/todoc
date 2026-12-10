---
id: doc:projects/todoc/bugs/archive/bug-skills-import-default-vault-ignores-projects.md
title: "skills import кладёт скилы мимо хранилища проектов"
doc_type: bug_report
lang: ru
created: 2026-12-07
updated: 2026-12-09
legacy_id: "BUG-106"
status: fixed
severity: "major"
agent_impact: ["friction"]
component: "cli"
found: "2026-12-07"
tags: ["bugs", "bug-report", "skills", "import", "projects"]
---

# skills import кладёт скилы мимо хранилища проектов

| Поле | Значение |
|---|---|
| Bug ID | bug-skills-import-default-vault-ignores-projects |
| Компонент | cli: `skills import` (`cli.py::skills_import`) |
| Обнаружено | 2026-12-07 — волна 5 плана code-documentation-sdd, how-to по подключению агента |
| Окружение | todoc 0.1.0, Python 3.11.2, Linux; демо в раскладке projects; ветка `arena/cb2cea85-todoc` |

## Сводка

`skills import` по умолчанию пишет в хранилище `skills/` от корня датасета (`--vault skills`).
В раскладке projects `skills tree`/`skills read` читают только `projects/<slug>/harness/skills`,
поэтому импортированный скил агенту не виден, хотя команда отвечает `applied: true`.

## Шаги воспроизведения

1. Папка `ext/review-checklist/SKILL.md` с `name`/`description`.
2. `todoc skills import --root demo --src ext/review-checklist --into docs/review` (предпросмотр).
3. `todoc skills tree --root demo --query review-checklist` после `--apply`.

## Ожидаемое поведение

Без `--vault` скил попадает в хранилище, которое читает `skills tree`: в раскладке projects —
общий `projects/core/harness/skills/` (в плоской раскладке — `skills/`, как раньше).

## Фактическое поведение

Шаг 2: `imported[0].path = "skills/docs/review/review-checklist"` — папка вне проектов. Шаг 3:
скила нет в дереве.

## Доказательства

- `cli.py::skills_import` — `@click.option("--vault", default="skills")`.
- `application/skills.py::scan_skill_layers` читает `project_vault(project)` =
  `projects/<slug>/harness/skills` для каждого активного проекта.

## Воздействие

Агент импортирует скил, получает успех и не находит его — повторные вызовы и ручной перенос
папки (friction).

## Предложение по исправлению

`--vault` по умолчанию `None`: в раскладке projects — `projects/core/harness/skills`, в плоской —
`skills`. Тест `tests/cli/test_cli_skills_import.py::test_import_default_vault_follows_projects_layout`.

## Заметки

- 2026-12-07: исправлено в рабочем дереве; проба bug-skills-import-default-vault-ignores-projects → `fixed`. Статус репорта — `open` до
  подтверждения владельцем. Скил проекта по-прежнему ставится явным
  `--vault projects/<slug>/harness/skills`.
- 2026-12-07 — закрыт автоматически: проба `tools/bug_acceptance.py` (bug-skills-import-default-vault-ignores-projects) → `fixed` (skills import preview exit=0 path='projects/core/harness/skills/docs/probe/probe-106'); перенесён в `bugs/archive/` (`--close-fixed --apply`).
