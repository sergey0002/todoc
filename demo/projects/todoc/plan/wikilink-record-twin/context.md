---
id: doc:projects/todoc/plan/wikilink-record-twin/context.md
title: "bug-docs-move-wikilink-ambiguous-record-twin: контекст задачи"
doc_type: task_context
lang: ru
created: 2026-12-08
updated: 2026-12-09
plan: "doc:projects/todoc/plan/wikilink-record-twin/wikilink-record-twin.md"
subject: ["doc:projects/todoc/plan/wikilink-record-twin/wikilink-record-twin.md"]
purpose: "task"
prepared_by: {"role": "context-manager", "model_class": "cheap"}
prepared_for: {"role": "coder", "model_class": "cheap"}
budget: 8000
derived_from: ["projects/todoc/plan/wikilink-record-twin/research/wikilink-resolution.md#section:Выводы@sha256:5fbb7f2442b46ccebfda1d5c741e5102508046b880fe4a05919045c05637cd69", "projects/todoc/plan/wikilink-record-twin/research/wikilink-resolution.md#section:Код@sha256:f5561f42c65d29ded9b209a35708797935bb4863bbf184488d03ba05f522f64e", "projects/todoc/bugs/archive/bug-docs-move-wikilink-ambiguous-record-twin.md#section:Ожидаемое поведение@sha256:a4b8831d1419de0352401a4bcde3f34b199e83bd3b8a8bface708b54e612ef4b"]
status: "active"
---

# bug-docs-move-wikilink-ambiguous-record-twin: контекст задачи

Контекст плана [wikilink-record-twin](wikilink-record-twin.md) для ролей команды `team-task`: планировщик, аудитор, кодер, ревьюер, тестировщик.

## Цель и критерий готовности

`docs move` переносит документ, у которого есть одноимённая запись-двойник `records/documents/<stem>.json`, когда на документ ведут вики-ссылки по имени; ссылки не меняются (имя файла то же). Готово: `docs move --preview` для `references/agent-contract.md` → `ok: true`.

## Постановка

> `docs move` разрешает вики-ссылку так же, как валидатор: markdown-документ важнее одноимённой JSON-записи (или записи-двойники `records/documents/*.json` не считаются кандидатами для вики-ссылки без расширения). Перенос проходит; ссылки по имени не меняются, потому что имя файла не меняется.

— bugs/archive/bug-127…md, «Ожидаемое поведение».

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
- Пары в демо: `agent-contract` (17 вики-ссылок), `constitution` (7), `implementation-plan` (1) — research/wikilink-resolution.md, «Воспроизведение».

## Где смотреть

- `src/todoc/application/validator.py` — `_wikilink_candidates`.
- `src/todoc/application/move_rewrite.py` — `rewrite_links`.
- `tests/unit/test_move_rewrite.py`, `tests/unit/test_move.py` — `test_reference_and_ambiguity`.
- Задача плана — `tasks/01-markdown-over-twin.json`.

## Как проверить

- `.venv/bin/python -m pytest tests/unit/test_move_rewrite.py tests/unit/test_move.py -q` → все passed.
- `TODOC_PROJECT=todoc tools/todoc docs move --root demo --from projects/todoc/constitution/constitution.md --to projects/todoc/notes/constitution.md --preview` → `ok: true`.

## Термины

- Запись-двойник — JSON-запись `records/documents/<stem>.json` с тем же именем файла, что у документа.
- Вики-ссылка по имени — `[[stem]]` без расширения и пути.

## Что пробовали и чего не делать

- Не убирать `.json` из кандидатов вообще: вики-ссылка `[[x.json]]` и ссылка на запись без Markdown-пары должны работать как раньше.
- Не менять разрешение ссылок в `validate`, `docs links`, `migrate` — вне задачи.

## Не включено

- История находки (перенос `agent-contract.md`, редакция 5 спеки) — в баг-репорте, «Обнаружено».

## Открытые вопросы

Нет.
