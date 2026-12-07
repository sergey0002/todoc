---
id: doc:todoc-ref-cli-ignore
title: "Справочник CLI todoc: ignore"
doc_type: reference
lang: ru
created: 2026-12-06
updated: 2026-12-06
generated: true
diataxis: reference
audience: [user, agent, developer]
tags: [reference, generated]
---

# Справочник CLI todoc: ignore

<!-- Сгенерировано tools/gen_code_docs.py из записей проекта; руками не править — правьте записи (purpose, cause, fix, effect) и перезапустите `render`. -->

Команд: 1. Общие для всех команд опции (`--root`, `--output`, `--project`, `--log-*` …) перечислены в `facts.common_options` записей.

## `todoc ignore check`

Проверить, какие пути исключены каскадом .todocignore или системными правилами.

- эффект `read`; область `single-root`; форматы `json`, `table`, `markdown`

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `paths` | text … |  | — | — |
| `--stdin` | boolean |  | — | Читать пути построчно из stdin. |

Запись: `cli_command:todoc-ignore-check`.
