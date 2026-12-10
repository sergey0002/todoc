---
id: doc:todoc-ref-cli-docs
title: "Справочник CLI todoc: docs"
doc_type: reference
lang: ru
created: 2026-12-06
updated: 2026-12-10
generated: true
diataxis: reference
audience: [user, agent, developer]
tags: [reference, generated]
---

# Справочник CLI todoc: docs

<!-- Сгенерировано tools/gen_code_docs.py из записей проекта; руками не править — правьте записи (purpose, cause, fix, effect) и перезапустите `render`. -->

Команд: 14. Общие для всех команд опции (`--root`, `--output`, `--project`, `--log-*` …) перечислены в `facts.common_options` записей.

## `todoc docs dedupe`

**Назначение:** Найти вероятные пары дублей среди репортов одного типа по шагам воспроизведения, кодам диагностик, компоненту и словам заголовка (только чтение).

Rank likely duplicate pairs by steps, codes, component and wording (read-only).

- эффект `read`; область `single-root`; форматы `json`, `table`, `markdown`

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--doc-type` | text |  | bug_report | Type of the documents to compare. |
| `--id` | text |  | — | Only pairs with this document (e.g. a report just filed). |
| `--min-score` | float range 0.0–1.0 |  | 0.3 | — |
| `--limit` | integer range 1–1000 |  | 10 | — |
| `--within` | text |  | . | — |
| `--scope` | choice: active\|archive\|all |  | all | Archive visibility scope: duplicates are often already archived. |
| `--cursor` | text |  | — | — |
| `--fields` | text |  | — | — |
| `--exclude-fields` | text |  | — | — |

Запись: `cli_command:todoc-docs-dedupe`.

## `todoc docs edit`

**Назначение:** Внести точечную правку в документ из скрипта по схеме предпросмотр → `--apply` с CAS.

Review-first patch edit (preview default, --apply to write).

- эффект `write`; область `single-root`; форматы `json`, `table`, `markdown`

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--id` | text | да | — | — |
| `--patch-file` | text | да | — | — |
| `--if-hash` | text |  | — | — |
| `--preview` | boolean |  | — | — |
| `--apply` | boolean |  | — | — |
| `--save-plan` | text |  | — | Save this preview to FILE (outside the dataset); apply it later with `todoc plan apply --plan-file FILE`. |

Запись: `cli_command:todoc-docs-edit`.

## `todoc docs flow render`

**Назначение:** Собрать витрину флоу (state machine, шаги, таблица решений, Mermaid) из записи `flow`/`agent_flow`.

Витрина флоу из записи: state machine, шаги (agent_flow), таблица решений, mermaid, lineage, термины.

- эффект `write`; область `single-root`; форматы `json`, `table`, `markdown`

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--id` | text | да | — | — |
| `--section` | choice: state\|steps\|table\|mermaid\|lineage\|terms |  | — | Одна секция витрины вместо полного markdown. |
| `--write` | text |  | — | Материализовать витрину в файл (fm derived_from). |
| `--preview` | boolean |  | — | — |
| `--apply` | boolean |  | — | — |
| `--if-hash` | text |  | — | Canonical CAS precondition hash. |
| `--if-plan-hash` | text |  | — | Deprecated: use --if-hash. (DEPRECATED) |
| `--save-plan` | text |  | — | Save this preview to FILE (outside the dataset); apply it later with `todoc plan apply --plan-file FILE`. |

Запись: `cli_command:todoc-docs-flow-render`.

## `todoc docs flow walk`

**Назначение:** Пройти дерево решений флоу: ветви по приоритету и пути до терминалов — без записи.

Пройти дерево решений флоу: ветви по приоритету, props развилок, пути до терминалов.

- эффект `read`; область `single-root`; форматы `json`, `table`, `markdown`

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--id` | text | да | — | — |
| `--at` | text |  | — | Старт обхода с узла дерева (id узла). |
| `--all-paths` | boolean |  | — | Все ациклические пути до терминалов вместо основного. |

Запись: `cli_command:todoc-docs-flow-walk`.

