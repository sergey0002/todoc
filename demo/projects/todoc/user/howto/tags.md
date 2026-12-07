---
id: doc:projects/todoc/user/howto/tags.md
title: "Теги: каталог и правка"
doc_type: howto
lang: ru
created: 2026-12-07
updated: 2026-12-07
diataxis: howto
audience: ["user", "agent"]
tags: ["howto", "docs", "user-docs", "tags"]
---

# Теги: каталог и правка

## Задача

Навести порядок в тегах: увидеть, какие теги есть и сколько у каждого документов,
записей и папок, и поменять теги одного объекта без ручной правки front matter.

## Рецепт

1. Каталог тегов. Фильтры: `--kind` (document|record|folder), `--within` (путь),
   `--match` (подстрока); сортировка по числу (`count`) или имени (`tag`):

```bash doctest
todoc tags list --root demo --within projects/todoc/bugs --match bug --limit 5 --output json
# expect: "tag": "bugs"
```

2. Найдите документы с тегом — фильтр поиска и списков `--tag-in`:

```bash doctest
todoc docs list --root demo --project todoc --tag-in history --limit 3 --output json
# expect: "ok": true
```

3. Добавьте тег документу. Режимы: `replace` (по умолчанию — заменить список), `add`,
   `remove`; несколько тегов разделяются `|`. Сначала предпросмотр:

```bash doctest
todoc tags set --root demo --project todoc --id doc:projects/todoc/user/tutorials/installation.md --tags "howto-tags|catalog" --mode add --output json
# expect: "new_tags"
# expect: "expected_hash"
```

4. Примените с хэшем из предпросмотра (`expected_hash` → `--if-hash`; готовая команда
   есть и в `next_actions`) — запись не пройдёт, если документ
   успел измениться:

```bash doctest
hash=$(todoc tags set --root demo --project todoc --id doc:projects/todoc/user/tutorials/installation.md --tags howto-tags --mode add --output json | python3 -c "import json,sys;print(json.load(sys.stdin)['data']['result']['expected_hash'])")
todoc tags set --root demo --project todoc --id doc:projects/todoc/user/tutorials/installation.md --tags howto-tags --mode add --apply --if-hash "$hash" --output json
todoc tags list --root demo --match howto-tags --output json
# expect: "tag": "howto-tags"
```

Теги записей и папок меняются той же командой: `--id <record_id>` или
`--id folder:<путь>` (у папки теги живут в её `.config.json`).

## Проверка

`tags list --match <тег>` показывает новый тег с ненулевым счётчиком; `validate` не
выдаёт диагностик по документу.

## Подводные камни

- `replace` без `--tags` очищает список — для добавления используйте `--mode add`.
- `tags list` флага `--project` не принимает: каталог строится по всему датасету,
  сужайте его через `--within`.
- `write.hash_mismatch` при `--apply` — объект изменился после предпросмотра; повторите
  предпросмотр.
