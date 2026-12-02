---
created: 2026-11-24
updated: 2026-12-02
id: doc:state-architecture
title: "Состояние: архитектура, слои и модули"
doc_type: state_doc
status: active
lang: ru
source: docs/state/02-architecture.md
copied: true
tags: [state, as-is, архитектура, состояние]
---

# 02. Архитектура CLI: слои, модули, правила размещения кода

Краткое содержание: [слои](#слои-модули-и-ответственность), [модульный карт](#модульный-карт-по-слоям),
[правила размещения](#правила-размещения-нового-кода-для-модернизации),
[пути чтения и записи](#пути-чтения-и-записи), [composition root](#composition-root).

## Слои, модули и ответственность

Система разбита на 6 слоёв с чёткой направленностью зависимости:
`domain/` → `ports/` → `adapters/` → `application/` → `output/` → `cli.py`
(composition root — `composition.py`, service-обёртка — `service.py`).
Зависимость направлена вниз: внешний слой знает внутренний, но не наоборот.
`cli.py` не содержит бизнес-логики — только декораторы Click, варианты и разбор
аргументов; вся логика в `application/`.

### Слой 1 — Интерфейс (CLI)

| Файл | Ответственность |
|---|---|
| `cli.py` (~5.5k строк) | Дерево Click: 104 leaf-команды, группы, опции, seleекторы и виды вывода. **Только** парсинг argparse/Click и  delegaция в `application/` — без бизнес-логики. |
| `__main__.py` | Входная точка: `python -m todoc`. |
| `errors.py` | `TodocError` и типа исключений — единый способ упасть с диагностикой. |

### Слой 2 — Вывод (output)

| Файл | Ответственность |
|---|---|
| `output/envelope.py` | Конверт v2: `{schema_version, ok, data, diagnostics, next_actions}`. Единый формат всех команд. |
| `output/views.py` | Shared projection rules: таблица, Markdown, Mermaid, витрины флоу. |
| `output/guidance.py` | Progressive help: подсказки из bundled catalog (`guidance`). |
| `output/capabilities.py` | Инвентар публичного Click-дерева и capability-registry (сравнение с контрактом). |
| `output/filter_options.py` | Привязка dynamic source-attribute-флагов к декларируемым Click-опциям. |

### Слой 3 — Композиция

| Файл | Ответственность |
|---|---|
| `composition.py` | Composition root: `build_service(root, config) -> ServiceBundle`. Единственная функция, которая собирает bundle: индекс, parse-кэш, history-backend, effective-модули. |
| `service.py` | `ServiceBundle`: контекст датасета (`DatasetContext`), подключение независимых адаптеров к конкретному корню, `HistoryRecorder`. |

### Слой 4 — Приложение (application)

Бизнес-логика. Не знает о Click и физических файлах — только через порты.
31 модуль, организованный по подсистемам:

| Подсистема | Файл | Ответственность |
|---|---|---|
| Чтение | `read.py` | Read-side use-cases: дерево документов, **Retriever-порт** (Protocol + `LexicalRetriever`) — единый вход для `docs search` и SDK. |
| Поиск | `search.py`, `ranker.py` | Детерминированный лексический поиск; ранжирование (registry: lexical/tag_boost/folder_config). |
| Фильтры | `filters.py` | Декларативные фильтры: flat `conditions` (implicit AND) либо operator-tree (AND/OR/NOT) через `expression` в `--filter-file`. |
| Разбор | `query.py` | Защищённые декларируемые запросы и агрегации (E7): нет eval/SQL/shell. |
| Пагинация | `paging.py` | Cursors привязанные к снимку для упорядоченных результатов. |
| Документы | `documents.py`, `metadata_patch.py` | Стендартная страница метаданных документов из снимка; множественные изменения атрибутов без трогания источника. |
| Запись | `write.py` | Review-first writes: `WritePlan`, create record, fix, edit (E9). Подтверждённые операции + предусловия. |
| История | `history.py`, `sync.py`, `changes.py`, `staleness.py`, `temporal.py` | Журнал событий, sync-финализация, дельты и жизненный цикл изменений, стерасть через `derived_from`, би-темпоральные факты. |
| Хранилище | `registry.py`, `storage.py`, `fingerprint.py` | Portable registry (атомарный снимок индекса + parse-кэш), контракты хранилища,指纹 корпуса независимо от индекса. |
| Валидация | `validator.py`, `policy.py` | Проверка источников (parse + schema + relations → диагностики); единая политика вложенности путей. |
| Скилы | `skills.py` → `skill_manager` | Адаптер над внешним пакетом `skill-manager` (Agent Skills: папка с `SKILL.md` = навык): слои проектов, ignore, пути от DATA_ROOT, plan-hash и ошибки todoc; механика — в пакете. |
| Перемещение | `move.py`, `move_rewrite.py` | Review-first перемещение документа; pure byte-preserving Markdown transformations. |
| Queue | `queues.py`, `queue_model.py`, `queue_assets.py` | Orchestration очередей, инварианты work_queue и детерминированная готовность DAG, безопасный bundle. |
| Состояние | `state.py`, `action_log.py`, `flow_view.py` | Агентский state.json, операционный лог действий, витрина дерева решений флоу. |
| Конфигурация | `modules.py`, `folder_config.py`, `context.py`, `source_commit.py`, `interop.py` | Декларативный registry модулей, самоописание папок, контекст задачи, git-commit источника, interop-экспорты. |

### Слой 5 — Порты (ports)

| Файл | Ответственность |
|---|---|
| `ports/history.py` | `HistoryBackend` Protocol: `name`, `available()`, `head()`, `read_at()`. Embedded + git (git optional — degrades, не ломает). |
| `application/storage.py` | Контракты хранилища: `IndexRead`, `IndexWrite`, `ParseCache`, `HistoryStore`. |

### Слой 6 — Адаптеры (adapters)

Физические реализации. Правила принадлежат application-слою; адаптер отвечает
только за I/O.

| Файл | Ответственность |
|---|---|
| `adapters/filesystem/scanner.py` | Детерминированное рекуррентное сканирование с вложенностью и hard-excludes. |
| `adapters/filesystem/ignore.py` | Cascading `.todocignore` matcher (pathspec.GitIgnoreSpec). |
| `adapters/filesystem/locks.py` | Атомарные стадийные записи (atomic directory rename). |
| `adapters/formats/markdown.py` | Markdown-адаптер: заголовки/ссылки/front matter из токенов, без regex. |
| `adapters/formats/jsonfmt.py` | JSON: строгий парсинг, отказ дубликатов ключей, JSON Pointer. |
| `adapters/formats/csvfmt.py` | CSV: явный диалект, проверка заголовков и ширины, локации строк. |
| `adapters/formats/metadata.py` | Адаптеры к общей модели метаданных документов. |
| `adapters/history/journal.py` | Append-only журнал `.todoc/history/journal.jsonl`. |
| `adapters/history/objects.py` | Снимки «до»: `.todoc/history/objects/<2hex>/<rest>`. |
| `adapters/history/store.py` | JSONL-журнал и локальный объектный store. |
| `adapters/history/backends.py` | Реализации порта: `embedded` и `git`. |

### Слой 7 — Домен и типы

| Файл | Ответственность |
|---|---|
| `domain/models.py` | Domain dataclasses: стабильные контракты для CLI, MCP и web-адаптеров. |
| `typing_system/descriptors.py` | Загрузка и валидация type-descriptorов (JSON, versioned). |
| `typing_system/resolver.py` | Resolution profile: dir_type / doc_type с явными приоритетами. |
| `typing_system/document_metadata.py` | Схема метаданных, общие для Markdown и JSON. |
| `typing_system/prompts.py` | Начальные шаблоны и CRUD-промпты внутри type-фолдера. |
| `config.py` | Чтение конфигурации (`.todoc/config.json`). |

### SDK (плоскость для агентов)

| Файл | Ответственность |
|---|---|
| `sdk/session.py`, `sdk/types.py` | Объект сессии и типы публичного Python Agent API (PTC) — аддитивная плоскость, независимая от CLI-слоя. |

## Правила размещения нового кода (для модернизации)

1. **Команда** → добавлять в `cli.py` только декоратор Click, вариант и разбор.
   Вызов контекста — через `ServiceBundle` из `composition.py`.
2. **Use-case** → `application/<подсистема>.py`. Если подсистема новая — новый
   модуль в `application/` (образец: `queues.py`, `state.py`). Логика без
   Click и без прямого I/O.
3. **Новый физический источник/формат** → `adapters/formats/<fmt>.py`
   (парсинг, location, диагностики) + реализация порта в `adapters/`.
4. **Новое хранилище** → порт в `ports/` (Protocol), адаптер в
   `adapters/` (и fake-адаптер для тестов). Application-слой не знает
   конкретную реализацию.
5. **Вывод** → конверт через `output/envelope.py`; новые проекции в `output/views.py`,
   подсказки — в `output/guidance.py`.
6. **Модели/типы** → `domain/models.py` для стабильных контрактов;
   `typing_system/` для декларируемой схемы (всё JSON, versioned).
7. **Тест** → `tests/` (unit/cli/integration); покрытие покрывает
   `--source=src/todoc` на 100%; golden-тесты защищают контракт вывода.
8. **Composition** — новые подключения только в `composition.py`; неизвестный
   модуль и disabled-dependency — явные ошибки (`TodocError`), не silent skip.

## Путь чтения

1. Контекст загружает конфигурацию, правила и типы. Строгое сканирование фиксирует хеши, состав папок и конфигурацию.
2. `SnapshotQuery` указывает идентичность датасета, отпечаток и нужные коллекции. Файловый адаптер проверяет поколение и хеши выбранных частей. При отсутствии подходящего снимка `DatasetContext` строит временную проекцию.
3. Фильтрация предшествует сортировке и страницам. Фильтры — `application/filters.py`: flat `conditions` (implicit AND) либо явный **operator-tree** (AND/OR/NOT) через ключ `expression` в `--filter-file` (AST: `Condition`/`And`/`Or`/`Not`). Для чтения текста из источника используется проверенный хеш. Явная невозможность прочитать выборку отражается в диагностике и метаданных полноты.
4. Поиск идёт через **Retriever-порт** (`Retriever` Protocol + `LexicalRetriever` в `application/read.py`) — `docs search` и SDK-поиск используют единый вход; ранжирование — `application/ranker.py` (registry: lexical/tag_boost/folder_config).
5. Чтение и предпросмотр не публикуют индекс и не записывают кэш или историю.

## Composition root

`composition.build_service(root, config) -> ServiceBundle` (`composition.py`) —
единственная функция, которая «собирает» bundle: index, parse-кэш,
history-store/backend и effective-модули. Конфигурация модулей
(`.todoc/config.json`, декларативный JSON) читается через
`application/modules.py`; unknown-module и disabled-dependency — явные ошибки
(`TodocError`), не silent skip. Объединённый composition root (storage +\nmodules) — именно здесь; подробности портов — в [09-storage-and-index.md](09-storage-and-index.md).

## Путь записи

Команда готовит конкретный план. При `--apply` проверяются область и предусмотренные обработчиком предусловия. Подтверждённые операции применяют файловую запись, сброс кэша и при необходимости историю или пересборку. Если файл или индекс опубликован, а следующий этап отказал, диагностика указывает уже завершённый этап. Один контракт адаптеров проверяют файловые и независимые in-memory реализации.

[Хранилища](09-storage-and-index.md) · [Схемы и типы](04-config-and-types.md) · [Диагностики](06-validation-and-diagnostics.md)
