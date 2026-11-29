# Baseline — результаты проверки (Этап 1)

**Baseline:** branch `arena/4817cd8f-todoc`, HEAD `cd86677`.
**Дата:** 2026-11-28 (финальная сверка в рамках финального аудита).

## Результаты гейтов

| Проверка | Результат |
|---|---|
| Полный тест-набор (`pytest`) | **2189 тестов**, все проходят |
| Покрытие (`coverage run --branch --source=src/todoc -m pytest`) | **100 %** (10607 stmts / 3914 branches, 0 misses) |
| Датасет-гейт (`todoc validate --root demo --all`) | **0 ошибок / 0 диагностик** |
| Linkcheck (`tools/linkcheck.py`) | **1556 ссылок, 0 broken** |
| CLI-reference check (`tools/render_cli_reference.py --check`) | ok |
| mypy (`--strict src/todoc/sdk`) | 0 ошибок |

## Команды (capability-registry vs Click-дерево)

- **69 leaf-команд**, 13 групп (82 записи в инвентаре).
- Граф групп: `change`, `docs` (+ `docs flow`), `history`, `index`, `interop`,
  `plan`, `records`, `relations`, `skills`, `state`, `types` + корневой group.
- Все 69 листьев присутствуют в `docs/state/cli.md`.
- Aliases: `docs mv` удалён (Этап 16); `docs move` — canonical.

## Зафиксированное состояние

- `cli.py`: 4014 строк (на старте ~4259; после Этапов 9–12 — 3837; аддитивные
  доработки Этапов 13–17 вернули часть строк — transport-декораторы и
  operator-tree; логика по-прежнему в `application/`).
- `src/todoc/application/`: documents.py, read.py (Retriever-порт + LexicalRetriever),
  write.py, history.py, ranker.py, modules.py, policy.py, filters.py (operator-tree
  AND/OR/NOT).
- `src/todoc/output/`: capabilities.py, envelope.py, guidance.py.
- `src/todoc/composition.py`: composition root `build_service(root, config) -> ServiceBundle`.
- `src/todoc/sdk/`: Python Agent API (PTC), mypy --strict clean.

## Использование

Baseline — точка сравнения для каждого этапа. Если после этапа гейты
расходятся с этой таблицей, этап не пройдён.
