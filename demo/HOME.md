---
id: doc:home
title: "HOME: карта содержимого демо-датасета"
doc_type: moc
lang: ru
created: 2026-11-26
updated: 2026-12-07
tags: [moc, содержимого, датасета]
---

# HOME: карта содержимого

Демо-датасет `todoc`: та же документация проекта, разложенная по типам папок и документов,
с записями, отношениями и схемами. Всё проверяется самим `todoc`.
У каждого документа во front matter есть `created`/`updated`/`tags` (папка + тип + тематические),
а `docs search --tag <тег>` фильтрует выдачу по тегу.

## Раскладка датасета: плоская и `projects/<slug>`

`demo/` — **плоский** датасет (`legacy_flat`): разделы лежат прямо в корне, выдача команд без
скоупа. Тот же движок поддерживает раскладку **`projects/<slug>/`**: каждый файл принадлежит
проекту, `projects/core/` — разделяемый проект (только `harness/`, `guides/`, `glossary/`,
`constitution/`; виден всем проектам на чтение), прикладная работа — в своих проектах
(`projects/todoc/`, `projects/billing/`, …). Окно задаёт `todoc project show|use|add|remove|focus`,
списки группируются в `result.groups` (фокус → активные → `core`), новые записи получают префикс
проекта (`note:billing-0001`). Плоский датасет переносится одной транзакцией:
`todoc project migrate-flat --into <slug> [--extract-core]` → превью → `--apply --if-hash <plan_hash>`.
Правила для агента — в [контракте CLI](notes/agent-contract.md), реализация —
[план мульти-проектного пространства](plan/multi-project-workspace.md).

Счётчики `demo/` (`todoc types list`, `docs list`, `records list`): 566 документов, 235 записей;
типы — 27 `dir_type`, 34 `doc_type`, 26 `entity_type`, 18 `relation_type`
(сверка от 2026-12-07 после аудита CLI, включая BUG-086…BUG-102; прецедент дрейфа — BUG-003).

## Нормативный слой

- [Конституция](plan/constitution.md) — что строить.
- [План реализации](plan/implementation-plan.md) — как строить.
- [Конкурентный анализ](plan/competitive-analysis.md) — ландшафт и C01–C60.
- [Аудит реализации](plan/audit-implementation.md) — что найдено в коде MVP.

### Планы и выпуски

