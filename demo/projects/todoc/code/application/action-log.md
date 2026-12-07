---
id: doc:projects/todoc/code/application/action-log.md
title: "Модуль todoc.application.action_log"
doc_type: module_doc
lang: ru
created: 2026-12-07
updated: 2026-12-07
diataxis: explanation
audience: ["developer", "agent"]
tags: ["code", "module-doc", "application"]
derived_from: ["projects/todoc/records/code_modules/application-action-log.json#/facts@sha256:e7089b711828107dfe4ca35251a78a48d9cf6884a3c8e05a6e6018020ff72498"]
---

# Модуль `todoc.application.action_log`

## Ответственность

Операционный журнал вызовов CLI вне DATA_ROOT: конфиг логирования, очистка argv, классификация уровня события, ротация и чтение для `todoc trace`.

Файл `src/todoc/application/action_log.py` (строк кода: 921), слой `application`.

## Устройство

Публичные символы (первая строка докстроки):

- `LoggingConfig` (класс)
- `logs_dir` — Return ``{XDG_STATE_HOME|~/.local/state}/todoc/logs``.
- `log_file_for` — Resolve the target JSONL path for ``dataset_id`` (or ``global.jsonl``).
- `validate_logging_section` — Validate optional ``dataset.json['logging']`` block.
- `resolve_logging_config` — Resolve effective logging config across CLI -> ENV -> state.json -> dataset.json -> default.
- `sanitize_argv` — Truncate long argv tokens and summarize payload files by size + sha256 only.
- `classify_event_level` — Classify completed CLI invocation into error / warning / notice / all.
- `should_emit_log` — Return True when ``event_level`` should be logged at ``configured_level``.
- `compact_diagnostics` — Keep at most MAX_LOGGED_DIAGNOSTICS compact {code, severity, path} items.
- `write_log_entry` — Write one compact JSONL line to stderr (optional) and rotating file (fail-open).
- `CallTrace` (класс)
- `preparse_log_flags` — Best-effort early scan of global log flags from raw argv before Click runs.
- `begin_call` — Start tracking a CLI invocation in the current contextvar scope.
- `current_call`
- `update_call_options`
- `record_dataset_opened`
- `record_scan_metrics`
- `record_index_usage`
- `record_history_event`
- `record_emitted_envelope`
- `suppress_current_file_log`
- `finalize_call` — Finalize CallTrace, reset contextvar, and emit JSONL entry if threshold matches.
- `parse_trace_bound` — Parse an ISO-8601 date or timestamp into UTC, raising trace.invalid_filter on error.
- `read_trace_entries` — Read and filter operational JSONL entries newest-first across active + rotated files.
- `summarize_trace` — Compute bounded aggregate metrics over filtered trace entries.
- `plan_trace_clear` — Build a review-first plan for removing a dataset/global operational log and backups.
- `apply_trace_clear` — Execute removal of a dataset/global operational log and its numeric backups.

Импортирует модули todoc: [`todoc.adapters.filesystem.scanner`](../../code/adapters/filesystem-scanner.md), [`todoc.application.state`](../../code/application/state.md), [`todoc.errors`](../../code/root/errors.md).

## Инварианты

- Чистый application-модуль: без `click` и без вывода в stdout.
- Логи лежат в `{XDG_STATE_HOME|~/.local/state}/todoc/logs/<dataset_id>.jsonl` (до выбора датасета — `global.jsonl`), не в данных.
- Ошибка файловой системы при логировании не роняет команду (fail-open).
- Длинные аргументы усекаются, файлы-полезные нагрузки записываются только размером и sha256.

## Подводные камни

- Лог внутри DATA_ROOT запрещён — `trace.log_inside_data_root`.
- Порядок приоритета настроек: CLI → ENV → `state.json` → `dataset.json` → умолчания; неверный блок `logging` — `config.invalid_logging`.

Коды отказа, которые испускает модуль (причина и исправление — в записях диагностик):

[`config.invalid_logging`](../../records/diagnostics/config-invalid-logging.json), [`trace.invalid_filter`](../../records/diagnostics/trace-invalid-filter.json), [`trace.log_inside_data_root`](../../records/diagnostics/trace-log-inside-data-root.json).

## Связи

- Запись: [`code_module:todoc-application-action-log`](../../records/code_modules/application-action-log.json) — факты генератора (`facts`), от них зависит этот текст через `derived_from`.
- Возможность: [`capability:todoc-interop-trace`](../../records/capabilities/todoc-interop-trace.json), спека — [interop-trace](../../specs/interop-trace/spec.md).
- Используется в: [`todoc.application.history`](../../code/application/history.md), [`todoc.cli`](../../code/root/cli.md), [`todoc.config`](../../code/root/config.md), [`todoc.output.capabilities`](../../code/output/capabilities.md), [`todoc.output.envelope`](../../code/output/envelope.md), [`todoc.service`](../../code/root/service.md).
- Тесты: `tests/cli/test_cli_action_log_intercept.py`, `tests/cli/test_cli_trace.py`, `tests/unit/test_action_log_config.py`, `tests/unit/test_action_log_metrics.py`, `tests/unit/test_action_log_writer.py`.
- Архитектура: [arc42](../../architecture/arc42.md), [слои и адаптеры](../../architecture/system-architecture.md).
