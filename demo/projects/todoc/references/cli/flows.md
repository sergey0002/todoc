---
id: doc:todoc-ref-cli-flows
title: "Справочник CLI todoc: flows"
doc_type: reference
lang: ru
created: 2026-12-06
updated: 2026-12-09
generated: true
diataxis: reference
audience: [user, agent, developer]
tags: [reference, generated]
---

# Справочник CLI todoc: flows

<!-- Сгенерировано tools/gen_code_docs.py из записей проекта; руками не править — правьте записи (purpose, cause, fix, effect) и перезапустите `render`. -->

Команд: 4. Общие для всех команд опции (`--root`, `--output`, `--project`, `--log-*` …) перечислены в `facts.common_options` записей.

## `todoc flows clone`

**Назначение:** Сделать агентный флоу из бизнес-флоу или копию существующего агентного флоу.

Агентный флоу из бизнес-флоу (или копия агентного): граф, состояния, исходы; превью по умолчанию.

- эффект `write`; область `single-root`; форматы `json`, `table`, `markdown`

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--from` | text | да | — | flow:<slug> or agent_flow:<slug> to copy. |
| `--to` | text | да | — | New agent_flow:<slug>. |
| `--path` | text |  | — | Explicit .json path relative to DATA_ROOT (any folder). |
| `--preview` | boolean |  | — | — |
| `--apply` | boolean |  | — | — |
| `--if-hash` | text |  | — | Canonical CAS precondition hash. |
| `--save-plan` | text |  | — | Save this preview to FILE (outside the dataset); apply it later with `todoc plan apply --plan-file FILE`. |

Запись: `cli_command:todoc-flows-clone`.

## `todoc flows step`

**Назначение:** Пройти агентный флоу по одному шагу: узел, скил, проверка, варианты и квиз для пользователя.

Один шаг агентного флоу: узел, скил шага, проверка, варианты и готовый квиз на ask-user.

- эффект `read`; область `single-root`; форматы `json`, `table`, `markdown`

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--id` | text |  | — | agent_flow record id; omitted — resume the saved cursor. |
| `--at` | text |  | — | Node id; default — the start node (or the saved node on resume). |
| `--save-cursor` | boolean |  | — | Save the position to the session state (flow.active). |

Запись: `cli_command:todoc-flows-step`.

## `todoc flows tree`

**Назначение:** Выбрать агентный флоу: что делает каждый и когда его применять.

Оглавление агентных флоу: что делает каждый и когда применять (по пути).

- эффект `read`; область `single-root`; форматы `json`, `table`, `markdown`

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--within` | text |  | — | Folder relative to DATA_ROOT. |
| `--query` | text |  | — | Every word in id, title, description or tags. |
| `--for-type` | text |  | — | Only flows a type offers (descriptor field flows). |
| `--fields` | text |  | — | — |
| `--exclude-fields` | text |  | — | — |
| `--limit` | integer range 0–1000 |  | 100 | — |
| `--cursor` | text |  | — | — |
| `--include-disabled` | boolean |  | — | Also show disabled items, marked disabled: true with disabled_by. |
| `--disabled-only` | boolean |  | — | Only disabled items (mute !, folder enabled: false, skill-manager profile, toggle field). |

Запись: `cli_command:todoc-flows-tree`.

## `todoc flows types install`

**Назначение:** Установить пакет типа `agent_flow` в существующий датасет.

Установить пакет типа agent_flow (только отсутствующий; изменённый — конфликт).

- эффект `write`; область `single-root`; форматы `json`, `table`, `markdown`

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--preview` | boolean |  | — | — |
| `--apply` | boolean |  | — | — |
| `--if-hash` | text |  | — | Canonical CAS precondition hash. |
| `--save-plan` | text |  | — | Save this preview to FILE (outside the dataset); apply it later with `todoc plan apply --plan-file FILE`. |

Запись: `cli_command:todoc-flows-types-install`.
