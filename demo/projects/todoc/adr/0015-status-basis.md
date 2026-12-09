---
id: doc:projects/todoc/adr/0015-status-basis.md
title: "ADR-0015: Основание терминального статуса — предупреждение, не блок"
doc_type: adr
status: accepted
lang: ru
created: 2026-12-09
updated: 2026-12-09
diataxis: explanation
audience: ["developer", "agent"]
tags: ["adr", "architecture", "status", "skills"]
---

# ADR-0015: Основание терминального статуса — предупреждение, не блок

- Статус: accepted
- Дата: 2026-12-03

## Контекст и проблема

`records status --set done` закрывал задачу без фразы пользователя: проверку делали только скилы. Конституция (G1) не даёт движку становиться менеджером задач. Как защитить закрытие, не нарушив G1? Вопрос — [DESIGN-Q01](../bugs/archive/design-q01-terminalnyy-status-zapisi-guard-procedurnyy-dvizhok-molchit.md), в конституции — §14, Q14.

## Варианты

1. Оставить как есть: проверка — дело скилов; но ошибку агента никто не видит.
2. Предупреждение: тип объявляет `status_basis`, команда принимает `--basis "<фраза>"`, без основания терминальный статус проходит с предупреждением.
3. Блок в движке с обязательным `--ack-phrase`: надёжно; но движок начинает решать за пользователя, что противоречит G1.

## Решение

Выбран вариант 2 (решение пользователя 2026-12-03). Ключ типа `status_basis` — `true` (статусы фаз `done`/`dropped`) или явный список. `docs status` и `records status` с `--basis` пишут поле `status_basis`; без него ответ и `validate` дают `status.basis_missing`.

## Последствия

- Хорошо: закрытие без фразы видно в ответе и в `validate`, движок ничего не блокирует.
- Хорошо: скилы `todoc-execute`, `todoc-transitions`, `bmad-wave-retro`, `bmad-forge-idea` передают фразу в `--basis`.
- Плохо: агент может проигнорировать предупреждение; защита остаётся процедурной.

Код: `status.basis_missing` в `src/todoc/application/validator.py`. Термин — [терминальный статус](../../core/glossary/terminal-status.md).

Обзор архитектуры — [arc42](../architecture/arc42.md).
