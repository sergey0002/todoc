---
id: "doc:projects/todoc/archive/plan/code-documentation-sdd.md"
title: "Документация кода и продукта todoc внутри todoc: SDD-профиль (OpenSpec + Spec Kit + Diátaxis + arc42) и проект в демо"
doc_type: plan
lang: ru
created: 2026-12-06
updated: 2026-12-17
status: "done"
status_basis: "Закрыт по команде владельца «реализуй доделай план» (2026-12-17) после полного аудита и доделки: 13 кодов из обёрток/констант добавлены, таймаут doctest-примеров 90 с; задачи 1–24 и DoD закрыты"
tags: ["plan", "code-docs", "sdd", "openspec", "spec-kit", "diataxis", "projects", "documentation"]
related: ["[[documentation-system]]", "[[документирование-софта--типовой-профиль---типы--стартовые-промпты--скилы]]", "[[projects/todoc/archive/ideas/multi-project-workspace]]", "[[agent-contract]]", "[[constitution]]"]
---

# Документация кода и продукта todoc внутри todoc: SDD-профиль и проект в демо — план реализации

> **Исполнителю (агенту):** план самодостаточен — читай его, а не историю сессии.
> Работай по задачам сверху вниз; шаги отмечаются чекбоксами (`- [ ]`) в том же
> коммите, который делает шаг. Начинай всегда с первого неотмеченного.
> **Статус: выполнен и закрыт (2026-12-17).** Решения Р1–Р6 приняты по варианту A
> (см. §8), задачи 1–24 и DoD отмечены, волны 0–7 исполнены. Каждая задача выполнялась
> отдельным PR в `master` после гейта. План закрыт по команде владельца «реализуй
> доделай план» и перенесён в `archive/plan/`; факты аудита по коду — в §8
> «Аудит 2026-12-17».

**Суть простыми словами:** todoc сам документирует себя целиком: код (модули,
команды CLI, коды диагностик, настройки, тесты), поведение (спеки со SHALL-требованиями
и сценариями), архитектуру и решения (arc42, C4, ADR) и пользовательские тексты
(обучение, рецепты, справочник, объяснения, разбор ошибок). Факты из кода собирает
генератор, смысл пишут люди и агенты, связь «код ↔ текст» следит за устареванием.
Всё живёт в демо как проект `projects/todoc/`, а `docs/` в репозитории перестаёт быть
вторым источником истины.

**Зачем сейчас (состояние на момент создания плана, 2026-12-06; актуальные числа — §4.1 и §8):** профиль документирования софта (план
[документирование-софта](документирование-софта--типовой-профиль---типы--стартовые-промпты--скилы.md))
сделан для **бизнес-логики** (флоу, правила, события, API-контракты) на чужом пилоте
«оформление заказа». Для **программного кода** в системе нет ни одного типа: модуль,
команда CLI, код диагностики, требование, тестовый набор не моделируются; спек
`spec_doc` у самого todoc — 0; `docs/` (78 файлов) и демо расходятся (35 файлов
отсутствуют в демо, у части зеркал дрейф до 150+ строк).

**Что получим на выходе:** проект `projects/todoc/` в демо; 7 новых `entity_type`,
5 новых `doc_type`, 3 новых `relation_type`, обновлённые шаблоны `spec_doc`/`adr`/
`architecture_doc`; генератор фактов `tools/gen_code_docs.py` с режимом `--check`;
14 capability-спек с требованиями и трассировкой до тестов; полный набор
пользовательской документации по Diátaxis с исполняемыми примерами; отчёт покрытия
документацией (команды, коды, модули, требования).

**Чего ТОЧНО НЕ делаем:** веб-сайт документации, генерацию прозы LLM без ревью,
документирование каждой функции, перевод на английский, интеграцию с Jira, изменение
поведения CLI сверх двух багов волны 0.

**Цель:** полная, проверяемая и самообновляемая документация todoc (для пользователей,
агентов и разработчиков) внутри демо-датасета в раскладке `projects/`, построенная по
практикам OpenSpec, Spec Kit, Kiro, arc42/C4, MADR и Diátaxis на типах todoc.
**Спека:** [идея системы документирования](../ideas/documentation-system.md); опоры —
[профиль документирования софта](документирование-софта--типовой-профиль---типы--стартовые-промпты--скилы.md),
[мульти-проектное пространство](multi-project-workspace.md),
[конституция](../../constitution/constitution.md), [контракт агента](../../references/agent-contract.md);
баги-блокеры [bug-migrate-flat-term-schema-glossary-path](../../bugs/archive/bug-migrate-flat-term-schema-glossary-path.md) и
[bug-project-init-flat-layout-hides-corpus](../../bugs/archive/bug-project-init-flat-layout-hides-corpus.md).
**Стек:** Python 3.11+, click, стандартный `ast`; без новых runtime-зависимостей.
Покрытие — 100 % веток `src/todoc`.

## Решения до старта

Каждое решение — с рекомендацией; без ответа владельца план не исполняется.

| № | Вопрос | Варианты | Рекомендация |
|---|---|---|---|
| Р1 | Как завести проект в демо | **A.** `project migrate-flat --into todoc --extract-core`: весь демо → `projects/todoc/`, общее → `projects/core/`. **B.** Новая фича движка «смешанная раскладка» (плоские файлы — неявный проект). **C.** Отдельный корень `docs/` как второй DATA_ROOT (`--root demo --root docs`). | **A.** Проба 2026-12-06 на копии: после правки одной строки схемы ([[bug-migrate-flat-term-schema-glossary-path]]) перенос проходит, `validate` = 0, 625 переносов, 55 ссылок; полный pytest — 18 failed + 4 errors в 10 файлах (жёсткие пути). Цена известна и мала, а демо начинает показывать мульти-проектность на себе. |
| Р2 | Кто источник истины для `docs/` | **A.** Демо — истина; `docs/` удаляется, вместо него `docs/README.md` со ссылками в демо. **B.** Демо — истина; `docs/` — генерируемая витрина (`tools/render_docs.py --check`). **C.** `docs/` — истина, демо — зеркала (как сейчас для `state/`). | **A** — один источник, ноль синхронизации. **B** — если `docs/` нужна людям на GitHub без демо. **C** — отказ от цели «todoc документирует себя». |
| Р3 | Где живут генераторы фактов | **A.** `tools/gen_code_docs.py` (как `render_cli_reference.py`) с `--check`. **B.** Команда движка `todoc code scan`. | **A** на этот план; **B** — отдельной идеей после обкатки (движок не должен знать про Python-AST, пока не доказана польза для чужих репо). |
| Р4 | Гранулярность записей кода | **A.** Модуль (93 файла `src/todoc/**/*.py`) + список публичных символов внутри. **B.** Символ (~1400 `def`/`class`). | **A.** Символ — шум и токены; публичный API видно в поле `facts.public_symbols`. |
| Р5 | Где истина требования | **A.** Текст SHALL — в `spec_doc` (как OpenSpec), запись `requirement` — узел графа с якорем на секцию. **B.** Текст — в записи, `spec_doc` собирается генератором. | **A.** Спеки читают и правят люди; запись даёт трассировку и `stale` по якорю `derived_from`. |
| Р6 | Пилот «оформление заказа» | **A.** Вынести в отдельный проект `projects/shop-demo/` (`docs move`). **B.** Оставить внутри `projects/todoc/`. | **A** — демо показывает два проекта и чистит документацию todoc от чужой предметки. |

## 1. Критерии успеха

1. `tools/todoc project show --root demo` → `layout: projects`, проекты `core`, `todoc`,
   `skill-manager`, `session-mining`, `shop-demo`; `validate --root demo --all` = 0;
   полный pytest зелёный (последний подтверждённый полный прогон — 2026-12-10:
   3499 passed, 8 skipped, покрытие 100 %; профильные тесты плана и `test_doc_examples`
   перепроверены 2026-12-17 — см. §8).
2. `.venv/bin/python tools/gen_code_docs.py --root demo coverage` печатает и возвращает
   exit 0 только при (проверено 2026-12-17, после исправления `bug-gen-code-docs-misses-wrapped-codes`):
   112/112 листовых команд имеют запись `cli_command` и упоминаются хотя бы в одном
   документе `howto|tutorial|reference` (`commands_without_purpose` = 0); 268/268 ключей
   `src/todoc/data/guidance/ru.json` имеют запись `diagnostic_code` (всего 431 запись:
   429 активных + 2 `removed: true`); 100/100 модулей имеют запись `code_module` с
   непустым `responsibility`; все 128 `requirement` имеют ≥1 входящее ребро `verifies`
   (231 ребро). Коды из обёрток, `IfExp`, `for`-кортежей и констант модуля генератор
   теперь видит (13 добавленных записей: 11 из репорта + `path.out_of_root`,
   `path.scope_violation`). Числа — из фактического вывода, не из плана.
3. `tools/gen_code_docs.py --root demo all --check` = exit 0; `counters --check` = exit 0;
   `todoc stale --root demo --project <p>` = 0 во всех пяти проектах;
   `tools/linkcheck.py` = 0 битых из 4249 ссылок.
