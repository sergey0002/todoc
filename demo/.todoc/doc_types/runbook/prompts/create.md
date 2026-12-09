# Создание: `runbook`

Процедура под алерт для дежурного «в 3 часа ночи»: симптом → воздействие → диагностика → митигация → проверка → эскалация; Last verified — обязательное поле свежести (D9).

## Как создавать

1. Источники — только существующие данные; каждый факт со ссылкой на источник.
2. Создать (папка по типу: contracts/ для api_contract, ops/runbooks/ для runbook,
   ops/postmortems/ для postmortem):

   ```bash
   todoc docs new --apply --root KB --doc-type runbook --title "<Название>" --path <путь>/<имя>.md
   todoc validate --root KB --all   # 0 диагностик
   ```

3. Наполнить по шаблону (`.todoc/doc_types/runbook/template.md`); правки —
   прямую правку файла + `todoc sync --apply --root KB <путь>`; чтение назад — `docs read --section`.

- **Свежесть**: после применения по живому инциденту — обновить `Last verified` в шапке; runbook без проверки — черновик.
## Запрещённые заглушки

- TBD/TODO; unverified-команды в runbook; Timeline без UTC; Action items без owner/due.

## Самопроверка

- `docs read --section` по каждой обязательной секции; скан заглушек пуст;
  консистентность ID (api_endpoint:/incident:/dep: с записями).
- `todoc validate --root KB --all` — 0 диагностик.

## Именование файла

- Русский `title`, файл — латиница-дефисы; канон: `references/agent-contract.md`.

> **Метаданные:** `created` и `updated` во front matter ставит движок (`docs new`) — руками не заполнять. Заполни `tags` (2–8 kebab-тегов: папка + тип + тематические) и, если есть явные связи, `related`-wikilinks (`[[имя-без-.md]]`).
