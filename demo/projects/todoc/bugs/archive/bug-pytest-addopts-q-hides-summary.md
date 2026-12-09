---
id: "doc:projects/todoc/bugs/archive/bug-pytest-addopts-q-hides-summary.md"
title: "addopts -q в pyproject плюс -q из AGENTS.md прячут итоговую строку pytest"
doc_type: bug_report
lang: ru
created: 2026-12-06
updated: 2026-12-09
legacy_id: "BUG-091"
status: fixed
severity: "minor"
agent_impact: ["token_overrun"]
component: "docs"
found: "2026-12-06"
tags: ["bugs", "bug-report", "pytest", "gates", "agents-md"]
---

# addopts -q в pyproject плюс -q из AGENTS.md прячут итоговую строку pytest

| Поле | Значение |
|---|---|
| Bug ID | bug-pytest-addopts-q-hides-summary |
| Компонент | docs/конфиг (`pyproject.toml`, `[tool.pytest.ini_options] addopts`; `AGENTS.md`, правило 6) |
| Обнаружено | 2026-12-06 — полный прогон тестов при развёртывании и при пробе переноса демо |
| Окружение | todoc 0.1.0, Python 3.11.2, Linux; чекаут `arena/cb2cea85-todoc`; pytest 9.2.0 |

## Сводка

`pyproject.toml` задаёт `addopts = "-q"`, а `AGENTS.md` (правило 6) и планы запускают
`pytest -q`. Вместе получается `-qq`: pytest не печатает итоговую строку
`N passed in Xs` (и `N failed`), остаются только точки. Узнать число прошедших и
упавших тестов из вывода нельзя — приходится перезапускать весь набор (≈4 минуты).

## Шаги воспроизведения

1. `env PYTHONPATH=src:packages/skill-manager/src .venv/bin/python -m pytest -q tests/unit/test_sync.py | tail -2`
2. `env PYTHONPATH=src:packages/skill-manager/src .venv/bin/python -m pytest -o addopts="" -q tests/unit/test_sync.py | tail -2`

## Ожидаемое поведение

Команда из AGENTS.md печатает итоговую строку `N passed in Xs`.

## Фактическое поведение

Шаг 1: только строка с точками и процентом; итога нет. Шаг 2: `N passed in Xs`.

## Доказательства

- `pyproject.toml` — `[tool.pytest.ini_options] addopts = "-q"`.
- `AGENTS.md`, правило 6 — `… -m pytest -q`.
- Сессия 2026-12-06: два полных прогона пришлось повторить с `-o addopts=""`, чтобы
  получить `3106 passed` и `18 failed, 3084 passed, 4 errors`.

## Воздействие

Лишний полный прогон тестов (≈4 минуты и сотни строк вывода) ради одного числа.
`agent_impact: token_overrun`.

## Предложение по исправлению

- Убрать `-q` из `addopts` (`addopts = ""` удалить); тогда `pytest -q` из AGENTS.md
  даёт обычный тихий вывод с итогом.
- Тест-проверка конфига: `addopts` не содержит `-q`.

## Заметки

- 2026-12-06 — заведён задним числом (правило 3).
- 2026-12-06, исправление: из `[tool.pytest.ini_options]` убран `addopts = "-q"` (с комментарием-причиной); `pytest -q` из AGENTS.md снова печатает «N passed». Тест `tests/unit/test_agent_entry_consistency.py::test_pytest_addopts_keep_the_summary_line`. Проверка: полный `pytest` 3118 passed, покрытие 100%; `validate --all` 0; linkcheck 0 broken; проба `tools/bug_acceptance.py --only 091` → `fixed` (на HEAD `1a2d5bc` → `open`). Не закоммичено (ветка `arena/cb2cea85-todoc`). Статус остаётся `open` до решения пользователя о закрытии.
- 2026-12-06 — исправление в коммите `54fedac`; после переноса демо в `projects/` проба `tools/bug_acceptance.py` → `fixed`, полный pytest 3125 passed, покрытие 100%. Статус `open` до подтверждения закрытия пользователем.
- 2026-12-07 — закрыт автоматически: проба `tools/bug_acceptance.py` (bug-pytest-addopts-q-hides-summary) → `fixed` (pyproject addopts=''); перенесён в `bugs/archive/` (`--close-fixed --apply`).
