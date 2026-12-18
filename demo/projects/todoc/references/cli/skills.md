---
id: doc:todoc-ref-cli-skills
title: "Справочник CLI todoc: skills"
doc_type: reference
lang: ru
created: 2026-12-06
updated: 2026-12-16
generated: true
diataxis: reference
audience: [user, agent, developer]
tags: [reference, generated]
---

# Справочник CLI todoc: skills

<!-- Сгенерировано tools/gen_code_docs.py из записей проекта; руками не править — правьте записи (purpose, cause, fix, effect) и перезапустите `render`. -->

Команд: 4. Общие для всех команд опции (`--root`, `--output`, `--project`, `--log-*` …) перечислены в `facts.common_options` записей.

## `todoc skills attach`

**Назначение:** Подключить диспетчер-скил todoc к платформе агента одной точкой входа.

Диспетчер-скил todoc → одна точка входа для любого агента.

- эффект `write`; область `single-root`; форматы `json`, `table`, `markdown`

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--to` | text | да | — | Каталог скилов платформы (.claude/skills/, .agents/skills/, .cursor/skills/, ...). |
| `--force` | boolean |  | — | Перезаписать существующий скил todoc. |
| `--preview` | boolean |  | — | — |
| `--apply` | boolean |  | — | — |
| `--if-hash` | text |  | — | Canonical CAS precondition hash. |
| `--if-plan-hash` | text |  | — | Deprecated: use --if-hash. (DEPRECATED) |
| `--save-plan` | text |  | — | Save this preview to FILE (outside the dataset); apply it later with `todoc plan apply --plan-file FILE`. |

Запись: `cli_command:todoc-skills-attach`.

## `todoc skills import`

**Назначение:** Импортировать чужие скилы офлайн из папок со SKILL.md.

Офлайн-импорт чужих скилов: папки со SKILL.md, обвязка пакетов не переносится.

- эффект `write`; область `single-root`; форматы `json`, `table`, `markdown`

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--src` | text | да | — | Локальная папка-скил или репо-пакет (**/SKILL.md). |
| `--skill` | text |  | — | Копировать один скил (по имени папки). |
| `--into` | text | да | — | Раздел vault, куда класть (напр. coding/review). |
| `--vault` | text |  | — | Vault from DATA_ROOT (default: skills; in the projects layout projects/core/harness/skills). |
| `--dry-run`, `--preview` | boolean |  | — | Показать план без записи. |
| `--adopt` | boolean |  | — | Источник уже в vault: валидировать и отчитаться без копии. |
| `--apply` | boolean |  | — | — |
| `--if-hash` | text |  | — | Canonical CAS precondition hash. |
| `--if-plan-hash` | text |  | — | Deprecated: use --if-hash. (DEPRECATED) |
| `--save-plan` | text |  | — | Save this preview to FILE (outside the dataset); apply it later with `todoc plan apply --plan-file FILE`. |

Запись: `cli_command:todoc-skills-import`.

## `todoc skills read`

**Назначение:** Прочитать исходник скила с метаданными в пределах бюджета.

Read one bounded skill source and its metadata.

- эффект `read`; область `single-root`; форматы `json`, `table`, `markdown`

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--vault` | text |  | skills | — |
| `--path` | text |  | — | Skill folder or relative path to SKILL.md. |
| `--line-range` | text |  | — | Inclusive line range A-B. |
| `--budget` | integer range 1– |  | 4000 | Maximum Unicode characters of skill content. |
| `--mode` | choice: auto\|compact\|guided |  | — | guided appends references/worked-example.md; auto\|compact read SKILL.md only (default: state agent.guidance_mode, else auto). |

Запись: `cli_command:todoc-skills-read`.

## `todoc skills tree`

**Назначение:** Выбрать скил по оглавлению хранилища, собранному на лету.

Оглавление хранилища скилов на лету (live-scan, без индекса — P1).

- эффект `read`; область `single-root`; форматы `json`, `table`, `markdown`

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--vault` | text |  | skills | Vault dir relative to DATA_ROOT. |
| `--within` | text |  | — | Срез раздела: префикс пути секции (напр. coding/git). |
| `--query` | text |  | — | Lowercase-подстрока по name+description+пути (кириллица работает). |
| `--all` | boolean |  | — | Deprecated alias for --include-disabled (also muted ! folders). |
| `--limit` | integer range 1–1000 |  | 100 | Bounded output (P7). |
| `--depth`, `--max-depth` | integer range 0– |  | 6 | Глубина печатаемого дерева. |
| `--view` | text |  | tree | — |
| `--fields` | text |  | — | — |
| `--exclude-fields` | text |  | — | — |
| `--cursor` | text |  | — | — |
| `--include-disabled` | boolean |  | — | Also show disabled items, marked disabled: true with disabled_by. |
| `--disabled-only` | boolean |  | — | Only disabled items (mute !, folder enabled: false, skill-manager profile, toggle field). |

Запись: `cli_command:todoc-skills-tree`.