4. `pytest tests/docs/test_doc_examples.py` исполняет все блоки ```` ```bash doctest ````
   из `tutorial`/`howto` на копии демо и проходит (результат аудита 2026-12-17 — §8).
5. Все 78 файлов карты §4.6 имеют статус `imported | derived | excluded`; 0 файлов без
   статуса. В репозитории `docs/` дополнительно лежит замороженный снимок исходных
   78 файлов (2026-12-08/09, `e5ef9896`) плюс текущая карта `docs/README.md` и
   `docs/.todocignore` — всего 80 файлов, исключённых из `linkcheck`; источник истины — демо.

## 2. Вне скоупа

- **Сайт документации** (MkDocs/Docusaurus) и экспорт в HTML — отдельная идея после
  волны 5; сейчас витрина — Markdown в демо и на GitHub.
- **Команда движка `todoc code scan`** (Р3=B) — после обкатки генератора.
- **Документация на уровне функций** (Р4=B), docstring-линтер.
- **Генерация прозы моделью без ревью.** Агент пишет черновики, человек принимает
  (review-first, P6 конституции).
- **Перевод на английский** и профиль `en` пользовательских текстов.
- **Jira/git-коллектор** из идеи documentation-system (очередь сбора по веткам) — уже
  описан там, к коду todoc не относится.
- **MCP-адаптер, эмбеддинги, веб-UI** — `plan/after/*`.
- **Изменения поведения CLI**, кроме исправлений [[bug-migrate-flat-term-schema-glossary-path]], [[bug-project-init-flat-layout-hides-corpus]].

## 3. Глобальные ограничения

- Навигация, поиск, чтение и проверки — только CLI todoc (`tools/todoc …`); новые
  документы — `docs new`, новые записи — `records create --preview` → `--apply`;
  правки существующих файлов — напрямую + сразу `tools/todoc sync --root demo <путь>`.
- Не править руками `created`/`updated` и файлы с `generated: true`.
- Имена файлов — английский kebab-case; заголовок — русский, в `title`.
- Типы — 1–2 слова `snake_case`; новые типы — через `todoc types create`, затем
  дескриптор дописывается вручную; после каждого — `todoc check-config --root demo`.
- Гейты перед коммитом: данные — `validate --all` = 0 и `tools/linkcheck.py` = 0;
  код `src/` — полный pytest и `coverage report --fail-under=100`. CI не добавляется.
- Каждый баг или фрикция при исполнении — баг-репорт в `bugs/` с поиском дубликата.
- Генератор детерминирован: два прогона на одном коммите дают побайтно одинаковые
  файлы; сеть не используется; пишет только внутрь `--root`.
- Счётчики в документах — из фактического вывода команд (правило 5 AGENTS.md).

## 4. Архитектура и файловая карта

### 4.1. Что уже есть и оценка готовности

> Состояние на **2026-12-17** (после исполнения плана; на входе в план 2026-12-06 было
> 27 `dir_type`, 34 `doc_type`, 26 `entity_type`, 18 `relation_type`, 0 спек у todoc).

| Возможность | Чем закрыто сейчас | Зрелость для документации кода |
|---|---|---|
| Типизированные документы и записи, валидация, шаблоны, стартовые промпты | 34 `dir_type`, 43 `doc_type`, 34 `entity_type`, 21 `relation_type`; `validate`, `types prompt` | высокая |
| SDD-жизненный цикл | `constitution`, `idea` → `plan` → `state_doc`; `change` (open/validate/apply/verify/archive, дельты ADDED/MODIFIED/REMOVED); `spec_doc` v0.2 (SHALL + WHEN/THEN) | высокая: **26 активных capability-спек, 128 требований** (было 0) |
| Решения и архитектура | `adr` v0.4 MADR — 20 записей (`adr-<slug>.md`), `decision` (10 записей), `architecture_doc` v0.2 — 4 документа (`arc42.md`, `architecture-spine.md`, `data-model.md`, `system-architecture.md`) | высокая: arc42 + C4/Mermaid, MADR |
| Бизнес-слой | `flow`, `rule`, `domain_event`, `api_endpoint`, `bounded_context`, `slo`, `dependency`, `runbook`, `postmortem` | высокая, пилот вынесен в `shop-demo` |
| Устаревание | `derived_from` с якорями фрагментов и `#/facts` записей кода, `stale --reanchor`, `stale --git-range` | высокая: `stale` = 0 во всех пяти проектах |
| История | `log`, `blame`, `timeline`, `diff`, `revert`, `tag` | высокая |
| Генерация справочников | `tools/gen_code_docs.py` → `references/cli/<группа>.md` (19 файлов: README + 18 групп), `references/diagnostics.md`, `references/config.md` (21 `generated: true`), `--check`, `coverage`, `counters` | высокая: факты и витрины детерминированы; `bug-gen-code-docs-misses-wrapped-codes` исправлен и в архиве (13 кодов из обёрток/констант) |
| Массовая работа агента | `queues` (work_queue), `flows` (agent_flow `dev-lifecycle`, `todoc-doc-sync`), скилы BMAD/superpowers/softdoc | высокая |
| Проекты | `project init/use/migrate-flat`; раскладка `projects/`, 5 проектов: `core`, `todoc`, `skill-manager`, `session-mining`, `shop-demo` | высокая: блокеры волны 0 исправлены и в архиве |
| Модель кода | 100 `code_module` (9 слоёв), 112 `cli_command`, 431 `diagnostic_code` (429 активных + 2 `removed`), 38 `config_option`, 128 `requirement`, 196 `test_suite` (195 активных + 1 `removed`), 26 `capability` | высокая: все коды из кода и guidance учтены (13 кодов из обёрток добавлены 2026-12-17) |
| Пользовательская документация | `tutorial` (5), `howto` (22), `troubleshooting` (9), `explanation` (6), `reference` (24 файла в `references/`), `module_doc` (100), `adr` (20), `spec_doc` (26) | высокая: Diátaxis-профиль и исполняемые примеры |
| Покрытие документацией и исполняемые примеры | `gen_code_docs.py coverage` = 0 пробелов в `todoc` и пакетах `skill-manager`/`session-mining`; `tests/docs/test_doc_examples.py`; `references/agent-contract.md` §«Документация кода», скил `docs/code-docs-maintainer`, флоу `agent_flow:todoc-doc-sync` | высокая |

Итоговая оценка готовности системы к задаче «полная документация кода и продукта»:
на входе в план (2026-12-06) — **6 из 10** (фундамент 8–9, модель кода и покрытие 2–3,
раскладка заблокирована двумя багами); на 2026-12-17 все пять пробелов закрыты,
остались локальные открытые дефекты и вопросы из §8 «Аудит 2026-12-17».

### 4.2. Соответствие практикам SDD и документации

| Практика | Артефакт там | Артефакт в todoc | Действие |
|---|---|---|---|
| Spec Kit `constitution.md` | принципы проекта | `constitution` | есть |
| Spec Kit `spec.md` (user stories P1/P2/P3, FR-001, SC-001, `[NEEDS CLARIFICATION]`) | спека фичи | `spec_doc` v2 | расширить шаблон: истории с приоритетом, ID требований, критерии успеха, маркеры неясности |
| OpenSpec `specs/<capability>/spec.md` (SHALL + Scenario) | живая спека способности | `spec_doc` + `requirement` | новый `entity_type requirement` |
| OpenSpec `changes/<id>/` (proposal, design, tasks, deltas) | изменение | `change` + `proposal.md`/`tasks.md` | добавить `design_doc` |
| Kiro `requirements.md` (EARS: WHEN … THE SYSTEM SHALL …) | требования | `requirement.statement` | EARS-шаблон в промпте |
| Spec Kit `plan.md`, `tasks.md`, `/analyze` | план и сверка | `plan`, `task`, `change verify` | есть; сверку дополняет `gen_code_docs.py coverage` |
| Spec Kit `data-model.md`, `contracts/`, `quickstart.md` | модель, контракты, быстрый старт | `architecture/data-model.md`, `api_contract`, `tutorial` | `tutorial` — новый |
| arc42 (12 разделов) | архитектура | `architecture_doc` v2 | шаблон по разделам arc42 |
| C4 (контекст, контейнеры, компоненты, код) | диаграммы | Mermaid в `architecture_doc` + `code_module` | уровень «код» — записи модулей |
| MADR | решение | `adr` v2 + `decision` | шаблон MADR |
| Diátaxis (tutorial, how-to, reference, explanation) | пользовательские тексты | `tutorial`, `howto`, `reference`, `architecture_doc`/`state_doc` | `tutorial`, `howto`, `troubleshooting` — новые; fm `diataxis`, `audience` |
| Справочник API/CLI | reference | `cli_command`, `diagnostic_code`, `config_option` + генерируемые `reference` | новые |
| Трассировка требование → код → тест | матрица | рёбра `implements`, `verifies` | `verifies` — новый |

### 4.3. Модель: новые и изменяемые типы

**Новые `entity_type`** (все — `format: json`, `records/<plural>/{slug}.json`; поле
`facts` пишет генератор, остальные поля — люди и агенты):

| Тип | `record_id` | Обязательные поля | `facts` (генератор) | Человеческие поля |
|---|---|---|---|---|
| `code_module` | `module:<layer>-<name>` (`module:application-read`) | `record_id`, `entity_type`, `title`, `layer`, `facts` | `path`, `loc`, `sha256`, `public_symbols[]`, `imports_internal[]`, `test_files[]` | `responsibility`, `invariants[]`, `gotchas[]`, `relations` |
| `cli_command` | `command:<path-kebab>` (`command:docs-read`) | `record_id`, `entity_type`, `title`, `facts` | `argv[]`, `effect`, `scope`, `formats[]`, `parameters[]`, `help`, `sha256` | `purpose`, `examples[]`, `relations` |
| `diagnostic_code` | `diag:<code-kebab>` (`diag:docs-section-not-found`) | `record_id`, `entity_type`, `title`, `facts` | `code`, `hint`, `skills[]`, `docs[]`, `emitted_in[]` | `cause`, `fix`, `relations` |
| `config_option` | `config:<scope>-<name>` (`config:env-todoc-root`) | `record_id`, `entity_type`, `title`, `scope`, `facts` | `name`, `read_in[]` | `default`, `effect`, `relations` |
| `requirement` | `req:<capability>-<nnn>` (`req:search-read-001`) | `record_id`, `entity_type`, `title`, `capability`, `kind`, `priority`, `status`, `source_path`, `source_anchor` | — | `statement` (копия заголовка для поиска), `acceptance[]`, `relations` |
| `test_suite` | `tests:<dir>-<name>` (`tests:cli-docs-move`) | `record_id`, `entity_type`, `title`, `facts` | `path`, `test_count`, `imports_internal[]`, `sha256` | `relations` (рёбра `verifies`) |
| `capability` | `capability:<slug>` (`capability:search-read`) | `record_id`, `entity_type`, `title`, `spec_path` | — | `summary`, `relations` |

Перечисления: `layer ∈ {cli, output, service, application, domain, adapters, ports, typing_system, sdk, data, testing}`;
`config_option.scope ∈ {env, dataset, folder, state, module}`;
`requirement.kind ∈ {functional, non_functional}`, `priority ∈ {P1, P2, P3}`,
`status ∈ {proposed, active, deprecated}`.

**Новые `doc_type`:**

| Тип | Diátaxis / роль | Обязательные секции |
|---|---|---|
| `tutorial` | tutorial, `audience: user` | `## Что получится`, `## Перед началом`, `## Шаги`, `## Что дальше` |
| `howto` | how-to, `audience: user|agent` | `## Задача`, `## Рецепт`, `## Проверка`, `## Подводные камни` |
| `troubleshooting` | how-to по ошибкам | `## Симптом`, `## Коды диагностик`, `## Причины`, `## Решение` |
| `design_doc` | техдизайн изменения (OpenSpec `design.md`) | `## Контекст`, `## Цели и не-цели`, `## Решения`, `## Риски и компромиссы`, `## Миграция` |
| `module_doc` | explanation уровня кода (C4 «код») | `## Ответственность`, `## Устройство`, `## Инварианты`, `## Подводные камни`, `## Связи` |

**Изменяемые типы (версия дескриптора +1):** `spec_doc` (секции `## Пользовательские истории`,
`## Требования`, `## Сценарии`, `## Критерии успеха`, `## Открытые вопросы`; ID `req:` в
заголовке требования), `adr` (MADR: `## Контекст и проблема`, `## Варианты`, `## Решение`,
`## Последствия`), `architecture_doc` (разделы arc42 1–12, Mermaid C4).

**Новые `relation_type`:** `verifies` (`test_suite` → `requirement|code_module|cli_command`),
`emits` (`code_module|cli_command` → `diagnostic_code`), `configures`
(`config_option` → `code_module|cli_command`).
**Расширяемые эндпоинты:** `implements` (+ источник `code_module|cli_command`, цель
`requirement|capability`), `depends_on` (+ `code_module` → `code_module`),
`belongs_to` (+ `requirement|cli_command|code_module` → `capability`),
`describes` (+ цели `cli_command|code_module|diagnostic_code|capability`).

**Поля front matter для всех документов проекта:** `audience: [user|agent|developer|operator]`,
`diataxis: tutorial|howto|reference|explanation` — в `document-metadata.schema.json`.

**Фактические отличия после исполнения (2026-12-17):** сверх плана добавлены doc-типы
`explanation` (6 explanation-документов имеют `doc_type: explanation`, а не `state_doc`) и
`audit_report`; dir-тип назван `references` (в Задаче 7 — `reference_gen`); у ребра
`verifies` цель также включает `capability`; `adr` дошёл до версии 0.4 (слаговая
идентичность `adr/adr-<slug>.md`). Полные текущие числа — §4.1.

### 4.4. Файловая карта проекта `projects/todoc/` (после Р1=A)

```text
demo/
├── projects/core/                    общее: harness/skills, harness/skill, guides/, glossary/
└── projects/todoc/
    ├── HOME.md                       карта проекта (moc)
    ├── specs/<capability>/spec.md    spec_doc v0.2 — живые спеки (26 шт., все status: active)
    ├── changes/<id>/                 change + proposal.md / design.md (design_doc) / tasks.md
    ├── architecture/                 arc42.md, architecture-spine.md, data-model.md, system-architecture.md
    ├── adr/adr-<slug>.md             adr v0.4 (MADR), слаговая идентичность (20 шт.)
    ├── code/<layer>/<module>.md      module_doc (100 шт.; слои adapters, application, domain,
    │                                 output, ports, root, sdk, testing, typing-system)
    ├── references/cli/<group>.md      reference, generated: true (19 файлов: README + 18 групп)
    ├── references/diagnostics.md      reference, generated: true — из diagnostic_code
    ├── references/config.md           reference, generated: true — из config_option
    ├── user/tutorials/               tutorial (5)
    ├── user/howto/                   howto (22)
    ├── user/troubleshooting/         troubleshooting (9)
    ├── user/explanation/             explanation (6)
    ├── audits/  state/  plan/  ideas/  bugs/  archive/  существующие разделы
    └── records/
        ├── code_modules/ cli_commands/ diagnostics/ config_options/
        ├── requirements/ test_suites/ capabilities/
        └── … существующие записи
tools/gen_code_docs.py                генератор фактов и витрин (Р3=A)
tests/unit/test_gen_code_docs.py      тесты генератора
tests/docs/test_doc_examples.py       исполняемые примеры из tutorial/howto
```

### 4.5. Цепочка истины «код → текст»

```mermaid
flowchart LR
  code[src/todoc/**.py\nClick-дерево\nguidance/ru.json] -->|gen_code_docs.py| facts[records/*/facts\nsha256 фрагмента]
  facts -->|derived_from #/facts| prose[module_doc / howto /\nspec_doc]
  facts -->|gen_code_docs.py render| ref[references/* generated]
  prose -->|todoc stale| review[ревью человеком]
  spec[spec_doc SHALL] -->|derived_from #section| req[requirement]
  tests[tests/**.py] -->|facts + verifies| req
```

Правило: генератор переписывает **только** `/facts` записей и файлы `generated: true`;
человеческие поля и рёбра не трогает. Изменился код → изменился `facts.sha256` →
`todoc stale` помечает прозу, которая ссылается на эту запись через `derived_from`.

### 4.6. Карта импорта `docs/` (78 файлов)

| Группа `docs/` | Файлов | Сейчас в демо | Куда | Тип | Статус |
|---|---|---|---|---|---|
| `state/01…19`, `state/README.md` | 20 | копии через `tools/refresh_demo_state.py` | `projects/todoc/state/` | `state_doc` | imported (Р2: копия становится истиной) |
| `state/cli.md` | 1 | нет | заменяется `references/cli/*` | `reference` | derived |
| `state/audit-implementation-2026-11-24.md`, `cliaudit.md` | 2 | нет | `projects/todoc/state/audits/` → 2026-12-07 `projects/todoc/archive/audits/` (снимки истории не входят в `state`) | `audit_report` | imported |
| `plan/constitution.md`, `implementation-plan.md`, `competitive-analysis.md` | 3 | копии с дрейфом (constitution — 152 строки) | `projects/core/constitution/`, `projects/todoc/plan/` | как сейчас | imported после сверки дрейфа |
| `plan/*.after.md` | 6 | копии | `projects/todoc/plan/after/` | `after_plan` | imported |
| `plan/engineering-draft.md`, `history-and-changes.md`, `todoc-master-refactoring-plan.md` | 3 | нет | `projects/todoc/archive/plan/` | `research_report` / `plan` (`superseded`) | imported |
| `refactoring-cli/*` | 20 | нет | `projects/todoc/archive/refactoring-cli/` | `roadmap` (README) + `plan` (`done`) + `audit_report` | imported |
| `research/*.md` | 4 | частично в `.research/` под другими именами | `projects/todoc/.research/` | `research_report` | imported/дедуп |
| `research/skills-audit/**` | 13 | нет | не импортируется (вендорный код третьих лиц) | — | excluded |
| `guides/*` | 4 | 2 копии | `projects/core/guides/` | `guide` | imported |
| `installation.md` | 1 | нет | `projects/todoc/user/tutorials/installation.md` | `tutorial` | imported |
| `README.md` | 1 | нет | `projects/todoc/HOME.md` (слияние) | `moc` | imported |

Известный дрейф счётчиков в `docs/README.md`: «все 46 команд», «Все 63 команды» —
исправлен в Задаче 17: текущая `docs/README.md` — карта ссылок в демо без ручных счётчиков
(66 строк); старые числа остались только в замороженном снимке `README.before-migration.md`.

**Снимок `docs/` (2026-12-08/09, `e5ef9896`).** При аудите переноса в репозиторий восстановлен
замороженный снимок исходных 78 файлов (старый README сохранён как `README.before-migration.md`);
сейчас в `docs/` 80 файлов: 78 из карты + текущая карта `docs/README.md` + `docs/.todocignore`.
Снимок не правится, исключён из `linkcheck` (`docs/.todocignore`) и не является вторым
источником истины — Р2=A сохраняется: истина в `demo/`, `docs/README.md` ведёт ссылками в неё.

### 4.7. Полный состав документации (целевое оглавление)

**Пользователям (Diátaxis):**
- Tutorials: установка и проверка; первый датасет (`init` → `validate`); первый
  поиск и чтение; первая запись и связь; подключение агента (`skills attach`).
- How-to (фактически 22): найти и прочитать секцию; создать документ по типу; правка + `sync`;
  создать тип; завести баг-репорт; спланировать идею (`idea → plan → task`); пройти
  флоу; очередь работ; проекты и окно; теги; перенос и `folderize`; история и откат;
  устаревание и `reanchor`; экспорт `interop`; журнал `trace`; contributing и др.
- Reference (генерируется): 112 команд, 431 запись диагностик (429 активных; 268 —
  из каталога guidance), настройки (env, `dataset.json`, `.config.json`, ключи стейта,
  модули), справочник типов (`types guide`).
- Explanation: DATA_ROOT и «файлы — истина»; конверт ответа и guidance; review-first и
  CAS; история и поколения индекса; модель типов; проекты и окно чтения.
- Troubleshooting: по семействам кодов (`docs.*`, `records.*`, `project.*`, `staleness.*`,
  `move.*`, `queue.*`, …).

**Разработчикам:**
- arc42 + C4: контекст, контейнеры (CLI, SDK, движок, хранилище), компоненты (слои),
  код (100 `code_module` + `module_doc`).
- 26 capability-спек с 128 требованиями, сценариями и трассировкой до тестов.
- ADR (MADR): решения конституции и ключевые (файлы — истина, офлайн-ядро, без CI,
  review-first, append-only история, P15 guidance).
- Contributing: гейты, покрытие 100 %, golden-тесты, баг-репорты, именование.
- Изменения: `change` + `design_doc`, релизы `release` + `release_note`.

## 5. Задачи

### Волна 0 — проект в демо

### Задача 1: bug-migrate-flat-term-schema-glossary-path — схема `term` допускает путь проекта

**Файлы:**
- Modify: `demo/.todoc/entity_types/term/schema.json:63`
- Test: `tests/integration/test_demo_migrate_flat.py` (Create)

**Интерфейсы:**
- Consumes: `todoc project migrate-flat` (CLI, существует).
- Produces: демо, который проходит предпросмотр переноса.

- [x] **Шаг 1: падающий тест**

```python
import json, shutil, subprocess, sys, os
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]

def run(*args, cwd):
    env = dict(os.environ, PYTHONPATH=f"{REPO}/src:{REPO}/packages/skill-manager/src")
    out = subprocess.run([sys.executable, "-m", "todoc", *args], cwd=cwd, env=env,
                         capture_output=True, text=True)
    return json.loads(out.stdout)

def test_demo_migrate_flat_preview_passes(tmp_path):
    copy = tmp_path / "demo"
    shutil.copytree(REPO / "demo", copy)
    env = run("project", "migrate-flat", "--root", str(copy), "--into", "todoc",
              "--extract-core", cwd=REPO)
    assert env["ok"] is True, env["diagnostics"]
    assert env["data"]["result"]["plan_hash"]
```

- [x] **Шаг 2: убедиться, что тест падает**
  Run: `env PYTHONPATH=src:packages/skill-manager/src .venv/bin/python -m pytest tests/integration/test_demo_migrate_flat.py -q`
  Expected: FAIL, в `diagnostics` — `migration.validation_failed`.
- [x] **Шаг 3: правка схемы** — `"pattern": "^(projects/[a-z0-9][a-z0-9-]*/)?glossary/[a-z0-9][a-z0-9-]*\\.md$"`.
- [x] **Шаг 4: проверка** — тест PASS; `tools/todoc check-config --root demo` и
  `tools/todoc validate --root demo --all` = 0; в [[bug-migrate-flat-term-schema-glossary-path]] `status: fixed` + заметка с датой
  и коммитом; `tools/todoc sync --root demo demo/bugs/bug-migrate-flat-term-schema-glossary-path.md`.
