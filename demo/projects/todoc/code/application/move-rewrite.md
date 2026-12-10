---
id: doc:projects/todoc/code/application/move-rewrite.md
title: "Модуль todoc.application.move_rewrite"
doc_type: module_doc
lang: ru
created: 2026-12-07
updated: 2026-12-09
diataxis: explanation
audience: ["developer", "agent"]
tags: ["code", "module-doc", "application"]
derived_from: ["projects/todoc/records/code_modules/application-move-rewrite.json#/facts@sha256:be2961e968b6d2e44950c56ba9ee59aebc72be232ee724d418b723ff561b58ec"]
---

# Модуль `todoc.application.move_rewrite`

## Ответственность

Чистые побайтовые преобразования при переносе: идентичность, ссылки, атрибуты и `derived_from` во всём корпусе.

Файл `src/todoc/application/move_rewrite.py` (строк кода: 268), слой `application`.

## Устройство

Публичные символы (первая строка докстроки):

- `set_metadata` — Set one YAML-lite field; preserve body and every other line verbatim.
- `rewrite_identity`
- `warning`
- `wikilink_indexes` — Basename indexes of the corpus before and after the move: built once per move, not per file.
- `rewrite_links`
- `rewrite_attributes`
- `rewrite_dependencies`
- `write_attributes`
- `rewrite_corpus`

Импортирует модули todoc: [`todoc.adapters.formats.markdown`](../../code/adapters/formats-markdown.md), [`todoc.adapters.formats.metadata`](../../code/adapters/formats-metadata.md), [`todoc.application.changes`](../../code/application/changes.md), [`todoc.application.move`](../../code/application/move.md), [`todoc.application.staleness`](../../code/application/staleness.md), [`todoc.application.validator`](../../code/application/validator.md), [`todoc.application.write`](../../code/application/write.md), [`todoc.errors`](../../code/root/errors.md).

## Инварианты

- Меняются только затронутые строки; остальной текст сохраняется дословно.
- Неоднозначные wikilinks не переписываются молча — предупреждение `move.wikilink_ambiguous`.
- Короткая вики-ссылка без расширения с одним Markdown-кандидатом и записью-двойником `records/documents/<stem>.json` ведёт на документ (`prefer_markdown`, [[bug-docs-move-wikilink-ambiguous-record-twin]]); отказ `move.wikilink_ambiguous` называет файл, ссылку и кандидатов.

## Подводные камни

- Перенос может сбросить подтверждения устаревания — `move.ack_invalidated`.
- Индексы имён для вики-ссылок строятся один раз на перенос (`wikilink_indexes` в `rewrite_corpus`); файл, где нет основы имени источника ни в тексте, ни после `unquote`, не разбирается. Пересчёт индекса на каждый файл делал перенос на демо минутным.

Коды отказа, которые испускает модуль (причина и исправление — в записях диагностик):

[`move.ack_invalidated`](../../records/diagnostics/move-ack-invalidated.json), [`move.active_change_conflict`](../../records/diagnostics/move-active-change-conflict.json), [`move.dependency_cycle`](../../records/diagnostics/move-dependency-cycle.json), [`move.link_unsupported`](../../records/diagnostics/move-link-unsupported.json), [`move.metadata_collision`](../../records/diagnostics/move-metadata-collision.json), [`move.preexisting_stale`](../../records/diagnostics/move-preexisting-stale.json), [`move.wikilink_ambiguous`](../../records/diagnostics/move-wikilink-ambiguous.json).

## Связи

- Запись: [`code_module:todoc-application-move-rewrite`](../../records/code_modules/application-move-rewrite.json) — факты генератора (`facts`), от них зависит этот текст через `derived_from`.
- Возможность: [`capability:todoc-move-folderize`](../../records/capabilities/todoc-move-folderize.json), спека — [move-folderize](../../specs/move-folderize/spec.md).
- Используется в: [`todoc.application.migrate`](../../code/application/migrate.md), [`todoc.application.move`](../../code/application/move.md).
- Тесты: `tests/unit/test_move_guards.py`, `tests/unit/test_move_rewrite.py`.
- Архитектура: [arc42](../../architecture/arc42.md), [слои и адаптеры](../../architecture/system-architecture.md).
