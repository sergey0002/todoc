---
id: doc:home
title: "HOME: карта содержимого демо-датасета"
doc_type: moc
lang: ru
created: 2026-11-26
updated: 2026-12-18
tags: [moc, содержимого, датасета]
---

# HOME: карта содержимого

Демо-датасет `todoc`: та же документация проекта, разложенная по типам папок и документов,
с записями, отношениями и схемами. Всё проверяется самим `todoc`.
У каждого документа во front matter есть `created`/`updated`/`tags` (папка + тип + тематические),
а `docs search --tag <тег>` фильтрует выдачу по тегу.

## Раскладка датасета: `projects/<slug>`

`demo/` — датасет в раскладке **`projects`** (перенос `project migrate-flat --into todoc --extract-core`,
2026-12-06). Каждый файл принадлежит проекту; `projects/core/` — разделяемый проект
(`harness/`, `guides/`, `glossary/`), виден всем проектам на чтение, запись — только с явным
`--project core`. Окно по умолчанию — `core`; для работы с этим проектом нужен `--project todoc`
(или `TODOC_PROJECT=todoc`), `--all-projects` — только чтение. Окно задаёт
`todoc project show|use|add|remove|focus`, списки группируются в `result.groups`, новые
записи получают префикс проекта. Правила для агента — в [контракте CLI](references/agent-contract.md),
реализация — [план мульти-проектного пространства](archive/plan/multi-project-workspace.md).

| Проект | Что внутри |
|---|---|
| [core](../core/HOME.md) | скил `todoc` и справочники, vault скилов, глоссарий, гайды |
| **todoc** (этот) | документация движка todoc: планы, идеи, баги, state, архитектура, спеки, факты кода |
| [skill-manager](../skill-manager/HOME.md) | пакет `packages/skill-manager/`: план, [[bug-skill-manager-plan-stale-vs-cli-architecture]], ресёрч, факты кода |
| [session-mining](../session-mining/HOME.md) | пакет `packages/session-mining/`: идея, план, задачи T1–T8, ресёрч, факты кода |
| [shop-demo](../shop-demo/HOME.md) | пилот профиля документирования: флоу, правила, события |

Числа демо по проектам, типы, баг-репорты, команды CLI и тесты — в [счётчиках](state/counters.generated.md):
страницу целиком пишет `tools/gen_code_docs.py counters`, при слиянии её пересобирает `tools/after_merge.sh`.

## Документация кода (generated)

Факты кода — записи, которые пишет генератор `tools/gen_code_docs.py` (план
[документации кода](archive/plan/code-documentation-sdd.md), волны 1–2); руками правятся только
авторские поля (`purpose`, `cause`/`fix`, `responsibility`, …), `facts` перезаписывается.

Сколько записей каждого типа в проекте — `tools/gen_code_docs.py coverage --project <проект>`
(поле `totals`); общие числа демо и репозитория — [счётчики](state/counters.generated.md).

Витрины (`generated: true`, из записей): [справочник CLI](references/cli/README.md) — оглавление групп
`references/cli/<группа>.md` (например, [project](references/cli/project.md), [docs](references/cli/docs.md)),
[диагностики](references/diagnostics.md), [конфигурация](references/config.md).
Проверка актуальности — `tools/gen_code_docs.py all --check` (тест
`tests/unit/test_gen_code_docs.py`), пробелы покрытия — `tools/gen_code_docs.py coverage`.

## Спеки способностей (`specs/`, doc_type `spec_doc`)

Живые спеки текущего поведения в нотации OpenSpec + Spec Kit (план
[документации кода](archive/plan/code-documentation-sdd.md), волна 3): SHALL-требование = запись
`requirement` (`records/requirements/`), способность = `capability` (`records/capabilities/`),
проверка = ребро `verifies` от `test_suite`, реализация = `implements` от `code_module`.
Граф одной способности: `todoc relations graph --root demo --project todoc --from
capability:todoc-search-read --depth 2`. Все спеки — `status: active` после ревью владельцем (2026-12-10).

| Спека | Способность | Требований |
|---|---|---|
| [изменения и дельты](specs/changes/spec.md) | `capability:todoc-changes` | 6 |
| [контекст-пакеты, привязка планов и чтение стейта](specs/context-planning/spec.md) | `capability:todoc-context-planning` | 4 |
| [инициализация и здоровье датасета](specs/dataset-health/spec.md) | `capability:todoc-dataset-health` | 4 |
| [агентные флоу: выбор, обход, витрина, клон](specs/flows-authoring/spec.md) | `capability:todoc-flows-authoring` | 4 |
| [агентные флоу и очереди работ](specs/flows-queues/spec.md) | `capability:todoc-flows-queues` | 5 |
| [форматы источников](specs/formats/spec.md) | `capability:todoc-formats` | 3 |
| [история изменений](specs/history/spec.md) | `capability:todoc-history` | 5 |
| [ревизии, метки и обслуживание истории](specs/history-ops/spec.md) | `capability:todoc-history-ops` | 5 |
| [идентичность документов, размещение и дубли](specs/identity-placement/spec.md) | `capability:todoc-identity-placement` | 6 |
| [интероп-экспорты и операционный лог](specs/interop-trace/spec.md) | `capability:todoc-interop-trace` | 3 |
| [перенос документов и folderize](specs/move-folderize/spec.md) | `capability:todoc-move-folderize` | 4 |
| [разбор путей, размещение и дерево](specs/paths-navigation/spec.md) | `capability:todoc-paths-navigation` | 4 |
| [управление проектами и окном](specs/project-admin/spec.md) | `capability:todoc-project-admin` | 3 |
| [мульти-проектное пространство (projects)](specs/projects/spec.md) | `capability:todoc-projects` | 9 |
| [чтение, статус, правка и агрегирование записей](specs/records-ops/spec.md) | `capability:todoc-records-ops` | 4 |
| [записи, отношения и время](specs/records-relations/spec.md) | `capability:todoc-records-relations` | 7 |
| [обзор, поиск и чтение](specs/search-read/spec.md) | `capability:todoc-search-read` | 8 |
| [скилы и хранилище скилов](specs/skills/spec.md) | `capability:todoc-skills` | 4 |
| [устаревание прозы и переякоривание](specs/staleness/spec.md) | `capability:todoc-staleness` | 4 |
| [агентский стейт и контекст](specs/state-context/spec.md) | `capability:todoc-state-context` | 2 |
| [хранилище, индекс и кэш](specs/storage-index/spec.md) | `capability:todoc-storage-index` | 4 |
| [справка по типам и создание типа](specs/type-guidance/spec.md) | `capability:todoc-type-guidance` | 4 |
| [конфигурация, типы и общая схема метаданных](specs/types-config/spec.md) | `capability:todoc-types-config` | 6 |
| [валидация и диагностики](specs/validation/spec.md) | `capability:todoc-validation` | 7 |
| [очереди работ: команды](specs/work-queues/spec.md) | `capability:todoc-work-queues` | 7 |
| [запись по контракту review-first и прямая правка с sync](specs/write-sync/spec.md) | `capability:todoc-write-sync` | 6 |

## Нормативный слой