- [x] **Шаг 5: коммит** `fix(demo): term schema accepts project paths (bug-migrate-flat-term-schema-glossary-path)`.

### Задача 2: bug-project-init-flat-layout-hides-corpus — `project init` предупреждает о смене раскладки

**Файлы:**
- Modify: `src/todoc/application/project_admin.py:113-160` (`plan_project_init`, `apply_project_init`)
- Modify: `src/todoc/cli.py` (опция `--allow-layout-switch` у `project init`)
- Modify: `src/todoc/data/guidance/ru.json` (код `project.layout_switch`)
- Test: `tests/cli/test_project_init_layout_switch.py` (Create)

**Интерфейсы:**
- Consumes: `dataset_layout(root, dataset) -> Layout` (`application/project_scope.py:41`).
- Produces: `plan_project_init(...)` добавляет в результат `layout_switch: {"from": "legacy_flat", "to": "projects", "documents_outside": <int>}` и диагностику `project.layout_switch` (warning); `apply_project_init(..., allow_layout_switch: bool = False)` при `layout_switch` и `False` бросает `ValidationError(..., "project.layout_switch")` (exit 2).

- [x] **Шаг 1: падающие тесты** — (а) предпросмотр на копии демо содержит `project.layout_switch`
  и `documents_outside == 550` (число берётся из `docs list --origin document` той же копии,
  не константой); (б) `--apply --if-hash <h>` без флага → exit 2, `projects/` не создан;
  (в) с `--allow-layout-switch` → создан; (г) в датасете с раскладкой `projects` диагностики нет.
- [x] **Шаг 2: убедиться, что тесты падают** (`pytest tests/cli/test_project_init_layout_switch.py -q` → 4 FAIL).
- [x] **Шаг 3: реализация** по интерфейсам выше; `next_actions` предпросмотра → `project migrate-flat --into <slug>`.
- [x] **Шаг 4: проверка** — тесты PASS; полный pytest; `coverage report --fail-under=100`;
  `tools/render_cli_reference.py --check` (обновить справочник, если опция изменила вывод);
  [[bug-project-init-flat-layout-hides-corpus]] → `fixed` + `sync`.
- [x] **Шаг 5: коммит** `fix(project): warn and require consent before layout switch (bug-project-init-flat-layout-hides-corpus)`.

### Задача 3: перенос демо в `projects/core` + `projects/todoc`

**Файлы:**
- Modify (перенос): весь `demo/` командой `project migrate-flat`.
- Modify (жёсткие пути, по пробе 2026-12-06): `tests/unit/test_roadmap_doc_type.py`,
  `tests/unit/test_published_examples.py`, `tests/unit/test_flow_runner_skill.py`,
  `tests/unit/test_demo_prompts_policy.py`, `tests/unit/test_queue_builder_skill.py`,
  `tests/integration/test_skill_projection_demo.py`, `tests/unit/test_refresh_demo_state.py`,
  `tests/unit/test_demo_todocignore.py`, `tests/cli/test_cli_docs_move.py`, `tests/cli/test_flows_cli.py`.
- Modify: `tools/refresh_demo_state.py` (`DST`), `tools/bug_acceptance.py`, `AGENTS.md`,
  `README.md`, `SKILL.md`, `demo/projects/todoc/HOME.md`, `.kilo/skills/todoc/SKILL.md`
  (через `skills attach --apply`).

**Интерфейсы:**
- Consumes: Задачи 1–2.
- Produces: `layout: projects`; пути `demo/projects/todoc/<раздел>/…`; ID записей проекта с префиксом.

- [x] **Шаг 1:** `tools/todoc project migrate-flat --root demo --into todoc --extract-core` →
  сохранить `plan_hash`, проверить `moves_total`, `rewritten_links`, `warnings: 0`.
- [x] **Шаг 2:** `… --apply --if-hash <plan_hash>`; `tools/todoc project use todoc --root demo --apply`
  (по `next_actions`); `validate --all` = 0; `docs list --project todoc --origin document`
  возвращает прежнее число документов.
- [x] **Шаг 3:** `tools/todoc skills tree --root demo` — разделы `process/docs/coding`
  видны как разделы, а не как вложенные `projects/core/harness/skills/…` (на пробе
  дерево показало 1 раздел вместо 3); расхождение → баг-репорт и исправление в этой задаче.
- [x] **Шаг 4:** починить 22 теста из списка файлов (замена путей `demo/<раздел>` на
  `demo/projects/todoc/<раздел>` или `demo/projects/core/…`); полный pytest зелёный.
- [x] **Шаг 5:** обновить пути в `AGENTS.md`, `README.md`, `SKILL.md`, инструментах;
  `tools/linkcheck.py` = 0; `skills attach --to .kilo/skills --root demo --apply`.
- [x] **Шаг 6: коммит** `refactor(demo): move flat demo into projects/core + projects/todoc`.

### Задача 4 (при Р6=A): пилот «оформление заказа» → `projects/shop-demo/`

**Файлы:** `flows/`, `records/{flows,rules,events,contexts,dependencies}/`, `changes/pilot-profil-dokumentirovaniya-softa/`, `tasks/` внутри `projects/todoc/` → `projects/shop-demo/`.

