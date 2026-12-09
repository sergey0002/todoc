---
id: doc:projects/todoc/user/howto/interop-export.md
title: "Экспорт во внешние форматы"
doc_type: howto
lang: ru
created: 2026-12-07
updated: 2026-12-08
diataxis: howto
audience: ["user", "agent"]
tags: ["howto", "docs", "user-docs", "interop", "exports"]
---

# Экспорт во внешние форматы

## Задача

Отдать витрину базы внешнему инструменту: правило решения — в DMN 1.3 (Camunda и
другие движки решений), бизнес-флоу — в Amazon States Language (ASL), глоссарий — в
обучающие данные Rasa NLU.

## Рецепт

1. Без `--write` артефакт печатается в ответе (`artifact`), датасет не меняется:

```bash doctest
todoc interop export --root demo --kind dmn --id rule:account-blocked-v1 --output json
# expect: "artifact"
# expect: definitions
```

2. Флоу — в ASL, весь глоссарий терминов — в Rasa (`--id` не нужен):

```bash doctest
todoc interop export --root demo --kind asl --id flow:order-placement --output json
todoc interop export --root demo --kind rasa --output json
# expect: StartAt
# expect: nlu
```

3. Нужен файл — укажите `--write` с путём **вне базы знаний** (относительный путь считается от
   текущего каталога). Без `--apply` команда только показывает предпросмотр с `plan_hash`:

```bash doctest
todoc interop export --root demo --kind dmn --id rule:no-funds-v1 --write /tmp/todoc-dmn-no-funds-v1.dmn --output json
# expect: "plan_hash"
```

4. Примените с `plan_hash` предпросмотра. В файл ляжет сырой артефакт — тот же текст, что в
   `data.result.artifact`; существующий файл перезаписывается, только если не менялся после
   предпросмотра:

```bash doctest
hash=$(todoc interop export --root demo --kind dmn --id rule:no-funds-v1 --write /tmp/todoc-dmn-no-funds-v1.dmn --output json | python3 -c "import json,sys;print(json.load(sys.stdin)['data']['result']['plan_hash'])")
todoc interop export --root demo --kind dmn --id rule:no-funds-v1 --write /tmp/todoc-dmn-no-funds-v1.dmn --apply --if-hash "$hash" --output json
head -c 60 /tmp/todoc-dmn-no-funds-v1.dmn
# expect: "applied": true
# expect: <\?xml
```

## Проверка

Файл начинается с артефакта (`<?xml` у DMN, `{` у ASL, `version:` у Rasa), без front matter;
в базе знаний новых документов нет — выгрузки в ней не хранятся.

## Подводные камни

- `interop.write_inside_dataset` — путь `--write` внутри базы знаний: уберите `--write`
  (текст придёт в ответе) или укажите файл вне базы, например `/tmp/<имя>`.
- `write.hash_mismatch` — файл изменился после предпросмотра: повторите предпросмотр.
- `interop.wrong_entity_type` — `dmn` ждёт запись `rule`, `asl` — `flow`.
- `interop export` флага `--project` не принимает: запись ищется по всему датасету.
