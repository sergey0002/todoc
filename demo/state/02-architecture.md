---
created: 2026-11-24
updated: 2026-11-29
id: doc:state-architecture
title: "Состояние: архитектура, слои и модули"
doc_type: state_doc
status: active
lang: ru
source: docs/state/02-architecture.md
copied: true
tags: [state, as-is, архитектура, состояние]
---

# 02. Архитектура

| Слой | Файлы | Ответственность |
|---|---|---|
| Интерфейс | `cli.py`, `output/capabilities.py`, `output/filter_options.py` | Дерево Click, опции и discovery, выбор селекторов и видов |
| Ответ | `output/envelope.py`, `output/views.py`, `output/guidance.py` | Конверт v2, проекции, таблица, Markdown, Mermaid и подсказки |
| Оркестрация | `service.py`, `composition.py` | `DatasetContext` и подключение независимых адаптеров к конкретному корню |
| Приложение | `application/validator.py`, `documents.py`, `filters.py`, `search.py`, `read.py`, `paging.py`, `query.py` | Валидация источников, разрешение атрибутов, запросы, сортировка, страницы и чтение (Retriever-порт) |
| Запись и история | `application/write.py`, `metadata_patch.py`, `changes.py`, `sync.py`, `history.py` | Предпросмотр, предусловия, транзакции истории, наблюдение внешних изменений |
| Порты | `application/storage.py`, `ports/history.py` | `IndexRead`, `IndexWrite`, `ParseCache`, `HistoryStore` и политика источника образов |
| Хранилища | `application/registry.py`, `adapters/history/` | JSON-снимок и кэш, JSONL-журнал, ссылки и объекты, embedded и Git |
| Источники и типы | `adapters/filesystem/`, `adapters/formats/`, `typing_system/`, `config.py`, `domain/models.py` | Безопасные файловые операции, парсеры, правила, схемы и модель данных |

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
(`TodocError`), не silent skip. Объединённый composition root (storage +
modules) — именно здесь; подробности портов — в [09-storage-and-index.md](09-storage-and-index.md).

## Путь записи

Команда готовит конкретный план. При `--apply` проверяются область и предусмотренные обработчиком предусловия. Подтверждённые операции применяют файловую запись, сброс кэша и при необходимости историю или пересборку. Если файл или индекс опубликован, а следующий этап отказал, диагностика указывает уже завершённый этап. Один контракт адаптеров проверяют файловые и независимые in-memory реализации.

[Хранилища](09-storage-and-index.md) · [Схемы и типы](04-config-and-types.md) · [Диагностики](06-validation-and-diagnostics.md)
