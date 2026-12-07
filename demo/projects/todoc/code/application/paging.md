---
id: doc:projects/todoc/code/application/paging.md
title: "Модуль todoc.application.paging"
doc_type: module_doc
lang: ru
created: 2026-12-07
updated: 2026-12-07
diataxis: explanation
audience: ["developer", "agent"]
tags: ["code", "module-doc", "application"]
derived_from: ["projects/todoc/records/code_modules/application-paging.json#/facts@sha256:65b919d507b35bf3dac617d51f921a77e87b6b444a43c994239ca8384df100a3"]
---

# Модуль `todoc.application.paging`

## Ответственность

Курсоры страниц, привязанные к снимку упорядоченной выборки.

Файл `src/todoc/application/paging.py` (строк кода: 40), слой `application`.

## Устройство

Публичные символы (первая строка докстроки):

- `selection_key`
- `cursor_offset`
- `next_page_cursor`
- `page`

Импортирует модули todoc: [`todoc.errors`](../../code/root/errors.md).

## Инварианты

- Курсор кодирует ключ выборки и смещение; при смене снимка курсор недействителен, а не пропускает строки.

## Подводные камни

- Курсор от другой выборки или устаревшего снимка — `cursor.invalid`.

Коды отказа, которые испускает модуль (причина и исправление — в записях диагностик):

[`cursor.invalid`](../../records/diagnostics/cursor-invalid.json).

## Связи

- Запись: [`code_module:todoc-application-paging`](../../records/code_modules/application-paging.json) — факты генератора (`facts`), от них зависит этот текст через `derived_from`.
- Используется в: [`todoc.application.documents`](../../code/application/documents.md), [`todoc.application.folderize`](../../code/application/folderize.md), [`todoc.application.history`](../../code/application/history.md), [`todoc.application.migrate`](../../code/application/migrate.md), [`todoc.application.move`](../../code/application/move.md), [`todoc.application.project_admin`](../../code/application/project-admin.md), [`todoc.application.queue_reads`](../../code/application/queue-reads.md), [`todoc.application.queues`](../../code/application/queues.md), [`todoc.application.skills`](../../code/application/skills.md), [`todoc.cli`](../../code/root/cli.md).
- Тесты: `tests/cli/test_skills_characterization.py`, `tests/cli/test_unified_failures.py`, `tests/unit/test_folderize.py`, `tests/unit/test_release_contracts.py`.
- Архитектура: [arc42](../../architecture/arc42.md), [слои и адаптеры](../../architecture/system-architecture.md).
