# Правка: `rule`

Бизнес-правило с примерами-тестами: проверяемая формулировка {given/when/then}; версии append-only (supersedes).

- **Запись версионная**: содержимое не редактируется. Новая версия — новая запись (`-vN+1` + `supersedes`).
  Единственная правка прежней версии — `status: superseded` (или `rejected`), когда её заменила новая:
  иначе `validate` предупредит `relation.superseded_target_active`.

## Как

```bash
todoc records read --root KB --id <record_id> --output json   # прочитать текущее содержимое и схему
# внести изменения напрямую в JSON-файл записи, сохранив record_id и entity_type
todoc sync --apply --root KB <путь-к-файлу.json>                      # обновит историю, индекс и проверит 0 диагностик
```
