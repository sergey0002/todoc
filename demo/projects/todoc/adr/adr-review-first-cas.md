---
id: doc:projects/todoc/adr/adr-review-first-cas.md
title: "Review-first запись с CAS"
doc_type: adr
status: accepted
lang: ru
created: 2026-12-07
updated: 2026-12-09
diataxis: explanation
audience: ["developer", "agent"]
tags: ["adr", "architecture", "review-first", "cas"]
legacy_id: "ADR-0003"
---

# Review-first запись с CAS

- Статус: accepted
- Дата: 2026-12-07

## Контекст и проблема

Агент может испортить данные пользователя молча, а параллельные писатели — затереть правки друг друга. Принцип P6 [конституция](../constitution/constitution.md), запись [`decision:review-first-writes`](../records/decisions/review-first-writes.json).

## Варианты

1. Прямая запись с автосохранением и откатом по истории: просто для агента; но ошибка становится фактом до того, как её увидели.
2. Блокировки файлов на время сессии: защищает от гонок; но блокировки зависают, а человек в редакторе их не видит.
3. Предпросмотр по умолчанию + `--apply --if-hash` (compare-and-swap): план виден до записи, хэш ловит изменение между просмотром и применением.

## Решение

Выбран вариант 3: двухшаговая запись не мешает сильному агенту (готовый argv в `next_actions`) и защищает от молчаливой порчи; блокировка держится только на время самой записи (`write.busy`).

## Последствия

- Хорошо: отказ CAS — exit 5 с понятным кодом (`write.hash_mismatch`, `move.plan_stale`), чужая правка не затирается.
- Хорошо: многофайловые операции (перенос, миграция) — одна транзакция с откатом.
- Плохо: два вызова на каждую запись; смягчается `--save-plan` и `plan apply`.
- Плохо: имя поля с хэшем разное у разных команд — [[bug-if-hash-token-differs-per-command]].

Обзор архитектуры — [arc42](../architecture/arc42.md).