## `todoc docs links`

**Назначение:** Найти битые локальные ссылки Markdown с координатами источника.

Audit broken local Markdown links with source coordinates.

- эффект `read`; область `single-root`; форматы `json`, `table`, `markdown`

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--limit` | integer range 1–1000 |  | 20 | — |
| `--within` | text |  | . | — |
| `--cursor` | text |  | — | — |
| `--fields` | text |  | — | — |
| `--exclude-fields` | text |  | — | — |

Запись: `cli_command:todoc-docs-links`.

## `todoc docs list`

**Назначение:** Перечислить документы по типу, статусу, тегам и атрибутам — обзор «что есть и в каком состоянии».

List current document metadata. Filter with --attr-NAME 'value1|value2'.

- эффект `read`; область `single-root`; форматы `json`, `table`, `markdown`

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--doc-type` | text … |  | — | Effective document type; separate alternatives by \|. |
| `--type` | text … |  | — | Deprecated: use --doc-type. (DEPRECATED) |
| `--dir-type` | text … |  | — | Effective directory type; separate alternatives by \|. |
| `--scope` | choice: active\|archive\|all |  | — | Archive visibility scope (default: active). |
| `--within` | text |  | . | — |
| `--tag` | text |  | — | — |
| `--tag-in` | text … |  | — | Match at least one tag, separated by \|. |
| `--tag-all` | text … |  | — | Match every tag, separated by \|. |
| `--file-format` | choice: markdown\|json\|csv\|opaque |  | — | — |
| `--attribute` | <text text> … |  | — | — |
| `--filter-file` | file |  | — | — |
| `--filter-fields` | boolean |  | — | List declared and observed metadata fields in this scope. |
| `--status` | text … |  | — | — |
| `--status-missing` | boolean |  | — | — |
| `--status-not` | text … |  | — | Exclude these statuses, separated by \|; documents without status stay. Not combinable with --status/--status-missing. |
| `--origin` | choice: document\|record |  | — | Authored documents or JSON mirrors under records/. |
| `--fields` | text |  | — | — |
| `--exclude-fields` | text |  | — | — |
| `--fields-help` | boolean |  | — | — |
| `--view` | text |  | flat | — |
| `--limit` | integer range 1–1000 |  | 50 | — |
| `--cursor` | text |  | — | — |
| `--include-disabled` | boolean |  | — | Also show disabled items, marked disabled: true with disabled_by. |
| `--disabled-only` | boolean |  | — | Only disabled items (mute !, folder enabled: false, skill-manager profile, toggle field). |

Запись: `cli_command:todoc-docs-list`.

## `todoc docs merge-duplicate`

**Назначение:** Склеить дубль с каноническим репортом: у дубля `status: duplicate` и `duplicate_of`, в «Заметки» канонического — ссылка и недостающие шаги и доказательства, живые ссылки на дубль — на канонический (превью → `--apply --if-hash`).

Склеить дубль: у дубля `status: duplicate` и `duplicate_of`, в «Заметки» канонического —
    ссылка на дубль и его шаги и доказательства, которых там нет; живые ссылки на дубль — на канонический.

- эффект `read`; область `single-root`; форматы `json`, `table`, `markdown`

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--keep` | text | да | — | Canonical report (document id); usually the earlier `found`. |
| `--duplicate` | text | да | — | Report that repeats it (document id). |
| `--preview` | boolean |  | — | — |
| `--apply` | boolean |  | — | — |
| `--if-hash` | text |  | — | Canonical CAS precondition hash. |
| `--save-plan` | text |  | — | Save this preview to FILE (outside the dataset); apply it later with `todoc plan apply --plan-file FILE`. |

Запись: `cli_command:todoc-docs-merge-duplicate`.

## `todoc docs move`

**Назначение:** Перенести или переименовать документ с автоматической правкой входящих ссылок.

Preview or apply a single Markdown move with automatic link rewrites.

- эффект `write`; область `single-root`; форматы `json`, `table`, `markdown`

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--from` | text |  | — | — |
| `--id` | text |  | — | — |
| `--to` | text | да | — | — |
| `--preview` | boolean |  | — | — |
| `--apply` | boolean |  | — | — |
| `--if-hash` | text |  | — | Canonic CAS precondition hash (plan). |
| `--if-plan-hash` | text |  | — | Deprecated: use --if-hash. (DEPRECATED) |
| `--keep-id` | boolean |  | — | — |
| `--pin-type` | boolean |  | — | — |
| `--verbose` | boolean |  | — | — |
| `--save-plan` | text |  | — | Save this preview to FILE (outside the dataset); apply it later with `todoc plan apply --plan-file FILE`. |

