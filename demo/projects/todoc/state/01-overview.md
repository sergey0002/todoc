---
created: 2026-11-24
updated: 2026-12-09
id: doc:state-overview
title: "Состояние: обзор продукта и статус MVP"
doc_type: state_doc
status: active
lang: ru
repo_source: "docs/state/01-overview.md"
tags: [state, as-is, состояние, продукта]
---

# 01. Обзор todoc

todoc валидирует переносимый датасет из обычных файлов, определяет типы, ищет документы и записи, строит связи и готовит проверяемые правки. Датасет задаётся через `--root`; переменная `TODOC_ROOT` ещё работает, но устарела — `todoc doctor` предупреждает и советует `--root` ([adr-deprecated-synonyms](../adr/adr-deprecated-synonyms.md)). Markdown, JSON и CSV обрабатываются собственными адаптерами. Для остальных файлов индекс может содержать карточки `opaque`.

| Задача | Интерфейс |
|---|---|
| Проверить конфигурацию, схемы и файлы | `check-config`, `validate --all`, `doctor` |
| Найти планы, идеи, документы и баг-репорты | `docs list` и `docs search` с проекцией полей и фильтрами метаданных |
| Открыть часть источника | `docs read` с секцией, строками, JSON Pointer или выборкой CSV |
| Посмотреть записи и связи | `records list/query/read/aggregate` и `relations graph/tree` |
| Создать или исправить данные | Просмотр плана, затем явный `--apply` |
| Проверить происхождение изменения | `log`, `show`, `diff`, `blame`, `timeline`, `context` |
| Разобрать операционный журнал вызовов CLI | `trace tail`, `trace stats`, `trace clear` |
| Выбрать скил | `skills tree` и `skills read` |

Исходные файлы и конфигурация определяют текущее состояние. Индекс и кэш пересобираются. Журнал и образы истории нужно сохранять. Штатный CLI — листовые команды по группам (число — в [счётчиках HOME](../HOME.md#раскладка-датасета-projects-slug)), среди них 15 — `todoc queues` (живые очереди работ). Python SDK (`todoc.sdk`) доступен как аддитивная плоскость для агентов, SQLite и отдельный граф тегов описаны в исследованиях и идеях.

[Архитектура](02-cli-architecture.md) · [Контракт CLI](03-cli-reference.md) · [Состав демо](13-demo-dataset.md) · [Связанные работы](16-leftovers-report.md)
