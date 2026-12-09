---
id: "doc:projects/todoc/bugs/archive/bug-skills-tree-project-layers-depth.md"
title: "skills tree в раскладке projects тратит глубину на префикс projects/<slug>/harness/skills и считает 1 раздел"
doc_type: bug_report
lang: ru
created: 2026-12-06
updated: 2026-12-09
legacy_id: "BUG-090"
status: fixed
severity: "major"
agent_impact: ["friction", "token_overrun"]
component: "engine"
found: "2026-12-06"
tags: ["bugs", "bug-report", "skills", "projects", "tree"]
---

# skills tree в раскладке projects тратит глубину на префикс projects/<slug>/harness/skills и считает 1 раздел

| Поле | Значение |
|---|---|
| Bug ID | bug-skills-tree-project-layers-depth |
| Компонент | engine (`src/todoc/application/skills.py`, `build_skills_tree`, ветка слоёв проектов) |
| Обнаружено | 2026-12-06 — проба переноса демо в `projects/` (план документирования кода, волна 0) |
| Окружение | todoc 0.1.0, Python 3.11.2, Linux; чекаут `arena/cb2cea85-todoc`; копия демо после `project migrate-flat --into todoc --extract-core` |

## Сводка

В раскладке `projects` скилы читаются слоями из `projects/<slug>/harness/skills/`,
пути считаются от DATA_ROOT. Глубина `--max-depth` (по умолчанию 6) отсчитывается
тоже от DATA_ROOT, и четыре уровня префикса `projects/<slug>/harness/skills`
съедают её: разделы `process/bmad`, `process/superpowers`, `coding/*` сворачиваются,
в ответе 11 скилов вместо 38. Счётчик `counts.sections` берёт первый компонент
пути раздела (`projects`) и показывает 1 вместо 3.

## Шаги воспроизведения

1. `rm -rf /tmp/d && cp -r demo /tmp/d` и исправить схему `term` по [[bug-migrate-flat-term-schema-glossary-path]].
2. `tools/todoc project migrate-flat --root /tmp/d --into todoc --extract-core` → `--apply --if-hash <plan_hash>`.
3. `tools/todoc skills tree --root /tmp/d --project todoc --output json` — посмотреть `meta.total`, `result.counts`.
4. Для сравнения: `tools/todoc skills tree --root demo --output json`.

## Ожидаемое поведение

Тот же срез, что и в плоском демо: `total: 38`, `counts: {skills: 39, sections: 3, muted: 1}`;
глубина считается от корня хранилища проекта.

## Фактическое поведение

Шаг 3: `total: 11`, `counts.sections: 1`; `bmad/`, `superpowers/`, `coding/env|git|review`
свёрнуты (`collapsed: true`). Шаг 4: `total: 38`, `sections: 3`.

## Доказательства

- `src/todoc/application/skills.py` — `build_skills_tree`: `within_depth(skill.path, scope, req.max_depth)`
  и `skills_fold(scope, req.max_depth, …)` получают пути от DATA_ROOT; `vault_counts(skills_list)`
  получает разделы с префиксом хранилища.
- `packages/skill-manager/src/skill_manager/tree.py:60-64` — `sections` = число разных
  `section.split("/")[0]`.

## Воздействие

После переноса в проекты агент видит неполный каталог скилов и вынужден повторять
вызов с `--max-depth 10` или `--within` (2–3 лишних вызова), счётчик разделов вводит
в заблуждение. `agent_impact: friction, token_overrun`.

## Предложение по исправлению

- В ветке слоёв: глубина считается от корня хранилища — к `max_depth` прибавляется
  число уровней префикса хранилища, ещё не покрытых `within`.
- `counts` считается по путям разделов без префикса хранилища.
- Тест на датасете с проектом: `total` и `counts.sections` совпадают с плоским хранилищем того же состава.

## Заметки

- 2026-12-06 — в плане документирования кода проблема была записана как шаг Задачи 3,
  но репорт сразу не заведён (нарушение правила 3); заведён задним числом.
- 2026-12-06, исправление: в `skills.build_skills_tree` для слоёв проектов глубина отсчитывается от корня хранилища (уровни префикса `projects/<slug>/harness/skills`, не покрытые `--within`, не тратят `--max-depth`), `counts.sections` считается по путям внутри хранилища. Тест `test_skills_tree_depth_and_sections_count_from_project_vault` в `tests/cli/test_cli_project.py`: слой проекта и то же хранилище через `--vault` дают одинаковый срез. Проверка: полный `pytest` 3118 passed, покрытие 100%; `validate --all` 0; linkcheck 0 broken; проба `tools/bug_acceptance.py --only 090` → `fixed` (на HEAD `1a2d5bc` → `open`). Не закоммичено (ветка `arena/cb2cea85-todoc`). Статус остаётся `open` до решения пользователя о закрытии.
- 2026-12-06 — исправление в коммите `54fedac`; после переноса демо в `projects/` проба `tools/bug_acceptance.py` → `fixed`, полный pytest 3125 passed, покрытие 100%. Статус `open` до подтверждения закрытия пользователем.
- 2026-12-07 — закрыт автоматически: проба `tools/bug_acceptance.py` (bug-skills-tree-project-layers-depth) → `fixed` (layer counts={'skills': 3, 'sections': 1, 'muted': 0} items=3; flat counts={'skills': 3, 'sections': 1, 'muted': 0} items=3); перенесён в `bugs/archive/` (`--close-fixed --apply`).
