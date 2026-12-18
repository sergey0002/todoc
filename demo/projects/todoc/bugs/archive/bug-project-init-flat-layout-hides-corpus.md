---
id: "doc:projects/todoc/bugs/archive/bug-project-init-flat-layout-hides-corpus.md"
title: "project init в плоском датасете молча переключает раскладку и прячет все документы"
doc_type: bug_report
lang: ru
created: 2026-12-06
updated: 2026-12-17
legacy_id: "BUG-087"
status: fixed
severity: "major"
agent_impact: ["friction", "token_overrun"]
component: "engine"
found: "2026-12-06"
tags: ["bugs", "bug-report", "project-init", "projects", "layout"]
---

# project init в плоском датасете молча переключает раскладку и прячет все документы

| Поле | Значение |
|---|---|
| Bug ID | bug-project-init-flat-layout-hides-corpus |
| Компонент | engine (`application/project_scope.py:41-51` `dataset_layout`, `application/project_admin.py:113-137` — `plan_project_init`/`apply_project_init`) |
| Обнаружено | 2026-12-06 — разведка для плана документирования кода: проба «создать проект прямо в демо» |
| Окружение | todoc 0.1.0, Python 3.11.2, Linux; копия датасета `demo` в `/tmp/democopy` |

## Сводка

`todoc project init <slug>` в плоском датасете (`layout: legacy_flat`, без явного
`layout` в `dataset.json`) создаёт `projects/<slug>/`. Раскладка автоматически
определяется как `projects` (по наличию папки), и все существующие документы вне
`projects/` выпадают из окна по умолчанию: `docs list` возвращает 0 вместо 550.
Предпросмотр об этом не предупреждает.

## Шаги воспроизведения

1. `rm -rf /tmp/democopy && cp -r demo /tmp/democopy`
2. `tools/todoc project init todoc --root /tmp/democopy --preview` — запомнить `plan_hash`.
3. `tools/todoc project init todoc --root /tmp/democopy --apply --if-hash <plan_hash>`
4. `tools/todoc docs list --root /tmp/democopy --limit 3`
5. `tools/todoc validate --root /tmp/democopy --all`

## Ожидаемое поведение

Предпросмотр `project init` в плоском датасете сообщает о смене раскладки и её
последствиях (N документов окажутся вне проектов) и предлагает
`project migrate-flat --into <slug>`; запись без явного флага согласия
(например, `--allow-layout-switch`) отклоняется кодом вроде `project.layout_switch`.

## Фактическое поведение

- Шаг 2: `ok: true`, в результате только `files`/`dirs`/`plan_hash`; диагностик и
  `guidance` нет.
- Шаг 4: `total: 0`, `items: []` (до шага 3 — 550 документов).
- Шаг 5: 23 предупреждения `layout.outside_projects` (по одному на корневой раздел).
- `docs list --all-projects` видит все 550 — данные целы, но окно по умолчанию пустое.

## Доказательства

- `src/todoc/application/project_scope.py:51` — `return "projects" if (root / PROJECTS_DIR).is_dir() else "legacy_flat"`.
- `src/todoc/application/project_scope.py:150-155` — `scope_allows`: файл без проекта
  виден только при `legacy_flat`.
- Вывод шагов 2–5 выше (сессия 2026-12-06).

## Воздействие

Агент, выполнивший рекомендованный `project init`, видит «пустой» датасет и
начинает искать пропавшие документы: 4–6 лишних вызовов (`status`, `docs list`,
`validate`, `project show`, `--all-projects`) и риск ошибочных действий по
«восстановлению». `agent_impact: friction, token_overrun`.

## Предложение по исправлению

- `project init`: если `dataset_layout(root) == "legacy_flat"` и в корне есть
  индексируемые документы вне `projects/`, предпросмотр добавляет диагностику
  `project.layout_switch` (severity `warning`) с числом затронутых документов и
  `next_actions` → `project migrate-flat --into <slug>`; `--apply` без
  `--allow-layout-switch` отклоняется (exit 2).
- Код и подсказка — в `src/todoc/data/guidance/ru.json`; CLI-тест на предупреждение
  и отказ; 100 % веток.

## Заметки

- 2026-12-06 — репорт заведён при разведке плана
  [документирования кода](../../archive/plan/code-documentation-sdd.md) (волна 0). Связан с
  [[bug-migrate-flat-term-schema-glossary-path]]: штатный обход (`migrate-flat`) на демо тоже не проходит.
- 2026-12-06, исправление: `project init` в плоском датасете с контентом и без явного `layout` в `dataset.json` показывает `result.layout_switch` (`from/to/entries_outside/documents_outside`), warning `project.layout_switch` с guidance и `next_actions` (`migrate-flat --into <slug>` или `--allow-layout-switch`); `--apply` без согласия отказывает кодом `project.layout_switch`, ничего не записав. Общий хелпер `entries_outside_projects` в `validator.py`, логика — `project_admin._layout_switch`. Тесты `tests/cli/test_project_init_layout_switch.py`. Проверка: полный `pytest` 3118 passed, покрытие 100%; `validate --all` 0; linkcheck 0 broken; проба `tools/bug_acceptance.py --only 087` → `fixed` (на HEAD `1a2d5bc` → `open`). Не закоммичено (ветка `arena/cb2cea85-todoc`). Статус остаётся `open` до решения пользователя о закрытии.
- 2026-12-06 — исправление в коммите `54fedac`; после переноса демо в `projects/` проба `tools/bug_acceptance.py` → `fixed`, полный pytest 3125 passed, покрытие 100%. Статус `open` до подтверждения закрытия пользователем.
- 2026-12-07 — закрыт автоматически: проба `tools/bug_acceptance.py` (bug-project-init-flat-layout-hides-corpus) → `fixed` (preview switch=True codes=['project.layout_switch']; apply exit=3 ['project.layout_switch']); перенесён в `bugs/archive/` (`--close-fixed --apply`).
