---
id: "doc:projects/todoc/bugs/bug-cli-returns-windows-paths-with-backslash.md"
title: "CLI возвращает Windows-пути с backslash в JSON вместо POSIX"
doc_type: bug_report
lang: ru
created: 2026-11-28
updated: 2026-12-09
tags: [bugs, bug-report, windows, paths]
legacy_id: BUG-032
status: open
severity: minor
agent_impact: friction
tokens_extra_est: 800
component: cli
found: 2026-11-28
---

# CLI возвращает Windows-пути с backslash в JSON вместо POSIX

| Поле | Значение |
|---|---|
| Bug ID | bug-cli-returns-windows-paths-with-backslash |
| Компонент | cli (`src/todoc/cli.py:961`, `src/todoc/application/changes.py:164`) |
| Обнаружено | 2026-11-28 — тест `test_change_open_files_resolve_note` падает на Windows |
| Окружение | todoc 0.1.0, Python 3.14.3, Windows 11 |

## Сводка

CLI возвращает пути в JSON-выводе с нативными разделителями платформы (backslash на Windows), вместо нормализованных POSIX-путей (forward slash). Это ломает кроссплатформенные тесты и усложняет работу агентов, которые ожидают единый формат путей.

## Шаги воспроизведения

1. `python -m pytest tests/cli/test_bugfixes.py::test_change_open_files_resolve_note -v`
2. `python -m pytest tests/cli/test_cli_changes.py::test_open_reports_path_and_status -v`

Оба теста падают из-за несовпадения путей: CLI возвращает `changes\pervoe\change.json`, тест ожидает `changes/pervoe/change.json`.

## Ожидаемое поведение

Все пути в JSON-выводе CLI должны быть в POSIX формате (forward slash), независимо от платформы. Это обеспечивает:
- Кроссплатформенную совместимость тестов
- Детерминированный контракт для агентов
- Корректную работу `explain-path` и других команд, принимающих пути

## Фактическое поведение

CLI использует `Path.relative_to()` который возвращает нативный `Path` с платформенно-зависимым разделителем. На Windows это backslash.

Код в `cli.py:961`:
```python
"path": str(record_path(ctx.root, record["record_id"]).relative_to(ctx.root)),
```

Код в `changes.py:164`:
```python
str(record_path(root, change_id).relative_to(root))
```

## Доказательства

```
$ python -m pytest tests/cli/test_cli_changes.py::test_open_reports_path_and_status -v
...
AssertionError: assert 'changes\\pervoe\\change.json' == 'changes/pervoe/change.json'

$ python -m pytest tests/cli/test_bugfixes.py::test_change_open_files_resolve_note -v
...
AssertionError: ./proposal.md
```

## Воздействие

- Тесты падают на Windows, ломает CI.
- Агенты, парсящие JSON, получают неожиданные пути и должны нормализовывать их сами.
- `severity: minor` — функциональность работает, но контракт API нарушен.
- `agent_impact: friction` — требует обходных путей в тестах и агентах.

## Предложение по исправлению

Нормализовать все пути к POSIX при выводе в JSON. В `cli.py` и `changes.py` использовать `.as_posix()` вместо `str()`:

```python
# cli.py:961
"path": record_path(ctx.root, record["record_id"]).relative_to(ctx.root).as_posix(),

# changes.py:164
record_path(root, change_id).relative_to(root).as_posix()
```

Также проверить другие места в CLI, где пути возвращаются в JSON (например, `docs_read`, `records_create`, `index_status` и др.).

Проверка: после фикса оба теста проходят на Windows и Linux.

## Заметки

- Дублирует по сути [[bug-windows-path-separator-test-failure]] (тест падает из-за того же корневого причины).
- [[bug-windows-path-separator-test-failure]] — про конкретный тест, bug-cli-returns-windows-paths-with-backslash — про общий контракт CLI.
- Связан с [[bug-no-runtime-contract-for-windows-wsl-harness]] (Windows runtime контракт) — нормализация путей часть кроссплатформенного контракта.
- Поиск перед созданием: `--type bug_report --query path` → [[bug-cyrillic-slug-docs-new]], [[bug-config-location-unicode-escape]], [[bug-history-journal-git-pollution]], `--query windows` → [[bug-docs-tree-silent-truncation]], [[bug-docs-read-full-ignores-budget]], [[bug-docs-search-empty-query]], [[bug-records-list-wrong-namespace]], [[bug-no-runtime-contract-for-windows-wsl-harness]], [[bug-windows-path-separator-test-failure]], `--query separator` → 0.
