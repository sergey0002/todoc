---
id: doc:todoc-ref-cli-tags
title: "Справочник CLI todoc: tags"
doc_type: reference
lang: ru
created: 2026-12-06
updated: 2026-12-09
generated: true
diataxis: reference
audience: [user, agent, developer]
tags: [reference, generated]
---

# Справочник CLI todoc: tags

<!-- Сгенерировано tools/gen_code_docs.py из записей проекта; руками не править — правьте записи (purpose, cause, fix, effect) и перезапустите `render`. -->

Команд: 2. Общие для всех команд опции (`--root`, `--output`, `--project`, `--log-*` …) перечислены в `facts.common_options` записей.

## `todoc tags list`

**Назначение:** Увидеть каталог тегов с числом документов, записей, папок и зеркал.

Tag catalog: each tag with counts of documents, records, folders and JSON mirrors (read-only).

- эффект `read`; область `single-root`; форматы `json`, `table`, `markdown`

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--kind` | text … |  | — | Entity kinds, separated by \| (document\|record\|folder). |
| `--within` | text |  | . | Only entities under this path. |
| `--match` | text |  | — | Keep tags containing this substring (case-insensitive). |
| `--sort` | choice: count\|tag |  | count | — |
| `--limit` | integer range 1–1000 |  | 200 | — |
| `--cursor` | text |  | — | — |

Запись: `cli_command:todoc-tags-list`.

## `todoc tags set`

**Назначение:** Задать, добавить или убрать теги документа, записи или папки.

Set, add or remove tags of a document, record or folder (preview by default).

- эффект `read`; область `single-root`; форматы `json`, `table`, `markdown`

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--id` | text | да | — | doc:<id or path> \| <record_id> \| folder:<path>. |
| `--tags` | text … |  | — | Tags, separated by \|. |
| `--mode` | choice: replace\|add\|remove |  | replace | — |
| `--preview` | boolean |  | — | Show the change without writing (default). |
| `--apply` | boolean |  | — | — |
| `--if-hash` | text |  | — | Canonical CAS precondition hash from the preview. |
| `--save-plan` | text |  | — | Save this preview to FILE (outside the dataset); apply it later with `todoc plan apply --plan-file FILE`. |

Запись: `cli_command:todoc-tags-set`.
