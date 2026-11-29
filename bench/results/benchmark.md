# Бенчмарк todoc

Дата: 2026-11-29 10:52:16 · датасет: `/tmp/todoc-bench-5othibu4/corpus` · документов: 529 · записей: 205

**Итоговый балл: 29.9 из 30** (100%)

## Контракт

| ID | Критерий | Статус | Балл | Детали |
|---|---|---|---|---|
| K1 | stdout — ровно один JSON-конверт | pass | 1.0 | exit=0, ключи конверта совпадают: True |
| K2 | Стабильные коды выхода (3 = валидация) | pass | 1.0 | docs read для неизвестного id → exit 3, traceback=False |
| K3 | Discovery без --id, ошибка при некорректном флаге | pass | 1.0 | без --id → exit 0; --budget 0 → exit 2 |
| K4 | next_actions: ключ всегда, подсказка при успехе и при диагностике | pass | 1.0 | ключ есть везде: True; успех→1, validate→0 (диагностик: 0) |
| K5 | Discovery: types guide описывает типовую систему | pass | 1.0 | символов в guide: 9449 |

## Корректность

| ID | Критерий | Статус | Балл | Детали |
|---|---|---|---|---|
| K6 | Детекция дефектов: precision/recall на seeded-корпусе | pass | 1.0 | precision=1.00, recall=1.00, F1=1.00; TP=9, FN=0, FP=0 |
| K7 | Точные локации (line/column) у диагностик | pass | 1.0 | 11 из 11 диагностик имеют номер строки |
| K8 | Front matter совместим с внешним YAML-парсером | pass | 1.0 | PyYAML: 308 файлов разобрано, 0 с ошибкой |
| K9 | Присвоение doc_type: front matter важнее маски папки | pass | 1.0 | doc_type=guide, rule_source=rule:fm-guide |
| K10 | Валидация записей: схема, тип, целостность отношений | pass | 1.0 | отказы записи: [('missing_field', 'record.schema_violation'), ('unknown_type', 'record.unknown_entity_type')]; файл не создан: True; коды отношений: ['relation.dangling_target', 'relation.unknown_type'] |

## Детерминизм

| ID | Критерий | Статус | Балл | Детали |
|---|---|---|---|---|
| K11 | Повторный scan даёт идентичные данные | pass | 1.0 | совпало: True, размер данных: 245 байт |
| K12 | Чтение не изменяет источники (инвариантность хешей) | pass | 1.0 | изменено: 0, добавлено: 0 |
| K13 | Идентификаторы диагностик стабильны между запусками | pass | 1.0 | тела диагностик идентичны: True; id совпали: True |

## Безопасность

| ID | Критерий | Статус | Балл | Детали |
|---|---|---|---|---|
| K14 | preview не пишет файлы и показывает план | pass | 1.0 | target=records/note/note-bench-safety-3a6057b9.json, файлов изменено: 0 |
| K15 | create-only: повторная запись → конфликт (exit 5) | pass | 1.0 | первая запись exit=0, повторная exit=5 |
| K16 | Containment: --out не пишет вне DATA_ROOT | pass | 1.0 | файл вне корня создан: False, exit=4 |

## Чтение

| ID | Критерий | Статус | Балл | Детали |
|---|---|---|---|---|
| K17 | Чтение без селектора: заголовок и оглавление | pass | 1.0 | заголовков: 70, текст: 4000 символов |
| K18 | Чтение раздела возвращает только раздел (≤40 строк) | pass | 1.0 | раздел '0. Аудит plan.md: цели, возмож': 40 строк |
| K19 | --budget ограничивает полезный текст в символах Unicode | pass | 1.0 | Текст: 500 символов, полный stdout: 2726 байт |
| K20 | JSON Pointer (RFC 6901): значение, вложенность, ошибка | pass | 1.0 | /record_id → 'competitor:anythingllm' (ожидалось 'competitor:anythingllm'); /no_such_field → exit 3 |
| K21 | CSV-проекция: колонки и строки | pass | 1.0 | строк: 5, колонок: ['doc_id', 'doc_type'] |

## Поиск

| ID | Критерий | Статус | Балл | Детали |
|---|---|---|---|---|
| K22 | Recall@3 и MRR на размеченных запросах | pass | 0.92 | Recall@3=0.89, Precision@3=0.86, MRR=0.96, запросов: 12 |
| K23 | Ранжирование детерминировано | pass | 1.0 | порядок совпал: True, результатов: 5 |
| K24 | Пагинация через --cursor продолжает выдачу без повторов | pass | 1.0 | cursor=ec4e9d30f6388cf671dc1a6476dcc4575cdf4cfe1494c1322ccb43cc21cc4c2c:2, вторая страница вернула 2 из total=133, пересечений с первой: 0 |

## Устойчивость

| ID | Критерий | Статус | Балл | Детали |
|---|---|---|---|---|
| K25 | Враждебный ввод не роняет CLI | pass | 1.0 | exit=3, конверт: True, traceback: False |
| K26 | Некорректные аргументы → конверт, а не traceback | pass | 1.0 | --cursor abc: exit=2, traceback=False; --line-range abc: exit=3, traceback=False |

## Производительность

| ID | Критерий | Статус | Балл | Детали |
|---|---|---|---|---|
| K27 | Латентность команд в пределах бюджета | pass | 1.0 | команд вне бюджета: 0 из 6; медианы: status=170мс, types list=175мс, docs search=1152мс, docs read=1081мс, records list=1058мс, validate=1741мс |

## Качество кода

| ID | Критерий | Статус | Балл | Детали |
|---|---|---|---|---|
| K28 | Тестовый набор проходит | pass | 1.0 | 2078 passed |
| K29 | Покрытие кода тестами | pass | 1.0 | покрытие 100%, пропущено инструкций: 0, веток: 0 |

## Портабельность

| ID | Критерий | Статус | Балл | Детали |
|---|---|---|---|---|
| K30 | 8 подкритериев портабельности (максимум 8) | pass | 1.0 | plain-files=да, no-database=да, derived-ignored=да, yaml-front-matter=да, relative-links=да, git-diffable=да, no-vendor-dirs=да, offline=да |

## Конкуренты (установленные)

```json
{
  "obsidiantools": {
    "available": false,
    "reason": "venv с obsidiantools не найден"
  },
  "open-knowledge": {
    "available": false,
    "reason": "venv с open-knowledge не найден"
  },
  "open-knowledge-capabilities": {
    "validate": false,
    "search": false,
    "index": false,
    "mcp": false,
    "skills": false,
    "sync": false,
    "ui": false,
    "graph": false,
    "types": false,
    "records": false
  }
}
```

