---
id: doc:projects/todoc/archive/refactoring-cli/baseline-results.md
title: "Baseline — результаты проверки (Этап 1)"
doc_type: research_report
lang: ru
created: 2026-12-07
updated: 2026-12-07
repo_source: "docs/refactoring-cli/baseline-results.md"
status: "done"
tags: ["imported", "research-report", "refactoring-cli"]
---

# Baseline — результаты проверки (Этап 1)

**Baseline:** branch `arena/4817cd8f-todoc`, HEAD `cd86677`.
**Дата:** 2026-11-28 (финальная сверка в рамках финального аудита).
**После merge с master (PR #102/#103, 2026-11-29):** цифры ниже пересчитаны на
объединённом дереве; исторические значения отмечены в тексте.

## Результаты гейтов (объединённое дерево после merge)

| Проверка | Результат |
|---|---|
| Полный тест-набор (`pytest`) | **2369 тестов**, все проходят |
| Покрытие (`coverage run --branch --source=src/todoc -m pytest`) | **100 %** (12346 stmts / 4626 branches, 0 misses) |
| Датасет-гейт (`todoc validate --root demo --all`) | **0 ошибок / 0 диагностик** |
| Linkcheck (`tools/linkcheck.py`) | **1613 ссылок, 0 broken** |
| CLI-reference check (`tools/render_cli_reference.py --check`) | ok |
| mypy (`--strict src/todoc/sdk`) | 0 ошибок |

## Команды (capability-registry vs Click-дерево)

- **74 leaf-команд** (включая скрытый alias `docs mv`), 12 групп.
- Граф групп: `change`, `docs` (+ `docs flow`), `history`, `index`, `interop`,
  `plan`, `records`, `relations`, `skills`, `state`, `types`, `trace` + корневой group.
- Все 74 листьев присутствуют в `docs/state/cli.md`.
- Aliases: `docs mv` — скрытый alias; `docs move` — canonical.

## Зафиксированное состояние

- `cli.py`: **4594 строк** (на старте ~4259; после Этапов 9–12 — 3837; аддитивные
  доработки Этапов 13–17 вернули часть строк — transport-декораторы и
  operator-tree; merge с master добавил ignore/queue/trace-команды; логика
  по-прежнему в `application/`).
- `src/todoc/application/`: documents.py, read.py (Retriever-порт + LexicalRetriever),
  write.py, history.py, ranker.py, modules.py, policy.py, filters.py (operator-tree
  AND/OR/NOT), search.py, skills.py, queue_model.py, queue_assets.py, queues.py.
- `src/todoc/output/`: capabilities.py, envelope.py, guidance.py, views.py,
  filter_options.py.
- `src/todoc/ports/`: `history.py` — порт HistoryBackend (embedded | git).
- `src/todoc/composition.py`: composition root `build_service(root, config) -> ServiceBundle`.
- `src/todoc/sdk/`: Python Agent API (PTC), mypy --strict clean.

## Исторический baseline (пред-merge, 2026-11-28)

- 2189 тестов; покрытие 100% (10607 stmts / 3914 branches); linkcheck 1556/0;
  69 leaf-команд / 13 групп; `cli.py` — 4014 строк.

## Использование

Baseline — точка сравнения для каждого этапа. Если после этапа гейты
расходятся с этой таблицей, этап не пройдён.
