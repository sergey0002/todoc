---
id: doc:todoc-ref-cli-root
title: "Справочник CLI todoc: команды верхнего уровня"
doc_type: reference
lang: ru
created: 2026-12-06
updated: 2026-12-06
generated: true
diataxis: reference
audience: [user, agent, developer]
tags: [reference, generated]
---

# Справочник CLI todoc: команды верхнего уровня

<!-- Сгенерировано tools/gen_code_docs.py из записей проекта; руками не править — правьте записи (purpose, cause, fix, effect) и перезапустите `render`. -->

Команд: 21. Общие для всех команд опции (`--root`, `--output`, `--project`, `--log-*` …) перечислены в `facts.common_options` записей.

## `todoc blame`

List changes to a file or one of its sections.

- эффект `read`; область `single-root`; форматы `json`, `table`, `markdown`

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--path` | text | да | — | — |
| `--section` | text |  | — | — |
| `--fields` | text |  | — | — |
| `--exclude-fields` | text |  | — | — |
| `--limit` | integer range |  | 50 | — |
| `--cursor` | text |  | — | — |
| `--view` | text |  | flat | — |

Запись: `cli_command:todoc-blame`.

## `todoc check`

Short health summary + general diagnostics (multi-root isolated).

- эффект `read`; область `single-root`; форматы `json`, `table`, `markdown`

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--strict` | boolean |  | — | Warnings become failures. |

Запись: `cli_command:todoc-check`.

## `todoc check-config`

Validate dataset configs before use.

- эффект `read`; область `single-root`; форматы `json`, `table`, `markdown`

Запись: `cli_command:todoc-check-config`.

## `todoc context`

Весь контекст задачи одним вызовом, в пределах бюджета в символах.

- эффект `read`; область `single-root`; форматы `json`, `table`, `markdown`

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--change` | text |  | — | — |
| `--tag` | text |  | — | — |
| `--budget` | integer range |  | 8000 | — |
| `--with-diff` | boolean |  | — | — |

Запись: `cli_command:todoc-context`.

## `todoc diff`

Разница между двумя ревизиями файла; без rev_b — против текущего состояния.

- эффект `read`; область `single-root`; форматы `json`, `table`, `markdown`

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `rev_a` | text |  | — | — |
| `rev_b` | text |  | — | — |
| `--path` | text | да | — | — |
| `--context` | integer range |  | 3 | — |
| `--budget` | integer range |  | — | — |

Запись: `cli_command:todoc-diff`.

## `todoc doctor`

Report checks and optionally repair the derived index.

- эффект `read`; область `single-root`; форматы `json`, `table`, `markdown`

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--check` | text |  | — | Comma-separated check ids. |
| `--scope` | text |  | — | Группа проверок: dataset \| environment \| all. |
| `--fix` | boolean |  | — | Preview rebuilding a missing, stale, or corrupt index. |
| `--preview` | boolean |  | — | — |
| `--apply` | boolean |  | — | — |
| `--if-hash` | text |  | — | Canonical CAS precondition hash. |
| `--if-plan-hash` | text |  | — | Deprecated: use --if-hash. (DEPRECATED) |
| `--save-plan` | text |  | — | Save this preview to FILE (outside the dataset); apply it later with `todoc plan apply --plan-file FILE`. |

Запись: `cli_command:todoc-doctor`.

## `todoc explain-path`

Show resolved type/rule for a path — документы И папки (с .config.json-метой предка).

- эффект `read`; область `single-root`; форматы `json`, `table`, `markdown`

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `path` | text | да | — | — |

Запись: `cli_command:todoc-explain-path`.

## `todoc fix`

Preview/apply a supported fix (review-first).

- эффект `write`; область `single-root`; форматы `json`, `table`, `markdown`

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--diagnostic` | text | да | — | — |
| `--preview` | boolean |  | — | — |
| `--apply` | boolean |  | — | — |
| `--if-hash` | text |  | — | Canonic CAS precondition hash (plan). |
| `--if-plan-hash` | text |  | — | Deprecated: use --if-hash. (DEPRECATED) |
| `--save-plan` | text |  | — | Save this preview to FILE (outside the dataset); apply it later with `todoc plan apply --plan-file FILE`. |

Запись: `cli_command:todoc-fix`.

## `todoc folderize`

Превратить документ или запись в одноимённую папку с .config.json (preview → --apply).

- эффект `write`; область `single-root`; форматы `json`, `table`, `markdown`

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--path` | text |  | — | Документ или JSON-запись, путь от DATA_ROOT. |
| `--id` | text |  | — | doc_id документа или record_id записи. |
| `--title` | text |  | — | Заголовок папки (иначе из title/name/H1/имени файла). |
| `--description` | text |  | — | Описание папки (иначе из «Сути» или первого абзаца). |
| `--aliases` | text |  | — | Алиасы папки через «\|». |
| `--order` | integer |  | — | Порядок папки среди соседей. |
| `--keep-id` | boolean |  | — | Сохранить прежний doc_id в front matter (только Markdown). |
| `--preview` | boolean |  | — | — |
| `--apply` | boolean |  | — | — |
| `--if-hash` | text |  | — | plan_hash из предпросмотра. |
| `--verbose` | boolean |  | — | Показать unified diff всех файлов. |
| `--save-plan` | text |  | — | Save this preview to FILE (outside the dataset); apply it later with `todoc plan apply --plan-file FILE`. |

