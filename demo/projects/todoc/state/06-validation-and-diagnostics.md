---
created: 2026-11-24
updated: 2026-12-08
id: doc:state-validation
title: "Состояние: валидация и каталог диагностик"
doc_type: state_doc
status: active
lang: ru
repo_source: "docs/state/06-validation-and-diagnostics.md"
tags: [state, as-is, диагностик, валидация]
---

# 06. Валидация и диагностики

`check-config` проверяет загрузку конфигурации, правила и типы. `check` и `validate --all` читают исходные файлы, применяют наборы правил, проверяют структуры и схемы, локальные ссылки, записи и отношения. Хранилища скилов (`skills/` и `harness/skills` проектов) проверяются проверками пакета skill-manager: сканер и стандарт, дубликаты имён, роли, правила и наборы оценок; `validate --lint` добавляет предупреждения качества `skills.lint_*`. `types metadata` показывает нарушения профиля документов. `doctor` проверяет выбранные аспекты конфигурации, Python и индекса. `doctor --scope environment` выполняет реальные пробы `entrypoint`, `python`, `venv`, `encoding`, `data_root` и работает без `--root`; `warn` означает необязательное предпочтение (например, системный Python вместо venv). `doctor --fix` готовит план ремонта производного индекса, а `--apply` выполняет его.

Диагностика содержит `code`, `severity`, `path` и `message`. Валидатор добавляет `dataset_id`, стабильный `id`, `location`, `evidence` и `suggested_fixes`. Коллекции могут выдавать более компактные сообщения. Координаты читаются как строка и колонка либо JSON Pointer. `data.meta.complete` указывает, завершён ли обход.

| Пример кода | Причина или результат |
|---|---|
| `config.invalid_schema` | Некорректная конфигурация |
| `document.schema_violation` | Данные документа не проходят схему |
| `record.schema_violation` | Запись не проходит схему сущности |
| `markdown.front_matter.yaml_unsafe` | Front matter выходит за поддерживаемый профиль |
| `markdown.front_matter.duplicate_key` | Ключ front matter повторяется (warning со строкой повтора): действует последнее значение, первое теряется (BUG-084) |
| `markdown.link.target_missing` | Не найдена цель локальной Markdown-ссылки |
| `markdown.link.target_ignored` | Ссылка из документа вне `skills/` ведёт на заигноренный в `.todocignore` файл (`warning`) |
| `ignore.unreadable`, `write.path_ignored` | Нечитаемый `.todocignore` или попытка записи по заигноренному пути |
| `config.invalid_type_id`, `config.legacy_type_id`, `config.type_dir_mismatch` | Нарушение конвенции `snake_case` у нового типа, легаси kebab-тип (`warning`) или расхождение имени папки и `type_id` |
| `usage.unknown_value`, `usage.empty_filter`, `usage.scope_conflict` | Ошибка значения фильтра `--dir-type`/`--scope`, пустой элемент `\|` или конфликт `--scope active` с путём/типом `archive` |
| `relation.dangling_target` | Цель отношения отсутствует |
| `folder.doc_type_not_allowed` | Вид документа из шапки не входит в `allowed_doc_types` вида папки; `suggested_fixes` — команда `docs move … --preview`. Ошибка `sync`/`validate` (гейт требует 0), но писателей не блокирует: `docs new`/`docs move` показывают её предупреждением, `docs move`, `folderize` и `project migrate-flat` её не считают ([размещение](04-config-and-types.md#размещение-документов-по-видам-папок)) |
| `planning.context_duplicate`, `planning.context_too_long`, `planning.task_ref_unresolved`, `planning.task_misplaced` | Папка плана (волна 18, AD-26): больше одного `task_context` в папке `plan_folder`; контекст длиннее 8000 символов текста (`warning`); у записи `task` с `plan` не находится `plan`, `context`, `plan_section` или `agent` (поле — в `location.field`); задача лежит не в `tasks/` папки своего плана (`suggested_fixes` — команда переноса). Три ошибки не блокируют писателей, гейт требует 0 |
| `agent_flow.agent_unknown`, `agent_flow.ask_user_subagent` | У шага флоу `props.agent` — роль, которой нет в `harness/agents/` ядра и проекта флоу; шаг `ask-user` отдан роли с `mode` не `primary` (AD-25) |
| `filter.invalid`, `fields.unknown` | Неподходящий фильтр или поле проекции |
| `cursor.invalid` | Курсор не подходит к выборке или снимку |
| `file.unreadable`, `read.changed` | Источник недоступен или изменился во время чтения |
| `write.hash_mismatch`, `write.busy` | Устарел план или идёт другая запись |
| `index.publish_failed`, `index.stats_failed`, `index.history_failed` | Ошибки на разных стадиях публикации индекса |
| `write.history_failed` | Файл опубликован, запись истории завершилась ошибкой |
| `history.adopt_refs_failed` | Базовое событие добавлено, ссылка head не обновлена |

Неблокирующие коды. Ошибки размещения и папки плана (`folder.doc_type_not_allowed`, `planning.context_duplicate`, `planning.task_ref_unresolved`, `planning.task_misplaced`) входят в `NON_BLOCKING_CODES` (`src/todoc/application/placement.py`): их показывают `sync`, `validate` и гейт, но писатели (`docs new`, `docs move`, `records create` и другие) из-за них не отказывают — отказ считается только по `blocking_errors` (AD-24, AD-26).

## Подсказки и исправления

`guidance` использует поставляемый русский каталог [ru.json](https://github.com/sergey0002/todoc/blob/master/src/todoc/data/guidance/ru.json). В обычном ответе режим `compact`. Для ошибок режим `on_error` содержит дедуплицированные подсказки по кодам, ссылки на скилы и документы, где они заданы. Каталог возвращает общую подсказку для неизвестного кода.

`fix --diagnostic ID --preview` использует подходящий предложенный фикс. Одинаковое доказательство, повторённое в одной строке, может сделать фикс неоднозначным. Перед `--apply` проверьте цель, исходный хеш и хеш плана. После применения перечитайте источник и повторите валидацию.

[Коды выхода](03-cli-reference.md) · [Баги и статусы](11-known-issues.md)
