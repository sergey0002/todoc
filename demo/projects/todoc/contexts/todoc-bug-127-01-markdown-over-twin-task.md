---
id: doc:projects/todoc/contexts/todoc-bug-127-01-markdown-over-twin-task.md
title: "BUG-127: Markdown важнее записи-двойника при переносе: контекст (task)"
doc_type: task_context
lang: ru
created: 2026-12-09
updated: 2026-12-09
subject: ["task:todoc-bug-127-01-markdown-over-twin"]
purpose: "task"
prepared_by: {"role": "context-manager", "model_class": "cheap"}
prepared_for: {"role": "coder", "model_class": "smart"}
budget: 8000
as_of: "03d9501091e3"
derived_from: ["projects/todoc/plan/bug-127-wikilink-twin/tasks/01-markdown-over-twin.json#/title@sha256:1ff2418653854245384268d51eae91c87119aff5883f6f8429a763d4678958bb", "projects/todoc/plan/bug-127-wikilink-twin/bug-127-wikilink-twin.md#section:Задача 1: Markdown важнее записи-двойника при переносе@sha256:c6bf7c4825e4be9b1e2841393f60f3e6a408d70eb0d40dab3e1e391e7dcf0e42", "projects/todoc/plan/bug-127-wikilink-twin/bug-127-wikilink-twin.md@sha256:f0e03ccac93b4f614e853c40ef1741c27301088c5dbd8f77ec4abe5e074a4a62", "projects/todoc/plan/bug-127-wikilink-twin/context.md@sha256:a7dc9368dd93d8f8183b999f37363c22e6861c0e27b7938d72943f09de6bf7c8", "projects/todoc/plan/bug-127-wikilink-twin/research/wikilink-resolution.md#section:Выводы@sha256:8b7dd3ce024b87a8c8a7836bf4ddcbf28731d5133b0443bc4d0b9eaf6c020c50", "projects/todoc/plan/bug-127-wikilink-twin/research/wikilink-resolution.md#section:Код@sha256:f5561f42c65d29ded9b209a35708797935bb4863bbf184488d03ba05f522f64e"]
status: "active"
---

# BUG-127: Markdown важнее записи-двойника при переносе: контекст (task)

Контекст-пакет к `task:todoc-bug-127-01-markdown-over-twin` для роли coder (task). Черновик собран `todoc context --for` детерминированно: строки — ссылки, подробности — по id; дописан контекст-менеджером по context.md плана и исследованию.

## Цель и критерий готовности

- BUG-127: Markdown важнее записи-двойника при переносе — `task:todoc-bug-127-01-markdown-over-twin`.
- Готово: `prefer_markdown` в `validator.py`, `move_rewrite` её вызывает; `docs move --preview` для `constitution.md` → `ok: true`; тесты из «Как проверить» зелёные — context.md плана, «Цель и критерий готовности».

## Постановка

> **Интерфейсы:** - Consumes: `_wikilink_candidates(target, by_basename, *, source_path)` (`validator.py`). - Produces: `prefer_markdown(target: str, candidates: list[str]) -> list[str]` — если у `target` нет расширения, кандидатов больше одного и ровно один оканчивается на `.md`, возвращает `[этот]`; иначе — `candidates` без изменений.

— `projects/todoc/plan/bug-127-wikilink-twin/bug-127-wikilink-twin.md`, «Задача 1: Markdown важнее записи-двойника при переносе».

## Ограничения

- Два Markdown-файла с одним именем — по-прежнему `move.wikilink_ambiguous`; `test_reference_and_ambiguity` не ослаблять — context.md плана, «Ограничения».
- Покрытие строк и ветвей `src/todoc` — 100 % — там же.
- Правило одно, рядом с `_wikilink_candidates`; `move_rewrite` вызывает, не копирует — там же.

## Принятые решения

- Без расширения, несколько кандидатов, ровно один `.md` → этот Markdown — research/wikilink-resolution.md, «Выводы».
- Полей `path`/`evidence` у `ValidationError` нет: детали — в тексте сообщения — research/wikilink-resolution.md, «Код».

## Факты и ссылки

- план: BUG-127: перенос документа с одноимённой записью-двойником — `doc:projects/todoc/plan/bug-127-wikilink-twin/bug-127-wikilink-twin.md`.
- контекст плана: BUG-127: контекст задачи — `doc:projects/todoc/plan/bug-127-wikilink-twin/context.md`.

## Где смотреть

- `src/todoc/application/validator.py` (modify).
- `src/todoc/application/move_rewrite.py` (modify).
- `tests/unit/test_move_rewrite.py` (test).

## Как проверить

- `.venv/bin/python -m pytest tests/unit/test_move_rewrite.py -q` → 2 failed.
- `.venv/bin/python -m pytest tests/unit/test_move_rewrite.py tests/unit/test_move.py -q` → все passed.
- `TODOC_PROJECT=todoc tools/todoc docs move --root demo --from projects/todoc/constitution/constitution.md --to projects/todoc/notes/constitution.md --preview; .venv/bin/coverage run --branch -m pytest tests/unit/test_move_rewrite.py tests/unit/test_move.py -q && .venv/bin/coverage report -m --include=src/todoc/application/validator.py,src/todoc/application/move_rewrite.py` → ok: true (до исправления — move.wikilink_ambiguous); в Missing нет строк prefer_markdown и новых строк rewrite_links (100 % всего src/todoc — этап test).

## Термины

- Запись-двойник, вики-ссылка по имени — context.md плана, «Термины».

## Что пробовали и чего не делать

- Не убирать `.json` из кандидатов вообще: `[[x.json]]` и запись без Markdown-пары должны работать — context.md плана, «Что пробовали и чего не делать».
- Не трогать разрешение ссылок в `validate`, `docs links`, `migrate` — там же.

## Не включено

- Пары двойников в демо и разбор отказа — research/wikilink-resolution.md, «Воспроизведение» и «Код».

## Открытые вопросы

Нет.
