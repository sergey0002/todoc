# Создание: `requirement`

Требование capability-спеки как узел графа (SHALL-текст живёт в spec_doc, запись — якорь для трассировки verifies/implements и stale).

## Как создавать

1. Взять стартовый шаблон: `.todoc/entity_types/requirement/template.json`.
2. Подготовить входной файл и создать запись (create-only):
   `todoc records create --entity-type requirement --input-file <file.json> --preview`,
   затем то же с `--apply`.
3. Путь файла определит тип: `records/requirements/{slug}.json`. Дальнейшие точечные правки созданного
   JSON-файла можно делать напрямую в файле с последующим `todoc sync --apply --root KB <путь>`.

## Обязательные поля

Обязательные поля: `record_id`, `entity_type`, `title`, `capability`, `kind`, `priority`, `status`, `source_path`, `source_anchor`, `statement`.

## После создания

- `todoc validate --all` — 0 диагностик.
- Отношения указывайте существующими `record_id`: иначе будет `relation.dangling_target`.

## Чего не делать

- Не рассчитывать на перезапись при `records create`: существующий `record_id` даёт `record.duplicate_id` и exit 5.
