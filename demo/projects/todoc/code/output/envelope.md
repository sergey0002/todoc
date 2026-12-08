---
id: doc:projects/todoc/code/output/envelope.md
title: "Модуль todoc.output.envelope"
doc_type: module_doc
lang: ru
created: 2026-12-07
updated: 2026-12-07
diataxis: explanation
audience: ["developer", "agent"]
tags: ["code", "module-doc", "output"]
derived_from: ["projects/todoc/records/code_modules/output-envelope.json#/facts@sha256:332388bd6111c3046f486d7fccc2b6c510d58ba0b7a4f08bc748745f5c9e72da"]
---

# Модуль `todoc.output.envelope`

## Ответственность

JSON-конверт и рендер в форматах json/table/markdown, запись в stdout или файл.

Файл `src/todoc/output/envelope.py` (строк кода: 141), слой `output`.

## Устройство

Публичные символы (первая строка докстроки):

- `Envelope` (класс)
- `make_envelope`
- `render` — Serialize an envelope without touching stdout or the filesystem.
- `write` — Transport only: send rendered text to a file or stdout.
- `emit` — Render in json/table/markdown mode, then write to stdout or ``out_path``.

Импортирует модули todoc: [`todoc.application.action_log`](../../code/application/action-log.md), [`todoc.output.guidance`](../../code/output/guidance.md), [`todoc.output.saved_plan`](../../code/output/saved-plan.md).

## Инварианты

- Рендер не трогает stdout и файловую систему; транспорт — отдельная функция.
- Форма конверта фиксирована: `schema_version`, `ok`, `data`, `diagnostics`, `next_actions`.

## Подводные камни

- Специфичных для модуля подводных камней не выявлено; общие риски — в [arc42](../../architecture/arc42.md).

## Связи

- Запись: [`code_module:todoc-output-envelope`](../../records/code_modules/output-envelope.json) — факты генератора (`facts`), от них зависит этот текст через `derived_from`.
- Используется в: [`todoc.application.write`](../../code/application/write.md), [`todoc.cli`](../../code/root/cli.md), [`todoc.output.capabilities`](../../code/output/capabilities.md), [`todoc.output.__init__`](../../code/output/init.md).
- Тесты: `tests/cli/test_saved_plan.py`, `tests/unit/test_action_log_metrics.py`, `tests/unit/test_config_envelope.py`, `tests/unit/test_coverage_extra.py`, `tests/unit/test_release_contracts.py`, `tests/unit/test_scope_next_actions.py`, `tests/unit/test_sync.py`.
- Архитектура: [arc42](../../architecture/arc42.md), [слои и адаптеры](../../architecture/system-architecture.md).
