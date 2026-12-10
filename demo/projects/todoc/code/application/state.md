---
id: doc:projects/todoc/code/application/state.md
title: "Модуль todoc.application.state"
doc_type: module_doc
lang: ru
created: 2026-12-07
updated: 2026-12-10
diataxis: explanation
audience: ["developer", "agent"]
tags: ["code", "module-doc", "application"]
derived_from: ["projects/todoc/records/code_modules/application-state.json#/facts@sha256:0ac6d940b877ae9355a40d683581e0ab69817e588aa142df1403709ec39bd6f6"]
---

# Модуль `todoc.application.state`

## Ответственность

Агентский стейт сессии `state.json` вне данных: белый список ключей, лимиты, атомарная запись.

Файл `src/todoc/application/state.py` (строк кода: 162), слой `application`.

## Устройство

Публичные символы (первая строка докстроки):

- `state_path` — Файл стейта датасета: ``{XDG_STATE_HOME|~/.local/state}/todoc/state-<id>.json``.
- `load_state` — Прочитать стейт; отсутствующий файл = пустой стейт, битый — ``state.file_unavailable``.
- `set_var` — Записать значение переменной стейта (whitelist + лимиты), вернуть новый стейт.
- `set_vars` — Set (str) or remove (None) several keys with one atomic file write.
- `get_var` — Прочитать переменную: ``None`` — файла нет или ключ не установлен.
- `unset_var` — Удалить переменную; ``True`` — была и удалена, ``False`` — не установлена.

Импортирует модули todoc: [`todoc.adapters.filesystem.scanner`](../../code/adapters/filesystem-scanner.md), [`todoc.errors`](../../code/root/errors.md).

## Инварианты

- Файл `{XDG_STATE_HOME|~/.local/state}/todoc/state-<dataset_id>.json`; датасет не мутирует.
- Ключи — белый список v1; несколько ключей пишутся одной атомарной записью.

## Подводные камни

- Битый файл стейта — `state.file_unavailable`; неизвестный ключ — `state.unknown_key`.

Коды отказа, которые испускает модуль (причина и исправление — в записях диагностик):

[`state.file_unavailable`](../../records/diagnostics/state-file-unavailable.json), [`state.invalid_value`](../../records/diagnostics/state-invalid-value.json), [`state.limit_exceeded`](../../records/diagnostics/state-limit-exceeded.json), [`state.unknown_key`](../../records/diagnostics/state-unknown-key.json).

## Связи

- Запись: [`code_module:todoc-application-state`](../../records/code_modules/application-state.json) — факты генератора (`facts`), от них зависит этот текст через `derived_from`.
- Возможность: [`capability:todoc-state-context`](../../records/capabilities/todoc-state-context.json), спека — [state-context](../../specs/state-context/spec.md); [`capability:todoc-context-planning`](../../records/capabilities/todoc-context-planning.json), спека — [context-planning](../../specs/context-planning/spec.md).
- Используется в: [`todoc.application.action_log`](../../code/application/action-log.md), [`todoc.application.project_admin`](../../code/application/project-admin.md), [`todoc.application.project_scope`](../../code/application/project-scope.md), [`todoc.cli`](../../code/root/cli.md).
- Тесты: `tests/unit/test_action_log_config.py`, `tests/unit/test_project_scope.py`, `tests/unit/test_release_contracts.py`, `tests/unit/test_state.py`, `tests/unit/test_wave_cli_helpers.py`.
- Архитектура: [arc42](../../architecture/arc42.md), [слои и адаптеры](../../architecture/system-architecture.md).