- [Конституция](constitution/constitution.md) — что строить.
- [Прослеживание конституции](constitution/traceability.md) — какой пункт где реализован.
- [План реализации](https://github.com/sergey0002/todoc/blob/master/docs/plan/implementation-plan.md) — как строить.
- [Конкурентный анализ](.research/competitive-analysis.md) — ландшафт и C01–C60.
- Аудит реализации MVP (2026-11-24) — [снимок docs/](https://github.com/sergey0002/todoc/blob/master/docs/state/audit-implementation-2026-11-24.md); разбор — [журнал приёма](audits/docs-intake-2026-12-09-docs.md).
- [Полное покрытие тестами](plan/test-coverage-comprehensive.md) — план контрактных, property-based, интеграционных и mutation-тестов (без статуса).

### Планы и выпуски

Исполненные (`done`) и вытесненные (`superseded`) планы с 2026-12-07 лежат в `archive/plan/`, исполненные идеи — в `archive/ideas/`, закрытые задачи — в `archive/tasks/` (перенос по фразе владельца «ДА»; `--scope archive|all` показывает их в выборках). Ссылки ниже ведут туда.

- [Агентно-дружественная спецификация продукта](plan/agent-friendly-product-spec.md) — **на согласовании** (2026-12-07): слои знаний «один факт — один дом», формат спеки v3 (OpenSpec + id + ревизия), реестр связей v2 с обратными рёбрами, профиль покрытия, `INDEX.md` для агентов; удаление `exports/` решено владельцем. Основание — [ресёрч форматов](.research/agent-friendly-product-spec-formats.md).
- [Волна 1: выгрузки печатаются прямо в ответ](archive/plan/exports-to-stdout.md) — **готов к исполнению** (2026-12-08, ворота PASS): `interop export --write` только вне базы, удаление `exports/` и типа `export`; детализирует задачу 0 плана выше.
- [Аудит флоу разбора документа и скилов документирования](audits/doc-intake-flow-and-doc-skills.md) — 2026-12-08: процесс пока **не** гарантирует документацию лучше OpenSpec и Spec Kit — 5 P0 (самоотчёт вместо доказательства, обход сверки, нет якорей на код, форма требований не проверяется, скил `adr` даёт невалидный ADR), 9 P1, 9 P2; после 15 действий — лучше по всем 8 свойствам.
- [Веб-панель todoc: отдельный проект `panel/` на PHP 8.5 + JS поверх CLI](plan/web-panel-php-js-over-cli.md) — **в работе** (`status: in_progress`, 2026-12-07; влит из master, перенесён из плоского `demo/plan/` в проект `todoc`).
- [Документация кода и продукта todoc внутри todoc: SDD-профиль](archive/plan/code-documentation-sdd.md) — **выполнен и закрыт** (`status: done`, 2026-12-17 по команде «реализуй доделай план»; волны 0–7 и DoD — 2026-12-07..10, полный аудит и доделка — 2026-12-17, §8 плана): демо в `projects/` ([core](../core/HOME.md), [todoc](../todoc/HOME.md), [skill-manager](../skill-manager/HOME.md), [session-mining](../session-mining/HOME.md), [shop-demo](../shop-demo/HOME.md)); 7 entity-типов кода, Diátaxis/doc-типы, генератор `tools/gen_code_docs.py` (112 команд, 100 модулей, 431 запись диагностик, 268 ключей guidance, 24 файла `references/`), 26 активных capability-спек и 128 требований с трассировкой до тестов и модулей (см. «Документация кода» и «Спеки способностей»); типы — 34 `dir_type`, 43 `doc_type`, 34 `entity_type`, 21 `relation_type`. Аудит 2026-12-17: `bug-gen-code-docs-misses-wrapped-codes` исправлен (13 кодов из обёрток/констант, репорт в архиве), таймаут `tests/docs/test_doc_examples.py` поднят до 90 с (7 ранее падавших тестов проходят); вне задач плана остаются `bug-scope-flags-inconsistent` (`--project` во все команды, 66 команд) и другие открытые репорты — см. §8 плана. Блокеры волны 0 — [bug-migrate-flat-term-schema-glossary-path](bugs/archive/bug-migrate-flat-term-schema-glossary-path.md), [bug-project-init-flat-layout-hides-corpus](bugs/archive/bug-project-init-flat-layout-hides-corpus.md) — исправлены и в архиве.
- [Аудит плана против связанных и реализованных планов: `derived_from` в графе, коллизии и `todoc plan audit`](archive/plan/plan-audit-implementation.md) — **исполнен и закрыт** (`status: done`, 2026-12-05; закрыт по подтверждению пользователя 2026-12-17): read-only команда собирает связанные планы и идеи по фазам, коллизии файлов с открытыми и реализованными планами, дрейф якорей и битые ссылки; слияние JSON-зеркал с md, `derived_from` как ребро графа, `done_collisions` в `plan portfolio`. Покрывает идею [plan-audit-consistency](archive/ideas/plan-audit-consistency.md).
- [Отчёт по планам и идеям одной командой: прогресс, следующий шаг и скил для агента](archive/plan/plan-report-command.md) — **исполнен и закрыт** (`status: done`, 2026-12-16; закрыт по подтверждению пользователя 2026-12-17): read-only `todoc plan report` за один вызов строит отчёт по проектам с прогрессом по чекбоксам, `next_step` и `updated`; скил `process/todoc-backlog` и контракт агента получили рецепт без ручного парсинга и циклов по файлам.
- [Слаг вместо номера: идентификаторы без столкновений](archive/plan/slug-ids-instead-of-numbers.md) — **выполнен** (`status: done`, 2026-12-10): по [багу про параллельные ветки](bugs/archive/bug-parallel-branches-collide-bug-numbers.md) и [ADR про слаг](adr/adr-slug-identity.md). Идентификатор — слаг (`bug-<слаг>`, `adr-<слаг>`); миграция 137 баг-репортов и 19 ADR с таблицей `legacy_id`; внешние ссылки на пункты — по якорю; сгенерированное — `-merge` и пересборка после слияния; склейка дублей — `docs dedupe` и `docs merge-duplicate`. Все 15 задач исполнены; слияние после фазы 4 проверено репетицией двух параллельных веток — сгенерированное руками не правилось.
- [Кроссплатформенный фикс остатка багов Windows: POSIX-пути, кодировка, line endings](plan/cross-platform-remaining-bugs-fix.md) — **в работе** (`status: active`, 2026-12-05): закрытие [[bug-cli-not-reachable-from-harness]], [[bug-cli-returns-windows-paths-with-backslash]], [[bug-history-tests-windows-chmod-line-endings]] без изменения поведения на Linux — `as_posix`-пути в движке, posix-only тесты, `bootstrap.sh`/ps1-харнесс.
- [Документирование софта: типовой профиль](archive/plan/документирование-софта--типовой-профиль---типы--стартовые-промпты--скилы.md) — **исполнена волна 1** (задачи 1–7: dir_types flows/reports/specs/changes, entity flow/rule/incident/release/task-snapshot/change, doc_types flow-doc/spec-doc/task-report/release-note + промпты, relation belongs_to/affects/fixes/blocked_by, пилот «оформление заказа», 5 скилов документирования) **и волна 2** (задачи 8–10: api-endpoint/domain-event/bounded-context/slo/dependency + depends_on, api-contract/runbook/postmortem + contracts/ops, событийный срез пилота). Он же gate задач 6/8 [entity-catalog](archive/plan/entity-catalog-implementation.md) — gate закрыт (З6/З8 исполнены). fm **done** (закрыт по явной фразе пользователя, 2026-11-26).
- [Конфиг папок](archive/plan/folder-config-implementation.md) — **исполнен** (38/38): `folder.*`, `folder_meta`, `docs suggest`, буст search. fm **done** (закрыт по явной фразе пользователя, 2026-11-26).
- [Агентский стейт](archive/plan/агентский-стейт--state-json-в-движке--v1---текущий-проект.md) — **исполнен** (20/20): `todoc state set/get/list/unset`, файл вне данных. fm **done** (закрыт по явной фразе пользователя, 2026-11-26).
- [Скилы взаимодействия](archive/plan/скилы-взаимодействия--захват--план--исполнение--переходы--жизненный-цикл.md) — **исполнен** (35/35; **done**): `docs status`/`records status`, allowed_statuses + enum task, 4 скила жизненного цикла в `skills/process/`, relations `implements`/`subtask_of`, сквозной сценарий «идея → план → задачи» на реальном пункте backlog (интероп-экспорты).
- [Entity-catalog: справочник сущностей](archive/plan/entity-catalog-implementation.md) — **исполнен полностью** (43/43; **done**): фрагменты ссылок, mention-индекс, relations tree, undo-relation, тип `term` + 10 терминов, source_anchor, tree пилотного флоу + uses_term, flow render/walk, DoD закрыт.
- [Теги документов как aliases поиска](archive/plan/теги-документов-как-aliases-поиска--tags-updated-related-в-front-matter.md) — **исполнен** (задачи 1–5; fm **done**, закрыт по явной команде пользователя, 2026-11-28): created/updated/tags/related во front matter, веса поиска, `docs search --tag`; пост-аудит восстановил теги у 60 md и унифицировал промпты CRUD.
- [Хранилище-движок скилов: skills tree, валидация, мьют, импорт, диспетчер](archive/plan/skills-vault-implementation.md) — vault по стандарту Agent Skills (11 демо-скилов), `todoc skills tree/read`, коды `skills.*`, мьют `!`, офлайн-импорт + диспетчер-скил `todoc` (`skills attach`) — одна точка входа для любого агента; закрывает открытые вопросы идеи [skills-engine](archive/ideas/skills-engine.md). **Исполнен 25.11.2026** (7 задач; проба пакета obra/superpowers: 15/15 одной командой). fm **done** (закрыт по явной фразе пользователя, 2026-11-26).
- [Интероп-экспорты: DMN, ASL, Rasa](archive/plan/interop-exports-dmn-asl-rasa.md) — **исполнен** (Задачи 1–2, DoD 3/3; **done**): конвертеры `interop export` реализованы, витрины демо экспортированы в `exports/` (ASL-машина флоу, 3 DMN-таблицы, Rasa-глоссарий на 10 интентов); 2 задачи-записи open (пересмотр форматов, CLI-конвертеры из других витрин).
- [Превращение документа или записи в папку-домен `todoc folderize`](archive/plan/folderize-implementation.md) — **исполнен и закрыт** (`status: done`, 6/6 задач, PR #149–#154; явное подтверждение пользователя 2026-12-02; аудит 2026-12-02: 1 BLOCKER и 6 WARNING исправлены в плане): одна команда разворачивает идею, план или задачу в одноимённую папку с `.config.json`, сохраняя ссылки и тип, с предпросмотром и откатом; плюс `records list/query --within`. Покрывает идею [folderize](archive/ideas/entity-to-folder.md).
- [Дерево по типам `todoc tree`: схлопывание промежуточных папок и цепочка предков](archive/plan/typed-tree-implementation.md) — **исполнен и закрыт** (`status: done`, 3/3 задач, PR #155–#157; явное подтверждение пользователя 2026-12-02; аудит идеи 2026-12-02: описание проблемы частично устарело, `docs tree` уже умеет `--within`/`--dir-type`/теги): типизированная проекция дерева с `skipped_dirs`, записями, `--lineage-for` и текстовым деревом.
- [Поиск связанных документов одной командой `todoc relations search`](archive/plan/related-search-implementation.md) — **исполнен и закрыт** (`status: done`, 3/3 задач, PR #158–#160; явное подтверждение пользователя 2026-12-02; аудит идеи 2026-12-02: связь «идея ↔ план» идёт в основном через `covers`, упоминания хранятся по путям, `relations graph --from doc:<id>` даёт пусто): набор документов или записей и все связанные сущности за один вызов, с подробностью и глубиной.
- [Агентные флоу `agent_flow`: тип, пошаговый раннер `todoc flows` и скил `flow-runner`](archive/plan/agent-flows-implementation.md) — **исполнен и закрыт** (`status: done`, 4/4 задач, PR #161–#165; явное подтверждение пользователя 2026-12-02; аудит идеи 2026-12-02: `flow` — тип только демо без проверки графа, очереди знают ссылку `agent_flow`, но всегда отвечают «не поддерживается», витрину уже рисует `docs flow render`): тип в пакете движка, проверка графа, `flows tree|step|clone`, квиз из рёбер, курсор в стейте, привязка к типам, скил `flow-runner` и два пилота.
- [Пакет скилов волнового планирования без переделок (`BMAD v6/v7` + `GSD` + `Spec Kit` + `OpenSpec`) и CLI-механика волн](archive/plan/bmad-wave-planning-skills.md) — **исполнен и закрыт** (`status: done`, 9/9 задач; явное подтверждение пользователя 2026-12-02): `doc_type: roadmap`, CLI-команды `todoc stale anchor/reanchor`, `todoc plan portfolio/bind`, секционный `docs edit` и 6 скилов `process/bmad/*` (идея → каркас → дорожная карта → план волны → ревью → приёмка) со связкой из `todoc-plan`. Известный остаток: профиль `en` каталога подсказок (идея `cli-guidance-profiles-en`); образцы `worked-example.md` есть у всех шести скилов (у `bmad-architecture-spine` и `bmad-adversarial-review` добавлены 2026-12-03).
- [Закрытие открытого бэклога багов: волны 0–4](archive/plan/open-bug-backlog-closure.md) — **выполнен** (`status: done`, закрыт сверкой 2026-12-01): 75 репортов `fixed`, 1 `duplicate`; открытыми вне плана остаются Windows-блок [[bug-cli-not-reachable-from-harness]], [[bug-no-runtime-contract-for-windows-wsl-harness]], [[bug-unicode-encode-error-windows-stdout]], [[bug-windows-path-separator-test-failure]], [[bug-cli-returns-windows-paths-with-backslash]], [[bug-history-revert-line-endings-windows]], [[bug-history-tests-windows-chmod-line-endings]] и решения [[design-q-terminal-status-guard]], [[design-q-review-first-cost]].
- [Транзакционный перенос документов `todoc docs move`](archive/plan/docs-move-implementation.md) — **исполнен и закрыт** (`status: done`, 10/10 задач; явное подтверждение пользователя 2026-11-28). Безопасные edit-spans, полный read-set, overlay, история удаления, CAS-revert; границы v1 и матрица всех 25 идей/14 планов — внутри. [[bug-move-link-spans]], [[bug-move-history-transaction-contract]], [[bug-move-provenance-reanchoring]], [[bug-move-review-readset]], [[bug-move-plan-execution-fixtures]] исправлены, проверены и закрыты (`fixed`). Пакетная миграция проектов требует отдельного gate.
- [Живая очередь работ: формат, попытки, привязки, скил и CLI](archive/plan/agent-flow-queue-implementation.md) — **исполнен и закрыт** (`status: done`, 12/12 задач; явное подтверждение пользователя 2026-11-29, слит PR #119): пакет `work_queue`, переходы и error policy, привязки, CAS/replay/recovery, CLI `todoc queues` (15 команд) с защитой от generic-записи, скил `process/queue-builder`, сквозные тесты жизненного цикла, документация и финальный аудит (все тесты матрицы и [[bug-queue-error-policy]], [[bug-queue-state-and-branches]], [[bug-queue-preview-replay]], [[bug-queue-install-and-generic-bypass]], [[bug-queue-history-and-commit-contract]] есть и проходят, покрытие 100%). Error policy: ветка исправления/вопрос/явный retry; успешные шаги повторяются добавлением новых. Очередь не требует agent_flow; task_ref только read-through, mandatory unverified conformance блокирует done.
- [Границы индексации `.todocignore`, таксономия `snake_case` с папкой `state` и семантика архива `archive`](archive/plan/todocignore-state-and-archive-taxonomy.md) — **исполнен** (Задачи 1–10, Фазы 1–3, DoD 5/5; fm **done**, закрыт по явному подтверждению пользователя, 2026-11-28): каскадный `.todocignore` (`pathspec>=1.0`, `74` вспомогательных файла скилов исключены из индекса `demo/`, `bug-skills-noise-no-todocignore` → `fixed`), `todoc ignore check` и `warning` на ссылки вне `skills/`, стандарт `1–2` слова `snake_case` (мягкий `warning` для старых типов, `error` для новых, `todoc types create`) + `dir_type: state` / `doc_type: state_doc` с переносом `demo/state/`, зарезервированный `dir_type: archive` с дефолтным скрытием архива `--scope active` в `docs` и `records` и OR-фильтром `--dir-type`.
- [Настраиваемое логирование действий и вызовов CLI вне данных: `action_log` и `todoc trace`](archive/plan/action-logging-implementation.md) — **исполнен** (Задачи 1–6, DoD 8/8; fm **done**, закрыт по команде пользователя, 2026-11-28): уровни `off/error/warning/notice/all` (дефолт `notice` в `main()`), корреляция `TODOC_SESSION_ID`/`--session-id`, JSONL с ротацией в `~/.local/state/todoc/logs/` (`fail-open`) и CLI-группа `todoc trace tail/stats/clear`.
- [Единый CLI: выпуск и приёмка](reports/unified-cli-release.md) — метаданные, фильтры, виды вывода и порты хранения.
- [Исследование BUG‑022](archive/plan/metadata-overview-and-harness-efficiency.md) — исторический материал со статусом superseded. [Результаты приёмки](reports/unified-cli-release.md).
- [Прямое редактирование файлов, команда финализации `todoc sync` и отказ от обязательного `docs edit` в правилах и промптах](archive/plan/direct-edit-and-sync.md) — **исполнен** (Задачи 1–5, DoD 7/7; fm **done**, закрыт по явному подтверждению пользователя, 2026-11-26): ядро `sync_files` и команда `todoc sync`, защита автособираемых витрин (`"generated": true` + `guidance` `P15`), скрытие `.todoc/history/` из Git (`bug-history-journal-git-pollution` → `fixed`) и перевод всех правил, скилов и 56 типов на прямую правку + `todoc sync`.

### Хранилище скилов (`skills/`)

39 скилов / 3 раздела (coding, docs, process) / 1 мьют (`!legacy-deploy`) —
открытый стандарт Agent Skills: 18 каноничных демо-скилов (в т.ч. жизненный цикл
`todoc-capture` / `todoc-plan` / `todoc-execute` / `todoc-transitions` / `todoc-backlog` и
[`queue-builder`](../core/harness/skills/process/queue-builder/SKILL.md) — составление живой очереди
работ с человеком через `todoc queues`, и [`flow-runner`](../core/harness/skills/process/flow-runner/SKILL.md) —
пошаговое прохождение агентного флоу через `todoc flows step`; девять флоу
([`idea-prep`](flows/agent/idea-prep.md), [`triz`](flows/agent/triz.md), [`brainstorm`](flows/agent/brainstorm.md), [`deep-research`](flows/agent/deep-research.md), [`karpathy-wiki`](flows/agent/karpathy-wiki.md), сквозной флоу разработки
[`dev-lifecycle`](flows/agent/dev-lifecycle.md) с подфлоу [`plan-audit`](flows/agent/plan-audit.md), [`task-exec`](flows/agent/task-exec.md) и
[`todoc-doc-sync`](flows/agent/doc-sync.md) — синхронизация документации кода по скилу проекта
[`docs/code-docs-maintainer`](harness/skills/docs/code-docs-maintainer/SKILL.md)) в `records/agent_flows/`,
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
`todoc skills import`. Канон: [agent-contract → «Скилы»](references/agent-contract.md).

### Баг-репорты (`bugs/`, doc_type `bug_report`)

Общие счётчики документов и баг-репортов — в [счётчиках](state/counters.generated.md) ([[bug-skill-manager-plan-stale-vs-cli-architecture]] — в
[skill-manager](../skill-manager/HOME.md)).

**Закрытые репорты живут в архиве** `bugs/archive/` (`dir_type: archive`): в `bugs/`
остаются только открытые. Исправленный баг закрывается автоматически, без подтверждения
(решение владельца 2026-12-07): проба `tools/bug_acceptance.py` дала `fixed` →
`tools/bug_acceptance.py --root demo --close-fixed` (предпросмотр) → `--close-fixed --apply`
(статус `fixed`, строка-основание, перенос в архив, ссылки, `sync`). Архив скрыт из дефолтных
выборок: `docs list --doc-type bug_report --scope archive|all`. Первый прогон 2026-12-07: закрыто
16 репортов ([[bug-migrate-flat-term-schema-glossary-path]], [[bug-project-init-flat-layout-hides-corpus]], [[bug-sync-preview-default-agents-md]], [[bug-template-h1-placeholder]], [[bug-skills-tree-project-layers-depth]], [[bug-pytest-addopts-q-hides-summary]], [[bug-demo-skill-copy-drift]], [[bug-docs-new-integer-attribute-rejected]], [[bug-record-mirrors-in-projects-counted-as-documents]], [[bug-next-actions-drop-project-scope]], [[bug-docs-tree-depth-counts-from-dataset-root]], [[bug-records-create-skips-relation-targets]], [[bug-docs-new-omits-initial-status]], [[bug-show-diff-wrong-version-for-sync-revisions]], [[bug-interop-export-write-ignores-project-exports]], [[bug-skills-import-default-vault-ignores-projects]]), в архив перенесено 95 (вместе с закрытыми ранее).
Правила — [контракт CLI → «Баг-репорты: автозакрытие и архив»](references/agent-contract.md#баг-репорты-автозакрытие-и-архив).
Аудит плана очередей: [bug-queue-error-policy, bug-queue-state-and-branches, bug-queue-preview-replay, bug-queue-install-and-generic-bypass, bug-queue-history-and-commit-contract](archive/plan/agent-flow-queue-implementation.md#7-риски-и-митигации) — обязательства реализации исполнены: пробы `bug_acceptance.py` дают `fixed` для всех пяти на `master`, репорты закрыты как `fixed` по подтверждению пользователя (2026-11-29).
Сессия SDD-плана (2026-12-06): [[bug-migrate-flat-term-schema-glossary-path]], [[bug-project-init-flat-layout-hides-corpus]], [[bug-sync-preview-default-agents-md]], [[bug-template-h1-placeholder]], [[bug-skills-tree-project-layers-depth]], [[bug-pytest-addopts-q-hides-summary]], [[bug-demo-skill-copy-drift]] исправлены (коммит `54fedac`), пробы `bug_acceptance.py` → `fixed`; 2026-12-07 закрыты автоматически и перенесены в `bugs/archive/`. Перенос в `projects/` дал [[bug-move-rewrites-source-provenance]], [[bug-move-preview-ignores-write-scope]], [[bug-move-rejects-dot-directories]], [[bug-docs-move-slow-no-batch]], [[bug-scope-flags-inconsistent]], [[bug-docs-new-integer-attribute-rejected]], [[bug-record-mirrors-in-projects-counted-as-documents]], [[bug-next-actions-drop-project-scope]], [[bug-docs-tree-depth-counts-from-dataset-root]]: исправлены в коде и тестах (пробы → `fixed`, закрыты и в архиве) — [bug-record-mirrors-in-projects-counted-as-documents](bugs/archive/bug-record-mirrors-in-projects-counted-as-documents.md) (JSON-зеркала в проектах считались документами), [bug-next-actions-drop-project-scope](bugs/archive/bug-next-actions-drop-project-scope.md) (`next_actions` теряли `--project`), [bug-docs-tree-depth-counts-from-dataset-root](bugs/archive/bug-docs-tree-depth-counts-from-dataset-root.md) (глубина `docs tree` от корня датасета); открыты без исправления — [bug-move-rewrites-source-provenance](bugs/bug-move-rewrites-source-provenance.md) (перенос переписывает `source:`), [bug-move-preview-ignores-write-scope](bugs/bug-move-preview-ignores-write-scope.md) (предпросмотр `docs move` без проверки окна), [bug-move-rejects-dot-directories](bugs/bug-move-rejects-dot-directories.md) (`docs move` отказывает на `.research/`), [bug-docs-move-slow-no-batch](bugs/bug-docs-move-slow-no-batch.md) (~45 с на перенос, нет пакета), [bug-scope-flags-inconsistent](bugs/bug-scope-flags-inconsistent.md) (флаги окна не у всех команд), [bug-docs-new-integer-attribute-rejected](bugs/archive/bug-docs-new-integer-attribute-rejected.md) (`docs new` отказывает на числовом атрибуте).

Отчёты аудита move (v1 проверена, [[bug-move-link-spans]], [[bug-move-history-transaction-contract]], [[bug-move-provenance-reanchoring]], [[bug-move-review-readset]], [[bug-move-plan-execution-fixtures]] закрыты как fixed по подтверждению пользователя):

- [bug-move-link-spans: недоказанные координаты ссылок](bugs/archive/bug-move-link-spans.md).
- [bug-move-history-transaction-contract: история удаления и безопасность отката](bugs/archive/bug-move-history-transaction-contract.md).
- [bug-move-provenance-reanchoring: автоматический reanchor скрывает старый дрейф](bugs/archive/bug-move-provenance-reanchoring.md).
- [bug-move-review-readset: preview не связывал весь read-set](bugs/archive/bug-move-review-readset.md).
- [bug-move-plan-execution-fixtures: неверные фикстуры и миграционный шов](bugs/archive/bug-move-plan-execution-fixtures.md).

Дефекты и недочёты, найденные при эксплуатации системы, **включая фрикцию
агента**: всё, что потребовало повторных вызовов, обходных путей или перерасхода
токенов против прямого взаимодействия с файлами без CLI. Один файл = один баг;
`status`, `severity` и `agent_impact` (`none|friction|token_overrun`) во front
matter; репорты не удаляются. **Перед созданием — поиск дубликата** (`--type
bug_report --scope all` по симптому и компоненту, архив тоже); нашли — сослайтесь на `BUG-NNN`, не
плодите дубль (канон: `references/agent-contract.md` → «Баг-репорты», промпт:
`todoc types prompt bug_report --op create`). Создание: `todoc docs new --apply --type
bug_report --title "BUG-NNN: суть" --dir bugs`.

Конвенция именования (2026-11-25): русский заголовок — в поле `title`
(метаданные md/json), имя файла — на английском; канон —
[Контракт CLI → «Именование документов»](references/agent-contract.md).

Фильтрация: `todoc records query --root demo --query-file demo/.todoc/queries/bugs-agent-friction.json`
(фрикция) · `…/bugs-token-overrun.json` (перерасход токенов) ·
`docs search --doc-type bug_report --query "agent_impact friction"` (ранжирующе).

- [bug-fm-doc-type-unknown: Явный doc_type без fm-правила резолвится в unknown](bugs/archive/bug-fm-doc-type-unknown.md) — `major`, fixed, friction
- [bug-change-open-note-unknown: change open создаёт файлы с doc_type note без правила](bugs/archive/bug-change-open-note-unknown.md) — `major`, fixed, friction
- [bug-readme-counters-stale: Счётчики демо в README разошлись с фактом](bugs/archive/bug-readme-counters-stale.md) — `major`, fixed, friction
- [bug-docs-edit-line-ops: docs edit не умеет вставку и удаление строк](bugs/archive/bug-docs-edit-line-ops.md) — `major`, fixed, friction + token_overrun
- [bug-section-ignores-budget: docs read --section игнорирует --budget](bugs/archive/bug-section-ignores-budget.md) — `minor`, fixed, friction + token_overrun
- [bug-cyrillic-slug-docs-new: docs new создаёт кириллические имена файлов](bugs/archive/bug-cyrillic-slug-docs-new.md) — `minor`, fixed, friction + token_overrun

## Пост-MVP направления (`plan/after/`)

- [MCP-адаптер](plan/after/mcp-adapter.after.md)
- [Память LLM и wiki-профиль](plan/after/memory-llm-wiki.after.md)
- [Поиск, эмбеддинги, векторы](plan/after/search-embeddings-vector.after.md)
- [Плагины форматов и импорт](plan/after/plugins-formats-import.after.md)
- [Синхронизация и экспорт](plan/after/sync-collab-export.after.md)
- [Веб-интерфейс](plan/after/web-ui.after.md)

## Исследования и срезы (`.research/`)

- [Инженерный набросок](.research/engineering-plan.md)
- [Форматы спецификаций и связей для агентно-дружественной документации](.research/agent-friendly-product-spec-formats.md) — OpenSpec, Spec Kit, Kiro/EARS, Tessl, BMAD, OpenFastTrace, sphinx-needs, StrictDoc, Backstage, Diátaxis, AGENTS.md/llms.txt; срез todoc (2026-12-07)
- [Исследование MCP и CLI](.research/mcp-cli-agents-research.md)
- [Сравнительный аудит Agent Skills](.research/comparative-audit.md)
- [Лучшие паки скилов и скриптов для мозговых штурмов и ресёрча](.research/agent-brainstorming-and-research-packs.md)
- [Python-библиотеки BM25/BM25F и двуязычного стемминга (`RU+EN`) для ранжирования выборок](.research/bm25-ranking-python-libs.md)
- [Скилы волнового синтеза идей и защиты от переделок (`BMAD Method v6.12.4/v7`, `GSD`, `Evolutionary Seams`)](.research/bmad-v6-wave-planning-skills.md)

## Идеи (`ideas/`; реализованные — `archive/ideas/`)

- [Система документирования кодовой базы через агента](archive/ideas/documentation-system.md) — git-дифы и Jira API → типизированные черновики todoc, очередь сбора, версии правил через `supersedes`. **Реализована** (fm done, 2026-11-26).
- [Хранилище-движок скилов на todoc](archive/ideas/skills-engine.md) — скил как dir_type (формат Agent Skills), иерархия-дерево решений, `todoc skills tree` — оглавление с описаниями на лету, мьют через `!`-префикс. **Запланирована** (25.11.2026) → [план](archive/plan/skills-vault-implementation.md). **Реализована** (fm done, 2026-11-26).
- [`.config.json` — самоописание папок](archive/ideas/folder-config.md) — заголовок, описание и порядок папки для CLI-вывода; описания разделов для дерева скилов. **Реализована** (fm done, 2026-11-26).
- [Агентский стейт — state.json в движке](archive/ideas/agent-state.md) — память рабочего состояния между сессиями вне данных; v1: только `context.current_project`. **Реализована** (fm done, 2026-11-26).

- [Интероп-экспорты: DMN, ASL, Rasa](archive/ideas/interop-exports.md) — конвертеры flow→ASL, rule→DMN 1.3, term→Rasa NLU без новых зависимостей. **Реализована** (fm done, 2026-11-26) — [план](archive/plan/interop-exports-dmn-asl-rasa.md) исполнен (DoD 3/3), витрины в `exports/`.
- [`.todocignore` — исключение посторонних файлов и папок по синтаксису gitignore](archive/ideas/todocignore.md) — пакет `pathspec` (`GitIgnoreSpec`) и каскадные `.todocignore` вместо жёстких списков в коде; сквозной учёт в сканере, валидаторе, поиске, скилах, `explain-path` и `linkcheck`. **Реализована** (fm done, 2026-11-28 — [план](archive/plan/todocignore-state-and-archive-taxonomy.md)).
- [`todoc docs move` — транзакционный перенос документа с автоправкой ссылок и связей](archive/ideas/docs-move.md) — перенос/переименование одной командой (`--preview`/`--apply`) с пересчётом всех входящих/исходящих ссылок, wikilinks, `source_path` записей, `derived_from` и индекса. **v1 реализована, проверена и закрыта**, fm done по подтверждению пользователя (2026-11-28 — [план](archive/plan/docs-move-implementation.md)).
- [Раздельные часы `valid_at` и `known_at` для би-темпоральных выборок](ideas/bitemporal-clocks.md) — учёт `observed_at`, разделение времени истинности (`--valid-at`) и времени знания (`--known-at`), скрытие закрытых `superseded_at` по умолчанию (`--include-superseded`). **Зафиксирована** (fm captured, 2026-11-26).
- [Аудит плана против связанных и реализованных планов: `derived_from` в графе, здоровье ссылок и команда `plan audit`](archive/ideas/plan-audit-consistency.md) — один read-only вызов собирает связанные планы/идеи/задачи по фазам, участки для чтения, коллизии с реализованными планами, дрейф якорей и битые ссылки; `derived_from` становится ребром графа, JSON-зеркала сливаются с md, `plan portfolio` получает `done_collisions`. **Реализована** (fm done, 2026-12-17 — [план](archive/plan/plan-audit-implementation.md) исполнен).
- [`todoc folderize` — преобразование любой сущности в папку-домен с `.config.json`](archive/ideas/entity-to-folder.md) — разворачивание документа или записи в одноимённую папку на том же месте, автогенерация `.config.json`, перенос сущности в корень с автоправкой ссылок и вложенный поиск `--within` по идее/плану/задачам. **Реализована** (fm done, план [folderize-implementation](archive/plan/folderize-implementation.md), 2026-12-02).
- [Настраиваемое логирование действий и вызовов CLI (`error` / `warning` / `notice` / `all`)](archive/ideas/action-logging.md) — структурированный JSONL-лог вне данных (`~/.local/state/todoc/logs/`) с ротацией, корреляцией `TODOC_SESSION_ID`, метриками всех вызовов для отладки и группой `todoc trace`. **Реализована** (fm **done**, 2026-11-28 — [план](archive/plan/action-logging-implementation.md) исполнен, DoD 8/8).
- [Стандарт именования типов (`1–2` слова `snake_case`) и тип папки `state` (`AS-IS`)](archive/ideas/type-naming-and-state-dir.md) — жёсткий формат `^[a-z][a-z0-9]*(?:_[a-z0-9]+)?$` для всех `dir_type`/`entity_type`/`doc_type` и триада `idea → plan → state` для реальной картины мира. **Реализована** (fm done, 2026-11-28 — [план](archive/plan/todocignore-state-and-archive-taxonomy.md)).
- [Сквозная система тегов (`todoc tags`, граф `has_tag` и фильтр `--tag-in`)](archive/ideas/unified-tags-and-tag-graph.md) — единые теги для документов, записей и папок, двухшаговая разметка (`tags list` → `tags set`, порог `200` тегов), рёбра связей по тегам и выборки `--tag-in "x|y|z"` во всех командах. **Реализована** (fm done, 2026-12-01).
- [`todoc tree` — типизированная проекция дерева в CLI со схлопыванием промежуточных папок](archive/ideas/typed-tree-projection.md) — выборка в директории по `--dir-type`, `--doc-type`, `--entity-type`, `--format` через `|` со сжатием папок других типов и сохранением иерархии (`--within` / `--lineage-for`). **Реализована** (fm done, план [typed-tree-implementation](archive/plan/typed-tree-implementation.md), 2026-12-02).
- [Унифицированная команда поиска связанных сущностей (набор + подробность + глубина)](archive/ideas/unified-related-entities-search.md) — один вызов: набор документов или записей и все связанные сущности с фильтрами типов, подробностью и глубиной; учитывает `related` и `covers`. **Реализована** (fm done, 2026-12-02; [план из 3 задач](archive/plan/related-search-implementation.md) исполнен): команда `todoc relations search` — набор по `--from` или фильтрам, рёбра из связей записей, упоминаний, `related` и `covers`, подробность, глубина, граф или дерево.
- [Переключаемые драйверы хранения кэша поиска и истории (`SQLite + FTS5 BM25` vs `JSON`/`JSONL`)](ideas/sqlite-storage-drivers.md) — раздельные БД `index.sqlite` (инкрементальный кэш `O(Δ)`, `FTS5 bm25()` + стемминг `RU+EN`, ранжирование выборок `-q ... --sort relevance --limit 100`) и `history.sqlite` с независимым переключением контуров. **Зафиксирована** (fm captured, 2026-11-26); **на паузе** — владелец отложил в пользу [LadybugDB-драйвера](ideas/ladybugdb-storage-driver.md).
- [LadybugDB как графовый драйвер индекса](ideas/ladybugdb-storage-driver.md) — embedded графовая БД за `IndexStore` вместо SQLite: md/json-типы → узлы и типизированные рёбра (`relation_types.endpoints`), файлы — истина, граф — производный поиск/обходы, эмбеддинги чанков — фазой позже; расширение типов для индексации — соседний `indexing.json` (поля поиска/фильтров/эмбеддингов), внешние/эфемерные объекты (Jira, чат) — напрямую в БД с выгрузкой в файлы по запросу. **Зафиксирована** (fm captured, 2026-12-15).
- [Система ориентации агента в коде и продукте (карта кода, проверенный `state`, заметки `notes/` для неподтверждённого)](ideas/agent-code-orientation.md) — факты кода генератором, смысл руками со сверкой, 16 вопросов агента с рецептами CLI, 12 правил полноты; план — [agent-friendly-product-spec](plan/agent-friendly-product-spec.md). **Зафиксирована** (fm captured, 2026-12-07).
- [Отключаемые правила харнеса (`doc_type: rules`, `enable`/`disable` и фильтр `--include-disabled`)](archive/ideas/toggleable-rules.md) — замыкание триады `skills + flows + rules`: тип файла и папки `rules` с переключателем `enabled: true|false` и скрытием отключённых правил/флоу/скилов во всех CLI-выборках без спецфлага. **Зафиксирована** (fm captured, 2026-11-26).
- [Мульти-проектное рабочее пространство (`projects/*`, системный проект `core` и параллельный скоуп CLI через `state.json`)](archive/ideas/multi-project-workspace.md) — единая структура `projects/<slug>/` с всегда доступным на чтение ядром `projects/core/`, параллельной работой над связкой проектов (`context.projects = "core|billing|auth"`), каскадным харнесом и разбором 12 архитектурных подводных камней. **Зафиксирована** (fm captured, 2026-11-26).
- [CLI-команды волнового планирования (`todoc stale anchor/reanchor`, `todoc plan portfolio` и пакетный `todoc plan bind`)](archive/ideas/wave-planning-cli-helpers.md) — детерминированная механика якорей свежести, рентгена сирот/дублей/файловых коллизий волн, секционных правок `docs edit` и сверки `git diff → state/`. **Реализована** (fm done, план [bmad-wave-planning-skills](archive/plan/bmad-wave-planning-skills.md) закрыт; явное подтверждение пользователя 2026-12-02).
- [Самодокументируемое поле `guidance` для моделей во всех выводах CLI и переключаемый `i18n`-каталог подсказок](archive/ideas/cli-model-guidance-and-hint-catalog.md) — принцип Конституции `P15`: коды ситуаций в коде, рекомендации со ссылками на скилы/доки в переключаемом каталоге (`JSON` + `CSV`), минимальный шум на успехе и подробная опора при ошибках. **Реализована на русском** (fm done, 2026-12-02): английский профиль и переключение профилей вынесены в отдельную идею ниже.
- [Английский профиль подсказок CLI и переключаемые профили `guidance`](ideas/cli-guidance-profiles-en.md) — `en.json` с теми же кодами, ключ `agent.guidance_profile`, локальное дополнение `.todoc/guidance.json` (безопасность `P10`), конвертер `CSV ↔ JSON` и тест неизменности кодов при смене профиля. **Идея** (fm captured, 2026-12-02).
- [Самодокументируемый CLI: единые виды вывода и фильтры](archive/ideas/unified-cli-output.md) — единые виды `flat/tree/graph`, предсказуемые умолчания и подсказки в ответе CLI.
- [Тип папки `archive` и семантика поиска по архиву в CLI](archive/ideas/archive-dir-type.md) — зарезервированный `dir_type: archive`, правило `**/archive` и query-атрибуты `--dir-type`/`--scope` вместо `--within` для отделения актуального знания от истории. **Реализована** (fm done, 2026-11-28 — [план](archive/plan/todocignore-state-and-archive-taxonomy.md)).
- [Прямое редактирование файлов без дорогого `docs edit`, короткая команда финализации `todoc sync --apply <path>` и замена правил/промптов](archive/ideas/direct-edit-and-git-sync.md) — отказ от принудительного построчного `docs edit --patch-file` во всех правилах/скилах/`prompts/edit.md` (`56` типов) в пользу прямой правки и одной короткой команды `todoc sync --apply <path>` (`updated:`, `history`, `parse_cache`, защита витрин + `guidance` `P15`, исключение `.todoc/history/` из Git). **Реализована** (Этап 1, fm **done**, 2026-11-26 — [план](archive/plan/direct-edit-and-sync.md) исполнен; Этап 2 `--from-git`/`auto-docs`/`auto-review` отложен).
- [Агентные флоу (`agent_flow`) — исполняемые деревья решений для агента поверх `flow`, квиз из рёбер и скил `flow-runner`](archive/ideas/agent-flows.md) — специализированный исполняемый наследник `flow` (в любой папке по `P4`, с `enabled: bool` и `todoc flows clone`), пошаговый навигатор `todoc flows step` (`~100` токенов/шаг), стандартный квиз `ask-user` прямо из рёбер `edges` и универсальный скил `flow-runner` для любых доменов (ТРИЗ, Карпаты, ресёрч, штурм, разработка). **Реализована** (fm done, 2026-12-02; [план из 4 задач](archive/plan/agent-flows-implementation.md) исполнен): тип `agent_flow`, `todoc flows tree|step|clone`, подсказки при чтении, ссылки очередей, скил `flow-runner`, пилоты `idea-prep` и `triz`. Доделки 2026-12-03: флоу `brainstorm`, `deep-research`, `karpathy-wiki` и тип витрины `agentflow_doc`; `dev-lifecycle` — отдельная идея.
- [Сквозной флоу разработки на базе `agent_flow` и папок-доменов `folderize` (от идеи до петли аудита полноты)](archive/ideas/dev-lifecycle-flow.md) — модульный граф `agent_flow:dev-lifecycle` с превращением идеи и плана в изолированные папки-домены (`todoc folderize` + `--within`), двойным аудитом свежести против мира, четырёхтактным циклом задачи (`task-exec`) и обязательной обратной петлёй аудита полноты перед `done`. **Зафиксирована** (fm captured, 2026-11-27).
- [Живая флоу-очередь: маршрут конкретного выполнения со статусами этапов](archive/ideas/agent-flow-queue.md) — изменяемые рабочие данные отдельно от методики agent_flow; граф этапов, результаты и продолжение между сессиями. **Реализована** (fm done, 2026-11-29; [план из 12 задач](archive/plan/agent-flow-queue-implementation.md) исполнен): формат `work_queue`, переходы и error policy, CLI `todoc queues`, скил `queue-builder`, сквозные тесты и финальный аудит.
- [Независимая маркировка контекста и майнинг сессий (`#session-…#`/`#skill-…#`/`#rules-…#`)](../session-mining/ideas/context-marking-and-session-mining/context-marking-and-session-mining.md) — переносимое правило-указатель в рулесах харнеса + документ скила, обязательный к чтению; парсер транскриптов с драйверами Kilo/Cursor/OpenCode/Claude, древовидный `session.json`, подсчёт токенов, `feed.json` под бюджет и детекторы тупиковых шагов. **Зафиксирована** (fm captured, 2026-11-28).
- [Группировка и пагинация выдачи `validate`](ideas/validate-report-grouping.md) — сводка по кодам и файлам, `total`/`truncated` (находка P1-11 аудита MVP).
- [Довести `todoc.sdk` до контракта гайда Python API](ideas/python-sdk-gaps.md) — пространства имён, операции плана кроме создания, `validate`/`links`, K31–K40.

## Пользовательская документация (`user/`, Diátaxis)

Каждая команда в учебниках и рецептах — исполняемый блок `doctest`; их прогоняет
`tests/docs/test_doc_examples.py` на копии демо.

### Учебники (`user/tutorials/`, doc_type `tutorial`)

- [Подключить агента: skills attach](user/tutorials/connect-agent.md)
- [Первый датасет: init → документ → validate](user/tutorials/first-dataset.md)
- [Первая запись и связь](user/tutorials/first-record-and-relation.md)
- [Первый поиск и чтение](user/tutorials/first-search-and-read.md)
- [Установка todoc](user/tutorials/installation.md)

### Рецепты (`user/howto/`, doc_type `howto`)

- [Стейт сессии агента](user/howto/agent-state.md)
- [Многофайловая правка через изменение (change)](user/howto/change-bundle.md)
- [Создать документ по типу](user/howto/create-document.md)
- [Создать свой тип](user/howto/create-type.md)
- [Проверить здоровье датасета](user/howto/diagnose-dataset.md)
- [Правка документа и todoc sync](user/howto/edit-and-sync.md)
- [Завести баг-репорт](user/howto/file-bug-report.md)
- [История изменений и откат](user/howto/history-and-revert.md)
- [Экспорт во внешние форматы](user/howto/interop-export.md)
- [Перенести документ и превратить его в папку](user/howto/move-and-folderize.md)
- [Спланировать идею: idea → plan → task](user/howto/plan-idea.md)
- [Проекты и окно чтения](user/howto/projects-and-window.md)
- [Найти, посчитать и поправить записи](user/howto/query-and-edit-records.md)
- [Сбой этапа, пауза и правка очереди](user/howto/queue-incidents.md)
- [Найти и прочитать раздел](user/howto/read-section.md)
- [Устаревание: найти, подтвердить, переякорить](user/howto/stale-and-reanchor.md)
- [Внести изменение в todoc: гейты, тесты, баги, именование](user/howto/contributing.md)
- [Теги: каталог и правка](user/howto/tags.md)
- [Журнал вызовов: trace](user/howto/trace-journal.md)
- [Пройти флоу](user/howto/walk-flow.md)
- [Вести очередь работ](user/howto/work-queue.md)

### Разбор проблем (`user/troubleshooting/`, doc_type `troubleshooting`)

Симптом → коды диагностик → причины → решение. Все 387 кодов с причиной и исправлением —
в [справочнике диагностик](references/diagnostics.md).

- [Документ или запись «не найдены»](user/troubleshooting/not-found-and-scope.md)
- [Запись отклонена: устаревший план или занятый датасет](user/troubleshooting/write-rejected.md)
- [validate находит ошибки в документах и записях](user/troubleshooting/validation-errors.md)
- [Ошибки окна проектов и раскладки](user/troubleshooting/projects-window.md)
- [Перенос или folderize не выполняется](user/troubleshooting/move-and-folderize.md)
- [stale: устаревшие или неразрешимые зависимости](user/troubleshooting/stale-dependencies.md)
- [История: ревизия недоступна, откат конфликтует](user/troubleshooting/history-and-revert.md)
- [Очередь работ не даёт сделать переход](user/troubleshooting/queue-errors.md)
- [Конфигурация не читается, индекс устарел](user/troubleshooting/config-and-index.md)

### Объяснения (`user/explanation/`, doc_type `state_doc`, `diataxis: explanation`)

- [DATA_ROOT и принцип «файлы — истина»](user/explanation/files-are-truth.md)
- [Конверт ответа, коды выхода и guidance](user/explanation/envelope-and-guidance.md)
- [Review-first запись и CAS](user/explanation/review-first-and-cas.md)
- [История и поколения индекса](user/explanation/history-and-index.md)
- [Модель типов](user/explanation/type-model.md)
- [Проекты и окно чтения](user/explanation/projects-and-window.md)

## Гайды

- [CLI для агентов](../core/guides/cli-for-agents.md)
- [Markdown knowledge base для агентов](../core/guides/markdown-knowledge-base.md)
- [MCP для агентов](../core/guides/mcp-for-agents.md)
- [SKILL.md](../core/harness/skill/SKILL.md)

## Справка (`references/`)

- [Workflow](../core/harness/skill/references/workflow.md)
- [Data roots и конфиг](../core/harness/skill/references/data-roots-and-config.md)
- [Типы и валидация](../core/harness/skill/references/types-and-validation.md)
- [Форматы CSV/JSON/Markdown](../core/harness/skill/references/formats-csv-json-markdown.md)
- [Сущности, отношения и запросы](../core/harness/skill/references/entities-relations-and-queries.md)
- [Безопасное чтение/запись](../core/harness/skill/references/safe-read-write.md)
- [Типовая система (сгенерировано)](../core/harness/skill/references/type-system.generated.md)
- [Ingest/query/write/lint](../core/harness/skill/references/ingest-query-lint.md)
- [Шаблоны страниц](../core/harness/skill/references/page-templates.md)

## Состояние системы (`state/`, AS-IS; до 2026-12-06 — `docs/state/`)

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
- [Глоссарий ядра](../core/glossary/glossary.md)
- [Бенчмарк качества](audits/benchmark.md)
- [Отчёт по остаткам](state/16-leftovers-report.md)
- [Скилы и vault](state/17-skills-and-vault.md)
- [Агентский стейт и контекст](state/18-agent-state-and-context.md)
- [Интероп-экспорты](state/19-interop-exports.md)

## Архив (`archive/`, скрыт при `--scope active`)

- Рефакторинг CLI — исполненный план из 17 этапов; решения — [adr-thin-cli-transport](adr/adr-thin-cli-transport.md),
  [adr-deprecated-synonyms](adr/adr-deprecated-synonyms.md), [adr-python-sdk-plane](adr/adr-python-sdk-plane.md); исходник — снимок
  [`docs/refactoring-cli/`](https://github.com/sergey0002/todoc/blob/master/docs/refactoring-cli/README.md), разбор — [журнал приёма](audits/docs-intake-2026-12-09-docs.md).
- [Мастер-план рефакторинга](https://github.com/sergey0002/todoc/blob/master/docs/plan/todoc-master-refactoring-plan.md) и
  [хронология и дельты](https://github.com/sergey0002/todoc/blob/master/docs/plan/history-and-changes.md) — `superseded`.
- Завершённые аудиты (снимок `docs/`): [реализация 2026-11-24](https://github.com/sergey0002/todoc/blob/master/docs/state/audit-implementation-2026-11-24.md),
  [CLI](https://github.com/sergey0002/todoc/blob/master/docs/cliaudit.md).
- Исполненные планы, идеи и задачи — `archive/plan/`, `archive/ideas/`, `archive/tasks/` (списки — в «Планы и выпуски» и «Идеи»).
- Закрытые баг-репорты — `bugs/archive/` (см. «Баг-репорты»).

## Архитектура

- [Архитектура todoc (arc42 + C4)](architecture/arc42.md) — сводный обзор: контекст,
  контейнеры, компоненты, runtime, сценарии качества, риски
- [Слои и адаптеры](architecture/system-architecture.md)
- [Модель данных](architecture/data-model.md)

### Архитектурные решения (`adr/`, MADR)

- [adr-files-are-truth: Файлы — истина, индекс производный](adr/adr-files-are-truth.md)
- [adr-cli-first: CLI-first контракт без демона](adr/adr-cli-first.md)
- [adr-review-first-cas: Review-first запись с CAS](adr/adr-review-first-cas.md)
- [adr-append-only-history: Append-only журнал истории со снимками «до»](adr/adr-append-only-history.md)
- [adr-offline-deterministic-core: Офлайн и детерминированное ядро](adr/adr-offline-deterministic-core.md)
- [adr-no-ci: Гейты локально, без CI](adr/adr-no-ci.md)
- [adr-guidance-p15: Самодокументируемые ошибки: guidance по стабильным кодам](adr/adr-guidance-p15.md)
- [adr-no-lsp: Не подключать LSP-сервер](adr/adr-no-lsp.md)
- [adr-record-schemas: Валидация записей по JSON Schema 2020-12](adr/adr-record-schemas.md)
- [adr-strict-json: Строгий JSON](adr/adr-strict-json.md)
- [adr-token-links: Ссылки и заголовки — из токенов парсера](adr/adr-token-links.md)
- [adr-mvp-scope: Узкий MVP: валидатор, записи, ограниченный поиск](adr/adr-mvp-scope.md)
- [adr-demo-dataset: Демо-датасет в репозитории как живой пример](adr/adr-demo-dataset.md)
- [adr-portability: Портабельность — отдельный критерий оценки](adr/adr-portability.md)
- [adr-status-basis: Основание терминального статуса — предупреждение, не блок](adr/adr-status-basis.md)
- [adr-save-plan: Сохранённый предпросмотр вместо второго ввода команды](adr/adr-save-plan.md)
- [adr-thin-cli-transport: Тонкий CLI-транспорт, логика в слое приложения](adr/adr-thin-cli-transport.md)
- [adr-deprecated-synonyms: Устаревшие формы CLI — канон и синоним с предупреждением](adr/adr-deprecated-synonyms.md)
- [adr-python-sdk-plane: Python SDK — аддитивная плоскость поверх тех же use-case](adr/adr-python-sdk-plane.md)
- [ADR: идентификатор документа — слаг, а не порядковый номер](adr/adr-slug-identity.md) — первый ADR без номера

## Карточки конкурентов

Сводка — в [конкурентном анализе](.research/competitive-analysis.md); карточки (`competitors/`, 30):
[AnythingLLM](competitors/anythingllm.md), [Astro-Han/karpathy-llm-wiki](competitors/astro-han-llm-wiki.md),
[Basic Memory](competitors/basic-memory.md), [bholmesdev/llm-knowledge-base-skills](competitors/bholmesdev-skills.md),
[Capacities](competitors/capacities.md), [claude-obsidian](competitors/claude-obsidian.md),
[ConardLi/rag-skill](competitors/conardli-rag-skill.md), [Foam](competitors/foam.md),
[Karpathy LLM Wiki gist](competitors/karpathy-gist.md), [Khoj](competitors/khoj.md),
[Letta](competitors/letta.md), [Logseq](competitors/logseq.md), [mdkb](competitors/mdkb.md),
[Mem0 / OpenMemory MCP](competitors/mem0.md), [obsidian-second-brain](competitors/obsidian-second-brain.md),
[Obsidian](competitors/obsidian.md), [OKF](competitors/okf.md), [Open Knowledge CLI](competitors/open-knowledge.md)
([снимок](competitors/openknowledge-cli-skill.md)), [Open Notebook](competitors/open-notebook.md),
[OpenKB](competitors/openkb.md), [QMD](competitors/qmd.md), [Quartz](competitors/quartz.md),
[RAGFlow / Dify / FastGPT](competitors/ragflow-dify-fastgpt.md), [SilverBullet](competitors/silverbullet.md),
[SiYuan](competitors/siyuan.md), [Tana](competitors/tana.md), [Trilium](competitors/trilium.md),
[vanillaflava/llm-wiki-skills](competitors/vanillaflava-skills.md), [Zep / Graphiti](competitors/zep-graphiti.md).

## Аудит CLI — 2026-12-06/07

Полный аудит справочника CLI (130 команд и атрибуты, прогоны + сверка с кодом).
Все 17 новых отчётов открыты (статус — в front matter каждого):

> Аудит шёл в параллельной ветке и пришёл в `master` под номерами BUG-086…102, уже занятыми
> репортами ветки SDD-плана. При слиянии 2026-12-07 отчёты аудита перенумерованы в
> BUG-108…124 (таблица соответствий и предложение, как исключить такие столкновения, —
> [bug-parallel-branches-collide-bug-numbers](bugs/archive/bug-parallel-branches-collide-bug-numbers.md)); [[bug-if-hash-token-differs-per-command]] склеен с
> [[bug-cas-token-differs-docs-status-tags-set]] как дубликат.

- [bug-incomplete-command-call-returns-descriptor: неполный вызов команды отдаёт дескриптор с ok:true/exit 0 (capabilities.py:281-294)](bugs/bug-incomplete-command-call-returns-descriptor.md) — `major`, open.
- [bug-blame-silent-empty-for-missing-path: blame молча пуст для несуществующего пути/секции](bugs/archive/bug-blame-silent-empty-for-missing-path.md) — `minor`, fixed.
- [bug-change-open-preview-id-unresolvable: превью change open возвращает не резолвящийся change_id](bugs/archive/bug-change-open-preview-id-unresolvable.md) — `minor`, fixed.
- [bug-docs-read-section-inline-code-headings: docs read --section не находит заголовки с инлайн-кодом](bugs/bug-docs-read-section-inline-code-headings.md) — `minor`, open.
- [bug-cas-token-differs-docs-status-tags-set: разнобой CAS у пишущих команд (+ карта CAS)](bugs/bug-cas-token-differs-docs-status-tags-set.md) — `minor`, open.
- [bug-change-open-archive-schema-violating-files: change open/archive материализует файлы, нарушающие схему; каскад блокирует move](bugs/archive/bug-change-open-archive-schema-violating-files.md) — `major`, fixed.
- [bug-change-revert-empty-change-revision-unknown: change revert пустого изменения → history.revision_unknown](bugs/archive/bug-change-revert-empty-change-revision-unknown.md) — `minor`, fixed.
- [bug-sync-outside-git-empty-before-revert-impossible: sync вне git-бэкенда пишет событие с пустым before — revert невозможен](bugs/bug-sync-outside-git-empty-before-revert-impossible.md) — `major`, open.
- [bug-plan-apply-saved-preview-no-apply-flag: plan apply сохранённого превью применяет сразу, флага --apply нет](bugs/bug-plan-apply-saved-preview-no-apply-flag.md) — `minor`, open.
- [bug-saved-plan-pinned-to-argv-root: сохранённый план прибит к root из argv — --root молча игнорируется](bugs/bug-saved-plan-pinned-to-argv-root.md) — `minor`, open.
- [bug-validate-diagnostics-in-envelope-only: validate: диагностики в конверте, result — только сводка](bugs/bug-validate-diagnostics-in-envelope-only.md) — `minor`, open.
- [bug-records-query-as-of-truth-time-only: records query --as-of — фильтр времени правды, не прошлое содержимое](bugs/bug-records-query-as-of-truth-time-only.md) — `docs`, open.
- [bug-sdk-idempotent-replay-missing-generation-id: SDK idempotency-replay: prior-итог с null generation_id/corpus_digest](bugs/bug-sdk-idempotent-replay-missing-generation-id.md) — `docs`, open.
- [bug-docs-tree-view-fallback-info-only: docs tree --view fallback: сигнал только info-диагностикой](bugs/bug-docs-tree-view-fallback-info-only.md) — `docs`, open.
- [bug-revert-range-conflict-reports-applied: revert при range_conflict: ok:true+applied:true с одним warning](bugs/bug-revert-range-conflict-reports-applied.md) — `minor`, open.
- [bug-types-list-default-limit-truncates: types list без --limit усекает до 100](bugs/bug-types-list-default-limit-truncates.md) — `docs`, open.
- [bug-stale-result-summary-only: stale: result {path: null, stale: N}, детали в diagnostics](bugs/bug-stale-result-summary-only.md) — `docs`, open.
- [bug-docs-move-wikilink-ambiguous-record-twin: docs move — move.wikilink_ambiguous при одноимённой записи records/documents](bugs/archive/bug-docs-move-wikilink-ambiguous-record-twin.md) — `minor`, fixed.

Открыты также Windows/harness-репорты ранних аудитов: [[bug-cli-not-reachable-from-harness]], [[bug-no-runtime-contract-for-windows-wsl-harness]], [[bug-unicode-encode-error-windows-stdout]], [[bug-windows-path-separator-test-failure]], [[bug-cli-returns-windows-paths-with-backslash]], [[bug-history-revert-line-endings-windows]], [[bug-history-tests-windows-chmod-line-endings]] (проверка требует Windows-харнесса). Итого по корпусу: 101 репорт, open: 24, fixed: 76, duplicate: 1.

## Глоссарий

[DATA_ROOT](../core/glossary/data-root.md) · [doc_type](../core/glossary/doc-type.md) · [dir_type](../core/glossary/dir-type.md) ·
[entity_type](../core/glossary/entity-type.md) · [relation_type](../core/glossary/relation-type.md) ·
[Диагностика](../core/glossary/diagnostic.md) · [Конверт ответа](../core/glossary/envelope.md) ·
[Поколение индекса](../core/glossary/generation.md) · [WritePlan](../core/glossary/write-plan.md) ·
[Зарезервированное имя](../core/glossary/reserved-basename.md)

## Записи и данные

- Записи: `records/documents/` (каталог документов), `records/decisions/`, `records/metrics/`, `records/terms/`, `records/guides/`, `records/competitors/`, `records/requirements/`, `records/capabilities/`, `records/agent_flows/` и записи кода (`code_modules`, `cli_commands`, `diagnostics`, `config_options`, `test_suites`).
- **Справочник сущностей** — 10 терминов глоссария (`term:<slug>`, витрины `core/glossary/*.md`,
  определение и алиасы в записи): [term:envelope](records/terms/envelope.json),
  [term:dir-type](records/terms/dir-type.json), [term:doc-type](records/terms/doc-type.json),
  [term:entity-type](records/terms/entity-type.json), [term:relation-type](records/terms/relation-type.json),
  [term:data-root](records/terms/data-root.json), [term:diagnostic](records/terms/diagnostic.json),
  [term:generation](records/terms/generation.json), [term:reserved-basename](records/terms/reserved-basename.json),
  [term:write-plan](records/terms/write-plan.json). `records read --id term:<slug>` —
  запись с `mentioned_in`; `relations tree --from term:<slug>` — витрина и `part_of`.
- CSV-инвентарь: [docs-inventory.csv](attachments/docs-inventory.csv) (пути сверены после приёма 2026-12-09: 95 строк; пути от `projects/todoc/`, скилы ядра — `../core/…`; копии, удалённые приёмом, сняты).
- Выгрузка глоссария в Rasa: `todoc interop export --kind rasa` (артефакт в ответе, в базе не хранится); входящие: [очередь разборки](inbox/triage-queue.md).
- Справочники: [как читать демо](references/how-to-read-this-demo.md), [token economy](references/token-economy.md), [контракт CLI](references/agent-contract.md).
- Заметки (`notes/`, тип `note` — одно непроверенное утверждение, исход verified / refuted / promoted):
  [для маленького корпуса одно чтение дешевле циклов поиска](notes/small-corpus-read-vs-search.md) — open;
  [окно миграции синонимов не определено](notes/deprecation-window-open.md) — open;
  [чек-лист чистого кода разошёлся с кодом](notes/clean-code-checklist-drift.md) — open;
  [основание отказа от `require_change_for_multi_file` устарело](notes/require-change-multi-file-premise.md) — open.

## Веб-панель

Локальная веб-панель поверх CLI: `python3 packages/panel/run.py --root demo`
(см. `packages/panel/README.md` в репозитории). localhost-only,
без авторизации; мутации — preview→Apply (CAS); агентам работать CLI, панель —
человеческая витрина.

## Аудит Codex — 2026-11-28

Новые отчёты комплексного аудита; статус каждого — в его front matter.
- [bug-malformed-relation-target: Неверная форма target отношения обрушает валидацию](bugs/archive/bug-malformed-relation-target.md) — `major`, fixed.
- [bug-invalid-utf8-search-crash: Поиск падает на файле с невалидным UTF-8](bugs/archive/bug-invalid-utf8-search-crash.md) — `major`, fixed.
- [bug-edit-preview-invalid-ops: Preview правки одобряет неисполнимый патч](bugs/archive/bug-edit-preview-invalid-ops.md) — `major`, fixed.
- [bug-zero-limit-search-cursor: Нулевой limit зацикливает курсор поиска](bugs/archive/bug-zero-limit-search-cursor.md) — `minor`, fixed.
- [bug-create-only-concurrent-overwrite: Конкурентное создание нарушает гарантию create-only](bugs/archive/bug-create-only-concurrent-overwrite.md) — `critical`, fixed.
- [bug-index-publish-loses-snapshot: Сбой rename при публикации уничтожает предыдущий снимок индекса](bugs/archive/bug-index-publish-loses-snapshot.md) — `major`, fixed.
- [bug-contract-tests-missing-nested-leaves: Контрактные тесты пропускают вложенные команды flow](bugs/archive/bug-contract-tests-missing-nested-leaves.md) — `minor`, fixed.
- [bug-current-docs-search-csv-drift: Актуальная справка описывает отменённое поведение поиска и CSV](bugs/archive/bug-current-docs-search-csv-drift.md) — `docs`, fixed.
- [bug-unknown-search-filter-silent-empty: Неизвестный --type/--within в docs search даёт тихий пустой результат](bugs/archive/bug-unknown-search-filter-silent-empty.md) — `major`, fixed, friction.
- [bug-no-tag-listing-or-record-filter: Нужна CLI-команда для списка тегов и фильтра записей по тегу (команды нет)](bugs/archive/bug-no-tag-listing-or-record-filter.md) — `major`, fixed, friction.
- [bug-open-bugs-list-not-discoverable: Обзор открытых баг-репортов не получается одной командой](bugs/archive/bug-open-bugs-list-not-discoverable.md) — `minor`, fixed, friction + token_overrun.
- [bug-routing-docs-gap: Инструкции и маршрутизация скилов не выводят на обзор статусов](bugs/archive/bug-routing-docs-gap.md) — `minor`, fixed, friction + token_overrun.
- [bug-refresh-demo-state-broken: tools/refresh_demo_state.py не запускается и расходится с demo-копиями](bugs/bug-refresh-demo-state-broken.md) — `minor`, triaged (рецидив), friction + token_overrun.
- [bug-status-filter-pipe-rejected: docs list --status не принимает альтернативы через pipe](bugs/archive/bug-status-filter-pipe-rejected.md) — `minor`, fixed, friction + token_overrun.
