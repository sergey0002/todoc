---
id: doc:projects/todoc/user/howto/query-and-edit-records.md
title: "Найти, посчитать и поправить записи"
doc_type: howto
lang: ru
created: 2026-12-07
updated: 2026-12-07
diataxis: howto
audience: ["user", "agent"]
tags: ["howto", "docs", "user-docs", "records", "query", "aggregate"]
---

# Найти, посчитать и поправить записи

## Задача

Работать с типизированными JSON-записями как с маленькой базой данных: выбрать записи
по полям и тегам, посчитать сумму по группам, сменить статус, поправить поле и
отменить ошибочную связь — без ручного редактирования JSON.

## Рецепт

Пример — на учебном датасете с человеком и тремя тренировками (тип `workout` поставляется
с `init`).

1. Подготовьте записи. Объём тренировки — величина с единицей (`value` + `unit`):

```bash doctest
todoc init --root kb --apply --output json >/dev/null
echo '{"schema_version": 1, "record_id": "person:sergey", "entity_type": "person", "name": "Сергей"}' > person.json
todoc records create --root kb --entity-type person --input-file person.json --apply --output json >/dev/null
for pair in 01:250 02:300 03:120; do
  day=${pair%%:*}; kg=${pair##*:}
  echo "{\"schema_version\": 1, \"record_id\": \"workout:2026-12-$day\", \"entity_type\": \"workout\", \"date\": \"2026-12-$day\", \"status\": \"planned\", \"tags\": [\"strength\"], \"volume\": {\"value\": $kg, \"unit\": \"kg\"}, \"relations\": [{\"type_id\": \"performed_by\", \"target\": {\"id\": \"person:sergey\"}}]}" > w.json
  todoc records create --root kb --entity-type workout --input-file w.json --apply --output json >/dev/null
done
todoc records list --root kb --entity-type workout --fields record_id --output json
# expect: "workout:2026-12-03"
```

2. Выборка. Сохранённый запрос (QuerySpec: `entity_type`, `scope`) плюс условия:
   `--attribute ПОЛЕ ЗНАЧЕНИЕ` — равенство, `--filter-file` — условия `eq`/`gte`/… по
   вложенным полям, `--tag-in`/`--tag-all` — теги:

```bash doctest
echo '{"schema_version": 1, "entity_type": "workout"}' > workouts.json
echo '{"schema_version": 1, "conditions": [{"op": "gte", "field": "volume.value", "value": 200}]}' > heavy.json
todoc records query --root kb --query-file workouts.json --attribute date 2026-12-02 --fields record_id --output json
todoc records query --root kb --query-file workouts.json --filter-file heavy.json --tag-in strength --fields record_id --output json
# expect: "workout:2026-12-02"
# expect: "workout:2026-12-01"
```

3. Агрегат: сумма числового поля с единицами и списком записей-источников в каждой
   группе:

```bash doctest
todoc records aggregate --root kb --entity-type workout --metric volume --output json
todoc records aggregate --root kb --entity-type workout --metric volume --group-by date --output json
# expect: "value": 670\.0
# expect: "group": "2026-12-02"
```

4. Связи вокруг записи — дерево с направлениями рёбер:

```bash doctest
todoc relations tree --root kb --from person:sergey --depth 1 --output json
# expect: "direction": "in"
```

5. Статус записи меняется отдельной командой — она трогает только поле `status`
   (допустимые значения — из схемы типа; `--basis` — основание смены). В `--if-hash`
   идёт `plan_hash` предпросмотра с теми же аргументами:

```bash doctest
todoc records status --root kb --id workout:2026-12-01 --output json
hash=$(todoc records status --root kb --id workout:2026-12-01 --set done --basis "тренировка проведена" --output json | python3 -c "import json,sys;print(json.load(sys.stdin)['data']['result']['plan_hash'])")
todoc records status --root kb --id workout:2026-12-01 --set done --basis "тренировка проведена" --apply --if-hash "$hash" --output json
# expect: "status": "planned"
# expect: "status": "done"
```

6. Остальные поля — структурный патч `records edit` (`set`, `remove`, `add_item`,
   `remove_item`; служебные поля `record_id`, `entity_type`, `schema_version` защищены):

```bash doctest
echo '{"metadata": [{"op": "add_item", "field": "tags", "value": "pr"}]}' > patch.json
hash=$(todoc records edit --root kb --id workout:2026-12-02 --patch-file patch.json --output json | python3 -c "import json,sys;print(json.load(sys.stdin)['data']['result']['expected_hash'])")
todoc records edit --root kb --id workout:2026-12-02 --patch-file patch.json --apply --if-hash "$hash" --output json
# expect: "applied": true
# expect: "pr"
```

7. Ошибочную связь отменяет `records undo-relation`: он находит в журнале ревизию,
   добавившую ребро по указателю `/relations/N`, и возвращает прежнее значение:

```bash doctest
echo '{"schema_version": 1, "record_id": "workout:2026-12-04", "entity_type": "workout", "date": "2026-12-04"}' > w4.json
todoc records create --root kb --entity-type workout --input-file w4.json --apply --output json >/dev/null
echo '{"metadata": [{"op": "set", "field": "relations", "value": [{"type_id": "performed_by", "target": {"id": "person:sergey"}}]}]}' > link.json
hash=$(todoc records edit --root kb --id workout:2026-12-04 --patch-file link.json --output json | python3 -c "import json,sys;print(json.load(sys.stdin)['data']['result']['expected_hash'])")
todoc records edit --root kb --id workout:2026-12-04 --patch-file link.json --apply --if-hash "$hash" --output json >/dev/null
plan=$(todoc records undo-relation --root kb --id workout:2026-12-04 --pointer /relations/0 --output json | python3 -c "import json,sys;print(json.load(sys.stdin)['data']['result']['plan_hash'])")
todoc records undo-relation --root kb --id workout:2026-12-04 --pointer /relations/0 --apply --if-hash "$plan" --output json
todoc relations tree --root kb --from workout:2026-12-04 --output json
# expect: "mode": "remove"
# expect: "groups": \[\]
```

## Проверка

`todoc validate --root kb` — без диагностик; `records read --id …` показывает новые
значения.

## Подводные камни

- Записи по умолчанию создаются один раз (`records create`); правка — `records edit`
  или `records status`, не перезапись файла.
- `fields.unknown` — в `--fields` попало поле, которого нет в проекции списка
  (`record_id`, `path`, `entity_type`, `title`, `status`, …); прочие поля читайте через
  `records read`.
- Архивные записи в выборку не попадают без `--scope archive|all`; состояние на дату —
  `--as-of`.
- `history.revision_missing` у `undo-relation` — ребро было в записи с момента создания:
  удалите его патчем `records edit`.
