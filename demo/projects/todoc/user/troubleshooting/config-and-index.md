---
id: doc:projects/todoc/user/troubleshooting/config-and-index.md
title: "Конфигурация не читается, индекс устарел"
doc_type: troubleshooting
lang: ru
created: 2026-12-07
updated: 2026-12-07
diataxis: howto
audience: ["user", "agent"]
tags: ["troubleshooting", "docs", "user-docs", "config", "index"]
---

# Конфигурация не читается, индекс устарел

## Симптом

Любая команда отвечает «нет датасета», `check-config` красный, поиск не видит свежие
файлы, постраничная выдача обрывается с «датасет изменился», `doctor` предупреждает об
индексе.

## Коды диагностик

| Код | Что означает |
|---|---|
| `config.missing_dataset` | в корне нет `.todoc/dataset.json` (exit 3) |
| `usage.missing_root` | нет `--root`, и `TODOC_ROOT` не задан |
| `config.invalid_json`, `config.invalid_schema`, `config.invalid` | конфигурация не разбирается или нарушает схему |
| `config.unknown_type`, `config.ambiguous_rule` | правило ссылается на несуществующий тип; путь совпал с двумя правилами одного приоритета |
| `config.schema_missing`, `config.template_missing`, `config.prompt_missing` | объявленный в типе файл отсутствует |
| `config.invalid_type_id`, `config.legacy_type_id`, `config.type_dir_mismatch` | имя типа не по конвенции `snake_case` |
| `folder.config.*` | ошибки `.config.json` папки (алиасы, `order`, поля) |
| `ignore.unreadable`, `write.path_ignored` | нечитаемый `.todocignore`; запись в исключённый путь |
| `index.publish_failed`, `index.stats_failed`, `generation.incomplete` | поколение индекса не опубликовалось целиком |
| `read.changed`, `cursor.invalid` | датасет изменился во время чтения; курсор от другой выборки |

## Причины

Конфигурация — данные в `.todoc/` (типы, правила, схемы); ошибка в одном файле делает
недоступной загрузку типов. Индекс — производный снимок в `.todoc/index/`: он
обновляется командами записи и `sync`, но не правками мимо CLI. Чтение при устаревшем
снимке собирает проекцию в памяти, а постраничная выдача привязана к снимку, поэтому курсор
перестаёт подходить после любых изменений.

Воспроизведение: корень без датасета.

```bash doctest
mkdir -p empty
todoc docs list --root empty --output json
# expect-exit: 3
# expect: "code": "config.missing_dataset"
```

## Решение

1. Проверьте корень (`--root` или `TODOC_ROOT`); новый датасет создаёт
   `todoc init --root <путь> --apply`.
2. `todoc check-config` называет файл и поле; `todoc explain-path <путь>` показывает, какое
   правило назначило тип и какое правило `.todocignore` исключило файл.
3. Устаревший индекс:

```bash doctest
todoc index status --root demo --output json
todoc doctor --root demo --output json
# expect: "checks_total"
```

   При расхождении — `todoc sync --apply` после ручных правок или
   `todoc index rebuild --apply` (индекс можно удалять: он пересобирается из файлов).
4. `read.changed`, `cursor.invalid` — повторите выборку с первой страницы с теми же
   фильтрами.

См. также: [здоровье датасета](../howto/diagnose-dataset.md),
[файлы — истина](../explanation/files-are-truth.md).
