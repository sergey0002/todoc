---
id: doc:projects/todoc/code/application/tags.md
title: "Модуль todoc.application.tags"
doc_type: module_doc
lang: ru
created: 2026-12-07
updated: 2026-12-07
diataxis: explanation
audience: ["developer", "agent"]
tags: ["code", "module-doc", "application"]
derived_from: ["projects/todoc/records/code_modules/application-tags.json#/facts@sha256:eb9b20d808210be9114a67ed2c2e3af26a389b65b35223dc6eaaa877744d8c30"]
---

# Модуль `todoc.application.tags`

## Ответственность

Каталог тегов и запись тегов (`todoc tags list` / `tags set`).

Файл `src/todoc/application/tags.py` (строк кода: 188), слой `application`.

## Устройство

Публичные символы (первая строка докстроки):

- `normalize_tag`
- `normalize_tags` — Normalized, de-duplicated tags in first-seen order; non-strings and blanks dropped.
- `mirror_source` — Path of the document a record mirrors, or None for an ordinary record.
- `tag_catalog` — Catalog rows ``{tag, count, docs, records, folders, mirrors}``.
- `plan_tags` — Resulting tag set: normalized, de-duplicated, order preserved.
- `MirrorRecordError` (класс) — The target is a JSON mirror: tags belong to its source document.
- `TagTarget` (класс)
- `resolve_tag_target` — Resolve ``doc:<id-or-path>``, ``folder:<path>`` or a ``record_id``.
- `plan_tag_write` — WritePlan replacing the target's tags through the existing writers.

Импортирует модули todoc: [`todoc.adapters.formats.jsonfmt`](../../code/adapters/formats-jsonfmt.md), [`todoc.application.metadata_patch`](../../code/application/metadata-patch.md), [`todoc.domain.models`](../../code/domain/models.md), [`todoc.errors`](../../code/root/errors.md).

## Инварианты

- Единица счёта — сущность: документ, запись или папка с `.config.json`.
- JSON-зеркало документа считается в своей колонке и не раздувает общий счёт.

## Подводные камни

- Запись тегов в зеркало отклоняется — `tags.mirror_record`.

Коды отказа, которые испускает модуль (причина и исправление — в записях диагностик):

[`tags.mirror_record`](../../records/diagnostics/tags-mirror-record.json), [`tags.target_not_found`](../../records/diagnostics/tags-target-not-found.json), [`usage.unknown_value`](../../records/diagnostics/usage-unknown-value.json).

## Связи

- Запись: [`code_module:todoc-application-tags`](../../records/code_modules/application-tags.json) — факты генератора (`facts`), от них зависит этот текст через `derived_from`.
- Возможность: [`capability:todoc-search-read`](../../records/capabilities/todoc-search-read.json), спека — [search-read](../../specs/search-read/spec.md).
- Используется в: [`todoc.cli`](../../code/root/cli.md).
- Тесты: `tests/unit/test_tags_catalog.py`.
- Архитектура: [arc42](../../architecture/arc42.md), [слои и адаптеры](../../architecture/system-architecture.md).
