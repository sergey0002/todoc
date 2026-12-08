---
id: doc:todoc-ref-cli-interop
title: "Справочник CLI todoc: interop"
doc_type: reference
lang: ru
created: 2026-12-06
updated: 2026-12-07
generated: true
diataxis: reference
audience: [user, agent, developer]
tags: [reference, generated]
---

# Справочник CLI todoc: interop

<!-- Сгенерировано tools/gen_code_docs.py из записей проекта; руками не править — правьте записи (purpose, cause, fix, effect) и перезапустите `render`. -->

Команд: 1. Общие для всех команд опции (`--root`, `--output`, `--project`, `--log-*` …) перечислены в `facts.common_options` записей.

## `todoc interop export`

**Назначение:** Выгрузить запись во внешний формат (ASL, DMN, Rasa) как производный артефакт.

Запись-источник → артефакт внешнего формата (derived-артефакт, review-first).

- эффект `write`; область `single-root`; форматы `json`, `table`, `markdown`

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--kind` | choice | да | — | — |
| `--id` | text |  | — | record_id источника (для rasa можно опустить — весь глоссарий). |
| `--write` | text |  | — | Путь экспорта относительно корня (только exports/… или projects/<slug>/exports/…); без него артефакт печатается в stdout. |
| `--preview` | boolean |  | — | — |
| `--apply` | boolean |  | — | — |
| `--if-hash` | text |  | — | Canonical CAS precondition hash. |
| `--if-plan-hash` | text |  | — | Deprecated: use --if-hash. (DEPRECATED) |
| `--save-plan` | text |  | — | Save this preview to FILE (outside the dataset); apply it later with `todoc plan apply --plan-file FILE`. |

Запись: `cli_command:todoc-interop-export`.
