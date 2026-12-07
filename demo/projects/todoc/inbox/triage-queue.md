---
id: doc:inbox-triage
title: Очередь разборки входящих
doc_type: guide
lang: ru
created: 2026-11-26
updated: 2026-12-07
tags: [inbox, guide, входящих, разборки]
---

# Очередь разборки входящих

Папка `inbox/` — место для неотсортированных материалов: `dir_type` присваивается правилом по basename,
а `doc_type` материал получает только явным объявлением в front matter. Тип `note` для входящих
не подходит: заметка — это одно непроверенное утверждение, и живёт она в `notes/`.

## Правила разборки

1. Дать документу `doc_type` в front matter.
2. Перенести в целевую папку (типы папок не перемещают файлы сами).
3. Завести запись-документ в `records/documents/` и связать её отношением `references`.

## Связи

- [Справка: workflow](../../core/harness/skill/references/workflow.md).
- [Как читать этот демо-датасет](../references/how-to-read-this-demo.md).