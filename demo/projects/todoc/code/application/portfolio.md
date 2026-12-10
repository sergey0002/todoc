---
id: doc:projects/todoc/code/application/portfolio.md
title: "Модуль todoc.application.portfolio"
doc_type: module_doc
lang: ru
created: 2026-12-07
updated: 2026-12-09
diataxis: explanation
audience: ["developer", "agent"]
tags: ["code", "module-doc", "application"]
derived_from: ["projects/todoc/records/code_modules/application-portfolio.json#/facts@sha256:fd4a0056b48121fbebac8abac9e006dbc1f0c16b61b7e508a2546c7e590fffde"]
---

# Модуль `todoc.application.portfolio`

## Ответственность

`todoc plan portfolio`: сквозной обзор статусов планов и идей через общие фазы, проверка покрытия и готовности волн.

Файл `src/todoc/application/portfolio.py` (строк кода: 298), слой `application`.

## Устройство

Публичные символы (первая строка докстроки):

- `build_portfolio` — Items with comparable phases, phase counts, coverage findings and warnings.
- `coverage_is_empty`
- `wave_candidates` — Authored ``plan`` / ``roadmap`` documents in the ``open`` phase — the texts the CLI must read.
- `wave_report` — ``file_collisions``, ``wave_cards_lint``, ``ready_waves`` and dependency warnings.
- `wave_cards_failing`

Импортирует модули todoc: [`todoc.adapters.formats.markdown`](../../code/adapters/formats-markdown.md), [`todoc.application.documents`](../../code/application/documents.md), [`todoc.typing_system.descriptors`](../../code/typing-system/descriptors.md).

## Инварианты

- Каждый тип отображает свои статусы на общие фазы через `status_phases`.
- Раздел покрытия только сообщает о расхождениях, статусы не меняет.

## Подводные камни

- Статус без фазы — `portfolio.unmapped_status`; ссылка на неизвестную волну — `portfolio.unknown_wave_dependency`.

Коды отказа, которые испускает модуль (причина и исправление — в записях диагностик):

[`portfolio.unknown_wave_dependency`](../../records/diagnostics/portfolio-unknown-wave-dependency.json), [`portfolio.unmapped_status`](../../records/diagnostics/portfolio-unmapped-status.json).

## Связи

- Запись: [`code_module:todoc-application-portfolio`](../../records/code_modules/application-portfolio.json) — факты генератора (`facts`), от них зависит этот текст через `derived_from`.
- Возможность: [`capability:todoc-search-read`](../../records/capabilities/todoc-search-read.json), спека — [search-read](../../specs/search-read/spec.md).
- Используется в: [`todoc.cli`](../../code/root/cli.md).
- Тесты: `tests/unit/test_portfolio.py`, `tests/unit/test_roadmap_doc_type.py`, `tests/unit/test_wave_cli_helpers.py`.
- Архитектура: [arc42](../../architecture/arc42.md), [слои и адаптеры](../../architecture/system-architecture.md).
