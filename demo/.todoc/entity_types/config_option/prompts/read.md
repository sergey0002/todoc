# Чтение: `config_option`

Параметр конфигурации: переменная окружения, ключ состояния, ключ dataset.json или .config.json. Имя и места чтения пишет генератор, умолчание и эффект — люди.

## Что делать

1. Найти запись: `todoc records list --entity-type config_option --limit 20`.
2. Прочитать: `todoc records read --id <record_id> --view summary`
   (или `--view full`, когда нужны все поля).
3. Посмотреть связи: `todoc relations graph --id <record_id>`.

## На что смотреть в первую очередь

- Обязательные поля: `record_id`, `entity_type`, `title`, `scope`, `facts`.
- `relations` — на что запись ссылается; цели проверены валидатором.
- Путь записи определяется шаблоном `records/config_options/{slug}.json`.

## Чего не делать

- Не угадывать `record_id`: сначала `records list`.
- Не менять запись вслепую без чтения текущих полей и связей (`records read`).