Запись: `cli_command:todoc-docs-move`.

## `todoc docs new`

**Назначение:** Создать документ из стартового шаблона его типа без риска перезаписи.

Create a document from its type's starter template (create-only, no-overwrite).

- эффект `write`; область `single-root`; форматы `json`, `table`, `markdown`

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--title` | text | да | — | — |
| `--dir` | text |  | inbox | — |
| `--path` | text |  | — | Явный относительный путь вместо --dir + slug. |
| `--slug` | text |  | — | Имя файла без .md (латиница, цифры, дефисы). Обязателен для типа с identity: путь <dir>/<префикс><slug>.md, занятый идентификатор — ошибка identity.taken. |
| `--doc-type` | text |  | — | Тип документа: шаблон и структура из папки типа. |
| `--type` | text |  | — | Deprecated: use --doc-type. (DEPRECATED) |
| `--template` | text |  | — | Тип документа или путь к файлу шаблона. |
| `--attributes-file` | text |  | — | JSON object with custom document metadata. |
| `--preview` | boolean |  | — | Show the write plan without creating the file. |
| `--apply` | boolean |  | — | — |
| `--if-hash` | text |  | — | Canonical CAS precondition hash. |
| `--if-plan-hash` | text |  | — | Deprecated: use --if-hash. (DEPRECATED) |
| `--save-plan` | text |  | — | Save this preview to FILE (outside the dataset); apply it later with `todoc plan apply --plan-file FILE`. |

Запись: `cli_command:todoc-docs-new`.

## `todoc docs read`

**Назначение:** Прочитать фрагмент документа (раздел, указатель, строки, колонки) в пределах бюджета.

Bounded projection read (section/pointer/columns).

- эффект `read`; область `single-root`; форматы `json`, `table`, `markdown`

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--id` | text |  | — | — |
| `--section` | text |  | — | — |
| `--anchor` | text |  | — | — |
| `--line-range` | text |  | — | — |
| `--pointer` | text |  | — | — |
| `--columns` | text |  | — | — |
| `--rows` | integer range 1– |  | — | — |
| `--where` | text |  | — | — |
| `--budget` | integer range 1– |  | — | Maximum Unicode characters of text (not JSON bytes). With an explicit budget, headings/tags/related require --fields; coordinates and lines are preserved. |
| `--fields` | text |  | — | — |
| `--exclude-fields` | text |  | — | — |

Запись: `cli_command:todoc-docs-read`.

## `todoc docs search`

**Назначение:** Найти документы по тексту и метаданным с детерминированным ранжированием.

Search document text or apply metadata filters with --attr-NAME 'value1|value2'.

