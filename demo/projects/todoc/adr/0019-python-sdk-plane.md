---
id: doc:projects/todoc/adr/0019-python-sdk-plane.md
title: "ADR-0019: Python SDK — аддитивная плоскость поверх тех же use-case"
doc_type: adr
status: accepted
lang: ru
created: 2026-12-09
updated: 2026-12-09
diataxis: explanation
audience: ["developer", "agent"]
tags: ["adr", "sdk", "python", "ptc", "агент", "плоскость"]
---

# ADR-0019: Python SDK — аддитивная плоскость поверх тех же use-case

- Статус: accepted
- Дата: 2026-11-29

## Контекст и проблема

Многошаговая задача агента через CLI — цепочка процессов: на каждую запись предпросмотр и
применение, временный JSON-файл, разбор конверта ([DESIGN-Q02](../bugs/archive/design-q02-review-first-dvoynoy-vyzov-stoimost-dlya-agenta-protiv-kontrolya.md)).
Рантаймы с программным вызовом инструментов (PTC) умеют выполнить один скрипт вместо цепочки.
Давать ли агенту Python-интерфейс и как не размножить правила домена?

## Варианты

1. Только CLI — один контракт, но многошаговые задачи дороги.
2. Отдельная библиотека со своей логикой — быстро, но второй источник правил.
3. Публичный `todoc.sdk` поверх того же слоя `application/` ([ADR-0017](0017-thin-cli-transport.md)):
   чтение — плоскими методами, запись — планом с той же проверкой.

## Решение

Выбран вариант 3 (этап 17 плана рефакторинга CLI):

- `open_session(root, mode="readonly"|"readwrite")` → `DatasetSession`; читающая сессия не пишет,
  попытка записи — ошибка `session.readonly`;
- чтение — плоские методы `docs_list`, `docs_search`, `docs_get`, `docs_collect_all`,
  `records_query`, `records_get`, `relations_list`, `staleness_list`, `staleness_inspect`,
  `types_list`, `resolve`; списки — `Page` с `total`, `truncated`, `next_cursor`;
- запись — `batch_plan()` → `apply_plan(plan, expected_digest=…, idempotency_key=…)` под
  `.todoc/write.lock`; поддержаны операции создания, остальные — `plan.unsupported_op`;
- ошибки — `TodocSDKError` с `fix_hint`; публичный контракт — `sdk/__init__.pyi`;
- CLI остаётся основным интерфейсом ([ADR-0002](0002-cli-first.md)).

## Последствия

- Хорошо: скрипт агента получает итог одним выполнением; по замеру этапа 17 цепочка через SDK
  дешевле CLI-цепочки на 93,8 % токенов (`bench/bench_cli_vs_sdk.py`, 2026-11-29); повтор
  2026-12-09 на нынешнем демо (10 записей, 1 прогон) — 88,7 % токенов и −90,1 % времени, 2 вызова
  вместо 20, гейт сценария ≥ 70 % пройден.
- Хорошо: правила записи те же — review-first и CAS ([ADR-0003](0003-review-first-cas.md)).
- Плохо: второй публичный контракт; его сверку с CLI держат тесты SDK.

Правила для скриптов агента — [контракт агента](../references/agent-contract.md), раздел
«Скрипты на Python SDK». Источник — снимок `docs/refactoring-cli/17-python-agent-api-ptc.md` и
`docs/guides/python-api-for-agents.md` (коммит `1a2d5bc`, вне базы); исследование —
[PTC и Python API](../.research/programmatic-tool-calling-and-python-api.md). Обзор архитектуры —
[arc42](../architecture/arc42.md).
