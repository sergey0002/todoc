---
id: doc:projects/todoc/user/tutorials/first-record-and-relation.md
title: "Первая запись и связь"
doc_type: tutorial
lang: ru
created: 2026-12-07
updated: 2026-12-07
diataxis: tutorial
audience: ["user", "agent"]
tags: ["tutorial", "docs", "user-docs", "records", "relations"]
---

# Первая запись и связь

Учебный маршрут: в новом датасете вы заведёте две типизированные JSON-записи —
человека и тренировку — и свяжете их ребром `performed_by`, а потом пройдёте по графу.

## Что получится

Две записи `records/person/sergey.json` и `records/workout/2026-12-01.json`, ребро
`workout:2026-12-01 —performed_by→ person:sergey` и ответ `relations graph` с обоими узлами.

## Перед началом

- Пройден [первый датасет](first-dataset.md) или вы умеете делать `todoc init --root kb --apply`.
- Запись — это JSON-файл с полями `record_id` (вида `тип:slug`), `entity_type` и
  обязательными полями своего типа (`todoc types show` покажет их). Связи хранятся в
  массиве `relations` у записи-источника.

## Шаги

### 1. Создать датасет и посмотреть тип записи

```bash doctest
todoc init --root kb --apply --output json > /dev/null
todoc types show --root kb person --output json
# expect: "required_fields"
# expect: "name"
```

### 2. Создать первую запись

Черновик записи — обычный JSON-файл. `records create` без `--apply` проверяет его по
схеме и показывает путь, куда запись ляжет:

```bash doctest
cat > person.json <<'JSON'
{"schema_version": 1, "record_id": "person:sergey", "entity_type": "person", "name": "Сергей"}
JSON
todoc records create --root kb --entity-type person --input-file person.json --output json
# expect: "preview": true
# expect: "target_path": "records/person/sergey.json"
```

```bash doctest
todoc records create --root kb --entity-type person --input-file person.json --apply --output json
# expect: "created": "records/person/sergey.json"
```

### 3. Создать запись со связью

Ребро описывается у источника: тип связи и цель. Цель обязана существовать — иначе
`records create` откажет с кодом `relation.dangling_target`:

```bash doctest
cat > workout.json <<'JSON'
{"schema_version": 1, "record_id": "workout:2026-12-01", "entity_type": "workout", "date": "2026-12-01",
 "relations": [{"type_id": "performed_by", "target": {"id": "person:sergey"}}]}
JSON
todoc records create --root kb --entity-type workout --input-file workout.json --apply --output json
# expect: "created": "records/workout/2026-12-01.json"
```

Проверка цели срабатывает уже в предпросмотре — запись на несуществующего человека не создаётся:

```bash doctest
sed 's/person:sergey/person:nobody/; s/2026-12-01/2026-12-02/g' workout.json > broken.json
todoc records create --root kb --entity-type workout --input-file broken.json --output json
# expect-exit: 3
# expect: relation\.dangling_target
```

### 4. Пройти по графу

`relations graph` от любого узла показывает соседей и происхождение ребра (файл и
JSON Pointer):

```bash doctest
todoc relations graph --root kb --from person:sergey --output json
# expect: "type_id": "performed_by"
# expect: "pointer": "/relations/0"
```

### 5. Прочитать и найти записи

```bash doctest
todoc records read --root kb --id workout:2026-12-01 --output json
todoc records list --root kb --entity-type workout --output json
# expect: "record_id": "workout:2026-12-01"
```

## Что дальше

- [Создать свой тип](../howto/create-type.md) — своя схема записей и шаблон документов.
- Объяснение: [модель типов](../../state/04-config-and-types.md).
