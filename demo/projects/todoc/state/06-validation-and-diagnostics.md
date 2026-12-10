---
created: 2026-11-24
updated: 2026-12-09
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

Диагностика содержит `code`, `severity`, `path` и `message`. Валидатор добавляет `dataset_id`, стабильный `id`, `location`, `evidence` и `suggested_fixes`. Координаты читаются как строка и колонка либо JSON Pointer ([диагностика](../../core/glossary/diagnostic.md)).

Коды, их причины и способы исправления не перечисляются здесь: полный список генерируется из кода и записей `diagnostic` — [справочник диагностик](../references/diagnostics.md) (`todoc records list --entity-type diagnostic`).

Неблокирующие коды. Ошибки размещения и папки плана (`folder.doc_type_not_allowed`, `planning.context_duplicate`, `planning.task_ref_unresolved`, `planning.task_misplaced`) входят в `NON_BLOCKING_CODES` (`src/todoc/application/placement.py`): их показывают `sync`, `validate` и гейт (гейт требует 0), но писатели (`docs new`, `docs move`, `records create` и другие) из-за них не отказывают — отказ считается только по `blocking_errors` ([[architecture-spine#ad-placement-not-blocking|AD-24]], [[architecture-spine#ad-task-context-document|AD-26]]). `docs new` и `docs move` показывают `folder.doc_type_not_allowed` предупреждением, а в `suggested_fixes` кладут команду `docs move … --preview` ([размещение](04-config-and-types.md#размещение-документов-по-видам-папок)).

Номер волны. Номер волны — атрибут `wave` плана, имя файла плана — слаг. Два плана одной дорожной карты с одним `wave` — предупреждение `planning.wave_duplicate` у каждого (`src/todoc/application/planning.py`): так ловится номер, который параллельные ветки взяли одновременно.

## Подсказки и исправления

`guidance` использует поставляемый русский каталог [ru.json](https://github.com/sergey0002/todoc/blob/master/src/todoc/data/guidance/ru.json). В обычном ответе режим `compact`. Для ошибок режим `on_error` содержит дедуплицированные подсказки по кодам, ссылки на скилы и документы, где они заданы. Каталог возвращает общую подсказку для неизвестного кода.

`fix --diagnostic ID --preview` использует подходящий предложенный фикс и правит только строку диагностики. Если то же доказательство встречается в этой строке дважды, фикс отклоняется с `fix.cannot_apply`. Перед `--apply` проверьте цель, исходный хеш и хеш плана. После применения перечитайте источник и повторите валидацию.

[Коды выхода](03-cli-reference.md) · [Баги и статусы](11-known-issues.md)
