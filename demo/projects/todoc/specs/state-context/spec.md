---
id: doc:projects/todoc/specs/state-context/spec.md
title: "Спека: агентский стейт и контекст"
doc_type: spec_doc
lang: ru
created: 2026-12-07
updated: 2026-12-10
status: active
status_basis: "владелец: «переводи все» (ревью 14 спек, PR #219)"
audience: [agent, developer]
diataxis: reference
tags: ["specs", "spec-doc", "capability", "state-context"]
---

# Спека: агентский стейт и контекст

**Capability:** `capability:todoc-state-context` · **Изменение:** — (спека текущего поведения)
**Источники:** [18. Агентский стейт и контекст](../../state/18-agent-state-and-context.md).

## Пользовательские истории

- **P1.** Как агент, я помню текущий проект и позицию флоу между вызовами, не трогая датасет.
- **P2.** Как агент, я собираю контекст изменения в пределах бюджета.

## Требования

### Requirement: req-001 — стейт вне DATA_ROOT

Стейт SHALL храниться в `$XDG_STATE_HOME/todoc/state-<dataset_id>.json` (по умолчанию `~/.local/state`) и принимать только разрешённые ключи версии 1; `state set|unset` пишут только с `--apply`.

- **Проверка:** `test_state_path_under_xdg`, `test_state_set_get_roundtrip`, `test_state_get_missing_returns_null` и ещё 5 (`tests/unit/test_state.py`, `tests/cli/test_cli_state.py`).

### Requirement: req-002 — контекст с бюджетом

`context --change ID|--tag NAME` SHALL объединять события, сведения об изменении и файлы в пределах `--budget` (8000 символов по умолчанию) и сообщать `used_chars`.

- **Проверка:** `test_context_collects_record_deltas_and_files`, `test_context_unknown_change`, `test_context_budget_truncates_files` и ещё 13 (`tests/unit/test_context.py`).

## Сценарии

#### Scenario: неразрешённый ключ

- **WHEN** `state set foo bar`
- **THEN** отказ с перечнем разрешённых ключей, файл стейта не меняется.

## Критерии успеха

- Каждое требование req-001…req-002 — запись `requirement` с ребром `verifies` от `test_suite`; `gen_code_docs.py coverage` не показывает требований без проверки.

## Открытые вопросы

- Нет.
