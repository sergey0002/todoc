# Чтение: `capability`

Возможность продукта (OpenSpec capability): одна живая спека specs/<capability>/spec.md, к ней принадлежат требования, команды и модули.

## Что делать

1. Найти запись: `todoc records list --entity-type capability --limit 20`.
2. Прочитать: `todoc records read --id <record_id> --view summary`
   (или `--view full`, когда нужны все поля).
3. Посмотреть связи: `todoc relations graph --id <record_id>`.

## На что смотреть в первую очередь

- Обязательные поля: `record_id`, `entity_type`, `title`, `spec_path`, `summary`.
- `relations` — на что запись ссылается; цели проверены валидатором.
- Путь записи определяется шаблоном `records/capabilities/{slug}.json`.

## Чего не делать

- Не угадывать `record_id`: сначала `records list`.
- Не менять запись вслепую без чтения текущих полей и связей (`records read`).
