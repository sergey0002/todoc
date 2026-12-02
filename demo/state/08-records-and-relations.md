---
created: 2026-11-24
updated: 2026-12-02
id: doc:state-records
title: "Состояние: записи, отношения, запросы"
doc_type: state_doc
status: active
lang: ru
source: docs/state/08-records-and-relations.md
copied: true
tags: [state, as-is, отношения, состояние]
---

# 08. Записи, отношения и история фактов

JSON-запись содержит `record_id` и `entity_type`. Тип сущности определяет допустимые поля и их схемы. Правила пути, обязательные поля, представления и метрики задаются описателем типа. `docs list` может показать физический JSON как документ, а `records list` возвращает логическую запись.

| Операция | Контракт |
|---|---|
| Создание | `records create --type T --input-file FILE` готовит план. `--apply` создаёт файл с защитой от повторного ID и занятого пути |
| Чтение | `records read --id ID --record-view NAME` возвращает полную или именованную проекцию. `--view` поддерживает совместимый старый вызов. Неизвестное представление даёт fallback |
| Правка | `records edit` использует JSON-патч метаданных и проверяет схему. `records status` меняет статус записи по описателю |
| Выборка | `records list` фильтрует по типу, датам, отношению `TYPE=ID`, тегам, атрибутам и папке (`--within A\|B` — только записи из этих поддеревьев) перед пагинацией |
| QuerySpec | `records query --query-file FILE` использует `entity_type`, `filters` и `limit`. Фильтры записи поддерживают `$in`, `$gte` и `$lte`. Дополнительно применяются общие фильтры метаданных и `--within` |
| Метрики | `records aggregate --type T --metric FIELD` суммирует числовое поле, поддерживает группировку и проверяет совместимость единиц в каждой группе |

`--within` у `records list` и `records query` ведёт себя как у `docs search`: папка внутри архива требует явного `--scope archive|all` (иначе `usage.scope_conflict`), в датасете с проектами путь без `projects/` раскрывается для каждого активного проекта, чужой проект — `project.out_of_scope`; ответ показывает папки в `meta.scope.within`. `records list` и `records query` проверяют `entity_type` до чтения индекса: известный тип без записей даёт пустой успех, неизвестный — `query.unknown_type`, тип из другого пространства имён — `query.namespace_mismatch`. QuerySpec принимает `schema_version: 1`, `name`, `entity_type`, `filters`, `limit` и `sort_hint`; неизвестные ключи, операторы и версия дают `query.invalid_file`.

### QuerySpec: операторы и пример

`filters` — объект «поле → условие». Поле может быть точечным путём (`volume.value`). Условие — либо скаляр (точное равенство), либо объект с одним из операторов `$in`, `$gte`, `$lte`:

```json
{
  "schema_version": 1,
  "name": "heavy-workouts",
  "entity_type": "workout",
  "filters": {
    "date": {"$gte": "2026-11-01", "$lte": "2026-11-30"},
    "volume.value": {"$gte": 50},
    "status": {"$in": ["done", "planned"]}
  },
  "limit": 50
}
```

- `$in` сравнивает значение целиком: для поля-списка (например, `tags`) он не означает «содержит элемент». Теги отбирайте флагами `--tag-in`/`--tag-all`.
- `$gte`/`$lte` сравнивают числа или строки; несравнимые типы дают `query.invalid_file`.
- Неизвестный оператор или лишний ключ — `query.invalid_file`; файл проверяется до чтения индекса.
- Готовый минимальный пример — `demo/.todoc/queries/tasks-by-project.json`.

Структурированная правка использует массив `metadata` с операциями `set`, `remove`, `add_item` и `remove_item`. Ключ идентификации и обязательные поля защищены контрактом. Для применения передайте хеш предпросмотра.

### Записи с семантическим владельцем

Тип `work_queue` (живая очередь работ) — обычная JSON-запись для чтения: `records list --entity-type work_queue`, `records read`, `docs list` и поиск видят её как любую другую. Менять её можно только через `todoc queues`: generic `records create|edit|status`, `docs edit`, `fix`, `revert`, `records undo-relation` и `change apply` проверяют байты «до» и «после» и отклоняют создание, правку, удаление или смену типа такой записи (`queue.semantic_write_required`, exit 4) с подсказкой нужной команды. Перенос тех же байтов на другой путь (`docs move`) разрешён. Схема очереди: дерево `tree{nodes,edges}` (этапы, ветви, обработчики `on_error`), попытки в `execution.attempts`, `incidents`, `receipts`, привязки `based_on`/`conforms_to`/`task_ref`. Контракт команд — [03. CLI](03-cli-reference.md#очереди-работ-todoc-queues).

## Связи и время

Типизированное ребро хранит `type_id` и `target`. Валидатор проверяет известность типа и разрешимость цели, строит координаты исходного отношения. Граф и дерево сохраняют направление и происхождение. Дерево показывает циклы и сохраняет контекст предков при пагинации. Упоминания из Markdown имеют отдельную метку происхождения.

`--as-of` в `records query` ограничивает факты временем правды. Интервал закрывается по `valid_to` или `superseded_at`, открывается по `valid_from`. `timeline` объединяет события журнала и темпоральные факты. `records undo-relation` восстанавливает отношение по сохранённой истории, с проверкой `--if-hash` при применении.

Точный синтаксис · [История и индексы](09-storage-and-index.md)
