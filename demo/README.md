---
id: doc:demo-readme
title: README демо-датасета todoc
doc_type: demo-readme
lang: ru
created: 2026-11-26
updated: 2026-11-28
tags: [demo-readme, датасета, readme]
---

# Демо-датасет `todoc`

Готовый DATA_ROOT, в котором вся документация проекта разложена по типам папок и документов,
а метаданные лежат в типизированных JSON-записях. Датасет создан командой `todoc init` и затем
расширен: добавлены типы, правила, шаблоны, JSON Schema и сохранённые запросы. Во front matter
каждого markdown-документа ведутся `created`/`updated`/`tags` (и `related`-wikilinks для явных
пар) — их ставит и бампит движок, поиск бустует совпадения по тегам (`docs search --tag`).

## Структура

| Папка | `dir_type` | Что внутри |
|---|---|---|
| `.todoc/` | — | Конфигурация: датасет, правила, типы, шаблоны, схемы, запросы |
| `plan/` | `plan` (reserved) | Конституция, план реализации, конкурентный анализ, аудит, `after/` |
| `.research/` | `research` (reserved) | Инженерный набросок, исследование MCP/CLI, аудит снимков |
| `architecture/` | `architecture` (reserved) | Слои, поток данных, модель данных |
| `glossary/` | `glossary` (reserved) | Определения терминов |
| `guides/` | `guides` | Гайды с постулатами и чек-листами |
| `references/` | `references` | Справка по подсистемам |
| `state/` | `state` (reserved) | Снимок фактического состояния (AS-IS, `doc_type: state_doc`): только реализованное и действующее |
| `archive/` | `archive` (reserved) | Холодный архив отработанных планов, спеков и записей (скрыт по умолчанию при `--scope active`) |
| `competitors/` | `competitors` | Карточки конкурентов и Agent Skills |
| `records/` | `records` | Типизированные JSON-записи |
| `notes/` | `notes` | Заметки со свободными связями |
| `ideas/` | `idea` | Идеи, не перешедшие в планы |
| `inbox/` | `inbox` | Неотсортированные материалы |
| `attachments/` | `attachments` | CSV-инвентарь документов |
| `skill/` | `skill` | Копия `SKILL.md` |

## Быстрая проверка

```bash
todoc validate --root demo --all          # ожидается 0 диагностик
todoc check --root demo                    # сводка по датасету
todoc types list --root demo               # 26 dir_types, 32 doc_types, 25 entity_types, 18 relation_types
todoc docs tree --root demo --max-depth 2  # дерево папок с типами
todoc docs search --root demo --query "портабельность" --limit 3
todoc docs read --root demo --id "doc:constitution#Принципы"   # fragment в id = --section
todoc records list --root demo --type term --limit 12      # 10 терминов глоссария
todoc records read --root demo --id term:envelope          # + mentioned_in: витрина и упоминания
todoc records list --root demo --type decision --limit 5
todoc records query --root demo --query-file demo/.todoc/queries/decisions-accepted.json
todoc records aggregate --root demo --type metric --metric value --group-by aspect
todoc relations graph --root demo --from decision:no-lsp --depth 2
todoc relations tree --root demo --from term:dir-type --output markdown
todoc records list --root demo --type dependency --limit 5  # dep:billing/pricing/payment-gateway
todoc relations graph --root demo --from event:order-placed-v1 --depth 2
```

<!-- витрина софтового профиля: flows/, specs/, reports/, contracts/, ops/ -->
```bash
todoc records list --root demo --type rule --limit 5      # правила пилота с belongs_to
todoc change show --root demo change:pilot-profil-dokumentirovaniya-softa
```

## Что демонстрирует датасет

1. **Приоритеты резолвера**: front matter `doc_type` (приоритет 200) побеждает маску папки (приоритет 100);
   зарезервированные имена дают `dir_type`, когда правила молчат.
2. **Записи с единицами измерения**: `records/metrics/*.json` → `records aggregate` возвращает `units` и `formula`.
3. **Справочник сущностей (термины)**: `records/terms/*.json` (`entity_type: term`) с витринами
   `glossary/<slug>.md`; упоминания записи в md видны в `records read` → `mentioned_in` и рёбрами
   `via:mention` в `relations graph`/`relations tree`; иерархия — `part_of` (reserved-basename → dir-type).
4. **Откат ребра из журнала**: `records undo-relation --id … --pointer /relations/N [--apply]` —
   план из ревизий (режим restore/remove), apply — сплайс JSON с CAS по `--expected-hash`.
5. **Валидация по JSON Schema**: `.todoc/entity_types/<entity_type>/schema.json` применяются к записям;
   нарушение даёт `record.schema_violation` с JSON Pointer.
6. **Отношения**: `documents`, `references`, `analyzes`, `describes`, `supersedes` — цель обязана существовать.
7. **Ссылки**: обычные Markdown-ссылки проверяются, wikilinks резолвятся по имени файла,
   код в fenced-блоках и инлайновый код ссылками не считаются.
8. **CSV**: `attachments/docs-inventory.csv` читается через `docs read --columns/--rows/--where`.

## Связь с репозиторием

Документы в демо — **копии** файлов репозитория (`docs/plan/`, `docs/state/`, `references/`, гайды,
исследования, `SKILL.md`) с добавленным front matter и поправленными относительными ссылками.
Исходники остаются на месте; демо можно пересобрать заново.
