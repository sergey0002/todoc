---
id: doc:demo-readme
title: README демо-датасета todoc
doc_type: demo_readme
lang: ru
created: 2026-11-26
updated: 2026-12-07
tags: [demo-readme, датасета, readme]
---

# Демо-датасет `todoc`

Готовый DATA_ROOT, в котором вся документация проекта разложена по типам папок и документов,
а метаданные лежат в типизированных JSON-записях. Датасет создан командой `todoc init` и затем
расширен: добавлены типы, правила, шаблоны, JSON Schema и сохранённые запросы. Во front matter
каждого markdown-документа ведутся `created`/`updated`/`tags` (и `related`-wikilinks для явных
пар) — их ставит и бампит движок, поиск бустует совпадения по тегам (`docs search --tag`).

## Структура

С 2026-12-06 датасет разложен по проектам (`demo/projects/<slug>/`, `todoc project migrate-flat`);
этот README описывает проект `todoc`. Общие для всех проектов скил `todoc`, vault скилов,
глоссарий и гайды лежат в проекте [`core`](../core/HOME.md); пакеты — в
[`skill-manager`](../skill-manager/HOME.md) и [`session-mining`](../session-mining/HOME.md);
учебный предметный пример — в [`shop-demo`](../shop-demo/HOME.md). Карта проекта — [HOME](HOME.md).

| Папка | `dir_type` | Что внутри |
|---|---|---|
| `demo/.todoc/` | — | Конфигурация датасета (общая для проектов): правила, типы, шаблоны, схемы, запросы |
| `plan/` | `plan` (reserved) | Конституция, план реализации, конкурентный анализ, планы фич, `after/` |
| `.research/` | `research` (reserved) | Инженерный набросок, исследования MCP/CLI, сравнительный аудит |
| `architecture/` | `architecture` (reserved) | arc42, системная архитектура, модель данных |
| `adr/` | `adr` | Архитектурные решения (ADR) |
| `code/` | `code` | Документы модулей кода (`module_doc`), по слоям |
| `specs/` | `specs` | Спецификации (`spec_doc`) с требованиями SHALL |
| `references/` | `references` | Сгенерированные справочники: [CLI](references/cli/README.md), диагностики, конфигурация |
| `user/` | `user` | Руководства по Diátaxis: tutorials, howto, explanation, troubleshooting |
| `flows/` | `flows` | Агентские потоки (`agentflow_doc`) |
| `state/` | `state` (reserved) | Снимок фактического состояния (AS-IS, `doc_type: state_doc`), `audits/` — завершённые аудиты |
| `archive/` | `archive` (reserved) | Холодный архив: исполненные и вытесненные планы (`plan/`), реализованные идеи (`ideas/`), закрытые задачи (`tasks/`), завершённые аудиты (`audits/`), рефакторинг CLI (скрыт по умолчанию при `--scope active`) |
| `bugs/` | `bugs` | Открытые баг-репорты; закрытые — в `bugs/archive/` (`dir_type: archive`) |
| `ideas/` | `idea` | Идеи; планы идеи лежат во вложенной папке `plan/` |
| `tasks/` | `tasks` | JSON-задачи очередей |
| `competitors/` | `competitors` | Карточки конкурентов и Agent Skills |
| `records/` | `records` | Типизированные JSON-записи (термины, решения, метрики, записи кода, требования, каталог документов) |
| `notes/` | `notes` | Заметки со свободными связями |
| `harness/` | `harness` | Скилы проекта (сопровождение документации кода) |
| `inbox/` | `inbox` | Неотсортированные материалы |
| `attachments/` | `attachments` | CSV-инвентарь документов |
| `exports/` | — | Производные артефакты экспорта (`doc_type: export`) |

## Быстрая проверка

Большинство команд принимает `--project <slug>`; без него действует проект по умолчанию
(`core`), и документы `todoc` окажутся вне области (`project.out_of_scope`). Команды без опции
`--project` берут проект из `TODOC_PROJECT`.

```bash
todoc validate --root demo --all          # ожидается 0 диагностик
todoc check --root demo                    # сводка по датасету
todoc types list --root demo --limit 200   # 30 dir_types, 39 doc_types, 33 entity_types, 21 relation_types (`--limit 200`: по умолчанию выдача усечена до 100 — BUG-123)
todoc project list --root demo             # пять проектов
todoc docs tree --root demo --project todoc --max-depth 2
todoc docs search --root demo --project todoc --query "портабельность" --limit 3
todoc docs read --root demo --project todoc --id "doc:constitution#2. Принципы (конституционные, MUST)"   # fragment в id = --section
todoc records list --root demo --project todoc --type term --limit 12      # 10 терминов глоссария
todoc records read --root demo --project todoc --id term:envelope          # + mentioned_in: витрина и упоминания
todoc records list --root demo --project todoc --type decision --limit 5
todoc records query --root demo --project todoc --query-file demo/.todoc/queries/decisions-accepted.json
todoc relations graph --root demo --project todoc --from decision:no-lsp --depth 2
TODOC_PROJECT=todoc todoc records aggregate --root demo --entity-type metric --metric value --group-by aspect
TODOC_PROJECT=todoc todoc relations tree --root demo --from term:dir-type --output markdown
```

<!-- витрина софтового профиля: проект shop-demo (records/, changes/, flows/, exports/) -->
```bash
todoc records list --root demo --project shop-demo --type dependency --limit 5  # dep:billing/pricing/payment-gateway
todoc relations graph --root demo --project shop-demo --from event:order-placed-v1 --depth 2
todoc records list --root demo --project shop-demo --type rule --limit 5      # правила пилота с belongs_to
TODOC_PROJECT=shop-demo todoc change show --root demo change:pilot-profil-dokumentirovaniya-softa
```

## Что демонстрирует датасет

1. **Приоритеты резолвера**: front matter `doc_type` (приоритет 200) побеждает маску папки (приоритет 100);
   зарезервированные имена дают `dir_type`, когда правила молчат.
2. **Записи с единицами измерения**: `records/metrics/*.json` → `records aggregate` возвращает `units` и `formula`.
3. **Справочник сущностей (термины)**: `records/terms/*.json` (`entity_type: term`) с витринами
   `core/glossary/<slug>.md`; упоминания записи в md видны в `records read` → `mentioned_in` и рёбрами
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

Документация проекта живёт **здесь**, а не в `docs/` репозитория: 2026-12-06 каталоги
`docs/state/`, `docs/plan/`, `docs/archive/`, `docs/guides/` и прочие перенесены в проект
(решение Р2 плана [документации кода](plan/code-documentation-sdd.md), карта переноса — его §4.6),
а `docs/README.md` оставлен картой-указателем. Поле `repo_source` во front matter хранит прежний
путь файла (provenance). Справочники `references/` и записи кода генерирует
`tools/gen_code_docs.py` — руками их не правят.
