---
created: 2026-11-24
updated: 2026-12-09
id: doc:state-readme
title: "Состояние системы todoc: оглавление"
doc_type: state_doc
status: active
lang: ru
repo_source: "docs/state/README.md"
tags: [state, as-is, оглавление, состояние]
---

# Состояние системы `todoc` — документация

Каталог `state/` проекта `todoc` (до 2026-12-06 — `docs/state/` репозитория) описывает **фактическое текущее состояние** реализации: что работает,
как устроено, как проверяется и что известно как дефект. Каждый факт здесь получен прогоном
кода или CLI; непроверенные утверждения помечены явно. Цель каталога — 100% покрытие
реализованного кода: каждой подсистеме и каждой команде есть раздел, у каждой возможности —
ссылка на источник (план → задача → идея/баг).

Документация сверена с текущим деревом и демо-датасетом.
Справочник команд генерируется из кода (число листовых команд — в [счётчиках HOME](../HOME.md#раскладка-датасета-projects-slug)). Приёмка и измерения приведены отдельно.

## Разделы

| Файл | Аспект | Для кого |
|---|---|---|
| [01-overview.md](01-overview.md) | Что такое `todoc`, границы продукта, статус | человек + агент |
| [02-cli-architecture.md](02-cli-architecture.md) | Слои, модули, поток данных, порты | человек + агент |
| [03-cli-reference.md](03-cli-reference.md) | Контракт CLI, фильтры, конверт и примеры | агент (основной) |
| [Справочник CLI](../references/cli/README.md) | Полный справочник команд по группам `references/cli/<группа>.md`: параметры, эффект, область — генерируется `tools/gen_code_docs.py` из кода | человек + агент |
| [04-config-and-types.md](04-config-and-types.md) | `dataset.json`, правила, типы, резолвер, статусы | человек + агент |
| [05-formats.md](05-formats.md) | Адаптеры Markdown/JSON/CSV, контракт YAML-lite | человек + агент |
| [06-validation-and-diagnostics.md](06-validation-and-diagnostics.md) | Каталог диагностик, фиксы | агент |
| [07-search-and-read.md](07-search-and-read.md) | Поиск, витрины флоу, скоринг папок, бюджетное чтение | агент |
| [08-records-and-relations.md](08-records-and-relations.md) | Записи, статусы, отношения, запросы, агрегация | человек + агент |
| [09-storage-and-index.md](09-storage-and-index.md) | Поколения индекса, кэш, derived-артефакты, история | человек + агент |
| [10-testing-and-quality.md](10-testing-and-quality.md) | Тесты, покрытие, как запускать | человек |
| [11-known-issues.md](11-known-issues.md) | Подтверждённые дефекты с воспроизведением | человек + агент |
| [12-agent-operations.md](12-agent-operations.md) | Как агенту работать с системой безопасно | агент (основной) |
| [13-demo-dataset.md](13-demo-dataset.md) | Демо-датасет: состав, планы, задачи, баги | человек + агент |
| [Глоссарий ядра](../../core/glossary/glossary.md) | Термины (записи `term`, страницы `core/glossary/`) | человек + агент |
| [audits/benchmark.md](../audits/benchmark.md) | Бенчмарк качества: 30 критериев, сравнение с конкурентами (отчёт аудита, перенесён из `state/` в волне 2) | человек |
| [16-leftovers-report.md](16-leftovers-report.md) | Отчёт по остаткам: что открыто и в каком порядке | человек |
| [17-skills-and-vault.md](17-skills-and-vault.md) | Скилы: vault, Agent Skills, жизненный цикл | агент |
| [18-agent-state-and-context.md](18-agent-state-and-context.md) | state.json, операционный лог trace, context, би-темпоральность | агент |
| [19-interop-exports.md](19-interop-exports.md) | Экспорты DMN 1.3 / ASL / Rasa NLU | агент |

## Источники состояния

- [Выпуск единого CLI](../reports/unified-cli-release.md) связывает изменения с идеями, исходным планом в Git и результатами приёмки.
- [Демо-датасет](13-demo-dataset.md) содержит команды для сверки фактических счётчиков.
- [Остатки](16-leftovers-report.md) и [реестр багов](11-known-issues.md) отражают отдельные направления работы.

## Связанные документы

- Установка и первый запуск: [user/tutorials/installation.md](../user/tutorials/installation.md).
- Карта всей документации: [`docs/README.md`](https://github.com/sergey0002/todoc/blob/master/docs/README.md) в корне репозитория; карта проекта — [HOME](../HOME.md).
- Норматив: [конституция](../constitution/constitution.md), [план реализации](https://github.com/sergey0002/todoc/blob/master/docs/plan/implementation-plan.md).
- Завершённые аудиты — исторические снимки в `docs/` репозитория:
  [аудит реализации 2026-11-24](https://github.com/sergey0002/todoc/blob/master/docs/state/audit-implementation-2026-11-24.md) и
  [аудит CLI](https://github.com/sergey0002/todoc/blob/master/docs/cliaudit.md); их разбор — [журнал приёма](../audits/docs-intake-2026-12-09-docs.md); открытые на данный момент
  дефекты — в [11-known-issues.md](11-known-issues.md).
- Живой пример: [`demo/`](../README.md) — полноценный DATA_ROOT из пяти проектов, проверяемый тем же CLI ([состав](13-demo-dataset.md)).
- Точка входа навыка: [SKILL.md](../../core/harness/skill/SKILL.md) и [`references/`](../../core/harness/skill/references/workflow.md).

## Как обновлять этот каталог

1. Любой факт (число, код, поведение) добавляется только после проверки командой.
2. Числа в [10-testing-and-quality.md](10-testing-and-quality.md) обновляются при каждом изменении кода.
3. Новый дефект попадает в [11-known-issues.md](11-known-issues.md) и в `bugs/` проекта с командой воспроизведения; исправленный закрывается и уходит в `bugs/archive/` через `tools/bug_acceptance.py --root demo --close-fixed --apply`.
4. Если меняются команды, пересоберите факты и справочник: `tools/gen_code_docs.py all` (проверка — `all --check`).
   Сверьте смысл контракта с [03-cli-reference.md](03-cli-reference.md).
5. Новая подсистема получает свой раздел (17–19 — образец) со ссылками на план-источник.