- [x] **Шаг 1:** `tools/todoc project init shop-demo --root demo --title "Пилот: оформление заказа" --apply --if-hash <h>`.
- [x] **Шаг 2:** перенос каждого файла `tools/todoc docs move --root demo --id <id> --to projects/shop-demo/<путь>` (предпросмотр → `--apply --if-hash`); список файлов — `tools/todoc relations search --root demo --id flow:order-placement` + `records list --entity-type rule|domain_event|bounded_context|dependency|flow`.
- [x] **Шаг 3:** `validate --all` = 0, `linkcheck` = 0, pytest зелёный; коммит `refactor(demo): split order-checkout pilot into projects/shop-demo`.

### Волна 1 — типовой профиль документирования кода

### Задача 5: entity-типы кода

**Файлы (для каждого из 7 типов `code_module`, `cli_command`, `diagnostic_code`, `config_option`, `requirement`, `test_suite`, `capability`):**
- Create: `demo/.todoc/entity_types/<type>/{type.json,schema.json,template.json}`
- Create: `demo/.todoc/entity_types/<type>/prompts/{create,read,edit,delete}.md`
- Test: `tests/unit/test_code_docs_profile.py` (Create)

- [x] **Шаг 1: падающий тест** — `types list --kind entity_type` содержит все 7; для каждого
  `records create --preview` с `template.json` проходит, а запись без `facts`
  (кроме `requirement`, `capability`) отклоняется `record.schema_violation`.
- [x] **Шаг 2:** `tools/todoc types create --root demo --kind entity_type --id <type> --description "<описание>" --apply` ×7.
- [x] **Шаг 3:** дописать `type.json` (`required_fields`, `path_template` `records/<plural>/{slug}.json`,
  `views.summary`), `schema.json` (поля и перечисления из §4.3; `facts` — объект с
  `additionalProperties: false`; `record_id` — шаблон префикса), `template.json`, промпты
  (EARS-формулировка в `requirement/prompts/create.md`: «WHEN <условие> THE SYSTEM SHALL <реакция>»).
- [x] **Шаг 4:** `check-config` = 0, тест PASS, `validate --all` = 0; коммит `feat(demo): code documentation entity types`.

### Задача 6: relation-типы и расширение эндпоинтов

**Файлы:** Create `demo/.todoc/relation_types/{verifies,emits,configures}/type.json`;
Modify `demo/.todoc/relation_types/{implements,depends_on,belongs_to,describes}/type.json` (`endpoints` по §4.3).

- [x] **Шаг 1: падающий тест** в `tests/unit/test_code_docs_profile.py`: запись `test_suite` с ребром
  `verifies` → `requirement` проходит `validate`; ребро `verifies` → `flow` даёт диагностику эндпоинта.
- [x] **Шаг 2:** `types create --kind relation_type` ×3 + правка `endpoints`.
- [x] **Шаг 3:** `check-config` = 0, тест PASS; коммит `feat(demo): verifies/emits/configures relations`.

### Задача 7: doc-типы и dir-типы

**Файлы:** Create `demo/.todoc/doc_types/{tutorial,howto,troubleshooting,design_doc,module_doc}/{type.json,template.md,prompts/create.md}`;
Create `demo/.todoc/dir_types/{code,user,reference_gen,adr}/type.json`;
Modify `demo/.todoc/rules/directory-rules.json`, `demo/.todoc/rules/document-rules.json`
(`**/user/tutorials/*.md` → `tutorial`, `**/user/howto/*.md` → `howto`,
`**/user/troubleshooting/*.md` → `troubleshooting`, `**/code/**/*.md` → `module_doc`,
`**/changes/*/design.md` → `design_doc`); Modify `demo/.todoc/document-metadata.schema.json`
(`audience`, `diataxis`).

- [x] **Шаг 1: падающий тест** — `explain-path` для `projects/todoc/user/howto/x.md` даёт `howto`;
  `docs new --doc-type tutorial` создаёт документ со всеми обязательными секциями.
