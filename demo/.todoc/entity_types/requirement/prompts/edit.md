# Правка: `requirement`

Требование capability-спеки как узел графа (SHALL-текст живёт в spec_doc, запись — якорь для трассировки verifies/implements и stale).

## Как править

1. `todoc records read --id <record_id> --view full` — прочитать текущее содержимое, схему и путь файла.
2. Отредактировать JSON-файл записи напрямую штатным редактором, сохранив `record_id` и `entity_type`.
3. Сразу после прямой правки выполнить короткую команду финализации:
   `todoc sync --apply --root KB <путь-к-файлу.json>` — она обновит историю, индекс и проверит JSON Schema и связи.

## Что нельзя ломать

- Обязательные поля: `record_id`, `entity_type`, `title`, `capability`, `kind`, `priority`, `status`, `source_path`, `source_anchor`, `statement`.
- `record_id`: на него ссылаются отношения других записей.
- Единицы измерений в числовых полях: смешение единиц ломает `records aggregate`.

## После правки

- `todoc sync --apply --root KB <путь>` — `ok: true`, `diagnostics: []`.
- `todoc relations graph --id <record_id>` — связи не оборвались.
- Не править `facts` руками: это поле пишет `tools/gen_code_docs.py` (перезапишется при следующем прогоне). Правьте только авторские поля.
