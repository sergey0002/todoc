---
id: doc:projects/todoc/bugs/archive/bug-docs-new-omits-initial-status.md
title: "docs new не ставит начальный статус типам с allowed_statuses"
doc_type: bug_report
lang: ru
created: 2026-12-07
updated: 2026-12-09
legacy_id: "BUG-103"
status: fixed
severity: "minor"
agent_impact: ["friction"]
component: "engine"
found: "2026-12-07"
tags: ["bugs", "bug-report", "docs-new", "status", "templates"]
---

# docs new не ставит начальный статус типам с allowed_statuses

| Поле | Значение |
|---|---|
| Bug ID | bug-docs-new-omits-initial-status |
| Компонент | engine: `docs new` (`application/write.py::plan_document_creation`) |
| Обнаружено | 2026-12-07 — волна 5 плана code-documentation-sdd, исполняемый пример how-to «Спланировать идею» |
| Окружение | todoc 0.1.0, Python 3.11.2, Linux; демо в раскладке projects; ветка `arena/cb2cea85-todoc` |

## Сводка

`docs new` строит front matter из `id`, `title`, `doc_type`, `lang`, `created`, `updated` и
не добавляет `status`, хотя тип объявляет `allowed_statuses`. Свежая идея (`idea`), план
(`plan`), `after_plan`, `roadmap` и `state_doc` создаются без статуса, и первые же команды
жизненного цикла отказывают: `plan bind --set-status planned` и `docs status --set …`
возвращают `docs.no_status_field`. `plan portfolio` относит такой документ к фазе `unknown`.

## Шаги воспроизведения

1. `todoc docs new --root demo --project todoc --doc-type idea --title "Пример идеи" --dir projects/todoc/ideas --apply`
2. `todoc docs new --root demo --project todoc --doc-type plan --title "Пример плана" --dir projects/todoc/plan --apply`
3. `todoc plan bind --root demo --plan doc:projects/todoc/plan/primer-plana.md --idea doc:projects/todoc/ideas/primer-idei.md --set-status planned`

## Ожидаемое поведение

Документ типа со списком статусов создаётся в начальном статусе — первом из
`allowed_statuses` (`idea` → `captured`, `plan`/`roadmap`/`state_doc` → `active`,
`after_plan` → `deferred`); явный `status` из `--attributes-file` сохраняется. Шаг 3
показывает план привязки.

## Фактическое поведение

Шаг 3: exit 3, `docs.no_status_field: В front matter нет поля status — set не добавляет его
молча: doc:projects/todoc/ideas/primer-idei.md`. В шапке созданных файлов поля `status` нет.

## Доказательства

- `src/todoc/application/write.py::create_document_plan` — `fm_lines` без `status`;
  `plan_document_creation` только проверял `status` из `--attributes-file`, но не задавал его.
- Шаблоны типов front matter не содержат ([[bug-template-front-matter-duplicated]]), поэтому взять статус было неоткуда.
- Тип `idea`: `allowed_statuses = [captured, planned, in_progress, done, rejected, superseded]`.

## Воздействие

Агент, который ведёт идею по триаде `idea → plan → task`, спотыкается на первом же шаге
и вынужден дописывать `status` руками с `sync` (friction, ~1500 токенов на разбор отказа).
Пять типов демо затронуты: `after_plan`, `idea`, `plan`, `roadmap`, `state_doc`.

## Предложение по исправлению

В `plan_document_creation`: если тип объявляет `allowed_statuses`, а в `--attributes-file`
нет `status`, добавить `status: <первый допустимый>` до сборки шапки. Тест: `state_doc`
получает `active`, явный статус сохраняется, тип без статусов — без поля.

## Заметки

- 2026-12-07: исправлено в рабочем дереве — `plan_document_creation` ставит первый
  допустимый статус; тест `tests/cli/test_bugfixes.py::test_docs_new_starts_in_first_allowed_status`,
  проба `tools/bug_acceptance.py` bug-docs-new-omits-initial-status → `fixed`. Статус репорта — `open` до
  подтверждения владельцем.
- 2026-12-07 — закрыт автоматически: проба `tools/bug_acceptance.py` (bug-docs-new-omits-initial-status) → `fixed` (docs new --doc-type idea preview exit=0 status='captured'); перенесён в `bugs/archive/` (`--close-fixed --apply`).