Запись: `cli_command:todoc-folderize`.

## `todoc init`

Create portable .todoc/ control files (never scans/moves user data).

- эффект `read`; область `no-root`; форматы `json`, `table`, `markdown`

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--root` | text | да | — | DATA_ROOT to initialize. |
| `--dataset-id` | text |  | — | Идентификатор датасета. По умолчанию случаен; явное значение делает демо-датасет и фикстуры воспроизводимыми. |
| `--document-metadata` | boolean |  | — | Install the shared schema for managed documents. |
| `--preview` | boolean |  | — | — |
| `--apply` | boolean |  | — | — |
| `--if-hash` | text |  | — | Canonical CAS precondition hash. |
| `--if-plan-hash` | text |  | — | Deprecated: use --if-hash. (DEPRECATED) |
| `--save-plan` | text |  | — | Save this preview to FILE (outside the dataset); apply it later with `todoc plan apply --plan-file FILE`. |

Запись: `cli_command:todoc-init`.

## `todoc log`

List matching history events in reverse journal order.

- эффект `read`; область `single-root`; форматы `json`, `table`, `markdown`

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--path` | text |  | — | — |
| `--section` | text |  | — | Только события, пересекающие этот заголовок. |
| `--change` | text |  | — | — |
| `--history-tag`, `--tag` | text |  | — | — |
| `--kind` | text |  | — | — |
| `--since` | text |  | — | — |
| `--until` | text |  | — | — |
| `--limit` | integer range |  | 20 | — |
| `--cursor` | text |  | — | — |
| `--fields` | text |  | — | — |
| `--exclude-fields` | text |  | — | — |
| `--view` | text |  | flat | — |

Запись: `cli_command:todoc-log`.

## `todoc revert`

Откат файла к ревизии. Без --apply — только план (review-first).

- эффект `write`; область `single-root`; форматы `json`, `table`, `markdown`

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `rev` | text |  | — | — |
| `--path` | text |  | — | — |
| `--change` | text |  | — | — |
| `--if-hash` | text |  | — | Canonic CAS precondition hash. |
| `--if-plan-hash` | text |  | — | Deprecated: use --if-hash. (DEPRECATED) |
| `--preview` | boolean |  | — | — |
| `--apply` | boolean |  | — | — |
| `--expected-hash` | text |  | — | Deprecated: use --if-hash. (DEPRECATED) |

Запись: `cli_command:todoc-revert`.

## `todoc scan`

Deterministic traversal without writing indexes.

- эффект `read`; область `single-root`; форматы `json`, `table`, `markdown`

Запись: `cli_command:todoc-scan`.

## `todoc show`

Содержимое файла на ревизии (или текущее, если rev не задан).

- эффект `read`; область `single-root`; форматы `json`, `table`, `markdown`

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `rev` | text |  | — | — |
| `--path` | text | да | — | — |
| `--budget` | integer range |  | — | — |

Запись: `cli_command:todoc-show`.

## `todoc stale`

Report documents whose dependencies drifted, acknowledge a drift, or re-anchor (BUG-011).

