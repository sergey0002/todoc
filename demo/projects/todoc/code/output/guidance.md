---
id: doc:projects/todoc/code/output/guidance.md
title: "Модуль todoc.output.guidance"
doc_type: module_doc
lang: ru
created: 2026-12-07
updated: 2026-12-18
diataxis: explanation
audience: ["developer", "agent"]
tags: ["code", "module-doc", "output"]
derived_from: ["projects/todoc/records/code_modules/output-guidance.json#/facts@sha256:ea0b0b505ff3d9e33141aa82ab9f60ff7a094df7bfde776546c1b481c0a12034"]
---

# Модуль `todoc.output.guidance`

## Ответственность

Прогрессивные подсказки из встроенного каталога `data/guidance/ru.json` по коду ситуации.

Файл `src/todoc/output/guidance.py` (строк кода: 28), слой `output`.

## Устройство

Публичные символы (первая строка докстроки):

- `guidance_for` — Resolve errors or explicit successful situations without inventing diagnostics.

Модулей todoc не импортирует.

## Инварианты

- Подсказки не выдумывают диагностик: только по известному коду или явной успешной ситуации (P15).

## Подводные камни

- Код без своей подсказки получает подсказку `usage.error`; новые коды требуют записи в каталоге (тесты guidance).

Коды отказа, которые испускает модуль (причина и исправление — в записях диагностик):

[`usage.error`](../../records/diagnostics/usage-error.json).

## Связи

- Запись: [`code_module:todoc-output-guidance`](../../records/code_modules/output-guidance.json) — факты генератора (`facts`), от них зависит этот текст через `derived_from`.
- Возможность: [`capability:todoc-validation`](../../records/capabilities/todoc-validation.json), спека — [validation](../../specs/validation/spec.md).
- Используется в: [`todoc.cli`](../../code/root/cli.md), [`todoc.output.envelope`](../../code/output/envelope.md).
- Тесты: `tests/cli/test_archive_records_and_guidance.py`, `tests/cli/test_cli_identity.py`, `tests/cli/test_folderize_cli.py`, `tests/unit/test_action_log_config.py`, `tests/unit/test_config_envelope.py`, `tests/unit/test_guidance_interop_codes.py`, `tests/unit/test_guidance_planning_codes.py`, `tests/unit/test_guidance_project_codes.py`, `tests/unit/test_guidance_skills_codes.py`, `tests/unit/test_queue_model_invariants.py`.
- Архитектура: [arc42](../../architecture/arc42.md), [слои и адаптеры](../../architecture/system-architecture.md).
