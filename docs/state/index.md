# `todoc` — оглавление системы по доменам

> **Коротко.** `todoc` — переносимый типизированный слой знаний поверх обычных файлов
> (Markdown/JSON/CSV): валидатор, типы, ограниченный поиск и чтение, связи, история и
> review-first мутации. CLI-first и agent-first. **Файлы в DATA_ROOT — источник истины; индекс,
> кэш и витрины — производные и пересобираемые.**

Этот документ — учебная карта проекта: по каждому домену **что это**, **зачем нужно**, **как
работает** и **где детали**. В конце — полные каталоги типов, связей и команд CLI. Начните с
маршрута под свою роль, затем углубляйтесь в нужные разделы и приложения.

## С чего начать

| Роль / задача | Маршрут чтения |
|---|---|
| Впервые вижу проект | [01-overview.md](01-overview.md) → [Живой пример `demo/`](../../demo/HOME.md) |
| Установить и запустить | [`../installation.md`](../installation.md) → [`../../README.md`](../../README.md) |
| Работать с системой из агента | [12-agent-operations.md](12-agent-operations.md) → [`../../demo/notes/agent-contract.md`](../../demo/notes/agent-contract.md) |
| Найти команду и её флаги | [03-cli-reference.md](03-cli-reference.md) → [cli.md](cli.md) · [Приложение E](#приложение-e-полное-дерево-cli) |
| Понять, как устроен код | [02-cli-architecture.md](02-cli-architecture.md) → [`../../src/todoc/`](../../src/todoc) |
| Найти тип документа/записи/связи | [Приложения A–D](#приложение-a-типы-папок-dir_type-27) |
| Узнать, что сломано | [11-known-issues.md](11-known-issues.md) |
| Понять замысел и норматив | [`../plan/constitution.md`](../plan/constitution.md) → [`../plan/implementation-plan.md`](../plan/implementation-plan.md) |

## Содержание

- [0. Продукт](#0-продукт-что-это-и-на-чём-стоит)
- [1. Архитектура и слои кода](#1-архитектура-и-слои-кода)
- [2. Модель данных: форматы, типы, резолвер](#2-модель-данных-форматы-типы-резолвер)
- [3. Поиск, чтение и ранжирование](#3-поиск-чтение-и-ранжирование)
- [4. Записи, связи и время](#4-записи-связи-и-время)
- [5. Запись, история и изменения](#5-запись-история-и-изменения)
- [6. Хранилище, индекс и кэш](#6-хранилище-индекс-и-кэш)
- [7. Валидация и диагностики](#7-валидация-и-диагностики)
- [8. Скилы и хранилище навыков](#8-скилы-и-хранилище-навыков)
- [9. Агентные флоу и очередь работ](#9-агентные-флоу-и-очередь-работ)
- [10. Состояние, контекст и операционный лог](#10-состояние-контекст-и-операционный-лог)
- [11. Проекты и окно чтения](#11-проекты-и-окно-чтения)
- [12. Интероп-экспорты](#12-интероп-экспорты)
- [13. Python Agent API (SDK)](#13-python-agent-api-sdk)
- [14. Качество: тесты и гейты](#14-качество-тесты-и-гейты)
- [15. Дополнительные подсистемы](#15-дополнительные-подсистемы)
- [CLI: карта поверхности](#cli-карта-поверхности)
- [Пакеты и вспомогательные подсистемы](#пакеты-и-вспомогательные-подсистемы)
- [Демо-датасет](#демо-датасет)
- [Индекс подразделов `state/`](#индекс-подразделов-state)
- [Приложение A. Типы папок (`dir_type`, 27)](#приложение-a-типы-папок-dir_type-27)
- [Приложение B. Типы документов (`doc_type`, 34)](#приложение-b-типы-документов-doc_type-34)
- [Приложение C. Типы сущностей (`entity_type`, 26)](#приложение-c-типы-сущностей-entity_type-26)
- [Приложение D. Типы связей (`relation_type`, 18)](#приложение-d-типы-связей-relation_type-18)
- [Приложение E. Полное дерево CLI](#приложение-e-полное-дерево-cli)
- [Приложение F. Каталоги `src/todoc/`](#приложение-f-каталоги-srctodoc)

---

## 0. Продукт: что это и на чём стоит

**Что.** Типизированный слой знания поверх файлов: пути и файлы получают типы, содержимое
проверяется схемами, поиск и чтение ограничены по объёму, связи между сущностями типизированы,
любая правка проходит через предпросмотр.

**Зачем.** Дать человеку и агенту дешёвый, воспроизводимый доступ к базе знаний без базы данных:
истина остаётся в обычных файлах, а движок добавляет типы, проверки, индекс и безопасные мутации.

**Как.** Пирамида доверия: `DATA_ROOT` (`*.md/json/csv`) → `.todoc/` (конфиг, типы, правила) →
`.todoc/index` + `cache` (пересобираемо) → `.todoc/history` (невосстановимо, бэкапить).

**Где.** [01-overview.md](01-overview.md) · [13-demo-dataset.md](13-demo-dataset.md) ·
[`../../README.md`](../../README.md) · [`../../SKILL.md`](../../SKILL.md).

---

## 1. Архитектура и слои кода

**Что.** Шесть слоёв с направлением зависимости
`domain → ports → adapters → application → output → cli`, плюс composition root и service-обёртка.

**Зачем.** Разделить бизнес-логику, I/O и интерфейс: `cli.py` только парсит Click и делегирует,
логика живёт в `application/`, физический доступ — в адаптерах, контракты — в портах.

**Как.**

| Слой | Каталог | Ответственность |
|---|---|---|
| Интерфейс | `cli.py`, `__main__.py`, `errors.py` | дерево Click, 108 leaf-команд; только парсинг и делегация |
| Вывод | [`output/`](../../src/todoc/output) | конверт v2, таблицы/Markdown/Mermaid, guidance, capabilities, saved plan |
| Композиция | [`composition.py`](../../src/todoc/composition.py), [`service.py`](../../src/todoc/service.py) | `build_service → ServiceBundle`: индекс, parse-кэш, history, модули |
| Приложение | [`application/`](../../src/todoc/application) | бизнес-логика (домены ниже) |
| Порты | [`ports/`](../../src/todoc/ports) | Protocol-контракты (`HistoryBackend`, `IndexRead/Write`, `ParseCache`) |
| Адаптеры | [`adapters/`](../../src/todoc/adapters) | физический I/O: filesystem, formats, history |
| Домен/типы | [`domain/`](../../src/todoc/domain), [`typing_system/`](../../src/todoc/typing_system) | модели, проекты, дескрипторы и резолвер типов |

Правила размещения нового кода и пути чтения/записи описаны в разделе.

**Где.** [02-cli-architecture.md](02-cli-architecture.md) · [Приложение F](#приложение-f-каталоги-srctodoc).

---

## 2. Модель данных: форматы, типы, резолвер

**Что.** Типизация путей и файлов: `dir_type` (27), `doc_type` (34), `entity_type` (26),
`relation_type` (18); адаптеры Markdown / JSON / CSV / opaque.

**Зачем.** Единые правила описывают, что за документ лежит по пути, какие у него обязательные
секции/поля и какие статусы допустимы, — без ручной разметки в коде.

**Как.** Эффективный `dir_type` наследуется от ближайшего типизированного предка; `doc_type`
вычисляется по правилам и явному front matter (`explain-path` показывает `rule_source`);
`.todoc/dataset.json` задаёт правила и пути к типам; общая схема метаданных — JSON Schema
Draft 2020-12 (`document-metadata.schema.json`). Каскадный `.todocignore` (pathspec) исключает
файлы из индексации. Реестр модулей (`application/modules.py`) декларативно включает компоненты.

**Где.** [04-config-and-types.md](04-config-and-types.md) · [05-formats.md](05-formats.md) ·
[`../../references/type-system.generated.md`](../../references/type-system.generated.md) ·
[`../../references/types-and-validation.md`](../../references/types-and-validation.md) ·
[`../../demo/.todoc/dataset.json`](../../demo/.todoc/dataset.json) ·
[`../../demo/.todoc/document-metadata.schema.json`](../../demo/.todoc/document-metadata.schema.json).

---

## 3. Поиск, чтение и ранжирование

**Что.** `docs list/search/read/tree/suggest/links`, `todoc tree`, фильтры, курсорная пагинация,
бюджетное чтение.

**Зачем.** Дать агенту дешёвый способ найти и прочитать ровно нужный фрагмент, не поднимая весь
датасет в контекст.

**Как.** Поиск идёт через Retriever-порт с lexical-ранжированием (registry:
lexical/tag_boost/folder_config); фильтры — flat `conditions` или operator-tree (AND/OR/NOT);
`--budget` ограничивает Unicode-символы (чтение) или UTF-8 байты (`search`). Устаревание
зависимостей (`derived_from`) ловит `todoc stale`; `plan portfolio` даёт обзор планов и идей.

**Где.** [07-search-and-read.md](07-search-and-read.md) ·
[`../../references/safe-read-write.md`](../../references/safe-read-write.md).

---

## 4. Записи, связи и время

**Что.** Типизированные JSON-записи (`records …`), 18 типов связей, граф/дерево связей,
`relations search`, би-темпоральность.

**Зачем.** Хранить сущности предметной области и связи между ними как данные, пригодные для
запросов, агрегации и анализа без SQL.

**Как.** Ребро хранит `type_id` и `target`, валидатор проверяет разрешимость цели; `--as-of` и
`timeline` дают состояние фактов на дату; `relations search` сводит типизированные связи,
упоминания (`mention`), ссылки `related` и поле `covers` в один граф за вызов; `records undo-relation`
восстанавливает ребро по истории.

**Где.** [08-records-and-relations.md](08-records-and-relations.md) ·
[`../../references/entities-relations-and-queries.md`](../../references/entities-relations-and-queries.md) ·
[Приложение C](#приложение-c-типы-сущностей-entity_type-26) ·
[Приложение D](#приложение-d-типы-связей-relation_type-18).

---

## 5. Запись, история и изменения

**Что.** Review-first мутации, `todoc sync` после прямой правки, `changes` (жизненный цикл
OpenSpec-дельты), откат `revert`.

**Зачем.** Не дать агенту испортить источник: каждое изменение сначала показывается планом,
применяется только с проверкой хеша и оставляет след в истории.

**Как.** preview → `plan_hash`/`expected_hash` → `--apply --if-hash`; CAS-защита и этапные записи;
прямая правка файла финализируется `sync` (бамп `updated`, ревизия в history, пересборка индекса);
`change open/verify/apply/archive` ведёт многофайловую правку; `--save-plan` +
`plan apply --plan-file` повторяет ровно показанный план.

**Где.** [09-storage-and-index.md](09-storage-and-index.md) · [03-cli-reference.md](03-cli-reference.md) ·
[`../plan/history-and-changes.md`](../plan/history-and-changes.md).

---

## 6. Хранилище, индекс и кэш

**Что.** Разделение «истина / производное»: `.todoc/index` и `.todoc/cache` пересобираемы,
`.todoc/history` — нет (нужен бэкап); `changes/` — намерение человека в DATA_ROOT, версионируется git.

**Зачем.** Индекс ускоряет чтение, но не является истиной: его можно удалить и пересобрать, а
историю — нельзя восстановить из файлов, поэтому её бэкапят.

**Как.** `SnapshotQuery` + порты `IndexRead/Write`; атомарная публикация поколения с хешами частей;
`index status/rebuild`, `doctor` сверяет свежесть индекса с источниками; отпечаток корпуса
независим от индекса.

**Где.** [09-storage-and-index.md](09-storage-and-index.md) · [`../../src/todoc/adapters/history`](../../src/todoc/adapters/history).

---

## 7. Валидация и диагностики

**Что.** `check-config`, `check`, `validate --all`, `doctor`, `fix`, `types metadata`.

**Зачем.** Обеспечить предсказуемое качество данных: типы, схемы, ссылки и связи проверяются до
того, как на них что-то построено.

**Как.** parse + schema + relations → диагностики
`{code, severity, path, message, location, evidence, suggested_fixes}`; `guidance` (i18n-каталог,
`src/todoc/data/guidance/`) подсказывает следующий шаг. `validate --all` = 0 диагностик —
обязательный гейт.

**Где.** [06-validation-and-diagnostics.md](06-validation-and-diagnostics.md) ·
[11-known-issues.md](11-known-issues.md) · [`../../src/todoc/data/guidance`](../../src/todoc/data/guidance).

---

## 8. Скилы и хранилище навыков

**Что.** Agent Skills: папка с `SKILL.md` = навык; `todoc skills tree/read/attach/import`; мьют `!`;
каскадное дерево разделов.

**Зачем.** Дать агенту каталог переиспользуемых приёмов с прогрессивной загрузкой: в контекст
попадает один диспетчер, а конкретный скил читается по требованию.

**Как.** Механика — отделяемый пакет [`skill-manager`](../../packages/skill-manager/README.md)
(scan, tree, install, attach, lint, evals, targets `claude`/`opencode`);
`application/skills.py` — единственный адаптер todoc к нему; платформам с нативными скилами
монтируется один диспетчер (`skills attach`). В демо два хранилища: основное `skills/` и legacy `skill/`.

**Где.** [17-skills-and-vault.md](17-skills-and-vault.md) ·
[`../../packages/skill-manager/README.md`](../../packages/skill-manager/README.md) ·
[`../../demo/skills`](../../demo/skills) · [`../../demo/skills/process`](../../demo/skills/process).

---

## 9. Агентные флоу и очередь работ

**Что.** `agent_flow` — исполняемый маршрут агента (`todoc flows tree/step/clone`); `work_queue` —
живая многошаговая очередь (`todoc queues …`).

**Зачем.** Держать длинный ветвистый процесс (ТРИЗ, ресёрч, разработка) как данные, а не как
простыню инструкций в контексте; очередь сохраняет прогресс между сессиями.

**Как.** Флоу выдаёт один шаг за вызов (`auto|ask-user`), курсор хранится в агентском стейте
(`flow.active`); тип `agent_flow` проверяется на граф в `validate`. Очередь хранит этапы, попытки и
error policy, требует подтверждения человека на закрытие, поддерживает CAS/replay/recovery. В демо
восемь флоу (`idea-prep`, `triz`, `brainstorm`, `deep-research`, `karpathy-wiki`, `dev-lifecycle`,
`plan-audit`, `task-exec`) и скил `flow-runner`; `work_queue` ставится отдельным пакетом.

**Где.** [03-cli-reference.md](03-cli-reference.md) · [17-skills-and-vault.md](17-skills-and-vault.md) ·
[`../../demo/records/agent_flows`](../../demo/records/agent_flows) · [`../../demo/flows`](../../demo/flows).

---

## 10. Состояние, контекст и операционный лог

**Что.** `state.json` вне данных, `context`, журнал вызовов `trace`.

**Зачем.** Хранить необязательное состояние сессии (текущий проект, режим подсказок, позиция во
флоу) и давать наблюдаемость вызовов CLI, не загрязняя DATA_ROOT.

**Как.** `$XDG_STATE_HOME/todoc/state-<dataset_id>.json` (vars: `context.current_project`,
`context.projects`, `log.level`, `agent.guidance_mode`, `flow.active`); JSONL-лог вызовов с
ротацией и `fail-open`; `context` собирает релевантные события/диффы в бюджет.

**Где.** [18-agent-state-and-context.md](18-agent-state-and-context.md).

---

## 11. Проекты и окно чтения

**Что.** Раскладки `projects/<slug>/` и `legacy_flat`; `todoc project …`.

**Зачем.** Разделить несколько прикладных проектов в одном датасете, сохранив общий `core` для
harness/guides/glossary/constitution.

**Как.** Наличие папки `projects/` включает проектную раскладку; окно задают флаги,
`TODOC_PROJECT`/`TODOC_PROJECTS` или `project use`; `core` доступен только для чтения; плоский
датасет переводится `project migrate-flat`.

**Где.** [04-config-and-types.md](04-config-and-types.md) · [`../../src/todoc/domain/projects.py`](../../src/todoc/domain/projects.py).

---

## 12. Интероп-экспорты

**Что.** `todoc interop export` → DMN 1.3 / ASL / Rasa NLU.

**Зачем.** Отдавать знание во внешние инструменты (правила, state machine, NLU), не делая копию
источником истины.

**Как.** Запись — истина, экспорт — derived-артефакт с `derived_from`; дрейф источника ловит
`todoc stale`; перезапись разрешена только для derived-целей.

**Где.** [19-interop-exports.md](19-interop-exports.md) · [`../../demo/exports`](../../demo/exports).

---

## 13. Python Agent API (SDK)

**Что.** `todoc.sdk`: `open_session()`, план-first мутации (PTC), независимо от CLI-слоя.

**Зачем.** Дать агентам программный доступ к тем же use-cases без парсинга CLI-вывода.

**Как.** Аддитивная плоскость поверх application-слоя и портов; контракты — в `sdk/types.py`.

**Где.** [`../../src/todoc/sdk/session.py`](../../src/todoc/sdk/session.py) ·
[`../guides/python-api-for-agents.md`](../guides/python-api-for-agents.md) ·
[`../research/programmatic-tool-calling-and-python-api.md`](../research/programmatic-tool-calling-and-python-api.md).

---

## 14. Качество: тесты и гейты

**Что.** Полный `pytest` + покрытие 100% строк и ветвей — гейт перед коммитом; `linkcheck`,
`render_cli_reference --check`, `refresh_demo_state --check`.

**Зачем.** Держать контракт вывода и поведение CLI стабильными: любое падение гейта блокирует коммит.

**Как.** `tests/cli`, `tests/unit`, `tests/integration`; golden-тесты контракта; изолированные каталоги;
in-memory фейки портов в `testing/fakes.py`; бенчмарк копирует демо перед прогоном.

**Где.** [10-testing-and-quality.md](10-testing-and-quality.md) · [15-benchmark.md](15-benchmark.md) ·
[`../refactoring-cli/baseline-results.md`](../refactoring-cli/baseline-results.md).

---

## 15. Дополнительные подсистемы

Кроме основных доменов, в движке реализованы:

| Подсистема | Что делает | Где |
|---|---|---|
| Module registry | декларативные модули (`parser.markdown`, `retriever.lexical`, `ranker.lexical/tag_boost/folder_config`, `history-backend.embedded`, `index-backend.registry`) через `.todoc/config.json` | [`application/modules.py`](../../src/todoc/application/modules.py) |
| Capabilities | инвентарь публичного Click-дерева и capability-registry, сверка с контрактом | [`output/capabilities.py`](../../src/todoc/output/capabilities.py) |
| Saved plans / PTC | `--save-plan`, `plan apply --plan-file`, `--expected-digest`, `--idempotency-key` | [`output/saved_plan.py`](../../src/todoc/output/saved_plan.py) |
| Folder config | самоописание папок (`.config.json`), `docs suggest`, буст поиска | [`application/folder_config.py`](../../src/todoc/application/folder_config.py) |
| Folderize | документ/запись → одноимённая папка-домен с `.config.json` и откатом | [`application/folderize.py`](../../src/todoc/application/folderize.py) |
| Tags | каталог тегов, `tags list/set`, зеркала документов | [`application/tags.py`](../../src/todoc/application/tags.py) |
| Portfolio / bind | обзор планов и идей, привязка идей к планам волн | [`application/portfolio.py`](../../src/todoc/application/portfolio.py) |
| Action log / trace | операционный JSONL-лог вне данных, ротация, `trace tail/stats/clear` | [`application/action_log.py`](../../src/todoc/application/action_log.py) |
| Session mining | разбор сессий агентов (detectors, metrics, draft, drivers) | [`../../packages/session-mining/`](../../packages/session-mining) |
| Guidance i18n | каталог подсказок (`ru.json`), режимы `compact|guided|on_error` | [`../../src/todoc/data/guidance`](../../src/todoc/data/guidance) |

---

## CLI: карта поверхности

38 команд/групп верхнего уровня, 108 листовых команд. Единичные: `init`, `check-config`, `check`,
`scan`, `validate`, `sync`, `stale`, `log`, `show`, `diff`, `blame`, `timeline`, `revert`, `tag`,
`context`, `explain-path`, `fix`, `doctor`, `status`, `folderize`, `tree`. Группы: `index`, `skills`,
`history`, `change`, `ignore`, `docs`, `records`, `interop`, `relations`, `types`, `state`, `project`,
`queues`, `flows`, `trace`, `plan`, `tags`.

Полный справочник флагов и примеров — [cli.md](cli.md); контракт вывода и коды выхода —
[03-cli-reference.md](03-cli-reference.md); полное дерево — [Приложение E](#приложение-e-полное-дерево-cli).

---

## Пакеты и вспомогательные подсистемы

| Пакет / каталог | Назначение |
|---|---|
| [`../../packages/skill-manager/`](../../packages/skill-manager/README.md) | движок Agent Skills (scan, tree, install, attach, lint, evals, targets), отдельный CLI |
| [`../../packages/session-mining/`](../../packages/session-mining) | разбор сессий агентов (detectors, metrics, draft, drivers); контракт — [`../../session-mining/CONTRACT.md`](../../session-mining/CONTRACT.md) |
| [`../../tools/`](../../tools) | bootstrap-обёртка `todoc`, `linkcheck`, `render_cli_reference`, `refresh_demo_state`, `bug_acceptance` |
| [`../../tests/`](../../tests) | тестовые наборы и гейты качества |
| [`../../references/`](../../references) | справочники по подсистемам (типы, связи, форматы, безопасное чтение/запись) |
| [`../../demo/`](../../demo/HOME.md) | живой проверяемый DATA_ROOT |

## Демо-датасет

`demo/` — полноценный DATA_ROOT, который проверяется тем же CLI: жизненный цикл
`idea → plan → state`, баг-репорты, записи, изменения, скилы, флоу, интероп-экспорты.
Реестр типов сверяется командой `todoc types list --root demo` (27 `dir_type`, 34 `doc_type`,
26 `entity_type`, 18 `relation_type`). Подробности — [13-demo-dataset.md](13-demo-dataset.md) и
[`../../demo/HOME.md`](../../demo/HOME.md).

## Индекс подразделов `state/`

| Файл | Аспект |
|---|---|
| [01-overview.md](01-overview.md) | Продукт, границы, статус |
| [02-cli-architecture.md](02-cli-architecture.md) | Слои, модули, поток данных |
| [03-cli-reference.md](03-cli-reference.md) | Контракт CLI, фильтры, конверт |
| [cli.md](cli.md) | Полный справочник CLI |
| [04-config-and-types.md](04-config-and-types.md) | `dataset.json`, правила, типы |
| [05-formats.md](05-formats.md) | Адаптеры Markdown/JSON/CSV |
| [06-validation-and-diagnostics.md](06-validation-and-diagnostics.md) | Диагностики и фиксы |
| [07-search-and-read.md](07-search-and-read.md) | Поиск, ранжирование, бюджет |
| [08-records-and-relations.md](08-records-and-relations.md) | Записи и связи |
| [09-storage-and-index.md](09-storage-and-index.md) | Индекс, кэш, история |
| [10-testing-and-quality.md](10-testing-and-quality.md) | Тесты и покрытие |
| [11-known-issues.md](11-known-issues.md) | Известные дефекты |
| [12-agent-operations.md](12-agent-operations.md) | Работа агента |
| [13-demo-dataset.md](13-demo-dataset.md) | Состав демо |
| [14-glossary.md](14-glossary.md) | Термины |
| [15-benchmark.md](15-benchmark.md) | Бенчмарк качества |
| [16-leftovers-report.md](16-leftovers-report.md) | Открытые остатки |
| [17-skills-and-vault.md](17-skills-and-vault.md) | Скилы и хранилище |
| [18-agent-state-and-context.md](18-agent-state-and-context.md) | Стейт и логи |
| [19-interop-exports.md](19-interop-exports.md) | Интероп-экспорты |
| [audit-implementation-2026-11-24.md](audit-implementation-2026-11-24.md) | Снимок аудита реализации |

---

# Приложения: полные каталоги

Источник истины — `.todoc/` датасета; сверяйте командой `todoc types list --root demo`.
Описатели типов: [`../../demo/.todoc/dir_types`](../../demo/.todoc/dir_types),
[`../../demo/.todoc/doc_types`](../../demo/.todoc/doc_types),
[`../../demo/.todoc/entity_types`](../../demo/.todoc/entity_types),
[`../../demo/.todoc/relation_types`](../../demo/.todoc/relation_types).
Стартовый промпт любого типа: `todoc types prompt <тип> --op create --root demo`.

Типы работают в связке: **`dir_type`** помечает папку, **`doc_type`** описывает Markdown-документ
внутри неё, **`entity_type`** — JSON-запись, **`relation_type`** — типизированное ребро между
записями. Резолвер наследует `dir_type` от ближайшего типизированного предка, `doc_type` вычисляет
по правилам пути (`document-rules.json`) и явному front matter, а записи и связи индексируются
отдельно (`records list`, `relations graph`).

## Приложение A. Типы папок (`dir_type`, 27)

`dir_type` задаёт семантику каталога: какие правила и дефолтные типы документов применяются к файлам
внутри, как папка выглядит в `docs tree`/`todoc tree` и как её фильтруют (`--dir-type`). Тип папки
выводится правилом (`directory-rules.json`) или берётся из `.config.json`; `explain-path` показывает источник.

**Жизненный цикл знания (`idea → plan → state`)**

| `dir_type` | Зачем и как работает |
|---|---|
| `idea` | Сырые предложения, ещё не ставшие планом. Документы `doc_type: idea` со статусами `captured→planned→…→done`. Вход триады. |
| `plan` | Планы изменений (`doc_type: plan`, `implementation_plan`, `roadmap`) и вложенные задачи/ресурсы плана (`plan/<slug>/tasks/`). Исполняемая единица работы. |
| `state`* | Актуальная картина AS-IS (`doc_type: state_doc`): только реализованное, сверяется с кодом. Выход триады. Зарезервирован в `RESERVED_DIR_TYPES`. |
| `inbox` | Неотсортированные входящие материалы до разбора. |
| `notes` | Рабочие заметки со свободными связями (`doc_type: note`). |

**Нормативный и справочный слой**

| `dir_type` | Зачем и как работает |
|---|---|
| `constitution` | Нормативная конституция (`doc_type: constitution`): миссия, принципы MUST, сценарии. Источник правил для планов. |
| `specs` | Capability-спеки в нотации OpenSpec (`doc_type: spec_doc`): SHALL-требования и WHEN/THEN-сценарии. |
| `architecture` | Архитектурные описания подсистем (`doc_type: architecture_doc`). |
| `references` | Справочники по подсистемам (`doc_type: reference`) — краткие конспекты для агентов. |
| `guides` | Инструктажи и гайды (`doc_type: guide`) для людей и агентов. |
| `glossary` | Глоссарий терминов (`doc_type: glossary_entry` + записи `term`). |
| `research` | Исследования и срезы (`doc_type: research_note`, `research_report`). |

**Эксплуатация, качество и анализ**

| `dir_type` | Зачем и как работает |
|---|---|
| `bugs` | Баг-репорты (`doc_type: bug_report`): один файл = один баг, статус/критичность во front matter, репорты не удаляются. Фильтр — `docs list --doc-type bug_report`. |
| `ops` | Эксплуатация (`doc_type: runbook`, `postmortem`): процедуры под алерты и блеймлесс-разборы инцидентов. |
| `reports` | Человекочитаемые отчёты (`doc_type: task_report`, `release_note`). |
| `competitors` | Карточки конкурентов/Skill (`doc_type: competitor_card` + записи `competitor`); сводный `competitive_analysis`. |
| `flows` | Флоу-документы (`doc_type: flow_doc`, `agentflow_doc`): state machine и витрины бизнес-/агентских флоу. |
| `contracts` | API-контракты и карты эндпоинтов (`doc_type: api_contract`) поверх спецификаций в репо сервисов. |

**Данные, изменения и записи**

| `dir_type` | Зачем и как работает |
|---|---|
| `records` | Типизированные JSON-записи (`entity_type` — `flow`, `rule`, `term`, `decision`, `metric`, `agent_flow` и т.д.). Читаются через `records …`, а не как обычные документы. |
| `changes` | Папки жизненного цикла изменений: `change.json`, `proposal.md`, `tasks.md`, `deltas/`. Управляет `todoc change`. |
| `tasks` | Снимки task-записей по проектам/трекеру (`entity_type: task`, `task_snapshot`). |
| `attachments` | Вложенные данные (CSV-инвентаризация и прочие файлы). |

**Скилы, проекты и архив**

| `dir_type` | Зачем и как работает |
|---|---|
| `skill` | Agent Skill: точка входа и `references/` (`doc_type: skill`, `agent_skill`). Читается через `skills …`. |
| `harness` | Обвязка проекта/агента (конфиг, вспомогательные ресурсы). |
| `projects` | Контейнер проектов: подпапки `projects/<slug>/` — проекты. Включает проектную раскладку. |
| `project` | Один проект `projects/<slug>/` с паспортом `.config.json`, своими `ideas/`, `plan/`, `tasks/`. Влияет на окно чтения. |
| `archive`* | Холодный архив отработанных/исторических материалов; скрыт по умолчанию при `--scope active`. Зарезервирован. |

\* `archive` и `state` — зарезервированы (`RESERVED_DIR_TYPES`); `state`/`archive` имеют жёсткие правила пути.

## Приложение B. Типы документов (`doc_type`, 34)

`doc_type` — это Markdown- (или CSV/JSON-) документ с обязательными секциями, статусами и шаблоном.
Тип вычисляется по правилам пути и/или явному полю `doc_type` во front matter (`rule_source: front-matter`).
Каждый тип даёт стартовый промпт (`todoc types prompt <тип> --op create`), шаблон и правило валидации
секций. Форматы: **markdown** (по умолчанию), **csv** (`inventory`), **json** (`record`).

**Жизненный цикл знания**

| `doc_type` | Зачем / как | Секций · статусы |
|---|---|---|
| `idea` | Предложение до плана: суть, проблема, принципы, предложение. Статусы двигает `docs status`. | 3 · captured, planned, in_progress, done, rejected, superseded |
| `plan` | Исполняемый агентом план: задачи по 2–5 минут, DoD, риски, resume-безопасный прогресс. Ядро флоу разработки. | 8 · active, in_progress, done, superseded |
| `implementation_plan` | Пошаговый план реализации более общего масштаба. | 5 |
| `roadmap` | Дорожная карта волн: двухслойные карточки волн (простыми словами + техпаспорт). Детали волны — `plan`. | 6 · active, in_progress, done, superseded |
| `after_plan` | Пост-MVP план направления (`*.after.md`), отложенный на потом. | 2 · deferred, active, in_progress, done, superseded |
| `state_doc` | Срез AS-IS (триада `idea→plan→state`). | 0 · active, deprecated, superseded |
| `note` | Свободная заметка. | 0 |

**Норматив и спецификации**

| `doc_type` | Зачем / как | Секций |
|---|---|---|
| `constitution` | Конституция: миссия, принципы MUST, сценарии. Базис для планов. | 5 |
| `spec_doc` | OpenSpec capability-спека: SHALL-требования, WHEN/THEN-сценарии. | 3 |
| `adr` | Architecture Decision Record — запись архитектурного решения. | 0 |
| `architecture_doc` | Архитектурное описание подсистемы. | 1 |

**Справочный слой**

| `doc_type` | Зачем / как | Секций |
|---|---|---|
| `reference` | Справочник по одной подсистеме. | 0 |
| `guide` | Гайд с постулатами и чек-листом для агентов. | 0 |
| `glossary_entry` | Статья глоссария по термину (витрина записи `term`). | 1 |
| `moc` | Map of Content — навигационная страница-оглавление (например `demo/HOME.md`). | 5 |
| `research_note` | Рабочая исследовательская заметка. | 0 |
| `research_report` | Итоговый отчёт/срез исследования. | 0 |
| `demo_readme` | README демо-датасета: что это и как проверить. | 4 |

**Процессы: флоу и агентские витрины**

| `doc_type` | Зачем / как | Секций |
|---|---|---|
| `flow_doc` | Эталон бизнес-флоу: state machine + таблица решений (истина) + flowchart + lineage. Витрина, истина — записи `flow`/`rule`. | 4 |
| `agentflow_doc` | Витрина агентного флоу; собирается `docs flow render --write`, истина — запись `agent_flow` из `derived_from`. | 2 |
| `skill` | SKILL.md — точка входа Agent Skill, привязанная к контракту движка. | 5 |
| `agent_skill` | SKILL.md по открытому стандарту Agent Skills; `required_sections` намеренно нет — чужой скил не обязан иметь секции движка. | 0 |
| `export` | Derived-артефакт `interop export` (DMN/ASL/Rasa); истина — источники из `derived_from`, правки затираются. | 0 |

**Качество, эксплуатация и анализ**

| `doc_type` | Зачем / как | Секций |
|---|---|---|
| `bug_report` | Воспроизводимый баг-репорт: шаги, ожидание/факт, доказательства, `agent_impact`. Один файл = один баг. | 7 |
| `audit_report` | Отчёт аудита реализации: вердикт, P0/P1/P2, что сохранить. | 5 |
| `runbook` | Процедура под алерт для дежурного: симптом→митигация→эскалация, поле свежести. | 7 |
| `postmortem` | Блеймлесс-разбор инцидента; итог — запись `incident` + ребро `fixes` от `release`. | 6 |
| `task_report` | Отчёт по задаче из пяти секций, каждая со своим источником фактов. | 5 |
| `release_note` | Релизная сводка: версия, задачи, затронутые флоу/правила, инциденты. | 4 |
| `competitive_analysis` | Конкурентный анализ и сравнительные таблицы. | 5 |
| `competitor_card` | Карточка одного конкурента/Skill. | 5 |
| `api_contract` | Человекочитаемый API-контракт поверх OpenAPI/AsyncAPI из репо сервиса (связки, не копии). | 5 |
| `inventory` | Табличный CSV-инвентарь. | 0 (csv) |
| `record` | Типизированная JSON-запись, увиденная как документ (зеркало `records/documents/`). | 0 (json) |

`status_phases` (сравнение фаз `open/deferred/done/dropped`) задан у `plan`, `idea`, `after_plan`;
`status_basis` (обязательное основание у терминальных статусов) — у `plan`, `idea`, `after_plan`,
`roadmap`, `task`. `toggle_field` у `doc_type` нет (только у `entity_type: agent_flow`).

## Приложение C. Типы сущностей (`entity_type`, 26)

`entity_type` — JSON-запись с фиксированной схемой (`schema.json`), `path_template` (папка по
умолчанию) и представлениями (`views: summary|full`). Читается/пишется через `records …`, может
иметь семантического владельца (например `work_queue` правится только `queues`). Пути записей —
в `demo/records/<домен>/<slug>.json`; задачи лежат в `tasks/`.

**Процессные и доменные модели**

| `entity_type` | Зачем / как | Путь по умолчанию |
|---|---|---|
| `flow` | Бизнес-флоу: актор, состояния, исходы. Витрина — `flow_doc`, истина — записи `flow`/`rule`. | `records/flows/` |
| `rule` | Бизнес-правило `{given/when/then}` с примерами-тестами; версии append-only (`supersedes`). | `records/rules/` |
| `domain_event` | Факт домена в прошедшем времени (`OrderPlaced`): producer, payload, consumers. | `records/events/` |
| `bounded_context` | Граница DDD-модели + ubiquitous language; события/эндпоинты входят `belongs_to`. | `records/contexts/` |
| `api_endpoint` | Операция API: method+path, auth, ошибки; истина — spec в репо (`spec_url`). | `records/endpoints/` |
| `slo` | Целевой уровень сервиса: SLI, цель, окно; связывает обязательство с документацией. | `records/slos/` |
| `dependency` | Внешняя система/очередь, от которой зависим; вход в runbook и анализ отказов. | `records/dependencies/` |
| `agent_flow` | Исполняемый маршрут агента: узлы-шаги, рёбра, `auto|ask-user`; проходится `flows step`. `toggle_field: enabled`. | `records/agent_flows/` |

**Управление изменениями и задачами**

| `entity_type` | Зачем / как | Путь по умолчанию |
|---|---|---|
| `change` | Движок жизненного цикла изменения + опциональная OpenSpec-дельта (`requirements_delta`). | `changes/<slug>/change.json` |
| `task` | Задача: минимум — заголовок; опционально снимок Jira и статусы этапов. | `tasks/` |
| `task_snapshot` | Снимок задачи Jira; живая истина в трекере, `origin.task` — поле, не ребро. | `records/tasks/` |
| `release` | Релиз: версия, дата, сводка; связывается `affects`/`fixes` с флоу, правилами, инцидентами. | `records/releases/` |
| `incident` | Разрешённый баг: симптом, причина, урок (блеймлесс); разбор — отдельный `postmortem`. | `records/incidents/` |

**Знание и решения**

| `entity_type` | Зачем / как | Путь по умолчанию |
|---|---|---|
| `document` | Метаданные файла датасета (источник `source_path`, `doc_type`) — зеркало документа в записях. | `records/documents/` |
| `term` | Термин глоссария: определение, алиасы, витрина `glossary_entry` (`source_path`). | `records/terms/` |
| `decision` | Зафиксированное решение по продукту/реализации: `decision` + `rationale`. | `records/decisions/` |
| `guide` | Гайд для агентов: аудитория, постулаты, чек-лист. | `records/guides/` |
| `competitor` | Конкурентный продукт/Skill со срезом возможностей. | `records/competitors/` |
| `metric` | Измеримый показатель с единицей измерения (демо агрегации `records aggregate`). | `records/metrics/` |

**Заготовки без схемы** (`link`, `note`, `person`, `plan`, `product`, `research`, `workout`) —
объявлены, но `path_template`/полей нет; используются как расширяемые/демонстрационные типы.

`work_queue` — тип живой очереди, приходит пакетом `todoc queues types install` (в демо не установлен);
коллекция читается `queues …`, а generic-правка запрещена (`queue.semantic_write_required`).

## Приложение D. Типы связей (`relation_type`, 18)

Связь хранит `type_id` и `target` в массиве `relations` записи; валидатор проверяет известность типа
и разрешимость цели (`relation.dangling_target`). `endpoints` ограничивает допустимые типы
источника и цели (`*` — любой). Граф и дерево — `relations graph|tree`, поиск — `relations search`,
точечное восстановление — `records undo-relation`.

**Доменно-модельные связи**

| `relation_type` | Что означает и направление |
|---|---|
| `belongs_to` | `rule`/`domain_event` → `flow`/`bounded_context`: правило/событие принадлежит контексту. |
| `depends_on` | `flow`/`api_endpoint`/`bounded_context`/`release` → `dependency`: зависимость от внешней системы. |
| `uses_term` | `flow`/`rule`/`incident`/`release`/`change`/`api_endpoint`/`domain_event` → `term`: использование термина глоссария. |
| `part_of` | `term` → `term`: термин входит в более общий термин. |

**Изменения, релизы и задачи**

| `relation_type` | Что означает и направление |
|---|---|
| `affects` | `change`/`task_snapshot`/`release` → `flow`/`rule`: затрагивает процесс/правило. |
| `fixes` | `release` → `incident`: релиз исправляет инцидент. |
| `blocked_by` | `change` → `change`: изменение заблокировано другим (пишет `change open --blocked-by`). |
| `implements` | `task`/документ → план/идея/спека: реализация (машино-ребро). |
| `subtask_of` | `task` → `task`: дочерняя задача в составе родительской. |
| `supersedes` | документ/запись → предыдущая версия: замена (append-only). |

**Документные и вспомогательные связи**

| `relation_type` | Что означает и направление |
|---|---|
| `derived_from` | производный артефакт → источник (витрины, экспорты); основа `todoc stale`. |
| `references` | документ → документ-источник (`*`→`*`). |
| `describes` | документ описывает подсистему/аспект (`*`→`*`). |
| `documents` | запись документирует целевой документ/решение (`*`→`*`). |
| `analyzes` | документ анализирует конкурента/снимок (`*`→`*`). |
| `contradicts` | утверждения противоречат друг другу (generic). |
| `supports` | подтверждающая связь (generic). |
| `performed_by` | кто/что выполняет действие (generic). |

Плюс неявные рёбра `relations search`: типизированные связи, `mention` (упоминания в Markdown),
`related` (front matter), `covers` (поле плана, покрытие идей).

## Приложение E. Полное дерево CLI

```
init
check-config
check
scan
validate
index/            status · rebuild
skills/           tree · read · attach · import
sync
stale
log
show
diff
blame
timeline
revert
tag
history/          gc · adopt · export
change/           list · open · show · validate · verify · apply · archive · revert
context
ignore/           check
explain-path
docs/             new · list · search · read · suggest · links · tree
                  flow/ render · walk
                  status · edit · move
records/          edit · create · undo-relation · list · status · query · aggregate · read
interop/          export
relations/        graph · search · tree
types/            create · list · metadata · show · prompt · guide
fix
doctor
status
state/            set · get · list · unset
project/          list · show · init · migrate-flat · use · add · remove · focus
queues/           types/ install
                  steps/ list · read · status · retry · decide · report
                  list · read · status · next · create · edit · history · validate
flows/            types/ install
                  tree · step · clone
trace/            tail · stats · clear
folderize
tree
plan/             apply · portfolio · bind
tags/             list · set
```

## Приложение F. Каталоги `src/todoc/`

| Каталог | Содержимое |
|---|---|
| [`domain/`](../../src/todoc/domain) | `models.py` (dataclass-контракты), `projects.py` (раскладка проектов) |
| [`typing_system/`](../../src/todoc/typing_system) | `descriptors.py`, `resolver.py`, `document_metadata.py`, `prompts.py` |
| [`ports/`](../../src/todoc/ports) | `history.py` (Protocol `HistoryBackend`) |
| [`adapters/filesystem/`](../../src/todoc/adapters/filesystem) | `scanner.py`, `ignore.py` (`.todocignore`), `locks.py` |
| [`adapters/formats/`](../../src/todoc/adapters/formats) | `markdown.py`, `jsonfmt.py`, `csvfmt.py`, `metadata.py` |
| [`adapters/history/`](../../src/todoc/adapters/history) | `journal.py`, `objects.py`, `store.py`, `backends.py` |
| [`application/`](../../src/todoc/application) | 49 модулей бизнес-логики (домены 3–15) |
| [`output/`](../../src/todoc/output) | `envelope.py`, `views.py`, `guidance.py`, `capabilities.py`, `filter_options.py`, `saved_plan.py` |
| [`sdk/`](../../src/todoc/sdk) | `session.py`, `types.py` (Python Agent API) |
| [`testing/`](../../src/todoc/testing) | `fakes.py` (in-memory порты) |
| [`data/`](../../src/todoc/data) | `guidance/`, `agent_flow/`, `queue/`, `agent-skill/`, `metadata/`, `output/` |

---

[Обзор](01-overview.md) · [Архитектура](02-cli-architecture.md) · [CLI](03-cli-reference.md) ·
[Типы](04-config-and-types.md) · [Данные](08-records-and-relations.md) · [Скилы](17-skills-and-vault.md)