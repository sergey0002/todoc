---
id: doc:projects/todoc/bugs/bug-guidance-missing-for-emitted-codes.md
title: "164 кода, которые испускает движок, не имеют своей подсказки guidance и отдают общий текст про синтаксис"
doc_type: bug_report
lang: ru
created: 2026-12-12
updated: 2026-12-12
status: triaged
severity: major
agent_impact: [friction, token_overrun]
component: engine
found: "2026-12-12"
tokens_extra_est: 1000
tags: [bugs, bug-report, process-audit, guidance, p15, diagnostics]
---

# 164 кода, которые испускает движок, не имеют своей подсказки guidance и отдают общий текст про синтаксис

| Поле | Значение |
|---|---|
| Bug ID | bug-guidance-missing-for-emitted-codes |
| Компонент | engine: каталог подсказок `src/todoc/data/guidance/ru.json` |
| Обнаружено | 2026-12-12 — [аудит процессов](../audits/process-registry-audit.md), находка P2; план [[process-registry-and-audit]] |
| Окружение | todoc 0.1.0, master `bc33157`, Linux (песочница Arena), демо в раскладке projects |

## Сводка

Правило 7 `AGENTS.md` (P15) требует, чтобы у каждого кода ситуации была подсказка из i18n-каталога. У 164 из 376 кодов, которые испускает движок (поле `emitted_in` записей `diagnostic_code`), подсказки нет: в ответ уходит общий текст `usage.error` «Проверьте синтаксис в справке команды.». Пример из аудита: `docs flow render --write` в ручной файл → `docs.flow_render_not_derived` с подсказкой про синтаксис, хотя синтаксис верен. Пути отказа процессов движка без подсказки агенту — непройденные.

## Шаги воспроизведения

1. `todoc docs flow render --root demo --id flow:order-placement --write projects/shop-demo/flows/order-placement.md` (проект `shop-demo`).
2. В ответе `guidance.items[0].hint` = «Проверьте синтаксис в справке команды.».
3. Подсчёт: записи `records/diagnostics/*.json` с непустым `emitted_in` (376) и кодом вне `guidance/ru.json` — 164.

## Ожидаемое поведение

У каждого испускаемого кода своя подсказка (что случилось, что делать), а тест сверяет коды из `emitted_in` с каталогом.

## Фактическое поведение

164 кода: `docs.*` 16, `history.*` 16, `config.*` 15, `record.*` 13, `change.*` 11, `markdown.*` 9, `plan.*` 8 и другие.

## Доказательства

Проба `probe_guidance_for_emitted_codes`: `emitted=… without_hint=…`. Причина и исправление у этих кодов есть в записях `diagnostic_code` (`cause`/`fix`), но в ответ CLI не попадают.

## Воздействие

На каждом отказе без подсказки агент читает справку и гадает — 1–3 лишних вызова; путь отказа процесса фактически не описан для исполнителя.

## Предложение по исправлению

1. Подсказки для 164 кодов — из `cause`/`fix` записей `diagnostic_code` (генератором или вручную).
2. Контрактный тест: каждый код из `emitted_in` есть в каталоге (как `probe_bug_080` для `skills.*`).

## Заметки

- Поиск перед созданием (2026-12-12): `docs search --doc-type bug_report --scope all` по симптому — дубля нет.
- Проба `tools/bug_acceptance.py --only bug-guidance-missing-for-emitted-codes`: `open`. Исправление — по команде владельца (правило «сначала баг-репорты»).