- эффект `read`; область `single-root`; форматы `json`, `table`, `markdown`

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--path` | text |  | — | Only this owner document/record (with --git-range: or folder). |
| `--severity` | text |  | — | Filter diagnostics by severity. |
| `--ack` | text |  | — | Acknowledge staleness of this owner. |
| `--reason` | text |  | — | Why the drift is not relevant (required with --ack). |
| `--preview` | boolean |  | — | — |
| `--apply` | boolean |  | — | Write the acknowledgement (default: preview). |
| `--if-hash` | text |  | — | Canonic CAS precondition hash. |
| `--expected-hash` | text |  | — | Deprecated: use --if-hash. (DEPRECATED) |
| `--anchor` | text … |  | — | Print the current anchor of path[#/pointer\|#section:H] (read-only, repeatable). |
| `--section` | text |  | — | Section heading for a single --anchor target. |
| `--reanchor` | text |  | — | Rewrite drifted anchors of this markdown owner to current hashes (preview by default). |
| `--only` | text |  | — | With --reanchor: only dependencies on this path. |
| `--git-range` | text |  | — | BASE..HEAD: markdown documents that mention files changed in the range but were not changed themselves (read-only). |

Запись: `cli_command:todoc-stale`.

## `todoc status`

Quick state snapshot (distinct from doctor).

- эффект `read`; область `single-root`; форматы `json`, `table`, `markdown`

Запись: `cli_command:todoc-status`.

## `todoc sync`

Finalize direct file edits: bump updated, record history, refresh index, and validate.

- эффект `write`; область `single-root`; форматы `json`, `table`, `markdown`

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--out` | text |  | — | Write envelope inside DATA_ROOT. |
| `--dirty` | boolean |  | — | Synchronize all locally modified/created/deleted data files. |
| `--if-hash` | text |  | — | Optimistic precondition hash before direct edit. |
| `--allow-derived` | boolean |  | — | Allow syncing generated views despite derived_from. |
| `--no-history` | boolean |  | — | Skip writing local history snapshot/journal event. |
| `--preview` | boolean |  | — | — |
| `--apply` | boolean |  | — | — |
| `paths` | text … |  | — | — |
| `--save-plan` | text |  | — | Save this preview to FILE (outside the dataset); apply it later with `todoc plan apply --plan-file FILE`. |

Запись: `cli_command:todoc-sync`.

## `todoc tag`

Метка на ревизии: привязка истории к релизу.

- эффект `write`; область `single-root`; форматы `json`, `table`, `markdown`

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `name` | text | да | — | — |
| `--rev` | text |  | — | По умолчанию — последнее событие журнала. |
| `--message` | text |  | — | — |
| `--preview` | boolean |  | — | — |
| `--apply` | boolean |  | — | — |
| `--if-hash` | text |  | — | Canonical CAS precondition hash. |
| `--if-plan-hash` | text |  | — | Deprecated: use --if-hash. (DEPRECATED) |
| `--save-plan` | text |  | — | Save this preview to FILE (outside the dataset); apply it later with `todoc plan apply --plan-file FILE`. |

Запись: `cli_command:todoc-tag`.

## `todoc timeline`

List journal events and fact intervals in chronological order.

- эффект `read`; область `single-root`; форматы `json`, `table`, `markdown`

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--as-of` | text |  | — | Состояние на этот момент (ISO-8601). |
| `--path` | text |  | — | Только события и факты этого файла. |
| `--limit` | integer range |  | 200 | — |
| `--cursor` | text |  | — | — |
| `--fields` | text |  | — | — |
| `--exclude-fields` | text |  | — | — |
| `--view` | text |  | flat | — |

Запись: `cli_command:todoc-timeline`.

## `todoc tree`

Дерево по типам: только папки и файлы нужных типов, промежуточные папки схлопнуты.

- эффект `read`; область `single-root`; форматы `json`, `table`, `markdown`

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--within` | text |  | — | Поддерево (папки через \|); по умолчанию весь DATA_ROOT. |
| `--lineage-for` | text |  | — | Цепочка подходящих предков папки от корня до неё (вместо --within). |
| `--dir-type` | text … |  | — | Эффективный тип папки-узла; остальные папки схлопываются (skipped_dirs). Через \|. |
| `--doc-type` | text … |  | — | Тип документа; через \|. |
| `--entity-type` | text … |  | — | Тип JSON-записи; вместе с --doc-type — объединение. Через \|. |
| `--format` | text … |  | — | Формат файла: markdown\|json\|csv. |
| `--tag-in` | text … |  | — | Хотя бы один тег из списка через \|. |
| `--tag-all` | text … |  | — | Все теги из списка через \|. |
| `--keep-empty` | boolean |  | — | Показывать подходящие папки без элементов. |
| `--max-depth` | integer range |  | — | Глубина по сжатому дереву (корень — 0). |
| `--limit` | integer range |  | 200 | Максимум строк: папки + элементы. |
| `--scope` | choice |  | — | Архив: active (по умолчанию), archive, all. |
| `--include-disabled` | boolean |  | — | Also show disabled items, marked disabled: true with disabled_by. |
| `--disabled-only` | boolean |  | — | Only disabled items (mute !, folder enabled: false, skill-manager profile, toggle field). |

Запись: `cli_command:todoc-tree`.

## `todoc validate`

Detailed file/rule/location report.

- эффект `read`; область `single-root`; форматы `json`, `table`, `markdown`

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--all` | boolean |  | — | — |
| `--lint` | boolean |  | — | Add skill quality warnings (skills.lint_*) of the skills vaults. |

Запись: `cli_command:todoc-validate`.
