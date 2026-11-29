---
created: 2026-11-24
updated: 2026-11-29
id: doc:state-overview
title: "Состояние: обзор продукта и статус MVP"
doc_type: state_doc
status: active
lang: ru
source: docs/state/01-overview.md
copied: true
tags: [state, as-is, состояние, продукта]
---

# 01. Обзор todoc

todoc валидирует переносимый датасет из обычных файлов, определяет типы, ищет документы и записи, строит связи и готовит проверяемые правки. Датасет задаётся через `--root` или `TODOC_ROOT`. Markdown, JSON и CSV обрабатываются собственными адаптерами. Для остальных файлов индекс может содержать карточки `opaque`.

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

Исходные файлы и конфигурация определяют текущее состояние. Индекс и кэш пересобираются. Журнал и образы истории нужно сохранять. Штатный CLI содержит 74 листовые команды (включая скрытый alias `docs mv`). Python SDK, SQLite и отдельный граф тегов описаны в исследованиях и идеях.

[Архитектура](02-architecture.md) · [Контракт CLI](03-cli-reference.md) · [Состав демо](13-demo-dataset.md) · [Связанные работы](16-leftovers-report.md)
