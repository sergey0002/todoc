---
id: doc:todoc-ref-cli-plan
title: "Справочник CLI todoc: plan"
doc_type: reference
lang: ru
created: 2026-12-06
updated: 2026-12-17
generated: true
diataxis: reference
audience: [user, agent, developer]
tags: [reference, generated]
---

# Справочник CLI todoc: plan

<!-- Сгенерировано tools/gen_code_docs.py из записей проекта; руками не править — правьте записи (purpose, cause, fix, effect) и перезапустите `render`. -->

Команд: 4. Общие для всех команд опции (`--root`, `--output`, `--project`, `--log-*` …) перечислены в `facts.common_options` записей.

## `todoc plan apply`

**Назначение:** Применить сохранённый предпросмотр (`--save-plan`) или пакетный план SDK позже, с проверкой CAS.

Apply a saved plan: a preview saved with --save-plan, or an SDK batch plan.

- эффект `read`; область `single-root`; форматы `json`, `table`, `markdown`

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--plan-file` | text | да | — | Saved preview of a write command (--save-plan) or a todoc.sdk BatchPlan (BatchPlan.to_dict()). |
| `--expected-digest` | text |  | — | CAS digest the plan must match. |
| `--idempotency-key` | text |  | — | Replay guard: same key re-applies idempotently. |

Запись: `cli_command:todoc-plan-apply`.

## `todoc plan bind`

**Назначение:** Привязать идеи к плану волны: `covers`, якоря `derived_from` и статус идей одним вызовом.

Bind ideas to a plan: covers, derived_from anchors and optional idea status (preview by default).

- эффект `write`; область `single-root`; форматы `json`, `table`, `markdown`

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--plan` | text | да | — | Plan or roadmap document id. |
| `--idea` | text … | да | — | Idea document id (repeatable). |
| `--section` | text |  | — | Anchor this idea section instead of the whole file. |
| `--set-status` | text |  | — | Also set this status on every idea. |
| `--preview` | boolean |  | — | — |
| `--apply` | boolean |  | — | — |
| `--if-hash` | text |  | — | plan_hash from the preview (required with --apply). |
| `--save-plan` | text |  | — | Save this preview to FILE (outside the dataset); apply it later with `todoc plan apply --plan-file FILE`. |

Запись: `cli_command:todoc-plan-bind`.

## `todoc plan portfolio`

**Назначение:** Увидеть сквозной статус планов и идей через общие фазы и расхождения покрытия.

Read-only overview of plans and ideas: comparable phases and plan/idea coverage (bug-no-plans-ideas-implementation-overview).

- эффект `read`; область `single-root`; форматы `json`, `table`, `markdown`

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--doc-type` | text … |  | — | Document types, separated by \| (default: plan\|idea\|after_plan). |
| `--phase` | text … |  | — | Keep items in these phases (open\|deferred\|done\|dropped\|unknown); coverage is not filtered. |
| `--fields` | text |  | — | — |
| `--exclude-fields` | text |  | — | — |
| `--limit` | integer range 1–1000 |  | 200 | — |
| `--cursor` | text |  | — | — |

Запись: `cli_command:todoc-plan-portfolio`.

## `todoc plan report`

**Назначение:** Показать отчёт по планам и идеям: прогресс, следующий шаг и группировка по проектам.

Read-only plan report: checkbox progress, next step, grouped by project.

- эффект `read`; область `single-root`; форматы `json`, `table`, `markdown`

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--doc-type` | text … |  | — | Document types, separated by \| (default: plan\|idea\|after_plan). |
| `--phase` | text … |  | — | Phases to report (open\|deferred\|done\|dropped\|unknown); default: open\|deferred\|unknown. |
| `--limit` | integer range 1–1000 |  | 200 | — |
| `--cursor` | text |  | — | — |

Запись: `cli_command:todoc-plan-report`.