- эффект `read`; область `single-root`; форматы `json`, `table`, `markdown`

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--doc-type` | text … |  | — | Effective document type; separate alternatives by \|. |
| `--type` | text … |  | — | Deprecated: use --doc-type. (DEPRECATED) |
| `--dir-type` | text … |  | — | Effective directory type; separate alternatives by \|. |
| `--scope` | choice: active\|archive\|all |  | — | Archive visibility scope (default: active). |
| `--query` | text |  | — | — |
| `--budget` | integer range 1– |  | — | Maximum UTF-8 bytes of the serialized result items (envelope excluded). |
| `--limit` | integer range 1–1000 |  | 10 | — |
| `--within` | text |  | . | — |
| `--cursor` | text |  | — | — |
| `--tag` | text |  | — | Match one exact tag. |
| `--tag-in` | text … |  | — | Match at least one tag, separated by \|. |
| `--tag-all` | text … |  | — | Match every tag, separated by \|. |
| `--file-format` | choice: markdown\|json\|csv\|opaque |  | — | — |
| `--attribute` | <text text> … |  | — | — |
| `--filter-file` | file |  | — | — |
| `--fields` | text |  | — | — |
| `--exclude-fields` | text |  | — | — |
| `--view` | text |  | flat | — |
| `--include-disabled` | boolean |  | — | Also show disabled items, marked disabled: true with disabled_by. |
| `--disabled-only` | boolean |  | — | Only disabled items (mute !, folder enabled: false, skill-manager profile, toggle field). |

Запись: `cli_command:todoc-docs-search`.

## `todoc docs status`

**Назначение:** Прочитать или сменить статус документа в пределах статусов его типа.

Чтение/смена статуса md-документа: fm `status`, набор — allowed_statuses его doc_type.

- эффект `read`; область `single-root`; форматы `json`, `table`, `markdown`

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--id` | text … | да | — | Документ; повторяемый — все проверяются до первой записи. |
| `--set` | text |  | — | Новое значение статуса (без --set — чтение). |
| `--basis` | text |  | — | Основание смены статуса: фраза пользователя или ссылка на решение (поле status_basis). |
| `--preview` | boolean |  | — | — |
| `--apply` | boolean |  | — | — |
| `--if-hash` | text |  | — | Canonical CAS precondition hash. |
| `--if-plan-hash` | text |  | — | Deprecated: use --if-hash. (DEPRECATED) |
| `--save-plan` | text |  | — | Save this preview to FILE (outside the dataset); apply it later with `todoc plan apply --plan-file FILE`. |

Запись: `cli_command:todoc-docs-status`.

## `todoc docs suggest`

**Назначение:** Подобрать папку для нового документа по заголовкам, тегам и псевдонимам папок.

Rank folders using their declared titles, tags and aliases.

- эффект `read`; область `single-root`; форматы `json`, `table`, `markdown`

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--query` | text |  | — | Search for a place to file or find documents. |
| `--limit` | integer range 1–1000 |  | 5 | — |
| `--within` | text |  | . | — |
| `--dir-type` | text … |  | — | Effective directory type; separate alternatives by \|. |
| `--scope` | choice: active\|archive\|all |  | — | Archive visibility scope (default: active). |
| `--fields` | text |  | — | — |
| `--exclude-fields` | text |  | — | — |
| `--cursor` | text |  | — | — |

Запись: `cli_command:todoc-docs-suggest`.

## `todoc docs tree`

**Назначение:** Получить компактное дерево папок и документов с курсором.

Compact derived outline (folders + documents).

- эффект `read`; область `single-root`; форматы `json`, `table`, `markdown`

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--within` | text |  | — | — |
| `--dir-type` | text … |  | — | Effective directory type; separate alternatives by \|. |
| `--scope` | choice: active\|archive\|all |  | — | Archive visibility scope (default: active). |
| `--depth`, `--max-depth` | integer range 0– |  | 3 | — |
| `--limit` | integer range 1–1000 |  | 50 | — |
| `--cursor` | text |  | — | — |
| `--view` | text |  | tree | — |
| `--fields` | text |  | — | — |
| `--exclude-fields` | text |  | — | — |
| `--match` | text |  | — | Фильтр папок Фазой A скоринга (.config.json): score ≥ 0.25, порядок score → order → путь. |
| `--tag` | text |  | — | Documents with this tag (a\|b — any of them); folders stay above a match. |
| `--tag-in` | text … |  | — | Match at least one tag, separated by \|. |
| `--tag-all` | text … |  | — | Match every tag, separated by \|. |
| `--include-disabled` | boolean |  | — | Also show disabled items, marked disabled: true with disabled_by. |
| `--disabled-only` | boolean |  | — | Only disabled items (mute !, folder enabled: false, skill-manager profile, toggle field). |

Запись: `cli_command:todoc-docs-tree`.
