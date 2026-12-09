# Чтение: `code_module`

Модуль исходного кода (Python-файл) проекта: факты из AST пишет генератор, ответственность, инварианты и подводные камни — люди и агенты.

## Что делать

1. Найти запись: `todoc records list --entity-type code_module --limit 20`.
2. Прочитать: `todoc records read --id <record_id> --view summary`
   (или `--view full`, когда нужны все поля).
3. Посмотреть связи: `todoc relations graph --id <record_id>`.

## На что смотреть в первую очередь

- Обязательные поля: `record_id`, `entity_type`, `title`, `layer`, `facts`.
- `relations` — на что запись ссылается; цели проверены валидатором.
- Путь записи определяется шаблоном `records/code_modules/{slug}.json`.

## Чего не делать

- Не угадывать `record_id`: сначала `records list`.
- Не менять запись вслепую без чтения текущих полей и связей (`records read`).
