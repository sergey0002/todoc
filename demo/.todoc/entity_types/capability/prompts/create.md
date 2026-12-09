# Создание: `capability`

Возможность продукта (OpenSpec capability): одна живая спека specs/<capability>/spec.md, к ней принадлежат требования, команды и модули.

## Как создавать

1. Взять стартовый шаблон: `.todoc/entity_types/capability/template.json`.
2. Подготовить входной файл и создать запись (create-only):
   `todoc records create --entity-type capability --input-file <file.json> --preview`,
   затем то же с `--apply`.
3. Путь файла определит тип: `records/capabilities/{slug}.json`. Дальнейшие точечные правки созданного
   JSON-файла можно делать напрямую в файле с последующим `todoc sync --apply --root KB <путь>`.

## Обязательные поля

Обязательные поля: `record_id`, `entity_type`, `title`, `spec_path`, `summary`.

## После создания

- `todoc validate --all` — 0 диагностик.
- Отношения указывайте существующими `record_id`: иначе будет `relation.dangling_target`.

## Чего не делать

- Не рассчитывать на перезапись при `records create`: существующий `record_id` даёт `record.duplicate_id` и exit 5.
