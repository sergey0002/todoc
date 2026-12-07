---
id: doc:projects/todoc/user/howto/interop-export.md
title: "Экспорт во внешние форматы"
doc_type: howto
lang: ru
created: 2026-12-07
updated: 2026-12-07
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

3. Сохраните экспорт документом. Путь — только внутри `exports/` или
   `projects/<slug>/exports/`; документ получает `derived_from` на поля записи-источника,
   поэтому `todoc stale` заметит, что запись изменилась:

```bash doctest
todoc interop export --root demo --kind dmn --id rule:no-funds-v1 --write projects/shop-demo/exports/dmn-no-funds-v1.md --output json
# expect: "plan_hash"
```

4. Примените с `plan_hash` предпросмотра. Перезаписать можно только сгенерированный
   файл (с `derived_from`) — ручной документ команда не тронет:

```bash doctest
hash=$(todoc interop export --root demo --kind dmn --id rule:no-funds-v1 --write projects/shop-demo/exports/dmn-no-funds-v1.md --output json | python3 -c "import json,sys;print(json.load(sys.stdin)['data']['result']['plan_hash'])")
todoc interop export --root demo --kind dmn --id rule:no-funds-v1 --write projects/shop-demo/exports/dmn-no-funds-v1.md --apply --if-hash "$hash" --output json
todoc stale --root demo --project shop-demo --output json
# expect: "applied": true
# expect: "stale": 0
```

## Проверка

`stale --project <slug>` — 0; в front matter экспорта `derived_from` указывает на
`records/rules/…json#/…` с хэшами.

## Подводные камни

- `interop.write_outside_exports` — путь вне `exports/`; в раскладке projects
  используйте `projects/<slug>/exports/` (до BUG-105 принимался только корневой).
- `interop.target_not_derived` — по пути лежит ручной документ.
- `interop.wrong_entity_type` — `dmn` ждёт запись `rule`, `asl` — `flow`.
- `interop export` флага `--project` не принимает: запись ищется по всему датасету.
