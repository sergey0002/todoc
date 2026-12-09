# Чтение: `bug_report`

Баг-репорт читается по секциям — как обычный markdown-документ.

## Команды

```bash
# Карта репорта: заголовки и мета
todoc docs read --root KB --id doc:bugs/<файл>

# Конкретная секция (окно до 40 строк; смотри флаг truncated, дальше — --line-range)
todoc docs read --root KB --id doc:bugs/<файл> --section "Доказательства"

# Статус и критичность — во front matter: см. ответ docs read (поле front_matter
# попадает в индекс; для файла — docs read без --section, поле text содержит шапку)
```

## Подсказки

- Список открытых репортов: `todoc docs list --root KB --doc-type bug_report --fields id,path,title,status --limit 1000`.
  Закрытые (`fixed | wontfix | duplicate`) лежат в `bugs/archive/` и скрыты по умолчанию —
  добавь `--scope archive` (только архив) или `--scope all` (все).
- **Фильтр по влиянию на агента** (атрибут `agent_impact` во front matter):
  - быстрый, ранжирующий: `docs search --doc-type bug_report --query "agent_impact friction" --limit 20`
    (или `token_overrun`);
  - точный, по записям-документам: `todoc records query --root KB --query-file KB/.todoc/queries/bugs-agent-friction.json`
    (или `bugs-token-overrun.json`).
- Доказательства не воспроизводятся? Сначала воспроизведи шаги из репорта,
  потом делай выводы; расхождение — новый репорт или дополнение этого.
