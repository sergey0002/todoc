---
id: doc:projects/todoc/bugs/bug-shop-demo-flow-view-hand-written.md
title: "Витрина бизнес-флоу order-placement в shop-demo написана руками — render --write её не обновляет, комментарий про CLI устарел"
doc_type: bug_report
lang: ru
created: 2026-12-12
updated: 2026-12-12
status: triaged
severity: minor
agent_impact: friction
component: demo
found: "2026-12-12"
tokens_extra_est: 200
tags: [bugs, bug-report, process-audit, shop-demo, flow-doc, render]
---

# Витрина бизнес-флоу order-placement в shop-demo написана руками — render --write её не обновляет, комментарий про CLI устарел

| Поле | Значение |
|---|---|
| Bug ID | bug-shop-demo-flow-view-hand-written |
| Компонент | demo: `projects/shop-demo/flows/order-placement.md` |
| Обнаружено | 2026-12-12 — [аудит процессов](../audits/process-registry-audit.md), находка B1; план [[process-registry-and-audit]] |
| Окружение | todoc 0.1.0, master `bc33157`, Linux (песочница Arena), демо в раскладке projects |

## Сводка

Эталонная витрина бизнес-процесса демо написана руками (нет `derived_from`), хотя движок умеет её собирать. `docs flow render --write` отказывает `docs.flow_render_not_derived`, комментарий в файле говорит «CLI-генерация витрины — в перспективе». Витрина может расходиться с записью, а скил `doc-flow-capture` учит процессу, которого эталон не проходит.

## Шаги воспроизведения

1. `TODOC_PROJECT=shop-demo todoc docs flow render --root demo --id flow:order-placement --write projects/shop-demo/flows/order-placement.md` → `docs.flow_render_not_derived`.
2. Файл: комментарий «CLI-генерация витрины — в перспективе (план entity-catalog, задача 8)».

## Ожидаемое поведение

Витрина собрана `render --write` (`derived_from` на запись) и пересобирается той же командой.

## Фактическое поведение

Ручной файл с устаревшим комментарием.

## Доказательства

Проба `probe_shop_demo_view_generated`: `derived_from=False`.

## Воздействие

Эталон бизнес-процесса не показывает штатный путь; правка записи не доходит до витрины.

## Предложение по исправлению

Переименовать ручной файл в архив или удалить, собрать витрину `render --write --apply`; проверить `validate`.

## Заметки

- Поиск перед созданием (2026-12-12): `docs search --doc-type bug_report --scope all` по симптому — дубля нет.
- Проба `tools/bug_acceptance.py --only bug-shop-demo-flow-view-hand-written`: `open`. Исправление — по команде владельца (правило «сначала баг-репорты»).
