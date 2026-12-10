---
id: doc:projects/todoc/notes/require-change-multi-file-premise.md
title: "Флаг history.require_change_for_multi_file: основание отказа устарело"
doc_type: note
lang: ru
created: 2026-12-09
updated: 2026-12-09
claim: "Флаг history.require_change_for_multi_file не нужен: многофайловой записи вне change в ядре нет"
source: "docs/plan/history-and-changes.md@1a2d5bc#17.4 Церемония должна быть необязательной"
verify_by: "todoc docs move --help (перезапись ссылок в других файлах); todoc plan apply --help; grep require_change_for_multi_file src"
scope: "history"
tags: ["notes", "note", "history", "change", "многофайловая-запись"]
status: "open"
---

# Флаг history.require_change_for_multi_file: основание отказа устарело

- Тип: `note`
- Создан: 2026-12-09
- Идентификатор: `doc:projects/todoc/notes/require-change-multi-file-premise.md`

## Утверждение

План хронологии и дельт (§17.4, решение 2026-11-25) отложил флаг
`history.require_change_for_multi_file`: «пути многофайловой записи в ядре не существует»,
единственная операция на несколько файлов — `change apply`, которая и так идёт через изменение.

## Почему не подтверждено

- С тех пор многофайловая запись вне `change` появилась: `docs move` переносит файл и
  перезаписывает ссылки в других документах («single Markdown move with automatic link rewrites»,
  `todoc docs move --help`); `plan apply --plan-file` применяет пакет операций по нескольким путям
  ([adr-save-plan](../adr/adr-save-plan.md), [adr-python-sdk-plane](../adr/adr-python-sdk-plane.md)).
- Флага в коде нет: `grep -rn require_change_for_multi_file src` → пусто. Значит, основание отказа
  устарело, а решение о флаге не пересмотрено.

## Как проверить

Решение владельца: нужен ли флаг для `docs move` и `plan apply` (по умолчанию выключен, как в
§17.4) → идея или ADR; если не нужен — исход `dropped` с причиной.

## Итог

Открыта (2026-12-09).