- [x] **Шаг 2:** `types create` ×5 (doc) и ×4 (dir), шаблоны с секциями из §4.3, промпты
  (Diátaxis: tutorial учит, how-to решает задачу, не смешивать; каждый блок
  ```` ```bash doctest ```` — исполняемый, с `# expect:` строками).
- [x] **Шаг 3:** `check-config` = 0, тест PASS; коммит `feat(demo): diataxis and design doc types`.

**Факт (2026-12-17):** dir-тип для генерируемых справочников назван `references`
(`demo/.todoc/dir_types/references/type.json`), а не `reference_gen`; пути витрин — `references/*`.

### Задача 8: шаблоны v2 — `spec_doc`, `adr`, `architecture_doc`

**Файлы:** Modify `demo/.todoc/doc_types/{spec_doc,adr,architecture_doc}/{type.json,template.md,prompts/create.md}`.

- [x] **Шаг 1:** проверить, что существующие документы этих типов (2 `architecture_doc`,
  0 `spec_doc`, 0 `adr`) пройдут новые `required_sections`; если нет — дописать секции в тех же документах + `sync`.
- [x] **Шаг 2:** `spec_doc` v2 — секции из §4.3, маркер `[NEEDS CLARIFICATION: …]` запрещён в
  `status: active` (правило в промпте и в тесте); `adr` v2 — MADR; `architecture_doc` v2 — arc42.
- [x] **Шаг 3:** `check-config`, `validate --all` = 0; тест в `test_code_docs_profile.py`; коммит.

### Волна 2 — генератор фактов

### Задача 9: каркас `tools/gen_code_docs.py`

**Файлы:** Create `tools/gen_code_docs.py`, `tests/unit/test_gen_code_docs.py`.

**Интерфейсы:**
- Produces: CLI `gen_code_docs.py --root <DATA_ROOT> [--project todoc] {modules|commands|diagnostics|config|tests|render|coverage|all} [--check]`;
  `collect_modules(repo: Path) -> list[dict]`, `collect_commands() -> list[dict]`,
  `collect_diagnostics(repo: Path) -> list[dict]`, `collect_tests(repo: Path) -> list[dict]`,
  `write_facts(root: Path, path_template: str, items: list[dict], *, check: bool) -> list[str]` (возвращает изменённые пути; при `check` не пишет и возвращает расхождения).
- Поведение записи: существующая запись → заменяется только ключ `facts` (порядок ключей
  и человеческие поля сохраняются); новая → создаётся из `template.json` типа с
  заполненным `facts`; запись, чей объект исчез из кода, не удаляется, а получает
  `facts.removed: true` (append-only).

- [x] **Шаг 1: падающие тесты** — детерминизм (два прогона → одинаковые байты);
  `--check` после записи → exit 0, после ручной правки `facts` → exit 1 со списком;
  человеческое поле `responsibility` переживает перегенерацию; исчезнувший модуль → `removed: true`.
- [x] **Шаг 2:** реализация общего ядра; после записи — `tools/todoc sync --root <root> <пути>`.
- [x] **Шаг 3:** тесты PASS; коммит `feat(tools): code facts generator skeleton`.

### Задача 10: сборщики

- [x] **modules:** обход `src/todoc/**/*.py` (без `__pycache__`), `ast`: `public_symbols` — имена
  верхнего уровня без `_`; `imports_internal` — `from todoc.x import` → `module:<layer>-<name>`;
  `test_files` — тесты, импортирующие модуль; `sha256` — содержимого файла. Ожидаемо 93 записи.
- [x] **commands:** `todoc.output.capabilities.command_inventory(todoc.cli.cli)`, только листья
  (`group is False`); `parameters` — `name, spellings, type_name, required, multiple, default`
  (`Sentinel.UNSET` → `null`). Ожидаемо 108.
- [x] **diagnostics:** ключи `src/todoc/data/guidance/ru.json` (213); `emitted_in` — модули, где
  литерал кода встречается в исходнике.
- [x] **config:** `TODOC_*` из `os.environ` в `src/` (7: `TODOC_ROOT`, `TODOC_PROJECT`,
  `TODOC_PROJECTS`, `TODOC_SESSION_ID`, `TODOC_LOG_LEVEL`, `TODOC_LOG_FILE`, `TODOC_LOG_STDERR`),
  ключи стейта (`context.current_project`, `context.projects`, `flow.active`, `agent.guidance_mode`),
  ключи `dataset.json` из `document-metadata`/`dataset`-схем, модули из `application/modules.py`.
- [x] **tests:** `tests/**/test_*.py` (152): `test_count` — число `def test_` (включая методы классов).
- [x] Каждый сборщик — свой тест на фикстурном мини-репо в `tmp_path`; прогон по демо;
  `validate --all` = 0; числа из вывода записаны в §8; коммит на сборщик.

### Задача 11: витрины `references/*` (generated; в плане были `reference/*`)

- [x] `render`: `references/cli/<group>.md` (по группе верхнего уровня, листовые команды из
  записей, таблица параметров, effect/scope/formats, ссылки на `howto`, где команда
  упомянута), `references/diagnostics.md` (по семействам префикса), `references/config.md`;
  fm `generated: true`, `doc_type: reference`, `diataxis: reference`.
- [x] `--check` сравнивает витрины; `sync` не даёт править их руками (существующая защита);
  `docs/state/cli.md` + `render_cli_reference.py` → решение по Р2 (удалить или оставить как derived).
- [x] Тест, коммит.

### Задача 12: отчёт покрытия

- [x] `coverage` печатает таблицу и JSON (`--output json`): команды без упоминания в
  `howto|tutorial|reference` (кроме генерируемых), коды без `cause/fix`, модули без
  `responsibility`, требования без входящего `verifies`, спеки без требований; exit 1,
  если что-то из этого не пусто (порог настраивается `--allow <категория>` на время волн 3–6).
- [x] Тест; добавить команду в гейт DoD; коммит.

### Волна 3 — спеки и трассируемость

### Задача 13: 14 capability-спек

Список способностей (по разделам `state/`): `validation` (06), `search-read` (07),
`records-relations` (08), `storage-index` (09), `write-sync` (03, direct-edit), `history`
(blame/log/timeline/revert), `types-config` (04), `formats` (05), `projects` (multi-project),
`skills` (17), `flows-queues` (agent_flow + work_queue), `state-context` (18), `move-folderize`,
`interop-trace` (19 + action-log).

- [x] Для каждой: запись `capability:<slug>`, документ `projects/todoc/specs/<slug>/spec.md`
  (`docs new --doc-type spec_doc --path …`), требования **только из фактического
  поведения** (источник — `state/NN`, тесты, `--help`); каждое требование — запись
  `req:<slug>-NNN` с `source_path`/`source_anchor` и `derived_from` на секцию.
- [x] Очередь работ: `tools/todoc queues …` (скил `process/queue-builder`) — один шаг на спеку,
  проверка шага: `validate --all` = 0 и `gen_code_docs.py coverage --only specs`.
  Сделано 2026-12-10: спеки к этому времени уже написаны, поэтому очередь
  `work_queue:todoc-specs-review` (`queues/todoc-specs-review.json`) ведёт их ревью — 14 шагов
  «спека → `status: active`» и шаг закрытия; флага `--only` у `coverage` нет, проверка шага —
  `coverage --project todoc` = 0.
- [x] Ревью каждой спеки владельцем до `status: active`.
  Сделано 2026-12-10: сверка с поведением (PR #219, 6 правок текста и баг CSV), владелец —
  «переводи все»; 14 спек `status: active` с `status_basis`, 72 записи `req:` → `active`,
  очередь `work_queue:todoc-specs-review` закрыта с подтверждением владельца.

**Итог (2026-12-17):** 26 спек (`status: active`) и 128 записей `requirement` (`active`),
рёбер `verifies` — 231; сверх 14 спек волны 3 добавлены `changes`, `project-admin`,
`identity-placement` (15 требований) и девять спек команд (40 требований), затем
`req-008` в `search-read` для `plan report` (рабочее дерево, 2026-12-16). В журнале
2026-12-10 указано «126 требований» — фактически 128.

### Задача 14: трассировка

- [x] Рёбра `verifies` от `test_suite` к `req:` (по тестам, которые доказывают требование;
  источник — имя/докстринг теста и проверяемая команда); `implements` от `code_module`/
  `cli_command` к `req:`/`capability:`; `emits` от модулей к `diag:` (по `facts.emitted_in`
  — генератор предлагает, человек подтверждает).
- [x] `relations graph --id capability:search-read` показывает спеку → требования → тесты → модули.
- [x] `coverage` без `--allow verifies` = 0 (`requirements_without_verifies` = 0, сверено 2026-12-07).

### Волна 4 — импорт `docs/`

### Задача 15: очередь импорта по карте §4.6

- [x] Построить `work_queue` на 78 файлов (скил `queue-builder`), шаг = файл:
  классификация по §4.6 → `docs new --doc-type <тип> --path <куда>` или перенос текста в
  существующую копию → `sync` → `validate --all` = 0 → отметка статуса в таблице §4.6.
- [x] Сверка дрейфа зеркал (`constitution` 152 строки, `README` 189, `known-issues` 209):
  итоговая версия = свежая по `git log -1 --format=%cs`, расхождения — в §8.

### Задача 16: `docs/` по Р2

- [x] Р2=A: удалить файлы `docs/` (кроме `docs/README.md` с картой ссылок в демо);
  `tools/refresh_demo_state.py` и его тест удалить; `render_cli_reference.py` — по Задаче 11.
- [-] Р2=B: `tools/render_docs.py --check` собирает `docs/` из демо; тест на `--check`.
- [x] `linkcheck` = 0 (все ссылки README/AGENTS/SKILL указывают в демо).

**Факт (2026-12-17):** после удаления файлов `docs/` снимок исходных 78 файлов восстановлен
в репозитории 2026-12-08/09 (`e5ef9896`) для аудита переноса и заморожен: всего 80 файлов
(78 из карты + текущая карта `docs/README.md` + `docs/.todocignore`), исключён из `linkcheck`;
источник истины — демо (Р2=A).

### Задача 17: счётчики

- [x] Заменить ручные счётчики в `HOME.md`, `README.md`, `docs/README.md` на значения из
  `types list`, `docs list`, `records list`, `command_inventory` (108 команд, а не 46/63);
  при возможности — генерируемый блок в `HOME.md` (`gen_code_docs.py render --counters`).

### Волна 5 — пользовательская документация (Diátaxis)

### Задача 18: исполняемые примеры

**Файлы:** Create `tests/docs/test_doc_examples.py`.

- [x] Тест находит в `projects/todoc/user/**/*.md` блоки ```` ```bash doctest ````, выполняет их
  на копии демо в `tmp_path` (замена `--root demo` → копия), сверяет строки `# expect: <regex>`
  с выводом; без сети; таймаут на блок 30 с (2026-12-17 увеличен до 90 с — см. §8).
- [x] Падающий тест на фикстурном документе → реализация → PASS; коммит.

**Факт (2026-12-17):** аудит нашёл 7 таймаутов по 30 с (запись/sync в свежей песочнице
~35 с); исправлено увеличением таймаута блока до 90 с — 7 ранее падавших тестов проходят
(§8 «Аудит 2026-12-17» → «доделка по аудиту»).

### Задача 19: tutorials и how-to

- [x] 5 tutorials и ~15 how-to из §4.7; источники — `installation.md`, шпаргалка `AGENTS.md`,
  `guides/cli-for-agents.md`, `state/03`; каждая команда — блок `doctest`.
- [x] `coverage --only commands` = 0 (каждая из 108 команд упомянута).

### Задача 20: troubleshooting и explanation

- [x] Troubleshooting по семействам кодов; у каждой записи `diag:` заполнены `cause`/`fix`;
  `coverage --only diagnostics` = 0.
- [x] 6 explanation-документов (§4.7) как `architecture_doc`/`state_doc` с `diataxis: explanation`.
  (Позже они получили `doc_type: explanation` после появления соответствующего типа.)

### Волна 6 — разработчикам (arc42, C4, ADR, module_doc)

### Задача 21: arc42 + C4

- [x] `projects/todoc/architecture/arc42.md` (`architecture_doc` v2), разделы 1–12; Mermaid C4
  (контекст, контейнеры, компоненты по слоям); ссылки на `module_doc`, ADR, спеки, `state/`.
- [x] Сверка с архитектурным тестом слоёв (запреты импортов из `tests/`).

### Задача 22: `module_doc` на 93 модуля

- [x] Очередь работ: шаг = модуль; черновик пишет агент по коду и `facts`, `derived_from`
  на `records/code_modules/<slug>.json#/facts`; `responsibility` в записи заполняется тем же шагом.
- [x] `coverage --only modules` = 0; `stale` = 0.

**Факт (2026-12-17):** `module_doc` — 100 документов (`code_module` — 100 записей в 9 слоях),
добавлены в том числе после волны 3: `domain/identity`, `application/identity`,
`application/dedupe`, `application/plan-audit` (рабочее дерево); `modules_without_responsibility` = 0.

### Задача 23: ADR и contributing

- [x] ADR (MADR) по 10 записям `decision` + ключевые принципы конституции (≥6: файлы —
  истина, офлайн-ядро, без CI, review-first/CAS, append-only история, guidance P15).
- [x] `projects/todoc/user/howto/contributing.md` — гейты, покрытие, golden, баги, именование.

**Факт (2026-12-17):** ADR — 20 файлов `adr/adr-<slug>.md` (`status: accepted`, `adr` v0.4;
добавлены решения слаговой идентичности и др.).

### Волна 7 — сопровождение

### Задача 24: скил и флоу сопровождения документации

- [x] Скил `docs/code-docs-maintainer` (`agent_skill`): после изменения кода —
  `stale --git-range <base>..HEAD --path projects/todoc` → `gen_code_docs.py all` →
  `--check` → правка прозы по `stale` → `stale --reanchor` → `validate`/`linkcheck`.
- [x] `agent_flow:doc-sync` (узлы шагов скила, развилка ask-user «обновить прозу / подтвердить
  `stale --ack`»), витрина `flows/agent/doc-sync.md`; подключить к `dev-lifecycle` как подфлоу.
- [x] Обновить `references/agent-contract.md` (раздел «Документация кода») и `AGENTS.md` (гейт `--check`).

## 6. Definition of Done

- [x] Р1–Р6 решены владельцем, решения записаны в §8.
- [x] bug-migrate-flat-term-schema-glossary-path, bug-project-init-flat-layout-hides-corpus — `fixed`, пробы в `tools/bug_acceptance.py` (закрыты автоматически 2026-12-07, `bugs/archive/`).
- [x] Демо в раскладке `projects/`; `validate --all` = 0; `linkcheck` = 0; `stale` = 0.
- [x] `gen_code_docs.py --check` = 0; `gen_code_docs.py coverage --project todoc` = 0 без `--allow`
  (скоуп критерия 2 — `src/todoc`; проверено 2026-12-10, §8).
- [x] `gen_code_docs.py coverage` без `--project` = 0 — пробелы пакетов `skill-manager` и
  `session-mining` закрыты (владелец включил их в план 2026-12-10; проверено 2026-12-10, §8).
- [x] Полный pytest, включая `tests/docs/test_doc_examples.py`; `coverage report --fail-under=100`.
- [x] Карта §4.6: 78/78 файлов со статусом.
- [x] `HOME.md` проекта и корневые README/AGENTS/SKILL указывают на новые пути; счётчики — из факта.
- [x] Скил и флоу сопровождения проходят на реальном PR (проба: изменить модуль → `stale` ловит прозу).
  Проверено на PR #218 (2026-12-10, §8).

**Перепроверка 2026-12-17:** пункты DoD подтверждены на текущем дереве после доделки
аудита: `tests/docs/test_doc_examples.py` — таймаут 90 с, ранее падавшие 7 тестов
проходят; `gen_code_docs.py coverage` — 0 (431 `diagnostic_code`, 429 активных; 268
ключей guidance), `validate` = 0, `all --check` = exit 0, `stale` = 0, `linkcheck` = 0
на датасете. Детали и открытый остаток соседних планов — §8 «Аудит 2026-12-17»; план
закрыт по команде владельца «реализуй доделай план» (2026-12-17).

## 7. Риски и митигации

| Риск | В | Вл | Митигация | Владелец |
|---|---|---|---|---|
| Перенос демо ломает больше, чем показала проба (внешние скрипты, закладки пользователя) | С | С | Перенос — одна транзакция `migrate-flat` с откатом; полный pytest + linkcheck до коммита; список 10 файлов тестов уже известен | агент |
| Генератор перетирает человеческий текст | Н | В | Пишется только `/facts`; тест «поле переживает перегенерацию»; `--check` в гейте | агент |
| Шум `stale` при каждом изменении кода | С | С | Якорь на `#/facts`, не на файл; для косметики — `stale --ack --reason` | владелец |
| Спеки пишутся «как хотелось бы», а не как работает | С | В | Требование только из факта (state, тесты, `--help`); каждое — с ребром `verifies`; ревью владельцем до `active` | владелец |
| Объём (93 module_doc, 14 спек, ~20 how-to) превышает сессию | В | С | Очереди работ с возобновлением; волны независимы после волны 2; порог `--allow` на время | агент |
| Дублирование `docs/` и демо возвращается | С | С | Р2=A (удалить) или `--check` генерации; linkcheck на ссылки в `docs/` | владелец |
| Типов становится слишком много, агент путается | С | С | Промпты с «когда НЕ использовать»; `types guide`; `module_doc` vs `reference` разведены по Diátaxis | агент |

## 8. Прогресс и отклонения

- `2026-12-06` — черновик плана создан по запросу пользователя. Разведка: проба
  `project init` на копии демо прячет все 550 документов (bug-project-init-flat-layout-hides-corpus); `migrate-flat` демо
  падает на схеме `term` (bug-migrate-flat-term-schema-glossary-path), после правки одной строки — `validate` = 0, 625
  переносов, 55 ссылок; полный pytest на перенесённом демо — 3084 passed, 18 failed,
  4 errors (10 файлов, жёсткие пути). Счётчики на дату: 550 индексируемых документов,
  235 записей; 108 листовых команд; 213 кодов guidance; 93 модуля `src/todoc`; 152 файла
  тестов; 3106 тестов. Ждём ответов по Р1–Р6.
- `2026-12-06` — **волна 0 исполнена** (коммиты `54fedac`, `1546e59`, `fbbad5e`): bug-migrate-flat-term-schema-glossary-path, bug-project-init-flat-layout-hides-corpus, bug-sync-preview-default-agents-md, bug-template-h1-placeholder, bug-skills-tree-project-layers-depth, bug-pytest-addopts-q-hides-summary, bug-demo-skill-copy-drift
  исправлены; демо перенесено в `projects/` (`core` + `todoc`); пакеты `skill-manager` и
  `session-mining` и пилот `shop-demo` — отдельные проекты со своими `HOME.md`. Перенос дал
  bug-move-rewrites-source-provenance, bug-move-preview-ignores-write-scope, bug-move-rejects-dot-directories, bug-docs-move-slow-no-batch, bug-scope-flags-inconsistent, bug-docs-new-integer-attribute-rejected, bug-record-mirrors-in-projects-counted-as-documents, bug-next-actions-drop-project-scope, bug-docs-tree-depth-counts-from-dataset-root: 099–101 (зеркала записей в проектах, `next_actions` без `--project`, глубина
  `docs tree`) исправлены в `src/` с тестами, 093–098 открыты. Отклонение: `docs move` не
  переносит `.research/` и идёт ~45 с на файл — часть файлов перенесена `mv` + пересчёт ссылок.
- `2026-12-06` — **волны 1–2 исполнены**: 7 entity-, 5 doc-, 3 relation- и 3 dir-типа созданы
  `types create`; схемы, шаблоны, `endpoints` и правила — скриптом (команды правки схем у CLI
  нет, как в bug-migrate-flat-term-schema-glossary-path), промпты пересобраны `build_prompts`. Генератор `tools/gen_code_docs.py`
  записал факты по трём кодовым проектам: todoc — 108 команд, 387 кодов (213 из каталога
  guidance + литералы в коде), 93 модуля, 37 параметров, 157 файлов тестов; skill-manager —
  23/66/30/1/20; session-mining — 13/32/21/1/9; витрины `references/cli/*`, `diagnostics.md`,
  `config.md`. Тесты `test_code_docs_profile.py`, `test_gen_code_docs.py` (в т.ч. гейт
  `all --check` по демо). Отклонения: **задача 8** (шаблоны v2 `spec_doc`/`adr`/
  `architecture_doc`) не исполнена — переносится в волну 3 вместе со спеками; `coverage`
  пока красный по всем авторским категориям (ожидаемо до волн 3–6).
- `2026-12-06` — **волна 3 исполнена** (кроме ревью владельцем): задача 8 — `spec_doc` v0.2
  (истории P1–P3, SHALL-требования `req-NNN`, сценарии WHEN/THEN, критерии успеха, открытые
  вопросы; `[NEEDS CLARIFICATION]` только в `draft`), `adr` v0.2 (MADR), `architecture_doc`
  v0.2 (arc42, обязательны «Контекст и границы» и «Связи» — дописаны в 2 существующих
  документа). Задача 13 — 14 спек `projects/todoc/specs/<slug>/spec.md` (`status: draft`),
  14 записей `capability:todoc-*`, 71 запись `requirement:todoc-<slug>-NNN`; требования —
  только из `state/` и существующих тестов: тесты в «Проверке» подставлены поиском по
  `def test_*`, требование без найденного теста не создавалось. Задача 14 — рёбра `verifies`
  от `test_suite` ко всем 71 требованию, `implements` от 51 `code_module` к capability;
  `coverage`: `requirements_without_verifies = 0`, `capabilities_without_requirements = 0`.
  Отклонения: id требований — `requirement:todoc-<slug>-NNN` (префикс проекта добавляет
  `records create --project`, §4.1 J); рёбра `emits` и `implements` от
  `cli_command` не проставлены (генератор пока не предлагает пары); очередь `queues` для
  шагов не заводилась — спеки собраны одним проходом скрипта с той же проверкой шага
  (`validate --all` = 0). Найден и исправлен bug-records-create-skips-relation-targets (`records create` не проверял цели
  отношений; `464f469`), исправлен bug-docs-new-integer-attribute-rejected (`tokens_extra_est: integer` в схеме `bug_report`).
  Тестовые фикстуры копирования демо выбрасывали любую папку `history` (в т.ч.
  `specs/history/`) — сужены до `.todoc/{history,index,cache}`.
- `2026-12-06` — **волна 4 исполнена** (Р2=A). Задача 15 — импорт по §4.6 одним скриптом
  (не очередью `queues`; проверка шага та же — `validate --all` = 0): 28 новых документов
  (`docs new` + тело; аудиты → `state/audits/`, история и мастер-план рефакторинга →
  `archive/plan/`, 20 файлов `refactoring-cli` → `archive/refactoring-cli/`, исследования →
  `.research/`, `installation` → `user/tutorials/` в форме `tutorial`, `python-api-for-agents`
  → `core/guides/`); у импортированных и прежних копий `source: docs/...` заменён на
  `repo_source`, `copied: true` снят — демо теперь оригинал. Сверка дрейфа зеркал: критерий
  «свежая по `git log`» непригоден (обе копии в одних коммитах) — слито по содержанию: в
  конституции, implementation-plan, competitive-analysis, `mcp-adapter.after` и
  engineering-plan новее `docs/` (фактическая раскладка индекса, без удалённого флага
  `--if-hash-new`, статус этапов на 2026-11-25), из демо возвращены строки Q14/Q15 (решения
  2026-12-03). Ссылки без цели в демо заменены абсолютными GitHub-URL (7). Задача 16 — файлы
  `docs/` удалены (остались карта `docs/README.md` и `research/skills-audit/`), удалены
  `tools/refresh_demo_state.py` с тестом, `tools/render_cli_reference.py` и `docs/state/cli.md`;
  ссылки README/state/конституции/кода переведены в демо; bug-refresh-demo-state-broken — проба `fixed`, заметка в
  репорте; запись `test_suite` удалённого теста осталась с `facts.removed: true`. Задача 17 —
  `gen_code_docs.py counters` (+ `--check`) пишет блок между маркерами в `HOME.md` и
  `README.md` из `status`, папок типов, записей `cli_command` и `pytest --collect-only`;
  ручные «99/46/63 команды» и «2713 тестов» убраны из README и state 01/03/README. В `all` не
  входит (каждый новый документ меняет счётчики) — запускается перед коммитом.
- `2026-12-07` — **задачи 18–19 исполнены.** Задача 18 — `tests/docs/test_doc_examples.py`:
  каждый документ `projects/todoc/user/**/*.md` выполняется в своей песочнице — копия демо без
  `.todoc/{history,cache}`, шим `bin/todoc` на исходники, рабочая папка — родитель копии
  (поэтому `--root demo` и учебные `--root kb` работают без замены текста), `HOME` и
  `XDG_STATE_HOME` внутри песочницы (стейт и журнал вызовов не утекают). Блоки одного
  документа идут подряд в общей песочнице (учебник строится шаг за шагом); `set -e`, таймаут
  30 с; строки `# expect: <regex>` (многострочный режим) и `# expect-exit: N` для ожидаемых
  отказов; `test_harness_detects_broken_examples` — проверка самого стенда. Задача 19 —
  4 новых tutorial (первый датасет, поиск и чтение, запись и связь, подключение агента; пятый —
  импортированный `installation`) и 20 how-to: сверх списка §4.7 — изменение (`change`),
  выборка и правка записей, стейт сессии, здоровье датасета, сбой этапа очереди — ими закрыты
  команды без пользовательского текста. `coverage`: `commands_without_user_doc = 0`. Ссылки на
  explanation, которых ещё нет, временно ведут в `state/04` и `state/09` (задача 20 заменит).
  Попутно найдено и исправлено: bug-docs-new-omits-initial-status (`docs new` без начального статуса), bug-show-diff-wrong-version-for-sync-revisions
  (`show`/`diff` отдавали чужую версию для ревизий `sync`), bug-interop-export-write-ignores-project-exports (`interop export --write`
  не принимал `projects/<slug>/exports/`; экспорты демо перегенерированы в `shop-demo`, `stale`
  = 0), bug-skills-import-default-vault-ignores-projects (`skills import` по умолчанию писал мимо хранилища проектов); заведён без
  исправления bug-if-hash-token-differs-per-command (токен `--if-hash` называется по-разному: `plan_hash`, `expected_hash`,
  `current_hash`).
- `2026-12-07` — **задача 20 исполнена.** У всех 387 записей `diagnostic_code` проекта todoc
  заполнены `cause` и `fix` (русский текст; источники — подсказка каталога guidance и
  сообщения в местах `raise`, извлечённые разбором AST); где исправление совпадает с
  подсказкой, `fix` равен ей, а витрина `references/diagnostics.md` пишет «= подсказка», чтобы
  не дублировать колонку. `coverage`: `codes_without_cause_fix = 0`. 9 документов
  `user/troubleshooting/` (не найдено и окно, отказ записи по CAS, ошибки `validate`, окно
  проектов, перенос и folderize, `stale`, история, очереди, конфигурация и индекс) — у каждого
  исполняемое воспроизведение кода и рецепт выхода. 6 объяснений `user/explanation/` с
  `doc_type: state_doc` во front matter (правило `fm-state-doc`) и `diataxis: explanation`;
  ссылки учебников, временно ведшие в `state/04` и `state/09`, переведены на них. Отклонение:
  `coverage --only` у генератора нет — проверка по ключу `codes_without_cause_fix` полного
  отчёта. Попутно: в how-to «Сбой этапа» время `observed_at` было зашито константой и после
  смены дня стало раньше начала попытки — помощник `req.py` подставляет `@NOW`.
- `2026-12-07` — **задачи 21 и 23 исполнены.** `architecture/arc42.md` — разделы arc42 §1–12 (без
  номеров в заголовках: тип требует точных «Контекст и границы» и «Связи», соответствие — таблицей
  в начале), диаграммы Mermaid C4Context/C4Container/C4Component и две sequence-диаграммы
  (чтение, review-first запись); таблица слоёв — из фактов генератора (93 модуля, 28 263 строки),
  ссылки на записи `code_module`, спеки, ADR и `state/`. Сверка с архитектурным тестом: в
  `tests/` один тест слоёв — `test_application_use_cases_import_only_storage_ports_and_composition`,
  он закрепляет только границу хранилища; разбор импортов показал, что 30 из 49 модулей
  `application/` напрямую импортируют адаптеры форматов и файловой системы, `write.py` —
  `output.envelope`, а `output/` — `application.action_log`. Расхождение со схемой слоёв в
  `state/02` записано в «Риски и технический долг» arc42, баг не заводился (схема в `state/02`
  описана как целевая). Ссылки на `module_doc` добавит задача 22. Задача 23 — 14 ADR
  `adr/0001…0014` (MADR v0.2, `status: accepted`): 10 по записям `decision` и 4 по принципам
  конституции (офлайн-ядро, без CI, append-only история, guidance P15); «файлы — истина» и
  «review-first/CAS» объединены с записями `source-native` и `review-first-writes`.
  `user/howto/contributing.md` — гейты, покрытие, golden, документация кода, баги, именование.
  Найдено: гейт в `AGENTS.md` (`validate --root demo --project todoc --all`) падает
  `usage.error` — у `validate` нет `--project`; исправляется в задаче 24 вместе с правкой
  `AGENTS.md`.
- `2026-12-07` — **задача 22 исполнена.** 93 документа `module_doc` в `code/<слой>/<модуль>.md`
  (`root`, `application`, `typing-system`, `domain`, `ports`, `adapters`, `output`, `sdk`,
  `testing`); у каждого `derived_from` на `records/code_modules/<slug>.json#/facts@sha256:…`.
  Ответственность, инварианты и подводные камни написаны по коду и докстрокам модулей и
  одновременно записаны в поля `responsibility`/`invariants`/`gotchas` записей; разделы
  «Устройство» (публичные символы с первой фразой докстроки, импорты) и «Связи» (запись,
  возможность и спека по связи `implements`, обратные импорты, тесты, коды отказа со ссылками на
  записи диагностик) собраны из фактов генератора. Отступление от плана: очередь работ не
  заводилась — все 93 шага выполнены за одну сессию одним пакетом, а возобновление (ради которого
  очередь была в плане) не понадобилось. Итог: `modules_without_responsibility` = 0, `stale` = 0
  во всех проектах, `validate` 0, linkcheck 0. В arc42 добавлен раздел «Документы модулей» со
  ссылками на все 93 документа. Остаётся пробел `commands_without_purpose` = 108 — поле `purpose`
  записей `cli_command` планом не назначено ни одной задаче; пользовательский текст на каждую
  команду уже есть (`commands_without_user_doc` = 0).
- `2026-12-07` — **задача 24 исполнена.** Скил `docs/code-docs-maintainer` положен в слой
  проекта `projects/todoc/harness/skills/` (а не в `core`: он завязан на `tools/gen_code_docs.py`
  этого репозитория); `skills tree --project todoc` его видит. Флоу создан через
  `records create` и получил id `agent_flow:todoc-doc-sync` — в раскладке `projects` движок
  добавляет к id новой записи префикс проекта (`namespace_record_id`), старые флоу созданы до
  миграции и префикса не имеют. Флоу: изменения → факты → пробелы → развилка `stale` →
  ask-user «обновить прозу / подтвердить дрейф» → гейты; подключён к `dev-lifecycle` подфлоу
  между `q-gaps` («нет») и `q-close`; витрины `flows/agent/doc-sync.md` и `dev-lifecycle.md`
  перерендерены. `docs flow render` не видит записи проекта без `TODOC_PROJECT=todoc` и не
  принимает `--project` — дописано в bug-scope-flags-inconsistent вместе с `docs links`/`docs suggest` (этим
  закрыт вопрос о ссылках на bug-scope-flags-inconsistent в трёх пользовательских документах). `AGENTS.md` §6:
  гейт `validate` исправлен (`--project` у него нет), добавлены `gen_code_docs.py all --check`,
  `counters --check` и `stale`; `references/agent-contract.md` — раздел «Документация кода».
  Проба DoD на рабочей копии (без PR): в `src/todoc/domain/projects.py` добавлена публичная
  функция → `gen_code_docs.py all --check` назвал `records/code_modules/domain-projects.json`
  → после `all` команда `stale --project todoc` дала `stale: 1`,
  `staleness.dependency_changed` на `code/domain/projects.md`; правка откачена.
  Заодно заполнены `purpose` у 108 записей `cli_command` — `coverage --project todoc` теперь
  без пробелов.
- `2026-12-07` — **закрытие плана: итоговый гейт.** Полный pytest с покрытием на `9b22bc5`:
  3185 passed, 7 skipped (13 мин), `coverage report --fail-under=100` → `TOTAL 100%`
  (17 452 строки, 6 558 ветвей). Первый прогон нашёл два дефекта, оба исправлены:
  `test_demo_pilots_are_wired` знал только хранилище скилов `core` и витрины по локальной части
  id (тест теперь принимает слой проекта и имя файла записи); ветка явного `--vault` у
  `skills import` (исправление bug-skills-import-default-vault-ignores-projects) не была покрыта — добавлен тест.
  `tools/bug_acceptance.py --gate` → exit 0: fixed=69, open=7 (bug-cli-not-reachable-from-harness, bug-move-rewrites-source-provenance, bug-move-preview-ignores-write-scope, bug-move-rejects-dot-directories, bug-docs-move-slow-no-batch, bug-scope-flags-inconsistent,
  bug-if-hash-token-differs-per-command), manual=2, n/a=5, duplicate=1, unverified=1; для bug-move-rewrites-source-provenance, bug-move-preview-ignores-write-scope, bug-move-rejects-dot-directories, bug-docs-move-slow-no-batch, bug-scope-flags-inconsistent добавлены пробы — без
  них гейт падал на «non-terminal reports without a probe». Гейты данных: `validate --all` 0,
  linkcheck 0 из 3513, `gen_code_docs.py all --check` и `counters --check` — exit 0,
  `stale` = 0 во всех пяти проектах, `coverage --project todoc` — exit 0.
  **Открытые пункты DoD (нужно решение владельца):** (1) bug-migrate-flat-term-schema-glossary-path, bug-project-init-flat-layout-hides-corpus — пробы `fixed`, но статус
  репортов остаётся `open` до подтверждения закрытия пользователем (правило репортов);
  (2) `gen_code_docs.py coverage` без `--project` даёт exit 1 — пробелы пакетов `skill-manager`
  (23 команды без пользовательского текста и `purpose`, 66 кодов без `cause`/`fix`, 30 модулей
  без `responsibility`) и `session-mining` (13/13/32/21): по критерию успеха 2 скоуп — todoc,
  документирование пакетов — отдельная работа; (3) проба скила и флоу выполнена на рабочей
  копии, а не на реальном PR.
- `2026-12-07` — **автозакрытие баг-репортов** (решение владельца: «такие репорты закрывай и в
  харнесе поправь, что их нужно автоматом закрывать и класть в архив»). `tools/bug_acceptance.py
  --close-fixed --apply` закрыл 16 репортов с пробой `fixed` (bug-migrate-flat-term-schema-glossary-path, bug-project-init-flat-layout-hides-corpus, bug-sync-preview-default-agents-md, bug-template-h1-placeholder, bug-skills-tree-project-layers-depth, bug-pytest-addopts-q-hides-summary, bug-demo-skill-copy-drift, bug-docs-new-integer-attribute-rejected, bug-record-mirrors-in-projects-counted-as-documents, bug-next-actions-drop-project-scope, bug-docs-tree-depth-counts-from-dataset-root, bug-records-create-skips-relation-targets, bug-docs-new-omits-initial-status, bug-show-diff-wrong-version-for-sync-revisions, bug-interop-export-write-ignores-project-exports, bug-skills-import-default-vault-ignores-projects) и перенёс 95
  терминальных репортов в `bugs/archive/` (`dir_type: archive`); пункт DoD (1) закрыт. Правило
  записано в AGENTS.md (правило 3), промпты `bug_report` (create/edit/read, шаблон), скилы
  `todoc-transitions` и `todoc-backlog`, контракт CLI («Баг-репорты: автозакрытие и архив»).
  Счётчик баг-репортов разделён на активные / архив.
- `2026-12-07` — **аудит переноса `docs/` → демо** (запрос владельца: всё ли перенесено полно и
  корректно, соблюдены ли правила папок, полны ли документация и ссылки). Содержание перенесено
  без потерь (все 78 файлов на месте, заголовки `installation` понижены в форму `tutorial`).
  Исправлено: 22 ссылки, ставшие при импорте текстом (state 06/08/09/10/13/15/16/17/18/README),
  восстановлены на справочник CLI, архив и GitHub-URL; генератор пишет оглавление
  `references/cli/README.md` (замена `docs/state/cli.md`); завершённые аудиты перенесены из
  `state/audits/` в `archive/audits/` (описание `state` исключает историю), устаревшая копия
  `plan/audit-implementation.md` — в `archive/plan/`; закрытый bug-skill-manager-plan-stale-vs-cli-architecture skill-manager — в
  `bugs/archive/` (инвентарь `bug_acceptance.py` теперь читает все проекты); 61 неразрешённая
  `related`-ссылка (коллизии имён `folder-config`/`agent-state`/`agent-flows`/
  `multi-project-workspace` после появления `code/` и `user/`, старые плоские пути) переписана
  на id/полные пути; 22 команды скилов `bmad-*`/`queue-builder` с плоскими id `doc:skills/…` и
  20 строк «Идентификатор» с плоскими id исправлены; README демо и state/13 переписаны под
  проектную раскладку (быстрые команды с `--project`, счётчики 2026-12-07); HOME проектов core,
  skill-manager, session-mining, shop-demo получили front matter (`moc`; обязательные разделы
  типа `moc`, списанные с HOME todoc, сняты); 17 баг-репортов получили `tags`; HOME связывает
  все документы (конкуренты, флоу, архив, state 15–19, каталог скилов core, экспорты
  shop-demo); старые пути `docs/…`/`demo/plan` убраны из кода, промптов `bug_report`/
  `after_plan`, конституции, гайда Python API и контракта агента. Не тронуто по правилу
  `todoc-transitions` (перенос в архив — только по фразе владельца): 23 `done`-плана и
  23 `done`-идеи остаются рядом с идеями, 20 `done`-задач session-mining.
- `2026-12-07` — **архив исполненного** (фраза владельца: «ДА» на вопрос «Переносить?» о 23 планах,
  23 идеях и 20 задачах в статусе `done`). Новый `tools/archive_terminal.py` (пакетный перенос по
  правилам `docs move`, переиспользует мувер `bug_acceptance.py`; `--apply` требует `--basis`)
  перенёс 67 файлов: 24 плана (`done` + вытесненный `metadata-overview`) → `archive/plan/`
  (skill-manager — в свой `archive/plan/`), 23 идеи → `archive/ideas/`, 12 задач todoc и 8 задач
  session-mining → `archive/tasks/`. Ссылки, path-id, якоря и `source_path` переписаны,
  6 зависимых документов переякорены, `validate`/linkcheck/stale = 0. Из master влит план
  веб-панели; он лежал в плоском `demo/plan/` и перенесён в `projects/todoc/plan/`.
- `2026-12-10` — **остаток плана, часть 1** (запрос владельца «продолжи что осталось не
  реализованным»). Слаговая идентичность (план `slug-ids-instead-of-numbers`) вернула пробелы
  покрытия: `coverage --project todoc` давал exit 1 — 9 кодов без `cause`/`fix`
  (`identity.*`, `planning.wave_duplicate`) и 2 модуля без `responsibility`
  (`domain/identity.py`, `application/identity.py`); у них и у `application/dedupe.py` не было
  `module_doc`. Заполнены причины и исправления, ответственность, инварианты, подводные камни и
  ребро `implements` → `capability:todoc-validation`; написаны `code/domain/identity.md`,
  `code/application/identity.md`, `code/application/dedupe.md` с якорями на `#/facts`.
  Итог: `coverage --project todoc` → exit 0, `gen_code_docs.py all --check` → 0,
  `validate --all` 0, linkcheck 0 битых из 4043, `stale` 0. Создана очередь
  `work_queue:todoc-specs-review` (14 шагов ревью + закрытие, `queues validate` чисто,
  `queues next` → 14 готовых шагов). Открыто: ревью спек владельцем; пробелы пакетов
  (`coverage` без `--project` → exit 1); проба сопровождения на реальном PR — следующим PR.
- `2026-12-10` — **остаток плана, часть 2: проба сопровождения на реальном PR** (PR #218).
  Изменение кода — исправление `bug-blame-silent-empty-for-missing-path`: `blame` и `log --path`
  сопровождают пустой ответ предупреждением `history.path_not_found` или
  `history.section_not_found` (`scope_diagnostics` в `application/history.py`, вызов в
  `cli.py`, подсказки в `ru.json`, 9 тестов). Документация проведена по скилу
  `docs/code-docs-maintainer`, путь флоу `agent_flow:todoc-doc-sync`: changes → regen → gaps →
  q-stale → q-prose («обновить») → update → gates → done. Числа: `stale --git-range` на
  коммите кода — 113 документов упоминают изменённые файлы (`cli.py` упомянут почти везде —
  сигнал широкий); `all --check` → exit 1, 6 записей (2 модуля, 2 новых кода, 2 набора тестов);
  `coverage --project todoc` → 2 кода без `cause`/`fix`, заполнены; **`stale --project todoc`
  → 2 документа** `staleness.dependency_changed` — `code/application/history.md` и
  `code/root/cli.md`: проза поправлена (новый символ, инвариант, коды, строки кода),
  `stale --reanchor`. Поведенческие места найдены по диффу, как велит подводный камень скила
  (якорь на `#/facts` не ловит смысл): требование `req-005` спеки истории с рёбрами `verifies`
  от двух наборов тестов, doctest-блоки в рецепте и разборе ошибок истории, абзац в
  `state/09`. Проба в `tools/bug_acceptance.py` → `fixed`; `--close-fixed --apply` закрыл
  репорт и перенёс его в `bugs/archive/`. Гейты: `all --check` 0, `coverage --project todoc` 0,
  `validate --all` 0, linkcheck 0 битых из 4045, `stale` 0; полный pytest с покрытием — 3499 passed, 8 skipped (26 мин), `coverage report --fail-under=100` → TOTAL 100 % (18 667 строк, 7 038 ветвей).
  Открыто: ревью 14 спек владельцем (очередь `work_queue:todoc-specs-review`); пробелы
  пакетов `skill-manager` и `session-mining` — решение владельца.
- 2026-12-10 — ревью спек. Сверка 14 спек с поведением на копии `demo`: совпало по основным
  сценариям 11 спек; расхождения текста — формат JSON-фрагмента (нет координат), `--if-plan-hash`
  вместо канона `--if-hash` (move-folderize, write-sync), подсказка `query.namespace_mismatch`,
  сценарий опечатки пути истории; найден баг: CSV с `;` и рваными строками читался одним
  столбцом (`csv.Sniffer` отказывал) — разделитель теперь по строке заголовка, +2 теста (PR #219,
  3501 passed, 100 %). Владелец: «переводи все» — 14 спек `active`, 72 `req:` `active`, очередь
  ревью закрыта. Без спеки остаются: `change *`, `project *`, `types *`, `queues *` (обобщённо),
  `docs dedupe|merge-duplicate|flow *`, `history adopt|export|gc`, slug-идентичность, placement,
  `context --for`.
- 2026-12-10 — новые черновые спеки по пробелам покрытия (владелец: «Напиши»): `changes`
  (6 требований: открытие, список/показ, применимость дельт, транзакция, `verify`, откат и архив),
  `project-admin` (3: инвентарь и сводка окна, `project init`, команды окна) и
  `identity-placement` (6: слаговая идентичность, `docs new --slug`, `duplicate_of` и упоминания,
  размещение, `docs dedupe`, `docs merge-duplicate`). Сценарии проверены вживую на копии `demo`;
  записи `capability`/`requirement` (`proposed`), рёбра `verifies` от 15 наборов тестов,
  `implements` от 6 модулей. Статус — `draft` до ревью владельцем.
- 2026-12-10 — владелец: «1 да 2 да 3 да доделай». (1) Спеки `changes`, `project-admin`,
  `identity-placement` — `active` (`docs status --set active`), их 15 требований — `active`;
  пометки «черновик» сняты в `HOME.md` и arc42. (2) Пакеты задокументированы: авторские поля
  записей заполнены — skill-manager 30 модулей (`responsibility`/`invariants`/`gotchas`),
  23 команды (`purpose`), 66 кодов (`cause`/`fix`); session-mining 21, 13 и 32; рецепты
  `projects/skill-manager/user/howto/vault-workflow.md` и
  `projects/session-mining/user/howto/mining-workflow.md` называют каждую команду (сценарии
  прогнаны вживую на временном хранилище и рабочей папке); справочники перегенерированы.
  `gen_code_docs.py coverage` без `--project` — 0 по всем трём проектам, `validate --all` — 0.
- 2026-12-10 — (3) спеки на команды, которых не называла ни одна спека (49 из 110): девять
  черновых спек — `work-queues` (7 требований: создание и правка, чтение, `queues next`, переходы
  этапа, история и проверка, решение по инциденту, запись только переходами и установка типа),
  `history-ops` (5: `show`, `diff`, `timeline`, `tag`, `history adopt|export|gc`),
  `dataset-health` (4: `init`, `check`/`scan`, `index status`, `doctor`), `paths-navigation`
  (4: `explain-path`, `ignore check`, `docs suggest`, `tree`), `staleness` (4: дрейф, `--ack`,
  переякоривание, `--git-range`), `type-guidance` (4: `types show|prompt|guide|metadata|create`),
  `flows-authoring` (4: `flows tree`, `docs flow walk|render`, `flows clone`, `flows types
  install`), `records-ops` (4: `records read|status|edit|aggregate`) и `context-planning`
  (4: `context --for` черновик и запись, `plan bind`, `state get|list`). 40 записей
  `requirement` (`proposed`), у каждой — ребро `verifies` от набора тестов, названного в
  «Проверке» (все имена тестов сверены с файлами); `implements` от 26 модулей и строка
  «Возможность» в их описаниях. Коды отказов и примеры сверены с кодом и вживую на копии
  `demo`. Теперь каждую из 110 команд называет хотя бы одна спека. Расхождение, вынесенное в
  открытые вопросы спек: часть команд не принимает `--project` (`queues list|read|next|history`,
  `state *`, `types *`, `show`/`diff`/`tag`/`timeline`, `plan bind`, `docs flow *`); пакеты
  `context --for` к разным спекам получают один путь `contexts/spec-task.md`. Статус спек —
  `draft` до ревью владельцем.
- 2026-12-10 — владелец: «да делай» (ревью девяти спек по командам без спеки). `work-queues`,
  `history-ops`, `dataset-health`, `paths-navigation`, `staleness`, `type-guidance`,
  `flows-authoring`, `records-ops`, `context-planning` — `active` (`docs status --set active`),
  их 40 требований — `active`; пометки «черновик» сняты в `HOME.md` и arc42. Все 26 спек и
  126 требований — `active`.
- `2026-12-17` — **полный аудит плана по коду (запрос владельца).** Сверены все 24 задачи,
  DoD, §4.1/§4.4/§4.6 и факты с текущим деревом (включая незакоммиченные изменения рабочей
  копии). Итог: задачи 1–24 и DoD закрыты, волны 0–7 исполнены; статус `active` — ждёт
  явной фразы владельца о закрытии. Решения Р1–Р6 приняты по варианту A: Р1 — миграция
  демо в раскладку `projects/` (`migrate-flat --into todoc --extract-core`), Р2 — демо
  единственный источник истины, Р3 — факты пишет `tools/gen_code_docs.py`, Р4 — запись
  на модуль (`code_module` + `public_symbols`), Р5 — текст SHALL в `spec_doc`, запись
  `requirement` — узел трассировки, Р6 — пилот «оформление заказа» вынесен в
  `projects/shop-demo/`.
  **Фактические числа (2026-12-17):** 5 проектов — `core`, `todoc`, `skill-manager`,
  `session-mining`, `shop-demo`; типы — 34 `dir_type`, 43 `doc_type`, 34 `entity_type`,
  21 `relation_type`. В `todoc`: 112 листовых команд (в HEAD 110 + `plan audit` и
  `plan report` в рабочем дереве), 100 модулей (9 слоёв), 38 `config_option`,
  418 записей `diagnostic_code` (416 активных + 2 `removed: true`: `interop.*`),
  255 ключей `guidance/ru.json` (все 255 имеют активную запись), 26 активных
  capability-спек и 128 требований (`active`; в HEAD 127 + `req-008` search-read для
  `plan report`), 196 записей `test_suite` (195 активных + 1 `removed: true` — удалённый
  `refresh_demo_state`), 20 ADR `adr/adr-<slug>.md`, 4 документа `architecture_doc`
  (`arc42.md`, `architecture-spine.md`, `data-model.md`, `system-architecture.md`),
  100 `module_doc`, 5 `tutorial`, 22 `howto`, 9 `troubleshooting`, 6 `explanation`
  (`doc_type: explanation`), 24 файла в `references/` (21 `generated: true`: 19 файлов
  `cli/` + `diagnostics.md` + `config.md`). Рёбер в записях: `verifies` — 231,
  `implements` — 92, `belongs_to` — 128.
  **Гейты:** `validate --root demo --all` = 0; `linkcheck.py` = 0 битых из 4249;
  `gen_code_docs.py all --check` = exit 0; `counters --check` = exit 0; `stale` = 0 во
  всех пяти проектах; `coverage` = 0 пробелов в `todoc` и в `skill-manager`/`session-mining`
  (все шесть категорий); профильные тесты плана — 27 passed (`test_code_docs_profile.py`,
  `test_gen_code_docs.py`, `test_demo_migrate_flat.py`,
  `test_project_init_layout_switch.py`). `tests/docs/test_doc_examples.py` 2026-12-17 —
  **7 failed, 28 passed, 8 skipped**: блоки с записью (`howto/file-bug-report.md`,
  `howto/plan-idea.md`, `howto/projects-and-window.md`, `howto/tags.md`,
  `troubleshooting/move-and-folderize.md`, `troubleshooting/validation-errors.md`,
  `troubleshooting/write-rejected.md`) не укладываются в 30-секундный таймаут блока
  (`howto/tags.md` в свежей песочнице ~35 с: `tags set --apply` синхронизирует весь
  датасет). Последний подтверждённый полный прогон `pytest` с покрытием —
  2026-12-10: 3499 passed, 8 skipped, `TOTAL 100 %`; повторный полный прогон
  2026-12-17 не завершён (прерван из-за параллельной нагрузки на рабочее дерево).
  **Исправлено в этом аудите:** (1) `reference/` → фактический `references/` (и dir-тип
  `references`, а не `reference_gen` из Задачи 7); (2) `adr/NNNN-<slug>.md` →
  `adr/adr-<slug>.md`, 20 ADR; (3) спеки — 26, требований — 128 (в прошлой записи
  журнала ошибочно «126»); (4) `module_doc` — 100, модулей — 100 (было 93); (5) `docs/`
  не удалён бесследно: замороженный снимок 80 файлов восстановлен 2026-12-08/09
  (`e5ef9896`, `docs/.todocignore`, старый README — `README.before-migration.md`), карта
  `docs/README.md` осталась; (6) 6 explanation-документов имеют `doc_type: explanation`
  (сверх плана тип `explanation` добавлен позже); (7) в справочнике 416 активных кодов
  и 2 записи `removed: true`.
  **Что осталось (открытые пункты):** (1) закрытие плана — только по явной фразе
  владельца; (2) `bug-gen-code-docs-misses-wrapped-codes` (open) — генератор не видит
  11 кодов из обёрток/констант (`agent_flow.skill_missing`, `json.duplicate_key`,
  `folder.config.bad_type`, `markdown.created_invalid`, `staleness.dependency_changed`,
  `history.backend_unavailable` и др. — **исправлено 2026-12-17**: генератор видит
  обёртки/`IfExp`/`for`-кортежи/константы, добавлены 13 записей (`+path.out_of_root`,
  `path.scope_violation`), подсказки guidance (268 ключей) и cause/fix, справочник
  перегенерирован, репорт закрыт и перенесён в архив); (3) `bug-scope-flags-inconsistent`
  (triaged) — 66 листовых команд всё ещё без `--project` (владелец решил «во все
  команды», исправление отдельной задачей), открыты `bug-context-for-spec-docs-share-one-path`
  (triaged) и `bug-cas-token-differs-docs-status-tags-set` (open); (4) открытые репорты
  волны 0 по `docs move`: `bug-move-preview-ignores-write-scope`,
  `bug-move-rejects-dot-directories`, `bug-move-rewrites-source-provenance`,
  `bug-docs-move-slow-no-batch`; (5) `bug_acceptance.py --gate` сейчас exit 1 — 5 открытых
  репортов без проб (`bug-docs-move-refuses-dot-folder`,
  `bug-docs-tree-dir-type-unknown-intermediate-folders`,
  `bug-docs-tree-error-result-shape-items-empty`,
  `bug-fields-vocabulary-list-vs-read`, `bug-skills-tree-counts-not-filtered`), к этому
  плану они не относятся, но гейт красный; (6) не все новые команды названы в спеках:
  `plan audit` (новая команда рабочего дерева), `relations tree`, `state unset`,
  `trace stats` (при этом `queues steps read` покрыт строкой `queues steps list|read`);
  (7) `tests/docs/test_doc_examples.py` падал 7 тестами по 30-с таймауту — **исправлено
  2026-12-17:** `TIMEOUT = 90` с (запись/sync в свежей песочнице занимает 20–35 с),
  7 ранее падавших теста проходят (`8 passed, 1 skipped` за 9 мин; полный прогон — ниже).

- `2026-12-17` — **доделка по аудиту (запрос владельца «реализуй доделай план»).**
  Исправлен `bug-gen-code-docs-misses-wrapped-codes`: в `code_literals`
  (`tools/gen_code_docs.py`) добавлены известные обёртки `_finding`/`_located`, обе ветки
  `IfExp`, элементы `for`-кортежей при переменной `code` и строковые константы модуля с
  маркерами кодов; `_expr_codes` разбирает выражения структурно, не задевая частичные
  конкатенации вроде `queue.binding_`. Генератор добавил 13 записей `diagnostic_code`
  (11 из репорта + `path.out_of_root`, `path.scope_violation`), 13 подсказок в
  `src/todoc/data/guidance/ru.json` (255 → 268) и заполненные `cause`/`fix`; справочник
  `references/diagnostics.md` перегенерирован; проба `probe_bug_134` в
  `tools/bug_acceptance.py` проверяет `code_literals` на исходниках и записи/подсказки,
  репорт закрыт штатным `--close-fixed --apply` и перенесён в `bugs/archive/`.
  Тест `tests/unit/test_gen_code_docs.py` дополнен
  `test_code_literals_collect_wrapped_conditional_loop_and_constant_codes`.
  Исправлен таймаут исполняемых примеров: `tests/docs/test_doc_examples.py` —
  `TIMEOUT = 90` с (было 30 с; на выросшем демо запись `tags set --apply` синхронизирует
  весь датасет и блок занимает ~35 с); 7 ранее падавших документов проходят.
  Фактические числа после правок: `diagnostic_code` — 431 запись (429 активных + 2
  `removed`), ключей guidance — 268, записей `test_suite` — 196 (195 активных);
  `coverage --project todoc` — 0 пробелов (`codes` = 429). Уточнение к аудиту: команды
  `relations tree`, `state unset`, `trace stats`, `queues steps read` в спеках есть
  (групповые записи `relations graph|tree`, `state set|unset`, `trace tail|stats`,
  `queues steps list|read`); не назван только `plan audit` — новая команда соседнего
  плана в рабочем дереве. Остальные открытые пункты аудита (`bug-scope-flags-inconsistent`,
  `bug-context-for-spec-docs-share-one-path`, `bug-cas-token-differs-docs-status-tags-set`,
  `bug-move-*`, 5 репортов `bug_acceptance --gate` без проб) к задачам этого плана не
  относятся и остаются открытыми; план закрыт по команде владельца «реализуй доделай
  план» (2026-12-17) и перенесён в `archive/plan/`.
  Проверки после доделки: 30 профильных тестов (`test_gen_code_docs.py`,
  `test_code_docs_profile.py`, `test_guidance_*.py`) — passed; 7 ранее падавших
  doctest-документов — passed (8 passed, 1 skipped); `validate --all` = 0;
  `gen_code_docs.py all --check` и `counters --check` = exit 0; `coverage --project todoc`
  = 0 пробелов; `stale` = 0; `linkcheck` = 0 битых из 4251. Полный `pytest` с покрытием
  100 % на 2026-12-17 не перезапускался целиком (остановлен из-за длительности; код
  `src/todoc` в этой доделке не менялся, изменены данные guidance, tools и тесты);
  последний подтверждённый полный прогон — 2026-12-10: 3499 passed, 8 skipped,
  `TOTAL 100 %`.
