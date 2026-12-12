---
id: doc:projects/todoc/bugs/bug-order-placement-retry-loop-no-exit.md
title: "Бизнес-флоу order-placement: повтор платежа без лимита и выхода, нет состояния отказа заказа"
doc_type: bug_report
lang: ru
created: 2026-12-12
updated: 2026-12-12
status: triaged
severity: minor
agent_impact: none
component: demo
found: "2026-12-12"
tokens_extra_est: 0
tags: [bugs, bug-report, process-audit, shop-demo, business-process, flow]
---

# Бизнес-флоу order-placement: повтор платежа без лимита и выхода, нет состояния отказа заказа

| Поле | Значение |
|---|---|
| Bug ID | bug-order-placement-retry-loop-no-exit |
| Компонент | demo: `projects/shop-demo/records/flows/order-placement.json`, `rule:gateway-down-v1` |
| Обнаружено | 2026-12-12 — [аудит процессов](../audits/process-registry-audit.md), находка B2; план [[process-registry-and-audit]] |
| Окружение | todoc 0.1.0, master `bc33157`, Linux (песочница Arena), демо в раскладке projects |

## Сводка

В бизнес-флоу оформления заказа ветка «шлюз недоступен» ведёт в `out-retry` (PAYMENT_RETRY) и обратно в `q-gateway` без лимита попыток: процесс может не завершиться. Исход ACC_BLOCKED — «заказ отклоняется», но в `states` нет состояния отказа (`created`, `payment_pending`, `paid`). Валидатор графа это пропускает: выход из цикла есть (ветка «да»).

## Шаги воспроизведения

1. `todoc records read --root demo --project shop-demo --id flow:order-placement` → рёбра `q-gateway -нет-> out-retry -> q-gateway`.
2. `states` = `[created, payment_pending, paid]`.

## Ожидаемое поведение

Повтор с лимитом (N попыток → терминал `PAYMENT_FAILED` или ручной разбор), состояние отказа `rejected`; правило `gateway-down` — новая версия с лимитом (`supersedes`).

## Фактическое поведение

Бесконечный цикл и исход без состояния.

## Доказательства

Проба `probe_order_placement_retry`: `retry exits to a terminal: False; rejected state: False`.

## Воздействие

Демо-эталон учит неполному бизнес-процессу; витрина и таблица решений наследуют пробел.

## Предложение по исправлению

Новая версия флоу/правила через `supersedes` (как учит `doc-rule-capture`), терминал исчерпания попыток, состояние `rejected`.

## Заметки

- Поиск перед созданием (2026-12-12): `docs search --doc-type bug_report --scope all` по симптому — дубля нет.
- Проба `tools/bug_acceptance.py --only bug-order-placement-retry-loop-no-exit`: `open`. Исправление — по команде владельца (правило «сначала баг-репорты»).
