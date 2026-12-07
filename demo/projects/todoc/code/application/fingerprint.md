---
id: doc:projects/todoc/code/application/fingerprint.md
title: "Модуль todoc.application.fingerprint"
doc_type: module_doc
lang: ru
created: 2026-12-07
updated: 2026-12-07
diataxis: explanation
audience: ["developer", "agent"]
tags: ["code", "module-doc", "application"]
derived_from: ["projects/todoc/records/code_modules/application-fingerprint.json#/facts@sha256:0141a5323927212c724b19d63975800ec37246938b54c9ea3e2ca92b3e62be7c"]
---

# Модуль `todoc.application.fingerprint`

## Ответственность

Отпечаток корпуса и конфигурации независимо от индекса: по нему проверяется свежесть снимка и курсоров.

Файл `src/todoc/application/fingerprint.py` (строк кода: 61), слой `application`.

## Устройство

Публичные символы (первая строка докстроки):

- `corpus_digest` — SHA-256 over sorted (rel_path, content_hash) pairs plus the config digest.
- `source_fingerprint` — Bind the snapshot to the file contents, folder inventory and local configuration.

Импортирует модули todoc: [`todoc.adapters.formats.markdown`](../../code/adapters/formats-markdown.md).

## Инварианты

- SHA-256 по отсортированным парам `(путь, хэш содержимого)` плюс дайджест конфигурации.
- Изменение любого файла или конфига меняет отпечаток.

## Подводные камни

- Специфичных для модуля подводных камней не выявлено; общие риски — в [arc42](../../architecture/arc42.md).

## Связи

- Запись: [`code_module:todoc-application-fingerprint`](../../records/code_modules/application-fingerprint.json) — факты генератора (`facts`), от них зависит этот текст через `derived_from`.
- Используется в: [`todoc.application.queue_reads`](../../code/application/queue-reads.md), [`todoc.application.queues`](../../code/application/queues.md), [`todoc.application.registry`](../../code/application/registry.md), [`todoc.service`](../../code/root/service.md).
- Тесты: прямых тестовых файлов генератор не нашёл; модуль покрыт через вызывающих.
- Архитектура: [arc42](../../architecture/arc42.md), [слои и адаптеры](../../architecture/system-architecture.md).
