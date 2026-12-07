---
id: doc:projects/todoc/code/domain/models.md
title: "Модуль todoc.domain.models"
doc_type: module_doc
lang: ru
created: 2026-12-07
updated: 2026-12-07
diataxis: explanation
audience: ["developer", "agent"]
tags: ["code", "module-doc", "domain"]
derived_from: ["projects/todoc/records/code_modules/domain-models.json#/facts@sha256:bbd801798eb8961b6810db32f18e1cfaa338a98d45908684d8e859f1e9efd005"]
---

# Модуль `todoc.domain.models`

## Ответственность

Доменные dataclass-контракты: `Diagnostic`, `Document`, `Record`, `Relation`, `WritePlan` и др.

Файл `src/todoc/domain/models.py` (строк кода: 209), слой `domain`.

## Устройство

Публичные символы (первая строка докстроки):

- `SuggestedFix` (класс)
- `Diagnostic` (класс)
- `Folder` (класс)
- `Document` (класс)
- `Record` (класс)
- `Relation` (класс)
- `SearchHit` (класс)
- `ValidationReport` (класс)
- `WritePlan` (класс)

Модулей todoc не импортирует.

## Инварианты

- Без зависимостей от Click, файловой системы и поиска.
- Общие контракты для CLI, SDK и будущих адаптеров.

## Подводные камни

- Специфичных для модуля подводных камней не выявлено; общие риски — в [arc42](../../architecture/arc42.md).

## Связи

- Запись: [`code_module:todoc-domain-models`](../../records/code_modules/domain-models.json) — факты генератора (`facts`), от них зависит этот текст через `derived_from`.
- Используется в: [`todoc.application.changes`](../../code/application/changes.md), [`todoc.application.history`](../../code/application/history.md), [`todoc.application.metadata_patch`](../../code/application/metadata-patch.md), [`todoc.application.read`](../../code/application/read.md), [`todoc.application.search`](../../code/application/search.md), [`todoc.application.staleness`](../../code/application/staleness.md), [`todoc.application.tags`](../../code/application/tags.md), [`todoc.application.validator`](../../code/application/validator.md), [`todoc.application.write`](../../code/application/write.md), [`todoc.cli`](../../code/root/cli.md), [`todoc.domain.__init__`](../../code/domain/init.md), [`todoc.service`](../../code/root/service.md).
- Тесты: `tests/unit/test_coverage_extra.py`, `tests/unit/test_policy.py`, `tests/unit/test_release_contracts.py`, `tests/unit/test_search_write.py`, `tests/unit/test_storage_contracts.py`.
- Архитектура: [arc42](../../architecture/arc42.md), [слои и адаптеры](../../architecture/system-architecture.md).
