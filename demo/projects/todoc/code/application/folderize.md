---
id: doc:projects/todoc/code/application/folderize.md
title: "Модуль todoc.application.folderize"
doc_type: module_doc
lang: ru
created: 2026-12-07
updated: 2026-12-08
diataxis: explanation
audience: ["developer", "agent"]
tags: ["code", "module-doc", "application"]
derived_from: ["projects/todoc/records/code_modules/application-folderize.json#/facts@sha256:3083e1b4fac28be589a9c700e55d18aad8b9bdceead9e392611ae82eb7165dbe"]
---

# Модуль `todoc.application.folderize`

## Ответственность

`todoc folderize`: превращение документа или записи в одноимённую папку с выведенным `.config.json`.

Файл `src/todoc/application/folderize.py` (строк кода: 361), слой `application`.

## Устройство

Публичные символы (первая строка докстроки):

- `build_folder_config` — Derive ``.config.json`` for the new folder from the entity itself (§4.2 of the plan).
- `render_folder_config` — Serialize and check the future ``.config.json`` with the ``validate`` code path.
- `FolderizePlan` (класс)
- `plan_folderize` — Plan turning one document or record into a same-named folder (read-only).
- `plan_summary` — The ``data.result`` fields of a folderize preview (§4.1 of the plan).
- `remove_empty_folder` — Remove ``folder`` if it is a real directory with nothing left in it.
- `apply_folderize` — Recompute on the live corpus under ``move.lock`` and commit one ``doc.folderize`` event.

Импортирует модули todoc: [`todoc.adapters.filesystem.ignore`](../../code/adapters/filesystem-ignore.md), [`todoc.adapters.filesystem.locks`](../../code/adapters/filesystem-locks.md), [`todoc.adapters.formats.markdown`](../../code/adapters/formats-markdown.md), [`todoc.application.folder_config`](../../code/application/folder-config.md), [`todoc.application.move`](../../code/application/move.md), [`todoc.application.paging`](../../code/application/paging.md), [`todoc.application.placement`](../../code/application/placement.md), [`todoc.application.write_guard`](../../code/application/write-guard.md), [`todoc.errors`](../../code/root/errors.md).

## Инварианты

- План — это `docs move` плюс `.config.json`; конфиг проверяется той же функцией, что и в `validate`, до записи.
- Применение пересчитывает план под `move.lock` и коммитит одно событие `doc.folderize`.

## Подводные камни

- Устаревший план — `folderize.plan_stale`; цель уже существует или игнорируется — `folderize.target_exists` / `folderize.target_ignored`.

Коды отказа, которые испускает модуль (причина и исправление — в записях диагностик):

[`folderize.alias_collision`](../../records/diagnostics/folderize-alias-collision.json), [`folderize.already_folderized`](../../records/diagnostics/folderize-already-folderized.json), [`folderize.config_invalid`](../../records/diagnostics/folderize-config-invalid.json), [`folderize.plan_stale`](../../records/diagnostics/folderize-plan-stale.json), [`folderize.source_ambiguous`](../../records/diagnostics/folderize-source-ambiguous.json), [`folderize.source_not_found`](../../records/diagnostics/folderize-source-not-found.json), [`folderize.source_unsupported`](../../records/diagnostics/folderize-source-unsupported.json), [`folderize.target_exists`](../../records/diagnostics/folderize-target-exists.json), [`folderize.target_ignored`](../../records/diagnostics/folderize-target-ignored.json), [`folderize.type_changed`](../../records/diagnostics/folderize-type-changed.json), [`move.baseline_invalid`](../../records/diagnostics/move-baseline-invalid.json), [`move.source_unreadable`](../../records/diagnostics/move-source-unreadable.json), [`move.validation_failed`](../../records/diagnostics/move-validation-failed.json), [`usage.error`](../../records/diagnostics/usage-error.json).

## Связи

- Запись: [`code_module:todoc-application-folderize`](../../records/code_modules/application-folderize.json) — факты генератора (`facts`), от них зависит этот текст через `derived_from`.
- Возможность: [`capability:todoc-move-folderize`](../../records/capabilities/todoc-move-folderize.json), спека — [move-folderize](../../specs/move-folderize/spec.md).
- Используется в: [`todoc.application.history`](../../code/application/history.md), [`todoc.cli`](../../code/root/cli.md).
- Тесты: `tests/unit/test_folder_config_check.py`, `tests/unit/test_folderize.py`.
- Архитектура: [arc42](../../architecture/arc42.md), [слои и адаптеры](../../architecture/system-architecture.md).
