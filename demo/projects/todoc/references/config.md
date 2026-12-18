---
id: doc:todoc-ref-config
title: "Справочник конфигурации todoc"
doc_type: reference
lang: ru
created: 2026-12-06
updated: 2026-12-17
generated: true
diataxis: reference
audience: [user, agent, developer]
tags: [reference, generated]
---

# Справочник конфигурации todoc

<!-- Сгенерировано tools/gen_code_docs.py из записей проекта; руками не править — правьте записи (purpose, cause, fix, effect) и перезапустите `render`. -->

Параметров: 38.

## Переменные окружения

| Имя | По умолчанию | Эффект | Читается в |
|---|---|---|---|
| `TODOC_LOG_FILE` | — | — | `action_log.py` |
| `TODOC_LOG_LEVEL` | — | — | `action_log.py` |
| `TODOC_PROJECT` | — | — | `project_scope.py` |
| `TODOC_PROJECTS` | — | — | `project_scope.py` |
| `TODOC_ROOT` | — | — | `capabilities.py`, `service.py` |
| `TODOC_SESSION_ID` | — | — | `action_log.py` |

## Ключи состояния (state.json)

| Имя | По умолчанию | Эффект | Читается в |
|---|---|---|---|
| `agent.guidance_mode` | — | — | `state.py`, `cli.py` |
| `context.current_project` | — | — | `project_scope.py`, `state.py` |
| `context.projects` | — | — | `project_scope.py`, `state.py` |
| `flow.active` | — | — | `state.py`, `cli.py` |
| `log.level` | — | — | `action_log.py`, `state.py` |

## Ключи .todoc/dataset.json

| Имя | По умолчанию | Эффект | Читается в |
|---|---|---|---|
| `dataset_id` | — | — | `action_log.py`, `context.py`, `documents.py`, `folder_config.py` … |
| `directory_rules` | — | — | `config.py` |
| `directory_types` | — | — | `config.py`, `descriptors.py` |
| `document_rules` | — | — | `config.py` |
| `document_types` | — | — | `config.py`, `descriptors.py` |
| `enabled_formats` | — | — | `config.py` |
| `entity_types` | — | — | `queues.py`, `validator.py`, `cli.py`, `config.py` … |
| `follow_symlinks` | — | — | `config.py`, `service.py` |
| `history` | — | — | `journal.py`, `objects.py`, `fingerprint.py`, `history.py` … |
| `layout` | — | — | `migrate.py`, `project_admin.py`, `project_scope.py` |
| `limits` | — | — | `queues.py`, `validator.py`, `cli.py`, `config.py` … |
| `logging` | — | — | `cli.py`, `config.py`, `service.py` |
| `queries` | — | — | `config.py` |
| `relation_types` | — | — | `plan_audit.py`, `cli.py`, `config.py`, `descriptors.py` |
| `schema_version` | — | — | `action_log.py`, `agent_flows.py`, `changes.py`, `filters.py` … |
| `trusted_workflows` | — | — | `config.py` |

## Ключи .config.json папки

| Имя | По умолчанию | Эффект | Читается в |
|---|---|---|---|
| `aliases` | — | — | `folder_config.py`, `folderize.py` |
| `description` | — | — | `agent_flows.py`, `context_pack.py`, `folder_config.py`, `folderize.py` … |
| `disabled_harness` | — | — | `folder_config.py` |
| `enabled` | true | false в .config.json папки (включая раздел vault и паспорт проекта) скрывает папку и всё её содержимое в выборках todoc; не-boolean даёт folder.config.bad_type (конфиг fail-open не применяется). | `agent_flows.py`, `folder_config.py`, `modules.py`, `cli.py` |
| `icon` | — | — | `folder_config.py` |
| `lang` | — | — | `folder_config.py`, `folderize.py`, `write.py`, `cli.py` |
| `order` | — | — | `changes.py`, `context.py`, `folder_config.py`, `folderize.py` … |
| `related_projects` | — | — | `folder_config.py`, `project_admin.py`, `cli.py` |
| `schema_version` | — | — | `action_log.py`, `agent_flows.py`, `changes.py`, `filters.py` … |
| `tags` | — | — | `store.py`, `agent_flows.py`, `documents.py`, `folder_config.py` … |
| `title` | — | — | `markdown.py`, `agent_flows.py`, `changes.py`, `context_pack.py` … |
