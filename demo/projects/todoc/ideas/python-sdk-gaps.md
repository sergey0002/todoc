---
id: doc:projects/todoc/ideas/python-sdk-gaps.md
title: "Идея: довести todoc.sdk до контракта гайда Python API"
doc_type: idea
lang: ru
created: 2026-12-09
updated: 2026-12-09
status: "captured"
tags: ["idea", "sdk", "python-api", "ptc", "гайд"]
---

# Идея: довести todoc.sdk до контракта гайда Python API

- Тип: `idea`
- Идентификатор: `doc:projects/todoc/ideas/python-sdk-gaps.md`
- Статус: идея (не перешла в план)

## Суть

[Гайд Python API](../../core/guides/python-api-for-agents.md) описывает контракт шире, чем
реализовано на этапе 17 ([adr-python-sdk-plane](../adr/adr-python-sdk-plane.md)). Разница собрана здесь,
чтобы гайд не выдавал план за факт, а план не потерялся.

## Проблема

Сверка 2026-12-09 (`src/todoc/sdk/session.py`, `src/todoc/sdk/__init__.pyi`,
`bench/run_benchmark.py`):

| Гайд обещает | В коде | Доказательство |
|---|---|---|
| Пространства имён `ds.docs.search()`, `ds.records.query()`, `ds.relations.neighbors()` | плоские методы `docs_search`, `records_query`, `relations_list` | `session.py:213–433` |
| Сессия как контекстный менеджер | нет `__enter__` | `grep __enter__ src/todoc/sdk` → пусто |
| `open_workspace` для нескольких корней (постулат 9) | только `open_session(root)` | `session.py:669` |
| `BatchPlanBuilder`: правка, перенос, статусы, `undo_relation` | только `create_document`, `create_record`; прочее — `plan.unsupported_op` | `session.py:610, 640, 654` |
| Мемоизация разбора в памяти (постулат 13) | снимок индекса на сессию, без кэша разбора в ОЗУ | `session.py:132` |
| `staleness.inspect()` с готовым `actual_anchor` (постулат 18) | `staleness_inspect` без `actual_anchor` | `grep actual_anchor src/todoc/sdk` → пусто |
| `validate`, `links`, `records.aggregate`, `relations.tree` в SDK (критерий K32) | нет | `session.py` |
| Критерии K31–K40 в `bench/` | нет | `grep K31 bench/run_benchmark.py` → пусто |
| Песочница `sandbox.py`, модули `snapshot.py`, `resolver.py`, `batch.py` | один модуль `session.py` + `types.py` | `ls src/todoc/sdk` |

## Предложение

1. Пространства имён как тонкие обёртки над нынешними методами (плоские оставить синонимами —
   [adr-deprecated-synonyms](../adr/adr-deprecated-synonyms.md)).
2. Операции плана, кроме создания, — через те же use-case, что `docs edit`, `docs move`,
   `docs status set`.
3. `validate` и `links` — первыми из недостающих чтений: их чаще всего зовут скрипты проверки.
4. Критерии K31–K40 — в `bench/` после [bug-benchmark-ignores-projects-layout](../bugs/bug-benchmark-ignores-projects-layout.md).

## Открытые вопросы

- Нужен ли `open_workspace`, если проекты одного DATA_ROOT уже выбираются `--project`?
- Песочница PTC — часть пакета или пример в документации?

## Связанные документы

- [adr-python-sdk-plane](../adr/adr-python-sdk-plane.md) — что принято и реализовано.
- [Исследование PTC и Python API](../.research/programmatic-tool-calling-and-python-api.md).
