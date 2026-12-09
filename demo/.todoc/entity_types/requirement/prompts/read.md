# Чтение: `requirement`

Требование capability-спеки как узел графа (SHALL-текст живёт в spec_doc, запись — якорь для трассировки verifies/implements и stale).

## Что делать

1. Найти запись: `todoc records list --entity-type requirement --limit 20`.
2. Прочитать: `todoc records read --id <record_id> --view summary`
   (или `--view full`, когда нужны все поля).
3. Посмотреть связи: `todoc relations graph --id <record_id>`.

## На что смотреть в первую очередь

- Обязательные поля: `record_id`, `entity_type`, `title`, `capability`, `kind`, `priority`, `status`, `source_path`, `source_anchor`, `statement`.
- `relations` — на что запись ссылается; цели проверены валидатором.
- Путь записи определяется шаблоном `records/requirements/{slug}.json`.

## Чего не делать

- Не угадывать `record_id`: сначала `records list`.
- Не менять запись вслепую без чтения текущих полей и связей (`records read`).
