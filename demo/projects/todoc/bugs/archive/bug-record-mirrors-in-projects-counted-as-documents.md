---
id: doc:projects/todoc/bugs/archive/bug-record-mirrors-in-projects-counted-as-documents.md
title: "JSON-зеркала под projects/<slug>/records/ считаются авторскими документами — plan portfolio получает 6 фаз unknown"
doc_type: bug_report
lang: ru
created: 2026-12-06
updated: 2026-12-09
legacy_id: "BUG-099"
status: fixed
severity: "major"
agent_impact: ["friction"]
component: "engine"
found: "2026-12-06"
tags: ["bugs", "bug-report", "projects", "portfolio", "records"]
---

# JSON-зеркала под projects/<slug>/records/ считаются авторскими документами — plan portfolio получает 6 фаз unknown

| Поле | Значение |
|---|---|
| Bug ID | bug-record-mirrors-in-projects-counted-as-documents |
| Компонент | engine: `application/documents.py::document_origin` (`plan portfolio`, `docs list --origin`, волны) |
| Обнаружено | 2026-12-06 — регрессия пробы [[bug-no-plans-ideas-implementation-overview]] в `tools/bug_acceptance.py` после переноса демо в `projects/` |
| Окружение | todoc 0.1.0, Python 3.11.2, Linux; демо в раскладке projects; ветка `arena/cb2cea85-todoc` |

## Сводка

`document_origin` отличает JSON-зеркала записей от авторских документов по префиксу пути
`records/`. В раскладке `projects` зеркала лежат в `projects/<slug>/records/documents/` —
префикс не совпадает, и 6 зеркал `*-after.json` попадают в `plan portfolio` как
`after_plan` без статуса (фаза `unknown`), в `docs list --origin document` — как документы.

## Шаги воспроизведения

1. `todoc project migrate-flat --root demo --into todoc --extract-core --apply --if-hash <h>`.
2. `todoc plan portfolio --root demo --fields id,doc_type,phase --limit 1000`.

## Ожидаемое поведение

Как в плоском датасете: 6 `after_plan` с фазой `deferred`, зеркала исключены.

## Фактическое поведение

12 `after_plan`, из них 6 — `doc:projects/todoc/records/documents/*-after.json` с фазой `unknown`;
проба [[bug-no-plans-ideas-implementation-overview]] → `open` (`after_plan phased=False (12)`).

## Доказательства

- Сверка с worktree `54fedac` (плоский демо): 6 элементов, все `deferred`.
- `src/todoc/application/documents.py:38` — `doc["path"].startswith("records/")`.

## Воздействие

Портфель и волновые проверки шумят ложными «неизвестными фазами» во всех мульти-проектных
датасетах. `agent_impact: friction`.

## Предложение по исправлению

Сравнивать путь внутри проекта (`project_relative(path) or path`), тест на оба вида путей.

## Заметки

- 2026-12-06 — найден и исправлен в той же сессии: `document_origin` через `project_relative`,
  тест `tests/unit/test_project_scope.py::test_document_origin_sees_record_mirrors_inside_projects`,
  проба `probe_bug_099`.
- 2026-12-07 — закрыт автоматически: проба `tools/bug_acceptance.py` (bug-record-mirrors-in-projects-counted-as-documents) → `fixed` (after_plan documents=6 record mirrors counted as documents=0); перенесён в `bugs/archive/` (`--close-fixed --apply`).
