# Создание: `test_suite`

Файл тестов: число тестов и импортируемые модули пишет генератор, рёбра verifies к требованиям и командам — люди и агенты.

## Как создавать

1. Взять стартовый шаблон: `.todoc/entity_types/test_suite/template.json`.
2. Подготовить входной файл и создать запись (create-only):
   `todoc records create --entity-type test_suite --input-file <file.json> --preview`,
   затем то же с `--apply`.
3. Путь файла определит тип: `records/test_suites/{slug}.json`. Дальнейшие точечные правки созданного
   JSON-файла можно делать напрямую в файле с последующим `todoc sync --apply --root KB <путь>`.

## Обязательные поля

Обязательные поля: `record_id`, `entity_type`, `title`, `facts`.

## После создания

- `todoc validate --all` — 0 диагностик.
- Отношения указывайте существующими `record_id`: иначе будет `relation.dangling_target`.

## Чего не делать

- Не рассчитывать на перезапись при `records create`: существующий `record_id` даёт `record.duplicate_id` и exit 5.
