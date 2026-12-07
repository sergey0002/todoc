---
id: doc:todoc-ref-cli-index
title: "Справочник CLI todoc: index"
doc_type: reference
lang: ru
created: 2026-12-06
updated: 2026-12-07
generated: true
diataxis: reference
audience: [user, agent, developer]
tags: [reference, generated]
---

# Справочник CLI todoc: index

<!-- Сгенерировано tools/gen_code_docs.py из записей проекта; руками не править — правьте записи (purpose, cause, fix, effect) и перезапустите `render`. -->

Команд: 2. Общие для всех команд опции (`--root`, `--output`, `--project`, `--log-*` …) перечислены в `facts.common_options` записей.

## `todoc index rebuild`

**Назначение:** Пересобрать производный индекс из файлов (предпросмотр или публикация).

Preview or publish a rebuilt index.

- эффект `write`; область `single-root`; форматы `json`, `table`, `markdown`

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--force` | boolean |  | — | Recompute even when the corpus digest is unchanged. |
| `--preview` | boolean |  | — | — |
| `--apply` | boolean |  | — | — |

Запись: `cli_command:todoc-index-rebuild`.

## `todoc index status`

**Назначение:** Узнать состояние производного индекса: свежий, устаревший, повреждённый.

- эффект `read`; область `single-root`; форматы `json`, `table`, `markdown`

Запись: `cli_command:todoc-index-status`.
