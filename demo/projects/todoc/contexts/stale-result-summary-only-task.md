---
id: doc:projects/todoc/contexts/stale-result-summary-only-task.md
title: "bug-stale-result-summary-only: stale в result отдаёт только сводку {path: null, stale: N} — детали дрейфа живут в diagnostics конверта: контекст (task)"
doc_type: task_context
lang: ru
created: 2026-12-09
updated: 2026-12-09
subject: ["doc:projects/todoc/bugs/bug-stale-result-summary-only.md"]
purpose: "task"
prepared_by: {"role": "context-manager", "model_class": "cheap"}
prepared_for: {"role": "coder", "model_class": "smart"}
budget: 8000
as_of: "a9eca452b1b5"
derived_from: ["projects/todoc/bugs/bug-stale-result-summary-only.md#section:Ожидаемое поведение@sha256:99ca5ed6446962d8c3866c5f99c7d764ed2ea6f1e2f121b81ed28231b977f3ed", "projects/todoc/bugs/bug-stale-result-summary-only.md#section:Сводка@sha256:0323174a7e2cf9eff01f306aed515fb768a1e7f9fee654fc85da5d811ae5b122", "projects/todoc/bugs/bug-stale-result-summary-only.md#section:Фактическое поведение@sha256:7e4f21d9c4187e8b3426a5eced85a7419c482afc9854d8ec9d5b7d936c454c2e", "projects/todoc/bugs/bug-stale-result-summary-only.md#section:Доказательства@sha256:24dc5550a23a3f6934249c480c5bfc271adfa84ac98fd4efd317e457e594d4a2", "projects/todoc/bugs/bug-stale-result-summary-only.md#section:Шаги воспроизведения@sha256:7d3c8d3d0cc2541ace16c4b114d1d864876f2e672da8fd4c9a1d5801d83d2a70", "projects/core/glossary/envelope.md@sha256:609c109ff1b11dc99e3cbb145e2d4e60cb2cbd1e48888e92936f091c760f9530", "projects/todoc/bugs/bug-stale-result-summary-only.md#section:Предложение по исправлению@sha256:33411a4c1247a243aeb7e191e7b42a6be157d41f678fe016d6a379e20f5f1584", "projects/todoc/adr/adr-cli-first.md#section:Последствия@sha256:880fb1ce11b7c8e594a86ca95b9ea3c0704339bf832a30f5bcf480b7dc5a66d7", "projects/todoc/records/cli_commands/stale.json#/record_id@sha256:030f677e6bc2d78a4dabd0827e5b22c97cf60fa7cee9fc6161e78dc7849221f6"]
status: "active"
---

# bug-stale-result-summary-only: stale в result отдаёт только сводку {path: null, stale: N} — детали дрейфа живут в diagnostics конверта: контекст (task)

Контекст-пакет к `doc:projects/todoc/bugs/bug-stale-result-summary-only.md` для роли coder (task). Черновик собран `todoc context --for` детерминированно: строки — ссылки, подробности — по id; дописан контекст-менеджером по баг-репорту и коду.

## Цель и критерий готовности

- «Ожидаемое поведение» — `projects/todoc/bugs/bug-stale-result-summary-only.md#Ожидаемое поведение`.
- Готово: при дрейфе `stale` отдаёт в `data.result` пути устаревших документов рядом со счётчиком (или форма описана в справочнике `stale` и глоссарии `envelope`); воспроизведение из «Как проверить» это показывает.

## Постановка

> `stale --root R` при наличии дрейфа возвращает `data.result` `{"path": null, "stale": 1}` — `path` равен null даже при ровно одном затронутом документе. Какой именно документ устарел, что именно изменилось и какой хэш ожидался — только в конвертном `diagnostics[]` (`staleness.dependency_changed`, `path`, `evidence` с ожидаемым/фактическим хэшем). Агент, читающий result, не получает главного — адресата дрейфа. Категория: неочевидная форма конверта (сводка в result, содержимое — в диагностике).

— `projects/todoc/bugs/bug-stale-result-summary-only.md`, «Сводка».

## Ограничения

- Поля конверта только добавляются: `path` и `stale` в `result` остаются, панель и SDK читают их — [[adr-cli-first]], «Последствия».
- Диагностики `staleness.dependency_changed` в конверте не убирать — по ним работают `--ack` и `--reanchor`.
- Покрытие строк и ветвей `src/todoc` — 100 %.

## Принятые решения

- Конверт v2 одинаков у всех команд: сводка в `result`, подробности — в `diagnostics[]` — [[adr-cli-first]]; исправление дополняет сводку, а не переносит диагностики.

## Факты и ссылки

- «Фактическое поведение» — `projects/todoc/bugs/bug-stale-result-summary-only.md#Фактическое поведение`.
- «Доказательства» — `projects/todoc/bugs/bug-stale-result-summary-only.md#Доказательства`.

## Где смотреть

- `src/todoc/cli.py` — команда `stale`, сборка `result` (`{"path": path}`).
- `tests/cli/test_cli_stale.py` — тесты команды.
- `projects/todoc/references/cli/root.md#todoc stale` — справочник (генерируется из `cli_command:todoc-stale`).

## Как проверить

- «Шаги воспроизведения» — `projects/todoc/bugs/bug-stale-result-summary-only.md#Шаги воспроизведения`.

## Термины

- Конверт ответа — `glossary:envelope` (glossary_entry).

## Что пробовали и чего не делать

- Не заполнять `result.path` первым устаревшим документом: при нескольких дрейфах это ложь — нужен список.

## Не включено

- Похожие асимметрии конверта ([[bug-validate-diagnostics-in-envelope-only]] у `validate`, [[bug-sdk-idempotent-replay-missing-generation-id]] у SDK) — баг-репорт, «Заметки»; в эту задачу не входят.
- [[bug-parallel-branches-collide-bug-numbers]] упоминает [[bug-stale-result-summary-only]] только в таблице номеров — не по сути.

## Открытые вопросы

- Какой вариант из «Предложение по исправлению» — пути в `result` или только документация — `projects/todoc/bugs/bug-stale-result-summary-only.md#Предложение по исправлению`; решает оркестратор (по умолчанию — вариант 1, пути в `result`).
