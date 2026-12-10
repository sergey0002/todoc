---
id: doc:session-mining-ref-cli
title: "Справочник CLI session-mining"
doc_type: reference
lang: ru
created: 2026-12-06
updated: 2026-12-10
generated: true
diataxis: reference
audience: [user, agent, developer]
tags: [reference, generated]
---

# Справочник CLI session-mining

<!-- Сгенерировано tools/gen_code_docs.py из записей проекта; руками не править — правьте записи (purpose, cause, fix, effect) и перезапустите `render`. -->

Команд: 13.

## `session-mining check`

**Назначение:** Проверить рабочую папку: скилы (строго), свежесть индекса, наличие протокола, игнор `out/`.

Workspace check: skills (strict), index freshness, protocol, ignored out/.

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--text` | boolean |  | — | Human-readable output instead of JSON. |

Запись: `cli_command:session-mining-check`.

## `session-mining drivers`

**Назначение:** Показать драйверы: доступность, версию хранилища и число сессий.

Drivers: availability, store version and number of sessions.

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--text` | boolean |  | — | Human-readable output instead of JSON. |

Запись: `cli_command:session-mining-drivers`.

## `session-mining feed`

**Назначение:** Собрать компактную ленту сессии для анализирующей модели в `out/<session>/feed.json`.

Compact feed for an analysing model → out/<session>/feed.json.

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `session` | text | да | — | — |
| `--budget` | integer range 500–200000 |  | — | Token budget (config feed.budget_tokens). |
| `--text` | boolean |  | — | Human-readable output instead of JSON. |

Запись: `cli_command:session-mining-feed`.

## `session-mining find`

**Назначение:** Найти сессии, где встречается текст (заголовок, текст, ввод и вывод инструментов), новые первыми.

Sessions where NEEDLE occurs (title, text, tool input and output), newest first.

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `needle` | text | да | — | — |
| `--driver` | text |  | kilo | — |
| `--cwd` | text |  | — | Only sessions started in this directory. |
| `--limit` | integer range 1–1000 |  | 50 | — |
| `--text` | boolean |  | — | Human-readable output instead of JSON. |

Запись: `cli_command:session-mining-find`.

## `session-mining findings`

**Назначение:** Найти тупики сессии и записать `out/<session>/findings.json`.

Dead-end findings → out/<session>/findings.json.

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `session` | text | да | — | — |
| `--text` | boolean |  | — | Human-readable output instead of JSON. |

Запись: `cli_command:session-mining-findings`.

## `session-mining index`

**Назначение:** Пересобрать (или проверить с `--check`) производный `index.md` скилов рабочей папки.

Rebuild (or check) the derived index.md of the workspace skills.

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--check` | boolean |  | — | Only compare index.md with the skills. |
| `--text` | boolean |  | — | Human-readable output instead of JSON. |

Запись: `cli_command:session-mining-index`.

## `session-mining init`

**Назначение:** Создать рабочую папку (предпросмотр, затем `--apply --if-hash`).

Create the workspace (preview first).

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `target` | text |  | — | — |
| `--apply` | boolean |  | — | Write; without it only the plan is shown. |
| `--if-hash` | text |  | — | plan_hash of the preview (required with --apply). |
| `--text` | boolean |  | — | Human-readable output instead of JSON. |

Запись: `cli_command:session-mining-init`.

## `session-mining marker new-session`

**Назначение:** Напечатать свежую строку-маркер сессии.

Print a fresh session marker line.

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--text` | boolean |  | — | Human-readable output instead of JSON. |

Запись: `cli_command:session-mining-marker-new-session`.

## `session-mining marker validate`

**Назначение:** Проверить грамматику, парность и вложенность маркеров транскрипта ассистента.

Check marker grammar, pairing and nesting of an assistant transcript.

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `file` | file |  | — | — |
| `--stdin` | boolean |  | — | — |
| `--text` | boolean |  | — | Human-readable output instead of JSON. |

Запись: `cli_command:session-mining-marker-validate`.

## `session-mining parse`

**Назначение:** Нормализовать одну сессию в `out/<session>/`: `session.json`, `steps.jsonl`, `session.md`.

Normalize one session into out/<session>/: session.json, steps.jsonl, session.md.

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--driver` | text |  | — | Harness driver, with --session. |
| `--file` | file |  | — | — |
| `--stdin` | boolean |  | — | — |
| `--format` | choice: auto\|kilo-export\|jsonl\|md |  | auto | — |
| `--cwd` | text |  | — | Working directory for transcripts that do not store it. |
| `--with-children` | boolean |  | — | Nest sub-agent sessions (driver kilo). |
| `--text` | boolean |  | — | Human-readable output instead of JSON. |

Запись: `cli_command:session-mining-parse`.

## `session-mining segments`

**Назначение:** Показать кандидатов-сегменты с вердиктом success, failure или unknown.

Candidate segments with verdict success | failure | unknown.

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `session` | text | да | — | — |
| `--text` | boolean |  | — | Human-readable output instead of JSON. |

Запись: `cli_command:session-mining-segments`.

## `session-mining skill draft`

**Назначение:** Набросать `skills/<section>/<name>/SKILL.md` из успешного сегмента (предпросмотр первым).

Draft skills/<section>/<name>/SKILL.md from a successful segment (preview first).

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `session` | text | да | — | — |
| `--segment` | integer | да | — | — |
| `--name` | text | да | — | — |
| `--description` | text | да | — | — |
| `--section` | text |  | auto | Folder under skills/ or auto. |
| `--apply` | boolean |  | — | — |
| `--if-hash` | text |  | — | — |
| `--text` | boolean |  | — | Human-readable output instead of JSON. |

Запись: `cli_command:session-mining-skill-draft`.

## `session-mining stats`

**Назначение:** Посчитать метрики по уровням: сессия, ходы, скилы.

Metrics by level: session, turns, skills.

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `session` | text | да | — | — |
| `--text` | boolean |  | — | Human-readable output instead of JSON. |

Запись: `cli_command:session-mining-stats`.
