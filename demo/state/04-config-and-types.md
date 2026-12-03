---
created: 2026-11-24
updated: 2026-12-03
id: doc:state-config-types
title: "Состояние: конфигурация и типовая система"
doc_type: state_doc
status: active
lang: ru
source: docs/state/04-config-and-types.md
copied: true
tags: [state, as-is, конфигурация, состояние]
---

# 04. Конфигурация, типы и общая схема

`todoc init --root DIR --preview` показывает план, `--apply` создаёт управляющие файлы. Данные и конфигурация лежат в DATA_ROOT. `.todoc/dataset.json` задаёт `dataset_id`, доступные форматы, пути к правилам и хранилищам типов, настройку симлинков, пределы и необязательную секцию `logging` (`level`, `max_bytes`, `backup_count`; ошибки проверяются кодом `config.invalid_logging`). Файл имеет `schema_version: 1`. Актуальный объявленный набор основных параметров формируется `default_dataset()` в `src/todoc/config.py`.

| Назначение | Путь по умолчанию |
|---|---|
| Типы папок и документов | `.todoc/dir_types/`, `.todoc/doc_types/` |
| Типы записей и отношений | `.todoc/entity_types/`, `.todoc/relation_types/` |
| Правила | `.todoc/rules/directory-rules.json`, `.todoc/rules/document-rules.json` |
| Запросы | `.todoc/queries/` |
| Общая схема метаданных | `.todoc/document-metadata.schema.json` |
| Исключения индексации | `.todocignore` (каскадно в корне и подпапках, синтаксис `.gitignore` / `pathspec`) |

`type.json` описывает `type_id`, разновидность, версию и параметры типа; новые типы создаются через `todoc types create --kind ... --id <snake_case>` с именами из 1–2 слов в `snake_case` (`^[a-z][a-z0-9]*(?:_[a-z0-9]+)?$`), а существующие двусловные дефисные идентификаторы продолжают работать с предупреждением `config.legacy_type_id`. В демо все 21 прежних дефисных типа переименованы в `snake_case` (`bug-report` → `bug_report`, `agent-skill` → `agent_skill` и т.д.; 2026-11-29), `check-config` — 0 предупреждений; значения тегов и `category` карточек конкурентов остались дефисными — это не идентификаторы типов. `plan portfolio` сопоставляет дефисное и `snake_case` написание типа (`after-plan` = `after_plan`). Имена `state` и `archive` входят в `RESERVED_DIR_TYPES` (`**/state` и `**/archive`), а для срезов фактического состояния зарегистрирован `doc_type: state_doc`. Дополнительные файлы могут задавать схему, шаблон и CRUD-промпты. Тип документа вычисляется по правилам и текущим данным. Явное поле `doc_type` участвует в маршрутизации при соответствующем правиле. `explain-path` показывает назначенный тип, источник решения и совпавшее правило `.todocignore` (`todoc ignore check` проверяет конкретные пути). `types list/show/prompt/guide/create` читают и пополняют реестр и ассеты. `types metadata` показывает нарушения общей схемы среди управляемых документов и пригоден для предпросмотра миграции.

`allowed_statuses` в `type.json` документа задаёт закрытый набор статусов: `validate` отклоняет иное значение кодом `docs.status_not_allowed`, `docs status --set` и `docs new --attributes-file` — до записи. `docs status` принимает несколько `--id`: все документы и допустимость статуса проверяются до первой записи, а ответ получает список `items` (`id`, `status`, хэши) и общий `plan_hash`; с одним `--id` форма ответа прежняя. Необязательный `status_phases` отображает эти статусы на общие фазы `open`, `deferred`, `done`, `dropped`, чтобы типы с разными словами для статуса сравнивались одной выборкой (BUG-069). Ключи — подмножество `allowed_statuses`, без `allowed_statuses` ключ запрещён; нарушения дают `config.invalid_schema` в `check-config`. Неотображённый или отсутствующий статус имеет фазу `unknown`: тип не даёт сравнимого ответа, это не значит «не сделано». Функция чтения — `status_phase()` в `src/todoc/typing_system/descriptors.py`. В демо фазы заданы у `plan`, `idea` и `after_plan`; у `after_plan` статус по умолчанию `deferred`.

