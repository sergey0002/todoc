---
id: doc:projects/todoc/user/howto/diagnose-dataset.md
title: "Проверить здоровье датасета"
doc_type: howto
lang: ru
created: 2026-12-07
updated: 2026-12-09
diataxis: howto
audience: ["user", "agent"]
tags: ["howto", "docs", "user-docs", "doctor", "diagnostics", "index"]
---

# Проверить здоровье датасета

## Задача

Быстро понять, всё ли в порядке с базой и окружением: конфигурация читается, индекс
свежий, ссылки целы, нужные файлы не исключены, документы соответствуют общей схеме
метаданных, — и найти подходящую папку для нового документа.

## Рецепт

1. Сводная проверка окружения и датасета. `--scope dataset|environment|all`, `--check` —
   отдельные проверки; `--fix` предлагает пересобрать отсутствующий или устаревший
   индекс (предпросмотр → `--apply`):

```bash doctest
todoc doctor --root demo --output json
# expect: "checks_total"
# expect: "id": "config"
```

2. Обход без записи индекса — сколько папок и документов видит движок, и
   состояние опубликованного индекса:

```bash doctest
todoc scan --root demo --output json
todoc index status --root demo --output json
# expect: "documents"
# expect: "dataset_id"
```

3. Почему файл не виден — проверьте каскад `.todocignore` и системные правила; ответ
   называет источник и шаблон:

```bash doctest
todoc ignore check --root demo .todoc/cache/x.json projects/todoc/HOME.md --output json
# expect: "ignored": true
# expect: "pattern": "\.todoc/"
```

4. Битые локальные ссылки с координатами источника (пустой список — ссылок к
   исправлению нет):

```bash doctest
todoc docs links --root demo --within projects/todoc --limit 20 --output json
# expect: "items": \[\]
```

5. Соответствие документов общей схеме метаданных (`document-metadata.schema.json`):
   `items` — документы, которым нужна правка, `inspected` — сколько проверено:

```bash doctest
todoc types metadata --root demo --limit 5 --output json
# expect: "inspected"
# expect: "installed": true
```

6. Куда положить новый документ — ранжирование папок по их заголовкам, тегам и алиасам
   из `.config.json`:

```bash doctest
todoc docs suggest --root demo --within projects/todoc --query "баг-репорт" --limit 3 --output json
# expect: "path": "projects/todoc/bugs"
```

## Проверка

`doctor` — `passed` равно `checks_total`; `validate --all` — 0 диагностик;
`docs links` — пустой список.

## Подводные камни

- `doctor --fix` чинит только производный индекс; ошибки в файлах исправляются правкой
  файлов и `sync`.
- `docs links` и `docs suggest` флага `--project` не принимают — сужайте их через
  `--within projects/<slug>` ([[bug-scope-flags-inconsistent]]).
- `scan` ничего не пишет, но и не обновляет индекс — для поиска после массовых правок
  нужен `sync` или `index rebuild --apply`.
