---
id: doc:projects/todoc/specs/staleness/spec.md
title: "Спека: устаревание прозы и переякоривание"
doc_type: spec_doc
lang: ru
created: 2026-12-10
updated: 2026-12-10
status: active
status_basis: "владелец: «да делай» — ревью 9 черновиков (PR #222)"
audience: [agent, developer]
diataxis: reference
tags: ["specs", "spec-doc", "capability", "staleness"]
---

# Спека: устаревание прозы и переякоривание

**Capability:** `capability:todoc-staleness` · **Изменение:** — (спека текущего поведения)
**Источники:** [справочник CLI](../../state/03-cli-reference.md), [модуль `staleness`](../../code/application/staleness.md), скил `code-docs-maintainer`.

## Пользовательские истории

- **P1.** Как агент, я узнаю, какая проза устарела после правки её источников.
- **P1.** Как агент, я обновляю якоря документа одной командой, не вычисляя sha256 руками.
- **P2.** Как ревьюер, я проверяю устаревание только по файлам диапазона коммитов.

## Требования

### Requirement: req-001 — обнаружение дрейфа

`stale [--path P] [--severity S]` SHALL сравнивать хеши якорей `derived_from` с текущими фрагментами источников и сообщать устаревшую прозу диагностикой `staleness.dependency_changed`; изменение вне якорного фрагмента дрейфом не считается; зависимость вне DATA_ROOT — ошибка `staleness.dependency_outside_root`; `--path` и `--severity` фильтруют; правка исходного флоу делает его витрину устаревшей.

- **Проверка:** `test_stale_clean_corpus`, `test_stale_reports_drift`, `test_stale_ignores_unrelated_change` и ещё 4 (`tests/cli/test_cli_stale.py`, `tests/unit/test_flow_render.py`).

### Requirement: req-002 — подтверждение дрейфа

`stale --ack PATH --reason R` SHALL без `--apply` показывать план, а с `--apply` фиксировать подтверждение в документе, сохраняя байты тела (включая CRLF); без `--reason` — `usage.error`, для записи — `staleness.ack_unsupported`, устаревший `--expected-hash` — `write.hash_mismatch`.

- **Проверка:** `test_stale_ack_preview_then_apply`, `test_stale_ack_requires_reason`, `test_stale_ack_on_record_refused` и ещё 4 (`tests/cli/test_cli_stale.py`).

### Requirement: req-003 — переякоривание

`stale --anchor TARGET [--section S]` SHALL выдавать якорь `путь#фрагмент@sha256:…` текущего состояния фрагмента, а `stale --reanchor PATH [--only DEP]` — переписывать разрешимые сдвинувшиеся якоря Markdown-владельца на текущие хеши (предпросмотр, затем `--apply --if-hash`); правка источника (`docs edit`, `docs status`) подсказывает `stale --reanchor` для затронутых документов; JSON-владелец — `staleness.reanchor_unsupported`.

- **Проверка:** `test_report_scenario_status_then_reanchor`, `test_anchor_section_and_only`, `test_stale_reanchor_errors` и ещё 2 (`tests/cli/test_cli_reanchor.py`).

### Requirement: req-004 — проверка по диапазону git

`stale --git-range A..B` SHALL ограничивать проверку файлами, изменёнными в диапазоне коммитов (`changed`), и сообщать устаревшие документы только по ним; вне репозитория git — `staleness.git_unavailable` (exit 1).

- **Проверка:** `test_stale_git_range_cli`, `test_stale_git_range_errors`, `test_stale_git_range_outside_git` (`tests/unit/test_wave_cli_helpers.py`).

## Сценарии

#### Scenario: чистый проект

- **WHEN** `stale --path projects/todoc` на учебном датасете
- **THEN** `stale: 0`, диагностик нет.

#### Scenario: правка источника

- **WHEN** правка раздела идеи, на который ссылается план через `derived_from`, затем `stale`
- **THEN** `staleness.dependency_changed` у плана; `stale --reanchor plan.md --apply --if-hash H` возвращает `stale: 0`.

## Критерии успеха

- Каждое требование req-001…req-004 — запись `requirement` с ребром `verifies` от `test_suite`; `gen_code_docs.py coverage` не показывает требований без проверки.

## Открытые вопросы

- Якорь на `#/facts` записи ловит изменение фактов, но не смысл поведения: поведенческие места ищутся по диффу (подводный камень скила сопровождения).