Необязательный `toggle_field` у `entity_type` называет булево поле записи, которое её выключает: запись с этим полем, равным `false`, скрыта в `records list|query` и `flows tree` без `--include-disabled`/`--disabled-only` (план toggleable-rules). Поле должно быть в схеме типа с `"type": "boolean"`, иначе `check-config` даёт `config.invalid_schema`; у `doc_type` ключа нет (`config.unknown_field`). В пакете и демо `agent_flow` объявляет `"toggle_field": "enabled"`.

Необязательный `status_basis` (DESIGN-Q01, вариант «б») требует записанного основания у терминальных статусов: `true` — статусы, отображённые на фазы `done` и `dropped` (нужен `status_phases`), или явный список статусов (так у `entity_type`, где фаз нет). Основание — поле `status_basis` во front matter или в записи: одна строка, дословная фраза пользователя или ссылка на решение. `docs status` и `records status` пишут его через `--basis "<фраза>"`; смена статуса без `--basis` убирает прежнее основание, повтор того же статуса — сохраняет. Движок смену не блокирует (конституция G1, вопрос Q14): терминальный статус без основания проходит, но ответ команды и `validate` дают предупреждение `status.basis_missing`. Если схема записи закрыта (`additionalProperties: false`) и не объявляет поле, `records status --basis` отказывает `records.status_basis_unsupported`. Форму ключа проверяет `check-config` (`config.invalid_schema`). В демо `status_basis: true` у `plan`, `idea`, `after_plan`, `roadmap`, у `task` — `["done", "cancelled"]`; закрытым до 2026-12-03 документам и задачам основание проставлено одной служебной фразой.

## Изменяемый контракт документов

При `init --document-metadata --apply` устанавливается общая JSON Schema Draft 2020‑12. В демо она включена. Базовая схема требует `id`, `title`, `lang`, `created` и `updated`. `status`, `tags` и `related` объявлены отдельно. Даты имеют формат `YYYY-MM-DD`. `doc_type` является также вычисляемым селектором `--type`.

В `properties` можно добавить пользовательское поле и изменить его тип. В `required` указываются обязательные поля. Markdown и JSON-документы проверяются по этой схеме и по схеме своего типа, если она задана. Для Markdown значения YAML-lite нормализуются согласно объявленным типам. Типизированные JSON-записи с `record_id` по-прежнему используют схемы сущностей. После изменения схемы выполните `check-config`, `types metadata` и `validate --all`. `docs list --filter-fields` показывает объявленные и наблюдаемые поля нужной выборки.

## Раскладка `projects/<slug>`

`init_dataset` добавляет `dir_type` `projects` и `project` и правила `reserved-projects` (`projects`) и `projects-subdirs` (`projects/*`). Раскладка вычисляется в `src/todoc/domain/projects.py`: при наличии папки `projects/` датасет имеет `layout: projects`, без неё — `legacy_flat`, и поведение прежнее (нет `result.groups`, нет скоупа). Маски типов в проектной раскладке сопоставляются относительно корня проекта. Окно проектов задаётся флагом (`--project`, `--projects`, `--all-projects`, `--no-core`), переменными `TODOC_PROJECT`/`TODOC_PROJECTS` или состоянием `project use`. Неявно подключённый `core` доступен лишь для чтения. По соглашению в нём лежат только `harness/`, `guides/`, `glossary/` и `constitution/`. Паспорт проекта `projects/<slug>/.config.json` может отключать скилы через `disabled_harness`. Если id не найден, выдаётся предупреждение `folder.config.unknown_harness_id`. Плоский датасет переводится транзакционной командой `project migrate-flat --into <slug> [--extract-core]`: preview, затем `--apply --if-hash <plan_hash>`. Если миграция не проходит валидацию, она откатывается целиком (`migration.validation_failed`).

[Форматы](05-formats.md) · [Запросы](07-search-and-read.md) · [Диагностики](06-validation-and-diagnostics.md)
