---
id: doc:todoc-ref-cli-project
title: "Справочник CLI todoc: project"
doc_type: reference
lang: ru
created: 2026-12-06
updated: 2026-12-09
generated: true
diataxis: reference
audience: [user, agent, developer]
tags: [reference, generated]
---

# Справочник CLI todoc: project

<!-- Сгенерировано tools/gen_code_docs.py из записей проекта; руками не править — правьте записи (purpose, cause, fix, effect) и перезапустите `render`. -->

Команд: 8. Общие для всех команд опции (`--root`, `--output`, `--project`, `--log-*` …) перечислены в `facts.common_options` записей.

## `todoc project add`

**Назначение:** Добавить проекты в окно чтения, не меняя фокус.

Добавить проекты в окно, не меняя фокус (пустой фокус получает первый).

- эффект `write`; область `single-root`; форматы `json`, `table`, `markdown`

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--preview` | boolean |  | — | — |
| `--apply` | boolean |  | — | — |
| `--if-hash` | text |  | — | Canonical CAS precondition hash. |
| `slugs` | text … | да | — | — |
| `--save-plan` | text |  | — | Save this preview to FILE (outside the dataset); apply it later with `todoc plan apply --plan-file FILE`. |

Запись: `cli_command:todoc-project-add`.

## `todoc project focus`

**Назначение:** Сменить проект записи по умолчанию (фокус).

Сменить фокус (проект записи по умолчанию) и добавить его в окно.

- эффект `write`; область `single-root`; форматы `json`, `table`, `markdown`

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--preview` | boolean |  | — | — |
| `--apply` | boolean |  | — | — |
| `--if-hash` | text |  | — | Canonical CAS precondition hash. |
| `slug` | text | да | — | — |
| `--save-plan` | text |  | — | Save this preview to FILE (outside the dataset); apply it later with `todoc plan apply --plan-file FILE`. |

Запись: `cli_command:todoc-project-focus`.

## `todoc project init`

**Назначение:** Создать каркас нового проекта `projects/<slug>/`.

Создать каркас projects/<slug>/ (.config.json, HOME.md, harness/, ideas/, plan/, state/, tasks/).

- эффект `write`; область `single-root`; форматы `json`, `table`, `markdown`

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `slug` | text | да | — | — |
| `--title` | text |  | — | Title in .config.json and HOME.md (default: the slug). |
| `--description` | text |  | — | — |
| `--preview` | boolean |  | — | — |
| `--apply` | boolean |  | — | — |
| `--if-hash` | text |  | — | Canonical CAS precondition hash. |
| `--allow-layout-switch` | boolean |  | — | Allow the first project of a flat dataset to switch the layout to projects (bug-project-init-flat-layout-hides-corpus). |
| `--save-plan` | text |  | — | Save this preview to FILE (outside the dataset); apply it later with `todoc plan apply --plan-file FILE`. |

Запись: `cli_command:todoc-project-init`.

## `todoc project list`

**Назначение:** Перечислить проекты датасета с паспортом и маркерами окна.

Проекты из projects/*: паспорт, маркеры focus/active/core, число документов.

- эффект `read`; область `single-root`; форматы `json`, `table`, `markdown`

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--fields` | text |  | — | — |
| `--exclude-fields` | text |  | — | — |
| `--limit` | integer range 0–1000 |  | 100 | — |
| `--cursor` | text |  | — | — |

Запись: `cli_command:todoc-project-list`.

## `todoc project migrate-flat`

**Назначение:** Перенести плоский датасет в раскладку `projects/` одной транзакцией.

Перенести плоский датасет в projects/<into>/ одной транзакцией (preview → --apply --if-hash).

- эффект `write`; область `single-root`; форматы `json`, `table`, `markdown`

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--into` | text | да | — | Slug of the project receiving the flat content. |
| `--extract-core` | boolean |  | — | Move shared harness/guides/glossary/constitution (and skills/, skill/) to projects/core/. |
| `--preview` | boolean |  | — | — |
| `--apply` | boolean |  | — | — |
| `--if-hash` | text |  | — | Canonical CAS precondition hash (required with --apply). |
| `--save-plan` | text |  | — | Save this preview to FILE (outside the dataset); apply it later with `todoc plan apply --plan-file FILE`. |

Запись: `cli_command:todoc-project-migrate-flat`.

## `todoc project remove`

**Назначение:** Убрать проекты из окна чтения.

Убрать проекты из окна (core защищён; фокус переходит к следующему активному).

- эффект `write`; область `single-root`; форматы `json`, `table`, `markdown`

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--preview` | boolean |  | — | — |
| `--apply` | boolean |  | — | — |
| `--if-hash` | text |  | — | Canonical CAS precondition hash. |
| `slugs` | text … | да | — | — |
| `--save-plan` | text |  | — | Save this preview to FILE (outside the dataset); apply it later with `todoc plan apply --plan-file FILE`. |

Запись: `cli_command:todoc-project-remove`.

## `todoc project show`

**Назначение:** Узнать текущее окно чтения: раскладку, фокус, активные проекты и источник настройки.

Текущее окно чтения: раскладка, фокус, активные проекты и источник (env, state, default).

- эффект `read`; область `single-root`; форматы `json`, `table`, `markdown`

Запись: `cli_command:todoc-project-show`.

## `todoc project use`

**Назначение:** Заменить окно чтения целиком: фокус и активные проекты.

Заменить окно: первый проект — фокус, остальные — активные (core подключается сам).

- эффект `write`; область `single-root`; форматы `json`, `table`, `markdown`

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--preview` | boolean |  | — | — |
| `--apply` | boolean |  | — | — |
| `--if-hash` | text |  | — | Canonical CAS precondition hash. |
| `slugs` | text … | да | — | — |
| `--with-related` | boolean |  | — | Also connect related_projects of the first project. |
| `--save-plan` | text |  | — | Save this preview to FILE (outside the dataset); apply it later with `todoc plan apply --plan-file FILE`. |

Запись: `cli_command:todoc-project-use`.
