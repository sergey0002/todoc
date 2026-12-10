---
id: "doc:projects/todoc/bugs/archive/bug-windows-path-separator-test-failure.md"
title: "Тест test_open_reports_path_and_status падает на Windows из-за разделителей путей"
doc_type: bug_report
lang: ru
created: 2026-11-28
updated: 2026-12-10
tags: [bugs, bug-report, windows, tests]
legacy_id: BUG-031
status: fixed
severity: minor
agent_impact: friction
tokens_extra_est: 500
component: tests
found: 2026-11-28
---

# Тест test_open_reports_path_and_status падает на Windows из-за разделителей путей

| Поле | Значение |
|---|---|
| Bug ID | bug-windows-path-separator-test-failure |
| Компонент | tests (`tests/cli/test_cli_changes.py:61`) |
| Обнаружено | 2026-11-28 — запуск `python -m pytest tests/cli/test_cli_changes.py -v` |
| Окружение | todoc 0.1.0, Python 3.14.3, Windows 11 |

## Сводка

Тест `test_open_reports_path_and_status` в `tests/cli/test_cli_changes.py:61` ожидает путь с forward slash (`changes/pervoe/change.json`), но на Windows CLI возвращает путь с backslash (`changes\pervoe\change.json`). Тест падает с `AssertionError`.

## Шаги воспроизведения

1. `python -m pytest tests/cli/test_cli_changes.py::test_open_reports_path_and_status -v`

## Ожидаемое поведение

Тест должен проходить на всех платформах. Пути в JSON-выводе CLI должны быть нормализованы к forward slash (POSIX стиль) для кроссплатформенной совместимости, либо тест должен использовать `os.path.normpath` / `Path.as_posix()` для сравнения.

## Фактическое поведение

```
FAILED tests/cli/test_cli_changes.py::test_open_reports_path_and_status - AssertionError: assert 'changes\\pervoe\\change.json' == 'changes/pervoe/change.json'
```

CLI возвращает Windows-пути с backslash, тест ожидает forward slash.

## Доказательства

```
$ python -m pytest tests/cli/test_cli_changes.py::test_open_reports_path_and_status -v
...
tests\cli\test_cli_changes.py:61: in test_open_reports_path_and_status
    assert data["path"] == "changes/pervoe/change.json"
AssertionError: assert 'changes\\pervoe\\change.json' == 'changes/pervoe/change.json'
```

Код теста: `tests/cli/test_cli_changes.py:61`
CLI код: `src/todoc/application/changes.py` (функция `open_change` / `record_path`)

## Воздействие

- Тест падает на Windows, ломает CI на Windows-раннерах.
- Агент не может использовать `pytest` для верификации изменений на Windows без обходных путей.
- `severity: minor` — только тест, функциональность работает корректно.
- `agent_impact: friction` — требует ручного запуска/проверки вместо автоматического теста.

## Предложение по исправлению

Вариант 1 (рекомендуемый): Нормализовать пути в CLI к POSIX (forward slash) в `application/changes.py` при возврате в JSON. Пути в данных должны быть платформонезависимыми.

Вариант 2: Исправить тест, используя `Path(data["path"]).as_posix() == "changes/pervoe/change.json"` или `os.path.normpath`.

Вариант 1 предпочтительнее — он фиксирует контракт CLI: пути в API всегда POSIX.

Проверка: после фикса тест проходит на Windows и Linux.

## Заметки

- Аналогичная проблема может встречаться в других тестах, сравнивающих пути.
- Поиск перед созданием: `--type bug_report --query path` → [[bug-cyrillic-slug-docs-new]] (cyrillic slug), [[bug-config-location-unicode-escape]] (unicode escape location), [[bug-history-journal-git-pollution]] (git status), `--query windows` → [[bug-docs-tree-silent-truncation]], [[bug-docs-read-full-ignores-budget]], [[bug-docs-search-empty-query]], [[bug-records-list-wrong-namespace]], [[bug-no-runtime-contract-for-windows-wsl-harness]], `--query separator` → 0.
- Связан с [[bug-no-runtime-contract-for-windows-wsl-harness]] (Windows runtime контракт) — нормализация путей часть кроссплатформенного контракта.

## Закрытие

- 2026-12-05, аудит-проверка: **симптом не воспроизводится**, статус `fixed`.
  `change open` отдаёт путь через `.as_posix()` (`src/todoc/cli.py:1722`,
  нормализация с `60b9f293`). Тест
  `tests/cli/test_cli_changes.py::test_open_reports_path_and_status` проходит
  (Linux-прогон: `... 3 passed`). Закрыто на `1a2d5bc`.