- [Документирование софта: типовой профиль](plan/документирование-софта--типовой-профиль---типы--стартовые-промпты--скилы.md) — **исполнена волна 1** (задачи 1–7: dir_types flows/reports/specs/changes, entity flow/rule/incident/release/task-snapshot/change, doc_types flow-doc/spec-doc/task-report/release-note + промпты, relation belongs_to/affects/fixes/blocked_by, пилот «оформление заказа», 5 скилов документирования) **и волна 2** (задачи 8–10: api-endpoint/domain-event/bounded-context/slo/dependency + depends_on, api-contract/runbook/postmortem + contracts/ops, событийный срез пилота). Он же gate задач 6/8 [entity-catalog](plan/entity-catalog-implementation.md) — gate закрыт (З6/З8 исполнены). fm **done** (закрыт по явной фразе пользователя, 2026-11-26).
- [Конфиг папок](plan/folder-config-implementation.md) — **исполнен** (38/38): `folder.*`, `folder_meta`, `docs suggest`, буст search. fm **done** (закрыт по явной фразе пользователя, 2026-11-26).
- [Агентский стейт](plan/агентский-стейт--state-json-в-движке--v1---текущий-проект.md) — **исполнен** (20/20): `todoc state set/get/list/unset`, файл вне данных. fm **done** (закрыт по явной фразе пользователя, 2026-11-26).
- [Скилы взаимодействия](plan/скилы-взаимодействия--захват--план--исполнение--переходы--жизненный-цикл.md) — **исполнен** (35/35; **done**): `docs status`/`records status`, allowed_statuses + enum task, 4 скила жизненного цикла в `skills/process/`, relations `implements`/`subtask_of`, сквозной сценарий «идея → план → задачи» на реальном пункте backlog (интероп-экспорты).
- [Entity-catalog: справочник сущностей](plan/entity-catalog-implementation.md) — **исполнен полностью** (43/43; **done**): фрагменты ссылок, mention-индекс, relations tree, undo-relation, тип `term` + 10 терминов, source_anchor, tree пилотного флоу + uses_term, flow render/walk, DoD закрыт.
- [Теги документов как aliases поиска](plan/теги-документов-как-aliases-поиска--tags-updated-related-в-front-matter.md) — **исполнен** (задачи 1–5; fm **done**, закрыт по явной команде пользователя, 2026-11-28): created/updated/tags/related во front matter, веса поиска, `docs search --tag`; пост-аудит восстановил теги у 60 md и унифицировал промпты CRUD.
- [Хранилище-движок скилов: skills tree, валидация, мьют, импорт, диспетчер](plan/skills-vault-implementation.md) — vault по стандарту Agent Skills (11 демо-скилов), `todoc skills tree/read`, коды `skills.*`, мьют `!`, офлайн-импорт + диспетчер-скил `todoc` (`skills attach`) — одна точка входа для любого агента; закрывает открытые вопросы идеи [skills-engine](ideas/skills-engine.md). **Исполнен 25.11.2026** (7 задач; проба пакета obra/superpowers: 15/15 одной командой). fm **done** (закрыт по явной фразе пользователя, 2026-11-26).
- [Интероп-экспорты: DMN, ASL, Rasa](plan/interop-exports-dmn-asl-rasa.md) — **исполнен** (Задачи 1–2, DoD 3/3; **done**): конвертеры `interop export` реализованы, витрины демо экспортированы в `exports/` (ASL-машина флоу, 3 DMN-таблицы, Rasa-глоссарий на 10 интентов); 2 задачи-записи open (пересмотр форматов, CLI-конвертеры из других витрин).
- [Превращение документа или записи в папку-домен `todoc folderize`](plan/folderize-implementation.md) — **исполнен и закрыт** (`status: done`, 6/6 задач, PR #149–#154; явное подтверждение пользователя 2026-12-02; аудит 2026-12-02: 1 BLOCKER и 6 WARNING исправлены в плане): одна команда разворачивает идею, план или задачу в одноимённую папку с `.config.json`, сохраняя ссылки и тип, с предпросмотром и откатом; плюс `records list/query --within`. Покрывает идею [folderize](ideas/entity-to-folder.md).
- [Дерево по типам `todoc tree`: схлопывание промежуточных папок и цепочка предков](plan/typed-tree-implementation.md) — **исполнен и закрыт** (`status: done`, 3/3 задач, PR #155–#157; явное подтверждение пользователя 2026-12-02; аудит идеи 2026-12-02: описание проблемы частично устарело, `docs tree` уже умеет `--within`/`--dir-type`/теги): типизированная проекция дерева с `skipped_dirs`, записями, `--lineage-for` и текстовым деревом.
- [Поиск связанных документов одной командой `todoc relations search`](plan/related-search-implementation.md) — **исполнен и закрыт** (`status: done`, 3/3 задач, PR #158–#160; явное подтверждение пользователя 2026-12-02; аудит идеи 2026-12-02: связь «идея ↔ план» идёт в основном через `covers`, упоминания хранятся по путям, `relations graph --from doc:<id>` даёт пусто): набор документов или записей и все связанные сущности за один вызов, с подробностью и глубиной.
- [Агентные флоу `agent_flow`: тип, пошаговый раннер `todoc flows` и скил `flow-runner`](plan/agent-flows-implementation.md) — **исполнен и закрыт** (`status: done`, 4/4 задач, PR #161–#165; явное подтверждение пользователя 2026-12-02; аудит идеи 2026-12-02: `flow` — тип только демо без проверки графа, очереди знают ссылку `agent_flow`, но всегда отвечают «не поддерживается», витрину уже рисует `docs flow render`): тип в пакете движка, проверка графа, `flows tree|step|clone`, квиз из рёбер, курсор в стейте, привязка к типам, скил `flow-runner` и два пилота.
- [Пакет скилов волнового планирования без переделок (`BMAD v6/v7` + `GSD` + `Spec Kit` + `OpenSpec`) и CLI-механика волн](plan/bmad-wave-planning-skills.md) — **исполнен и закрыт** (`status: done`, 9/9 задач; явное подтверждение пользователя 2026-12-02): `doc_type: roadmap`, CLI-команды `todoc stale anchor/reanchor`, `todoc plan portfolio/bind`, секционный `docs edit` и 6 скилов `process/bmad/*` (идея → каркас → дорожная карта → план волны → ревью → приёмка) со связкой из `todoc-plan`. Известный остаток: профиль `en` каталога подсказок (идея `cli-guidance-profiles-en`); образцы `worked-example.md` есть у всех шести скилов (у `bmad-architecture-spine` и `bmad-adversarial-review` добавлены 2026-12-03).
- [Закрытие открытого бэклога багов: волны 0–4](plan/open-bug-backlog-closure.md) — **выполнен** (`status: done`, закрыт сверкой 2026-12-01): 75 репортов `fixed`, 1 `duplicate`; открытыми вне плана остаются Windows-блок BUG-023/028/030–034 и решения DESIGN-Q01/Q02.
- [Транзакционный перенос документов `todoc docs move`](plan/docs-move-implementation.md) — **исполнен и закрыт** (`status: done`, 10/10 задач; явное подтверждение пользователя 2026-11-28). Безопасные edit-spans, полный read-set, overlay, история удаления, CAS-revert; границы v1 и матрица всех 25 идей/14 планов — внутри. BUG-070–074 исправлены, проверены и закрыты (`fixed`). Пакетная миграция проектов требует отдельного gate.
- [Живая очередь работ: формат, попытки, привязки, скил и CLI](plan/agent-flow-queue-implementation.md) — **исполнен и закрыт** (`status: done`, 12/12 задач; явное подтверждение пользователя 2026-11-29, слит PR #119): пакет `work_queue`, переходы и error policy, привязки, CAS/replay/recovery, CLI `todoc queues` (15 команд) с защитой от generic-записи, скил `process/queue-builder`, сквозные тесты жизненного цикла, документация и финальный аудит (все тесты матрицы и BUG-075–079 есть и проходят, покрытие 100%). Error policy: ветка исправления/вопрос/явный retry; успешные шаги повторяются добавлением новых. Очередь не требует agent_flow; task_ref только read-through, mandatory unverified conformance блокирует done.
- [Границы индексации `.todocignore`, таксономия `snake_case` с папкой `state` и семантика архива `archive`](plan/todocignore-state-and-archive-taxonomy.md) — **исполнен** (Задачи 1–10, Фазы 1–3, DoD 5/5; fm **done**, закрыт по явному подтверждению пользователя, 2026-11-28): каскадный `.todocignore` (`pathspec>=1.0`, `74` вспомогательных файла скилов исключены из индекса `demo/`, `BUG-024` → `fixed`), `todoc ignore check` и `warning` на ссылки вне `skills/`, стандарт `1–2` слова `snake_case` (мягкий `warning` для старых типов, `error` для новых, `todoc types create`) + `dir_type: state` / `doc_type: state_doc` с переносом `demo/state/`, зарезервированный `dir_type: archive` с дефолтным скрытием архива `--scope active` в `docs` и `records` и OR-фильтром `--dir-type`.
- [Настраиваемое логирование действий и вызовов CLI вне данных: `action_log` и `todoc trace`](plan/action-logging-implementation.md) — **исполнен** (Задачи 1–6, DoD 8/8; fm **done**, закрыт по команде пользователя, 2026-11-28): уровни `off/error/warning/notice/all` (дефолт `notice` в `main()`), корреляция `TODOC_SESSION_ID`/`--session-id`, JSONL с ротацией в `~/.local/state/todoc/logs/` (`fail-open`) и CLI-группа `todoc trace tail/stats/clear`.
- [Единый CLI: выпуск и приёмка](notes/unified-cli-release.md) — метаданные, фильтры, виды вывода и порты хранения.
- [Исследование BUG‑022](plan/metadata-overview-and-harness-efficiency.md) — исторический материал со статусом superseded. [Результаты приёмки](notes/unified-cli-release.md).
- [Прямое редактирование файлов, команда финализации `todoc sync` и отказ от обязательного `docs edit` в правилах и промптах](plan/direct-edit-and-sync.md) — **исполнен** (Задачи 1–5, DoD 7/7; fm **done**, закрыт по явному подтверждению пользователя, 2026-11-26): ядро `sync_files` и команда `todoc sync`, защита автособираемых витрин (`"generated": true` + `guidance` `P15`), скрытие `.todoc/history/` из Git (`BUG-012` → `fixed`) и перевод всех правил, скилов и 56 типов на прямую правку + `todoc sync`.

### Хранилище скилов (`skills/`)

39 скилов / 3 раздела (coding, docs, process) / 1 мьют (`!legacy-deploy`) —
открытый стандарт Agent Skills: 18 каноничных демо-скилов (в т.ч. жизненный цикл
`todoc-capture` / `todoc-plan` / `todoc-execute` / `todoc-transitions` / `todoc-backlog` и
[`queue-builder`](skills/process/queue-builder/SKILL.md) — составление живой очереди
работ с человеком через `todoc queues`, и [`flow-runner`](skills/process/flow-runner/SKILL.md) —
пошаговое прохождение агентного флоу через `todoc flows step`; восемь флоу
(`idea-prep`, `triz`, `brainstorm`, `deep-research`, `karpathy-wiki`, сквозной флоу разработки
`dev-lifecycle` с подфлоу `plan-audit` и `task-exec`) в `records/agent_flows/`,
витрины — в `flows/agent/` (`doc_type: agentflow_doc`); тип `idea` предлагает подготовку идеи,
штурм и сквозной флоу, `plan` — проверку свежести и выполнение задачи, `task` — выполнение задачи,
`research_report` — исследование и сборку вики) + 6 скилов волнового планирования в
`process/bmad/` (адаптация [BMAD-METHOD](https://github.com/bmad-code-org/BMAD-METHOD), MIT:
`bmad-forge-idea`, `bmad-architecture-spine`, `bmad-slice-roadmap`, `bmad-wave-plan`,
`bmad-adversarial-review`, `bmad-wave-retro`) + 15 из пакета
[obra/superpowers](https://github.com/obra/superpowers) в
`process/superpowers/` (импорт 25.11.2026 одной командой `todoc skills
import`, оставлен на постоянку). Разделы описаны файлами `.config.json`
(`Процессы` → `Документы и KB` → `Скилы кодинга` — порядок `order`), заголовки
видны в дереве. Оглавление: `todoc skills tree --root demo`;
тело: `todoc skills read --root demo --path <из дерева>`; диспетчер для
платформ: `todoc skills attach`; импорт чужих: копия папки + validate или
`todoc skills import`. Канон: [agent-contract → «Скилы»](notes/agent-contract.md).

### Баг-репорты (`bugs/`, doc_type `bug_report`)

Срез после очередей T1–T11 (2026-11-29): **496 индексируемых документов, 216 записей** (ещё 74 файла исключены `.todocignore`)
(`todoc status --root demo`); на 2026-12-07 — **566 документов, 235 записей, 101 Markdown-баг-репорт**
(`docs list --type bug_report --origin document --limit 1000`, полный результат).
Аудит плана очередей: [BUG-075–079](plan/agent-flow-queue-implementation.md#7-риски-и-митигации) — обязательства реализации исполнены: пробы `bug_acceptance.py` дают `fixed` для всех пяти на `master`, репорты закрыты как `fixed` по подтверждению пользователя (2026-11-29).

Отчёты аудита move (v1 проверена, BUG-070–074 закрыты как fixed по подтверждению пользователя):

- [BUG-070: недоказанные координаты ссылок](bugs/bug-070-move-link-spans.md).
- [BUG-071: история удаления и безопасность отката](bugs/bug-071-move-history-transaction-contract.md).
- [BUG-072: автоматический reanchor скрывает старый дрейф](bugs/bug-072-move-provenance-reanchoring.md).
- [BUG-073: preview не связывал весь read-set](bugs/bug-073-move-review-readset.md).
- [BUG-074: неверные фикстуры и миграционный шов](bugs/bug-074-move-plan-execution-fixtures.md).

Дефекты и недочёты, найденные при эксплуатации системы, **включая фрикцию
агента**: всё, что потребовало повторных вызовов, обходных путей или перерасхода
токенов против прямого взаимодействия с файлами без CLI. Один файл = один баг;
`status`, `severity` и `agent_impact` (`none|friction|token_overrun`) во front
matter; репорты не удаляются. **Перед созданием — поиск дубликата** (`--type
bug_report` по симптому и компоненту); нашли — сослайтесь на `BUG-NNN`, не
плодите дубль (канон: `notes/agent-contract.md` → «Баг-репорты», промпт:
`todoc types prompt bug_report --op create`). Создание: `todoc docs new --apply --type
bug_report --title "BUG-NNN: суть" --dir bugs`.

Конвенция именования (2026-11-25): русский заголовок — в поле `title`
(метаданные md/json), имя файла — на английском; канон —
[Контракт CLI → «Именование документов»](notes/agent-contract.md).

Фильтрация: `todoc records query --root demo --query-file demo/.todoc/queries/bugs-agent-friction.json`
(фрикция) · `…/bugs-token-overrun.json` (перерасход токенов) ·
`docs search --type bug_report --query "agent_impact friction"` (ранжирующе).

- [BUG-001: Явный doc_type без fm-правила резолвится в unknown](bugs/bug-001--явный-doc_type-без-fm-правила-резолвится-в-unknown.md) — `major`, triaged, friction
- [BUG-002: change open создаёт файлы с doc_type note без правила](bugs/bug-002--change-open-создаёт-файлы-с-doc_type-note-без-правила---резолвится-в-unknown.md) — `major`, triaged, friction
- [BUG-003: Счётчики демо в README разошлись с фактом](bugs/bug-003--счётчики-демо-в-readme-разошлись-с-фактом.md) — `major`, triaged, friction
- [BUG-004: docs edit не умеет вставку и удаление строк](bugs/bug-004--docs-edit-не-умеет-вставку-и-удаление-строк.md) — `major`, open, friction + token_overrun
- [BUG-005: docs read --section игнорирует --budget](bugs/bug-005--docs-read---section-игнорирует---budget.md) — `minor`, open, friction + token_overrun
- [BUG-006: docs new создаёт кириллические имена файлов](bugs/bug-006--docs-new-создаёт-кириллические-имена-файлов-из-кириллического-заголовка.md) — `minor`, open, friction + token_overrun

## Пост-MVP направления (`plan/after/`)

- [MCP-адаптер](plan/after/mcp-adapter.after.md)
- [Память LLM и wiki-профиль](plan/after/memory-llm-wiki.after.md)
- [Поиск, эмбеддинги, векторы](plan/after/search-embeddings-vector.after.md)
- [Плагины форматов и импорт](plan/after/plugins-formats-import.after.md)
- [Синхронизация и экспорт](plan/after/sync-collab-export.after.md)
- [Веб-интерфейс](plan/after/web-ui.after.md)

## Исследования и срезы (`.research/`)

- [Инженерный набросок](.research/engineering-plan.md)
- [Исследование MCP и CLI](.research/mcp-cli-agents-research.md)
- [Сравнительный аудит Agent Skills](.research/comparative-audit.md)
- [Лучшие паки скилов и скриптов для мозговых штурмов и ресёрча](.research/agent-brainstorming-and-research-packs.md)
- [Python-библиотеки BM25/BM25F и двуязычного стемминга (`RU+EN`) для ранжирования выборок](.research/bm25-ranking-python-libs.md)
- [Скилы волнового синтеза идей и защиты от переделок (`BMAD Method v6.12.4/v7`, `GSD`, `Evolutionary Seams`)](.research/bmad-v6-wave-planning-skills.md)

## Идеи (`ideas/`)

- [Система документирования кодовой базы через агента](ideas/documentation-system.md) — git-дифы и Jira API → типизированные черновики todoc, очередь сбора, версии правил через `supersedes`. **Реализована** (fm done, 2026-11-26).
- [Хранилище-движок скилов на todoc](ideas/skills-engine.md) — скил как dir_type (формат Agent Skills), иерархия-дерево решений, `todoc skills tree` — оглавление с описаниями на лету, мьют через `!`-префикс. **Запланирована** (25.11.2026) → [план](plan/skills-vault-implementation.md). **Реализована** (fm done, 2026-11-26).
- [`.config.json` — самоописание папок](ideas/folder-config.md) — заголовок, описание и порядок папки для CLI-вывода; описания разделов для дерева скилов. **Реализована** (fm done, 2026-11-26).
- [Агентский стейт — state.json в движке](ideas/agent-state.md) — память рабочего состояния между сессиями вне данных; v1: только `context.current_project`. **Реализована** (fm done, 2026-11-26).

- [Интероп-экспорты: DMN, ASL, Rasa](ideas/interop-exports.md) — конвертеры flow→ASL, rule→DMN 1.3, term→Rasa NLU без новых зависимостей. **Реализована** (fm done, 2026-11-26) — [план](plan/interop-exports-dmn-asl-rasa.md) исполнен (DoD 3/3), витрины в `exports/`.
- [`.todocignore` — исключение посторонних файлов и папок по синтаксису gitignore](ideas/todocignore.md) — пакет `pathspec` (`GitIgnoreSpec`) и каскадные `.todocignore` вместо жёстких списков в коде; сквозной учёт в сканере, валидаторе, поиске, скилах, `explain-path` и `linkcheck`. **Реализована** (fm done, 2026-11-28 — [план](plan/todocignore-state-and-archive-taxonomy.md)).
- [`todoc docs move` — транзакционный перенос документа с автоправкой ссылок и связей](ideas/docs-move.md) — перенос/переименование одной командой (`--preview`/`--apply`) с пересчётом всех входящих/исходящих ссылок, wikilinks, `source_path` записей, `derived_from` и индекса. **v1 реализована, проверена и закрыта**, fm done по подтверждению пользователя (2026-11-28 — [план](plan/docs-move-implementation.md)).
- [Раздельные часы `valid_at` и `known_at` для би-темпоральных выборок](ideas/bitemporal-clocks.md) — учёт `observed_at`, разделение времени истинности (`--valid-at`) и времени знания (`--known-at`), скрытие закрытых `superseded_at` по умолчанию (`--include-superseded`). **Зафиксирована** (fm captured, 2026-11-26).
- [`todoc folderize` — преобразование любой сущности в папку-домен с `.config.json`](ideas/entity-to-folder.md) — разворачивание документа или записи в одноимённую папку на том же месте, автогенерация `.config.json`, перенос сущности в корень с автоправкой ссылок и вложенный поиск `--within` по идее/плану/задачам. **Реализована** (fm done, план [folderize-implementation](plan/folderize-implementation.md), 2026-12-02).
- [Настраиваемое логирование действий и вызовов CLI (`error` / `warning` / `notice` / `all`)](ideas/action-logging.md) — структурированный JSONL-лог вне данных (`~/.local/state/todoc/logs/`) с ротацией, корреляцией `TODOC_SESSION_ID`, метриками всех вызовов для отладки и группой `todoc trace`. **Реализована** (fm **done**, 2026-11-28 — [план](plan/action-logging-implementation.md) исполнен, DoD 8/8).
- [Стандарт именования типов (`1–2` слова `snake_case`) и тип папки `state` (`AS-IS`)](ideas/type-naming-and-state-dir.md) — жёсткий формат `^[a-z][a-z0-9]*(?:_[a-z0-9]+)?$` для всех `dir_type`/`entity_type`/`doc_type` и триада `idea → plan → state` для реальной картины мира. **Реализована** (fm done, 2026-11-28 — [план](plan/todocignore-state-and-archive-taxonomy.md)).
- [Сквозная система тегов (`todoc tags`, граф `has_tag` и фильтр `--tag-in`)](ideas/unified-tags-and-tag-graph.md) — единые теги для документов, записей и папок, двухшаговая разметка (`tags list` → `tags set`, порог `200` тегов), рёбра связей по тегам и выборки `--tag-in "x|y|z"` во всех командах. **Реализована** (fm done, 2026-12-01).
- [`todoc tree` — типизированная проекция дерева в CLI со схлопыванием промежуточных папок](ideas/typed-tree-projection.md) — выборка в директории по `--dir-type`, `--doc-type`, `--entity-type`, `--format` через `|` со сжатием папок других типов и сохранением иерархии (`--within` / `--lineage-for`). **Реализована** (fm done, план [typed-tree-implementation](plan/typed-tree-implementation.md), 2026-12-02).
- [Унифицированная команда поиска связанных сущностей (набор + подробность + глубина)](ideas/unified-related-entities-search.md) — один вызов: набор документов или записей и все связанные сущности с фильтрами типов, подробностью и глубиной; учитывает `related` и `covers`. **Реализована** (fm done, 2026-12-02; [план из 3 задач](plan/related-search-implementation.md) исполнен): команда `todoc relations search` — набор по `--from` или фильтрам, рёбра из связей записей, упоминаний, `related` и `covers`, подробность, глубина, граф или дерево.
- [Переключаемые драйверы хранения кэша поиска и истории (`SQLite + FTS5 BM25` vs `JSON`/`JSONL`)](ideas/sqlite-storage-drivers.md) — раздельные БД `index.sqlite` (инкрементальный кэш `O(Δ)`, `FTS5 bm25()` + стемминг `RU+EN`, ранжирование выборок `-q ... --sort relevance --limit 100`) и `history.sqlite` с независимым переключением контуров. **Зафиксирована** (fm captured, 2026-11-26).
- [Отключаемые правила харнеса (`doc_type: rules`, `enable`/`disable` и фильтр `--include-disabled`)](ideas/toggleable-rules.md) — замыкание триады `skills + flows + rules`: тип файла и папки `rules` с переключателем `enabled: true|false` и скрытием отключённых правил/флоу/скилов во всех CLI-выборках без спецфлага. **Зафиксирована** (fm captured, 2026-11-26).
- [Мульти-проектное рабочее пространство (`projects/*`, системный проект `core` и параллельный скоуп CLI через `state.json`)](ideas/multi-project-workspace.md) — единая структура `projects/<slug>/` с всегда доступным на чтение ядром `projects/core/`, параллельной работой над связкой проектов (`context.projects = "core|billing|auth"`), каскадным харнесом и разбором 12 архитектурных подводных камней. **Зафиксирована** (fm captured, 2026-11-26).
- [CLI-команды волнового планирования (`todoc stale anchor/reanchor`, `todoc plan portfolio` и пакетный `todoc plan bind`)](ideas/wave-planning-cli-helpers.md) — детерминированная механика якорей свежести, рентгена сирот/дублей/файловых коллизий волн, секционных правок `docs edit` и сверки `git diff → state/`. **Реализована** (fm done, план [bmad-wave-planning-skills](plan/bmad-wave-planning-skills.md) закрыт; явное подтверждение пользователя 2026-12-02).
- [Самодокументируемое поле `guidance` для моделей во всех выводах CLI и переключаемый `i18n`-каталог подсказок](ideas/cli-model-guidance-and-hint-catalog.md) — принцип Конституции `P15`: коды ситуаций в коде, рекомендации со ссылками на скилы/доки в переключаемом каталоге (`JSON` + `CSV`), минимальный шум на успехе и подробная опора при ошибках. **Реализована на русском** (fm done, 2026-12-02): английский профиль и переключение профилей вынесены в отдельную идею ниже.
- [Английский профиль подсказок CLI и переключаемые профили `guidance`](ideas/cli-guidance-profiles-en.md) — `en.json` с теми же кодами, ключ `agent.guidance_profile`, локальное дополнение `.todoc/guidance.json` (безопасность `P10`), конвертер `CSV ↔ JSON` и тест неизменности кодов при смене профиля. **Идея** (fm captured, 2026-12-02).
- [Самодокументируемый CLI: единые виды вывода и фильтры](ideas/unified-cli-output.md) — единые виды `flat/tree/graph`, предсказуемые умолчания и подсказки в ответе CLI.
- [Тип папки `archive` и семантика поиска по архиву в CLI](ideas/archive-dir-type.md) — зарезервированный `dir_type: archive`, правило `**/archive` и query-атрибуты `--dir-type`/`--scope` вместо `--within` для отделения актуального знания от истории. **Реализована** (fm done, 2026-11-28 — [план](plan/todocignore-state-and-archive-taxonomy.md)).
- [Прямое редактирование файлов без дорогого `docs edit`, короткая команда финализации `todoc sync --apply <path>` и замена правил/промптов](ideas/direct-edit-and-git-sync.md) — отказ от принудительного построчного `docs edit --patch-file` во всех правилах/скилах/`prompts/edit.md` (`56` типов) в пользу прямой правки и одной короткой команды `todoc sync --apply <path>` (`updated:`, `history`, `parse_cache`, защита витрин + `guidance` `P15`, исключение `.todoc/history/` из Git). **Реализована** (Этап 1, fm **done**, 2026-11-26 — [план](plan/direct-edit-and-sync.md) исполнен; Этап 2 `--from-git`/`auto-docs`/`auto-review` отложен).
- [Агентные флоу (`agent_flow`) — исполняемые деревья решений для агента поверх `flow`, квиз из рёбер и скил `flow-runner`](ideas/agent-flows.md) — специализированный исполняемый наследник `flow` (в любой папке по `P4`, с `enabled: bool` и `todoc flows clone`), пошаговый навигатор `todoc flows step` (`~100` токенов/шаг), стандартный квиз `ask-user` прямо из рёбер `edges` и универсальный скил `flow-runner` для любых доменов (ТРИЗ, Карпаты, ресёрч, штурм, разработка). **Реализована** (fm done, 2026-12-02; [план из 4 задач](plan/agent-flows-implementation.md) исполнен): тип `agent_flow`, `todoc flows tree|step|clone`, подсказки при чтении, ссылки очередей, скил `flow-runner`, пилоты `idea-prep` и `triz`. Доделки 2026-12-03: флоу `brainstorm`, `deep-research`, `karpathy-wiki` и тип витрины `agentflow_doc`; `dev-lifecycle` — отдельная идея.
- [Сквозной флоу разработки на базе `agent_flow` и папок-доменов `folderize` (от идеи до петли аудита полноты)](ideas/dev-lifecycle-flow.md) — модульный граф `agent_flow:dev-lifecycle` с превращением идеи и плана в изолированные папки-домены (`todoc folderize` + `--within`), двойным аудитом свежести против мира, четырёхтактным циклом задачи (`task-exec`) и обязательной обратной петлёй аудита полноты перед `done`. **Зафиксирована** (fm captured, 2026-11-27).
- [Живая флоу-очередь: маршрут конкретного выполнения со статусами этапов](ideas/agent-flow-queue.md) — изменяемые рабочие данные отдельно от методики agent_flow; граф этапов, результаты и продолжение между сессиями. **Реализована** (fm done, 2026-11-29; [план из 12 задач](plan/agent-flow-queue-implementation.md) исполнен): формат `work_queue`, переходы и error policy, CLI `todoc queues`, скил `queue-builder`, сквозные тесты и финальный аудит.
- [Независимая маркировка контекста и майнинг сессий (`#session-…#`/`#skill-…#`/`#rules-…#`)](ideas/context-marking-and-session-mining/context-marking-and-session-mining.md) — переносимое правило-указатель в рулесах харнеса + документ скила, обязательный к чтению; парсер транскриптов с драйверами Kilo/Cursor/OpenCode/Claude, древовидный `session.json`, подсчёт токенов, `feed.json` под бюджет и детекторы тупиковых шагов. **Зафиксирована** (fm captured, 2026-11-28).

## Гайды

- [CLI для агентов](guides/cli-for-agents.md)
- [Markdown knowledge base для агентов](guides/markdown-knowledge-base.md)
- [MCP для агентов](guides/mcp-for-agents.md)
- [SKILL.md](skill/SKILL.md)

## Справка (`references/`)

- [Workflow](references/workflow.md)
- [Data roots и конфиг](references/data-roots-and-config.md)
- [Типы и валидация](references/types-and-validation.md)
- [Форматы CSV/JSON/Markdown](references/formats-csv-json-markdown.md)
- [Сущности, отношения и запросы](references/entities-relations-and-queries.md)
- [Безопасное чтение/запись](references/safe-read-write.md)
- [Типовая система (сгенерировано)](references/type-system.generated.md)
- [Ingest/query/write/lint](references/ingest-query-lint.md)
- [Шаблоны страниц](references/page-templates.md)

## Состояние системы (`docs/state/` → `state/`)

- [Оглавление](state/README.md)
- [Обзор и статус MVP](state/01-overview.md)
- [Архитектура](state/02-cli-architecture.md)
- [Справочник CLI](state/03-cli-reference.md)
- [Конфигурация и типы](state/04-config-and-types.md)
- [Форматы](state/05-formats.md)
- [Валидация и диагностики](state/06-validation-and-diagnostics.md)
- [Поиск и чтение](state/07-search-and-read.md)
- [Записи и отношения](state/08-records-and-relations.md)
- [Индекс и кэш](state/09-storage-and-index.md)
- [Тесты и качество](state/10-testing-and-quality.md)
- [Известные проблемы](state/11-known-issues.md)
- [Работа агента](state/12-agent-operations.md)
- [Демо-датасет](state/13-demo-dataset.md)
- [Глоссарий](state/14-glossary.md)

## Архитектура

- [Слои и адаптеры](architecture/system-architecture.md)
- [Модель данных](architecture/data-model.md)

## Карточки конкурентов

Полный список — в папке `competitors/`; примеры: [QMD](competitors/qmd.md),
[Basic Memory](competitors/basic-memory.md), [OKF](competitors/okf.md),
[OpenKB](competitors/openkb.md), [mdkb](competitors/mdkb.md).

## Аудит CLI — 2026-12-06/07

Полный аудит справочника CLI (130 команд и атрибуты, прогоны + сверка с кодом).
Все 17 новых отчётов открыты (статус — в front matter каждого):

- [BUG-86: неполный вызов команды отдаёт дескриптор с ok:true/exit 0 (capabilities.py:281-294)](bugs/bug-086-nepolnyy-vyzov-komandy-otdaet-deskriptor-parametrov-s-ok-true-i-exit-0-vmesto-usage-oshibki.md) — `major`, open.
- [BUG-87: blame молча пуст для несуществующего пути/секции](bugs/bug-087-blame-molcha-otdaet-pustoy-rezultat-dlya-nesuschestvuyuschego-puti-ili-sekcii.md) — `minor`, open.
- [BUG-88: превью change open возвращает не резолвящийся change_id](bugs/bug-088-prevyu-change-open-vozvraschaet-change-id-kotoryy-ne-rezolvitsya-do-apply-bez-podskazki.md) — `minor`, open.
- [BUG-89: docs read --section не находит заголовки с инлайн-кодом](bugs/bug-089-docs-read-section-ne-nahodit-zagolovki-s-inlayn-kodom-po-ih-bukvalnomu-tekstu.md) — `minor`, open.
- [BUG-90: разнобой CAS у пишущих команд (+ карта CAS)](bugs/bug-090-raznoboy-cas-u-pishuschih-komand-docs-status-trebuet-plan-hash-tags-set-ozhidaet-expected-hash.md) — `minor`, open.
- [BUG-91: change open/archive материализует файлы, нарушающие схему; каскад блокирует move](bugs/bug-091-change-open-archive-materializuet-proposal-md-i-tasks-md-s-front-matter-narushayuschim-shemu-dokumenta.md) — `major`, open.
- [BUG-92: change revert пустого изменения → history.revision_unknown](bugs/bug-092-change-revert-pustogo-izmeneniya-bez-delt-padaet-history-revision-unknown-vmesto-chestnogo-otkaza.md) — `minor`, open.
- [BUG-93: sync вне git-бэкенда пишет событие с пустым before — revert невозможен](bugs/bug-093-sync-dlya-faylov-vne-git-bekenda-zapisyvaet-sobytie-modifikaciyu-s-pustym-before-revert-takih-reviziy-nevozmozhen.md) — `major`, open.
- [BUG-94: plan apply сохранённого превью применяет сразу, флага --apply нет](bugs/bug-094-plan-apply-sohranennogo-prevyu-primenyaet-izmeneniya-srazu-otdelnogo-flaga-apply-u-komandy-net.md) — `minor`, open.
- [BUG-95: сохранённый план прибит к root из argv — --root молча игнорируется](bugs/bug-095-sohranennyy-plan-pribit-k-root-iz-argv-pri-replay-na-drugom-korne-togo-zhe-dataseta-root-molcha-ignoriruetsya.md) — `minor`, open.
- [BUG-96: validate: диагностики в конверте, result — только сводка](bugs/bug-096-validate-kladet-diagnostiki-v-konvert-a-result-soderzhit-tolko-svodku-asimmetriya-s-ostalnym-cli.md) — `minor`, open.
- [BUG-97: records query --as-of — фильтр времени правды, не прошлое содержимое](bugs/bug-097-records-query-as-of-filtruet-po-vremeni-pravdy-zapisey-no-ne-vosstanavlivaet-proshloe-soderzhimoe-pravok.md) — `docs`, open.
- [BUG-98: SDK idempotency-replay: prior-итог с null generation_id/corpus_digest](bugs/bug-098-povtor-sdk-plana-s-tem-zhe-idempotency-key-vozvraschaet-rekonstruirovannyy-prior-itog-bez-generation-id-i-corpus-digest.md) — `docs`, open.
- [BUG-99: docs tree --view fallback: сигнал только info-диагностикой](bugs/bug-099-neizvestnoe-znachenie-view-v-docs-tree-otkatyvaetsya-k-obychnomu-vidu-s-ok-true-info-signal-fallback-teryaetsya-pri-ok-filtracii-konvertov.md) — `docs`, open.
- [BUG-100: revert при range_conflict: ok:true+applied:true с одним warning](bugs/bug-100-revert-staroy-revizii-otchityvaetsya-ok-true-i-applied-true-pri-range-conflict-otkat-pereshagivaet-bolee-novye-pravki-s-odnim-warning.md) — `minor`, open.
- [BUG-101: types list без --limit усекает до 100](bugs/bug-101-types-list-bez-limit-usekaet-vydachu-do-100-prodolzhenie-tolko-cherez-next-cursor-v-meta.md) — `docs`, open.
- [BUG-102: stale: result {path: null, stale: N}, детали в diagnostics](bugs/bug-102-stale-v-result-otdaet-tolko-svodku-path-null-stale-n-detali-dreyfa-zhivut-v-diagnostics-konverta.md) — `docs`, open.

Открыты также Windows/harness-репорты ранних аудитов: BUG-023, BUG-028, BUG-030–034 (проверка требует Windows-харнесса). Итого по корпусу: 101 репорт, open: 24, fixed: 76, duplicate: 1.

## Глоссарий

[DATA_ROOT](glossary/data-root.md) · [doc_type](glossary/doc-type.md) · [dir_type](glossary/dir-type.md) ·
[entity_type](glossary/entity-type.md) · [relation_type](glossary/relation-type.md) ·
[Диагностика](glossary/diagnostic.md) · [Конверт ответа](glossary/envelope.md) ·
[Поколение индекса](glossary/generation.md) · [WritePlan](glossary/write-plan.md) ·
[Зарезервированное имя](glossary/reserved-basename.md)

## Записи и данные

- Записи: `records/documents/`, `records/decisions/`, `records/guides/`, `records/competitors/`, `records/metrics/`, `records/terms/`.
- **Справочник сущностей** — 10 терминов глоссария (`term:<slug>`, витрины `glossary/*.md`,
  определение и алиасы в записи): [term:envelope](records/terms/envelope.json),
  [term:dir-type](records/terms/dir-type.json), [term:doc-type](records/terms/doc-type.json),
  [term:entity-type](records/terms/entity-type.json), [term:relation-type](records/terms/relation-type.json),
  [term:data-root](records/terms/data-root.json), [term:diagnostic](records/terms/diagnostic.json),
  [term:generation](records/terms/generation.json), [term:reserved-basename](records/terms/reserved-basename.json),
  [term:write-plan](records/terms/write-plan.json). `records read --id term:<slug>` —
  запись с `mentioned_in`; `relations tree --from term:<slug>` — витрина и `part_of`.
- CSV-инвентарь: [docs-inventory.csv](attachments/docs-inventory.csv).
- Заметки: [как читать демо](notes/how-to-read-this-demo.md), [token economy](notes/token-economy.md), [контракт CLI](notes/agent-contract.md).

## Аудит Codex — 2026-11-28

Новые отчёты комплексного аудита; статус каждого — в его front matter.
- [BUG-047: Неверная форма target отношения обрушает валидацию](bugs/bug-047-malformed-relation-target.md) — `major`, fixed.
- [BUG-048: Поиск падает на файле с невалидным UTF-8](bugs/bug-048-invalid-utf8-search-crash.md) — `major`, fixed.
- [BUG-049: Preview правки одобряет неисполнимый патч](bugs/bug-049-edit-preview-invalid-ops.md) — `major`, fixed.
- [BUG-050: Нулевой limit зацикливает курсор поиска](bugs/bug-050-zero-limit-search-cursor.md) — `minor`, fixed.
- [BUG-051: Конкурентное создание нарушает гарантию create-only](bugs/bug-051-create-only-concurrent-overwrite.md) — `critical`, fixed.
- [BUG-052: Сбой rename при публикации уничтожает предыдущий снимок индекса](bugs/bug-052-index-publish-loses-snapshot.md) — `major`, fixed.
- [BUG-053: Контрактные тесты пропускают вложенные команды flow](bugs/bug-053-contract-tests-missing-nested-leaves.md) — `minor`, fixed.
- [BUG-054: Актуальная справка описывает отменённое поведение поиска и CSV](bugs/bug-054-current-docs-search-csv-drift.md) — `docs`, fixed.
- [BUG-055: Неизвестный --type/--within в docs search даёт тихий пустой результат](bugs/bug-055-unknown-search-filter-silent-empty.md) — `major`, fixed, friction.
- [BUG-056: Нужна CLI-команда для списка тегов и фильтра записей по тегу (команды нет)](bugs/bug-056-no-tag-listing-or-record-filter.md) — `major`, fixed, friction.
- [BUG-057: Обзор открытых баг-репортов не получается одной командой](bugs/bug-057-open-bugs-list-not-discoverable.md) — `minor`, fixed, friction + token_overrun.
- [BUG-058: Инструкции и маршрутизация скилов не выводят на обзор статусов](bugs/bug-058-routing-docs-gap.md) — `minor`, fixed, friction + token_overrun.
- [BUG-059: tools/refresh_demo_state.py не запускается и расходится с demo-копиями](bugs/bug-059-refresh-demo-state-broken.md) — `minor`, fixed, friction + token_overrun.
- [BUG-060: docs list --status не принимает альтернативы через pipe](bugs/bug-060-status-filter-pipe-rejected.md) — `minor`, fixed, friction + token_overrun.
