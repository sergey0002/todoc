---
id: doc:projects/todoc/code/application/move.md
title: "Модуль todoc.application.move"
doc_type: module_doc
lang: ru
created: 2026-12-07
updated: 2026-12-09
diataxis: explanation
audience: ["developer", "agent"]
tags: ["code", "module-doc", "application"]
derived_from: ["projects/todoc/records/code_modules/application-move.json#/facts@sha256:906cfb2432cb6f63f7c0c0a1152c0a9121fbb4ea886f3f9e358da876e2481ac9"]
---

# Модуль `todoc.application.move`

## Ответственность

Перенос одного документа по схеме review-first: проверка путей, план, предпросмотр, применение под блокировкой.

Файл `src/todoc/application/move.py` (строк кода: 307), слой `application`.

## Устройство

Публичные символы (первая строка докстроки):

- `digest`
- `today`
- `checked_path` — Check lexical AND physical components, including dangling symlinks.
- `MoveFile` (класс)
- `MovePlan` (класс)
- `fresh_context`
- `resolve_source`
- `resolve_target`
- `read_bytes`
- `plan_move`
- `plan_relocation` — The shared relocation planner behind ``docs move`` and ``todoc folderize``.
- `virtual_scan`
- `validate_files`
- `stale_findings`
- `MoveFailure` (класс) — An operation failure with explicit source-of-truth commit state.
- `commit_files` — Compatible move facade; caller owns move-lock, shared helper owns history.
- `apply_move`

Импортирует модули todoc: [`todoc.adapters.filesystem.locks`](../../code/adapters/filesystem-locks.md), [`todoc.adapters.filesystem.scanner`](../../code/adapters/filesystem-scanner.md), [`todoc.application.move_rewrite`](../../code/application/move-rewrite.md), [`todoc.application.paging`](../../code/application/paging.md), [`todoc.application.placement`](../../code/application/placement.md), [`todoc.application.source_commit`](../../code/application/source-commit.md), [`todoc.application.staleness`](../../code/application/staleness.md), [`todoc.application.write`](../../code/application/write.md), [`todoc.errors`](../../code/root/errors.md), [`todoc.service`](../../code/root/service.md).

## Инварианты

- Истина — исходники, а не опубликованный индекс: план строится по живому корпусу.
- Проверяются лексические и физические компоненты пути, включая висячие симлинки.
- Перенос запрещён при невалидной базе датасета.

## Подводные камни

- Любая ошибка `validate` в датасете (даже битая ссылка) блокирует перенос — `move.baseline_invalid`; исключение — `folder.doc_type_not_allowed` (`placement.blocking_errors`, AD-24): предпросмотр показывает её предупреждением с подсказкой.
- Цель в папке с точкой в начале имени (`.research/`) отказывает `move.path_invalid` — [bug-docs-move-refuses-dot-folder](../../bugs/bug-docs-move-refuses-dot-folder.md).
- Перенос только сменой регистра — `move.case_only_rename`; смена расширения — `move.extension_mismatch`.

Коды отказа, которые испускает модуль (причина и исправление — в записях диагностик):

[`move.baseline_invalid`](../../records/diagnostics/move-baseline-invalid.json), [`move.case_only_rename`](../../records/diagnostics/move-case-only-rename.json), [`move.extension_mismatch`](../../records/diagnostics/move-extension-mismatch.json), [`move.hash_mismatch`](../../records/diagnostics/move-hash-mismatch.json), [`move.path_invalid`](../../records/diagnostics/move-path-invalid.json), [`move.pin_type_unavailable`](../../records/diagnostics/move-pin-type-unavailable.json), [`move.plan_stale`](../../records/diagnostics/move-plan-stale.json), [`move.same_path`](../../records/diagnostics/move-same-path.json), [`move.source_ambiguous`](../../records/diagnostics/move-source-ambiguous.json), [`move.source_not_found`](../../records/diagnostics/move-source-not-found.json), [`move.source_not_markdown`](../../records/diagnostics/move-source-not-markdown.json), [`move.source_unreadable`](../../records/diagnostics/move-source-unreadable.json), [`move.source_unsupported`](../../records/diagnostics/move-source-unsupported.json), [`move.target_dir_missing`](../../records/diagnostics/move-target-dir-missing.json), [`move.target_exists`](../../records/diagnostics/move-target-exists.json), [`move.target_reserved`](../../records/diagnostics/move-target-reserved.json), [`move.target_symlink`](../../records/diagnostics/move-target-symlink.json), [`move.validation_failed`](../../records/diagnostics/move-validation-failed.json), [`usage.error`](../../records/diagnostics/usage-error.json).

## Связи

- Запись: [`code_module:todoc-application-move`](../../records/code_modules/application-move.json) — факты генератора (`facts`), от них зависит этот текст через `derived_from`.
- Возможность: [`capability:todoc-move-folderize`](../../records/capabilities/todoc-move-folderize.json), спека — [move-folderize](../../specs/move-folderize/spec.md).
- Используется в: [`todoc.application.folderize`](../../code/application/folderize.md), [`todoc.application.history`](../../code/application/history.md), [`todoc.application.move_rewrite`](../../code/application/move-rewrite.md), [`todoc.cli`](../../code/root/cli.md).
- Тесты: `tests/cli/test_cli_docs_move.py`, `tests/cli/test_cli_queues.py`, `tests/unit/test_folderize.py`, `tests/unit/test_history_move.py`, `tests/unit/test_move.py`, `tests/unit/test_move_guards.py`, `tests/unit/test_move_overlay.py`, `tests/unit/test_move_rewrite.py`, `tests/unit/test_source_commit.py`.
- Архитектура: [arc42](../../architecture/arc42.md), [слои и адаптеры](../../architecture/system-architecture.md).
