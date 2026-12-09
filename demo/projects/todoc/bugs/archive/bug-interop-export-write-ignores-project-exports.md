---
id: doc:projects/todoc/bugs/archive/bug-interop-export-write-ignores-project-exports.md
title: "interop export --write не принимает exports проекта"
doc_type: bug_report
lang: ru
created: 2026-12-07
updated: 2026-12-09
legacy_id: "BUG-105"
status: fixed
severity: "major"
agent_impact: ["friction"]
component: "cli"
found: "2026-12-07"
tags: ["bugs", "bug-report", "interop", "exports", "projects", "staleness"]
---

# interop export --write не принимает exports проекта

| Поле | Значение |
|---|---|
| Bug ID | bug-interop-export-write-ignores-project-exports |
| Компонент | cli: `interop export` (`cli.py::interop_export`) |
| Обнаружено | 2026-12-07 — волна 5 плана code-documentation-sdd: разбор `stale` = 11 перед задачей 22 |
| Окружение | todoc 0.1.0, Python 3.11.2, Linux; демо в раскладке projects; ветка `arena/cb2cea85-todoc` |

## Сводка

`interop export --write` принимает только путь `exports/…` от корня датасета. В раскладке
projects экспорты живут в `projects/<slug>/exports/`, и перегенерировать их нельзя:
`interop.write_outside_exports`. Перенос демо (`migrate-flat`, [[bug-move-rewrites-source-provenance]]..098) оставил
4 экспорта в `projects/todoc/exports/`, а их записи-источники уехали в проект `shop-demo` —
`stale` показывал 10 `staleness.dependency_missing`, и исправить это штатной командой было
невозможно.

## Шаги воспроизведения

1. `todoc interop export --root demo --kind dmn --id rule:no-funds-v1 --write projects/shop-demo/exports/dmn-no-funds-v1.md`
2. `todoc stale --root demo --project todoc` (до исправления демо)

## Ожидаемое поведение

Экспорт пишется в папку `exports/` проекта так же, как в корневую: `projects/<slug>/exports/<файл>`
— законная цель (раскладка projects, `state/18-agent-state-and-context.md`).

## Фактическое поведение

Шаг 1: exit 2, `interop.write_outside_exports: --write принимает путь только внутри exports/:
'projects/shop-demo/exports/dmn-no-funds-v1.md'`. Шаг 2: `stale: 11` — 10 отсутствующих
зависимостей экспортов и 1 изменившаяся секция (`toggleable-rules`, переписанные переносом
ссылки).

## Доказательства

- `src/todoc/cli.py::interop_export` — проверка `rel.startswith("exports/")`.
- `derived_from` экспортов указывал на `projects/todoc/records/{flows,rules}/…`, а записи лежат в
  `projects/shop-demo/records/…`.

## Воздействие

Агент не может обновить derived-артефакт после переноса и либо правит его руками (ломая
контракт «экспорт генерируется»), либо оставляет `stale` красным (friction; гейт `stale = 0`
задачи 22 плана недостижим).

## Предложение по исправлению

Разрешить `--write` внутри `exports/` и `projects/<slug>/exports/` (`_is_exports_path`). Тест
`tests/cli/test_cli_interop.py::test_write_accepts_project_exports_folder`.

## Заметки

- 2026-12-07: исправлено в рабочем дереве; экспорты демо перегенерированы в
  `projects/shop-demo/exports/`, старые удалены; `stale --reanchor` для
  `plan/toggleable-rules-implementation.md` (изменились только пути ссылок). `stale` = 0 во
  всех проектах. Проба bug-interop-export-write-ignores-project-exports → `fixed`. Статус репорта — `open` до подтверждения владельцем.
- 2026-12-07 — закрыт автоматически: проба `tools/bug_acceptance.py` (bug-interop-export-write-ignores-project-exports) → `fixed` (interop export --write projects/shop-demo/exports/… preview exit=0 codes=[]); перенесён в `bugs/archive/` (`--close-fixed --apply`).
