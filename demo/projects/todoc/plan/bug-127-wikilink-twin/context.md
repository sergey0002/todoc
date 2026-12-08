---
id: doc:projects/todoc/plan/bug-127-wikilink-twin/context.md
title: "BUG-127: контекст задачи"
doc_type: task_context
lang: ru
created: 2026-12-08
updated: 2026-12-08
plan: "doc:projects/todoc/plan/bug-127-wikilink-twin/bug-127-wikilink-twin.md"
derived_from: ["projects/todoc/plan/bug-127-wikilink-twin/research/wikilink-resolution.md#section:Выводы@sha256:8b7dd3ce024b87a8c8a7836bf4ddcbf28731d5133b0443bc4d0b9eaf6c020c50", "projects/todoc/plan/bug-127-wikilink-twin/research/wikilink-resolution.md#section:Код@sha256:f5561f42c65d29ded9b209a35708797935bb4863bbf184488d03ba05f522f64e", "projects/todoc/bugs/archive/bug-127-docs-move-wikilink-ambiguous-record-twin.md#section:Ожидаемое поведение@sha256:a4b8831d1419de0352401a4bcde3f34b199e83bd3b8a8bface708b54e612ef4b"]
status: "active"
---

# BUG-127: контекст задачи

Контекст плана [bug-127-wikilink-twin](bug-127-wikilink-twin.md) для ролей команды `team-task`.

## Цель

`docs move` переносит документ, у которого есть одноимённая запись-двойник `records/documents/<stem>.json`, когда на документ ведут вики-ссылки по имени; ссылки не меняются (имя файла то же). Готово: `docs move --preview` для `references/agent-contract.md` → `ok: true`.

## Ограничения

- Настоящая неоднозначность (два Markdown-файла с одним именем) по-прежнему отказ `move.wikilink_ambiguous` — тест `test_reference_and_ambiguity` не ослаблять.
- Покрытие строк и ветвей `src/todoc` — 100 %.
- Правило разрешения — одно, рядом с `_wikilink_candidates` (`validator.py`); `move_rewrite` его вызывает, а не копирует.

## Принятые решения

- Вики-ссылка без расширения при нескольких кандидатах, из которых ровно один `.md`, означает этот Markdown — research/wikilink-resolution.md, «Выводы».
- Полей `path`/`evidence` у `ValidationError` нет; файл со ссылкой, ссылку и кандидатов называет текст сообщения — research/wikilink-resolution.md, «Код».

## Факты и ссылки

- Отказ: `move_rewrite.rewrite_links`, `len(candidates) != 1` и проверка нового индекса `!= [target]` — research/wikilink-resolution.md, «Код».
- Валидатор неоднозначность не флагует, только наличие кандидата — там же.
- Ожидаемое поведение из бага: Markdown важнее записи-двойника, ссылки по имени не меняются — bugs/bug-127…md, «Ожидаемое поведение».
- Пары в демо: `agent-contract` (17 вики-ссылок), `constitution` (7), `implementation-plan` (1) — research/wikilink-resolution.md, «Воспроизведение».

## Термины

- Запись-двойник — JSON-запись `records/documents/<stem>.json` с тем же именем файла, что у документа.
- Вики-ссылка по имени — `[[stem]]` без расширения и пути.

## Чего не делать

- Не убирать `.json` из кандидатов вообще: вики-ссылка `[[x.json]]` и ссылка на запись без Markdown-пары должны работать как раньше.
- Не менять разрешение ссылок в `validate`, `docs links`, `migrate` — вне задачи.

## Открытые вопросы

Нет.
