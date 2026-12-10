---
id: doc:projects/todoc/bugs/archive/bug-docs-tree-depth-counts-from-dataset-root.md
title: "docs tree в раскладке projects считает глубину от корня датасета — документы проекта не видны при глубине 3"
doc_type: bug_report
lang: ru
created: 2026-12-06
updated: 2026-12-09
legacy_id: "BUG-101"
status: fixed
severity: "major"
agent_impact: ["friction"]
component: "engine"
found: "2026-12-06"
tags: ["bugs", "bug-report", "projects", "tree"]
---

# docs tree в раскладке projects считает глубину от корня датасета — документы проекта не видны при глубине 3

| Поле | Значение |
|---|---|
| Bug ID | bug-docs-tree-depth-counts-from-dataset-root |
| Компонент | engine: `docs tree` (`cli.py::_tree_items`, `within_depth`) |
| Обнаружено | 2026-12-06 — регрессия пробы [[bug-no-tag-listing-or-record-filter]] после переноса демо в `projects/` |
| Окружение | todoc 0.1.0, Python 3.11.2, Linux; демо в раскладке projects; ветка `arena/cb2cea85-todoc` |

## Сводка

`docs tree` по умолчанию режет дерево на глубине 3 от `--within` (по умолчанию `.`). В раскладке
`projects` два верхних уровня — служебные (`projects/<slug>/`), и `projects/todoc/bugs/x.md`
лежит на глубине 4: документы разделов проекта пропадают, остаются только папки. Тот же
запрос по плоскому датасету отдавал документы. `docs tree --tag-in tags` вернул 5 папок и
ни одного документа.

## Шаги воспроизведения

1. `todoc docs tree --root demo --project todoc --tag-in tags --view flat --fields id,kind`

## Ожидаемое поведение

Глубина целого дерева считается от папки проекта, как от корня в плоском датасете
(5 документов с тегом `tags`, как на `54fedac`).

## Фактическое поведение

5 папок (`projects`, `projects/todoc`, `…/bugs`, `…/ideas`, `…/plan`), 0 документов; без тега —
полное дерево проекта обрезано на уровне разделов.

## Доказательства

- Проба [[bug-no-tag-listing-or-record-filter]]: `docs tree --tag-in` → `kind` только `folder`.
- Сверка с worktree `54fedac`: 9 элементов, из них 5 документов.

## Воздействие

Навигация по проекту требует подбирать `--depth` или `--within projects/<slug>`; агент считает,
что документов нет. `agent_impact: friction`.

## Предложение по исправлению

При `--within .` в раскладке `projects` мерить глубину по `project_relative(path)`; явный
`--within` — как раньше.

## Заметки

- 2026-12-06 — найден и исправлен в той же сессии: `_tree_items.in_depth`, тест
  `tests/unit/test_scope_next_actions.py::test_docs_tree_depth_counts_from_the_project_folder`;
  пробы [[bug-no-tag-listing-or-record-filter]], [[bug-open-bugs-list-not-discoverable]] снова `fixed`.
- 2026-12-07 — закрыт автоматически: проба `tools/bug_acceptance.py` (bug-docs-tree-depth-counts-from-dataset-root) → `fixed` (docs tree --tag-in tags exit=0 documents=6); перенесён в `bugs/archive/` (`--close-fixed --apply`).
