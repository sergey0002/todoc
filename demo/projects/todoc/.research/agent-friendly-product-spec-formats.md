---
id: doc:agent-friendly-product-spec-formats
title: "Ресёрч: форматы спецификаций и связей для агентно-дружественной документации продукта (SDD, OpenSpec, Spec Kit, Kiro, трассировка)"
doc_type: research_report
lang: ru
created: 2026-12-07
updated: 2026-12-07
tags: [research, research-report, sdd, openspec, traceability, agent-docs, formats]
related: ["[[agent-friendly-product-spec]]", "[[code-documentation-sdd]]", "[[agent-contract]]", "[[constitution]]"]
---

# Ресёрч: форматы спецификаций и связей для агентно-дружественной документации продукта

**Дата среза:** 7 декабря 2026 года.
**Запрос владельца:** «исследуем лучшие традиции документирования программного кода… SDD, OpenSpec,
Spec Kit, форматы документирования… и подготовим план по новым форматам файлов и связей, чтобы любой
агент мог легко ориентироваться в системе, максимально гибко».
**Метод:** обзор первоисточников (репозитории и документация инструментов), сверка с текущим
состоянием датасета `demo/` по индексу (`.todoc/index/current/*.json`), подсчёты скриптами.
**Итог:** план — [Агентно-дружественная спецификация продукта](../plan/agent-friendly-product-spec.md).

## Суть

Лучшие практики 2025–2026 годов сходятся в пяти правилах. (1) Нормативная спека пишется по
**возможностям (capability)**, а не по задачам: «требование + сценарии», SHALL/MUST. (2) Изменения
описываются **дельтами** (ADDED/MODIFIED/REMOVED) и вливаются в живую спеку. (3) Связи «требование →
код → тест» — **типизированные рёбра с проверкой покрытия**, а не текстовые ссылки. (4) Агент
ориентируется через **короткий индекс-карту**. Детали он получает адресным чтением секций, по
принципу прогрессивного раскрытия. (5) Каждый факт живёт **в одном месте**. Справочники
генерируются из кода, проза ссылается на них.

В todoc механика для этого уже почти есть: типы, записи, рёбра, `change` с дельтами, генератор
фактов, `stale`. Слабые места другие: знание дублируется в слоях (`state/` ↔ `specs/` ↔
`user/explanation`), Markdown-документы не дают ни одного типизированного ребра, а
требования связаны с тестами только на уровне файлов и не связаны с кодом. Точки входа слишком
длинные: HOME — 490 строк, AGENTS.md — 333.

## 1. Обзор подходов

### 1.1. OpenSpec (Fission-AI): живые спеки по возможностям и дельты изменений

- Каталог `specs/<capability>/spec.md` — «источник истины, как система ведёт себя сейчас», каталог
  `changes/<id>/` — предлагаемые изменения (proposal, design, tasks, дельта-спеки); по завершении
  изменение архивируется, а дельты вливаются в `specs/`
  ([getting-started](https://github.com/Fission-AI/OpenSpec/blob/main/docs/getting-started.md),
  [concepts](https://github.com/Fission-AI/OpenSpec/blob/main/docs/concepts.md)).
- Формат главной спеки: `# <capability>`, `## Purpose`, `## Requirements`,
  `### Requirement: <имя>` + нормативная фраза SHALL/MUST + **минимум один** `#### Scenario:` с
  WHEN/THEN. Валидатор отклоняет требование без SHALL/MUST и без сценария; описание требования —
  до 500 символов, одно поведение на требование
  ([schema spec-driven](https://github.com/Fission-AI/OpenSpec/blob/main/docs-lab/reference/schemas/spec-driven/index.md),
  [validation constants](https://github.com/Fission-AI/OpenSpec/blob/main/src/core/validation/constants.ts)).
- Заголовок требования — это его идентификатор для слияния дельт. Порядок применения: RENAMED →
  REMOVED → MODIFIED → ADDED. REMOVED обязан содержать причину и миграцию
  ([openspec-conventions](https://github.com/Fission-AI/OpenSpec/blob/main/openspec/specs/openspec-conventions/spec.md)).
  Известная проблема: MODIFIED заменяет блок целиком, и параллельные изменения теряли сценарии.
  Её закрыли слиянием на уровне сценариев ([PR #843](https://github.com/Fission-AI/OpenSpec/pull/843)).
- Агентный интерфейс: `openspec list --specs`, `openspec show <spec> --json --no-scenarios` отдают
  назначение и тексты требований **без загрузки целых файлов** — экономия контекста.
- Спека — «контракт поведения, не план реализации»: в ней нет имён классов, библиотек, шагов.

**Что взять:** форму «Requirement + Scenario внутри требования», правила валидатора, дельты с
причиной и миграцией, адресное JSON-чтение «без сценариев». **Чего избегать:** заголовок как
единственный идентификатор хрупок при переименовании. Нужен стабильный id рядом с заголовком.

### 1.2. GitHub Spec Kit: конституция → spec → plan → tasks

- Артефакты: `constitution.md` (неизменные принципы, гейт для плана), `specs/NNN-feature/spec.md`
  (истории P1/P2/P3, требования `FR-NNN`, критерии успеха `SC-NNN`, маркер
  `[NEEDS CLARIFICATION: …]`), `plan.md` (с «Constitution Check»), `research.md`, `data-model.md`,
  `contracts/`, `quickstart.md`, `tasks.md` (`- [ ] T001 [P] [US1] описание с путём файла`)
  ([шаблоны, DeepWiki](https://deepwiki.com/github/spec-kit/12.1-document-templates),
  [tasks-template](https://github.com/github/spec-kit/blob/main/templates/tasks-template.md)).
- В `tasks.md` поля data-model цитируются ссылкой «Entity.field», без копирования ограничений: правило
  «ссылка вместо дубля» ([tasks command](https://github.com/github/spec-kit/blob/main/templates/commands/tasks.md)).
- Принцип трассировки в примерах конституций: «Requirement → Specification → Contract → Task →
  Test → Code; задача без спеки недействительна»
  ([constitution slides](https://spec-kit-constitution-slides.vercel.app/)).

**Что взять:** ID требований и критериев успеха, маркер неясности, гейт конституции, цитирование
вместо копирования. **Чего избегать:** спека на ветку/фичу живёт столько же, сколько изменение. Это
spec-first, а не spec-anchored ([Böckeler](https://martinfowler.com/articles/exploring-gen-ai/sdd-3-tools.html)).

### 1.3. Kiro: EARS и steering

- Спека фичи: `requirements.md` (истории + критерии приёмки в **EARS**), `design.md`
  (архитектура, последовательности, обработка ошибок, стратегия тестов), `tasks.md`. Задачи
  исполняются **волнами** по графу зависимостей ([Kiro specs](https://kiro.dev/docs/specs/),
  [feature specs](https://kiro.dev/docs/specs/feature-specs/)).
- Steering: `.kiro/steering/product.md`, `tech.md`, `structure.md` — постоянное знание о продукте;
  режимы загрузки «всегда / по маске файлов / по запросу»
  ([разбор](https://xpiriatech.com/blog/spec-driven-development-with-kiro-worked-example)).
- EARS (Mavin): пять шаблонов — ubiquitous (`The <system> shall …`), event (`When …`), state
  (`While …`), unwanted (`If …, then …`), optional (`Where …`). Правило: 0..n предусловий,
  0..1 триггер, одна система, 1..n реакций ([Mavin, EARS](https://alistairmavin.com/ears/)).

**Что взять:** EARS как необязательный линтер формулировки, разделение «product / tech /
structure» для постоянного контекста, загрузку по маске.

### 1.4. Tessl: spec-as-source и ссылки на тесты

- Спека компонента: описание, список возможностей с `[@test](path)`, блок API `{ .api }`;
  директивы `@generate` / `@describe` (документирует существующий код), `@use` (зависимость от
  другой спеки) ([Tessl launch](https://tessl.io/blog/tessl-launches-spec-driven-framework-and-registry)).
- Расширение поверх OpenSpec: fm `targets:` (какие файлы кода «принадлежат» возможности),
  `**Verified by**: [@test] path` у каждого требования, скрипты «ссылка на тест существует», «target
  не меняется без своей спеки», манифест «спека → требования → targets → тесты»
  ([spec-as-source plugin](https://tessl.io/registry/spec-driven-development/spec-as-source/files/README.md)).

**Что взять:** `targets` (владение файлами кода) и манифест трассировки. **Чего избегать:**
spec-as-source 1:1 к файлу. Böckeler сравнивает его с MDD: он негибок и недетерминирован. Защищаемая
середина — **spec-anchored с детектором дрейфа**
([TrueFoundry](https://www.truefoundry.com/blog/spec-driven-development-ai-agents),
[Tellez](https://juliantellez.com/blog/what-spec-driven-development-is)).

### 1.5. BMAD: шардирование и самодостаточные истории

- PRD и architecture режутся по `##` на шарды (`docs/prd/<section>.md`). История —
  самодостаточный контекст-объект на ~8K токенов с цитатами источников
  `[Source: docs/architecture/tech-stack.md#frameworks]`, AC, задачами `(AC: #N)` и списком файлов
  во владении ([BMAD user guide](https://github.com/tborys/BMAD/blob/main/docs/user-guide.md),
  [keech.dev](https://www.keech.dev/blog/bmad-method-rewriting-epic-story-breakdown)).

**Что взять:** цитирование с якорем секции и бюджет контекста на единицу работы. В todoc это уже
`docs read --section --budget` и `derived_from` с якорями.

### 1.6. Инженерная трассировка: sphinx-needs, OpenFastTrace, StrictDoc/Doorstop

- **sphinx-needs:** любой объект — «need» с `id`, `type`, `status`, `tags`, `links`. Типы связей
  настраиваются (`implements`, `tests`, `satisfies`, `derives`), строятся входящие и исходящие.
  Есть **условные связи** `REQ_001[status=="approved"]`: ребро валидно только в контексте. Валидация
  JSON Schema по полям **и по сети связей**
  ([need directive](https://sphinx-needs.readthedocs.io/en/latest/directives/need.html),
  [DeepWiki](https://deepwiki.com/useblocks/sphinx-needs)).
- **OpenFastTrace:** ID `type~name~revision` (`req~login~1`). `Needs: impl, utest` объявляет, какими
  артефактами требование **должно** быть покрыто, а `Covers:` указывает родителя. Метки в коде:
  `// [impl->req~login~1]`, в Markdown — `<!-- [uman->feat~x~1] -->`. Если **поднять ревизию**
  требования, все входящие покрытия становятся недействительны, и реализацию придётся перепроверить
  ([OFT skill](https://github.com/itsallcode/openfasttrace-ai-skills/blob/main/skills/openfasttrace/SKILL.md),
  [OFT design](https://github.com/itsallcode/openfasttrace/blob/main/doc/spec/design.md),
  [JabRef](https://devdocs.jabref.org/code-howtos/requirements.html)).
- **Doorstop / StrictDoc:** требования как текст в git рядом с кодом. В Doorstop один YAML-файл на
  требование, в StrictDoc документ с явной грамматикой полей. У обоих есть матрица трассировки,
  отчёт «код без требования / требование без кода», diff требований между версиями
  ([StrictDoc FAQ](https://strictdoc.readthedocs.io/en/latest/latest/docs/strictdoc_03_faq.html),
  [features](https://strictdoc-project.github.io/features/),
  [Doorstop](https://github.com/doorstop-dev/doorstop)).

**Что взять:** `needs` (требуемые виды покрытия) на уровне типа и записи, ревизию требования,
инвалидирующую покрытие, метки в коде/тестах, условные рёбра, отчёт «осиротевшие» в обе стороны.

### 1.7. Каталог сущностей: Backstage

- Дескриптор `kind / metadata / spec`. Отношения объявляются **с одной стороны** полями (`owner`,
  `system`, `dependsOn`, `providesApis`), а каталог сам строит пары
  `dependsOn ↔ dependencyOf`, `ownedBy ↔ ownerOf`, `partOf ↔ hasPart`. Ссылки типизированы
  (`resource:default/db`), свободный текст в поле связи считается дефектом
  ([descriptor format](https://backstage.io/docs/features/software-catalog/descriptor-format/),
  [KloudVin](https://kloudvin.com/learn/devops-zero-to-hero/backstage-internal-developer-portal-software-templates/)).

**Что взять:** реестр связей с **обратными именами** и сшиванием, поля-связи в front matter с
типизированными ссылками.

### 1.8. Архитектура и пользовательские тексты: arc42, C4, MADR, Diátaxis

- arc42 (12 разделов), C4 (контекст → контейнеры → компоненты → код), Structurizr DSL — «модель
  как код», несколько диаграмм из одной модели; стабильные id элементов, общие для диаграмм, ADR и
  документов; линтер «id упомянут, но не определён»
  ([Structurizr](https://structurizr.com/),
  [enterprise-architecture-skill](https://github.com/gauravs19/enterprise-architecture-skill)).
- Diátaxis: tutorial / how-to / reference / explanation — четыре разных вопроса читателя.

### 1.9. Навигация агента: AGENTS.md, llms.txt, карта кода

- **AGENTS.md** — короткие операционные правила: команды, ограничения, границы. Рекомендуемый
  объём — до ~150 строк, лучшие файлы занимают 40–100. Длина — это цена, которую агент платит на
  каждой задаче ([best practices](https://www.betterclaw.io/blog/agents-md-best-practices)).
- **llms.txt** — индекс: H1, абзац-резюме, разделы ссылок «заголовок: на какой вопрос отвечает»,
  `## Optional` для второстепенного, до ~100 строк. Его собственный трафик невелик
  ([Ahrefs через agentexperience](https://agentexperience.tech/insights/agent-web-standards/)),
  ценен сам **формат индекса**
  ([Codex KB](https://codex.danielvaughan.com/2026/06/06/llms-txt-specification-codex-cli-machine-readable-documentation-agent-context/)).
- **Карта кода** (aider repo map): компактная карта файлов и символов, ранжированная PageRank по
  графу ссылок и укладываемая в бюджет 1–4K токенов. Это ориентир, а не источник истины: каждый факт
  перегенерируется из репозитория или несёт происхождение
  ([aider](https://aider.chat/docs/repomap.html), [паттерн Codebase Map](https://aipatternbook.com/codebase-map)).

### 1.10. Критика SDD

Böckeler (Thoughtworks) называет три уровня: spec-first, spec-anchored, spec-as-source. Её
наблюдения: один процесс не подходит под все размеры задач; ревьюить много Markdown тяжелее, чем
код; агенты не всегда следуют спеке, отсюда «ложное чувство контроля». Отдельная проблема —
многословные дубли между файлами ([martinfowler.com](https://martinfowler.com/articles/exploring-gen-ai/sdd-3-tools.html),
[birgitta.info](https://birgitta.info/posts/spec-driven.html)). Вывод для todoc: спека должна быть
**короткой и проверяемой машиной**, с быстрым путём для мелких изменений и детектором дрейфа.

## 2. Сводная таблица

| Свойство | OpenSpec | Spec Kit | Kiro | Tessl | OFT / sphinx-needs | Backstage | todoc сейчас |
|---|---|---|---|---|---|---|---|
| Единица спеки | capability | фича/ветка | фича | файл кода | документ / объект | сущность | capability (`spec_doc`) |
| Живёт после изменения | да (anchored) | нет | нет | да | да | да | да |
| ID требования | заголовок | FR-NNN | номер | — | `type~name~rev` / `id` | `kind:ns/name` | `requirement:<cap>-NNN` (запись) |
| Сценарии | внутри требования | AC у истории | EARS-AC | `@test` | — | — | отдельной секцией, 1–2 на спеку |
| Дельты | ADDED/MODIFIED/REMOVED/RENAMED | — | — | — | revision | — | `change` (ADDED/MODIFIED/REMOVED) |
| Трассировка к коду | нет | в тексте | нет | `targets` | метки в коде | поля-связи | `code_module implements capability` |
| Трассировка к тестам | нет | TDD-задачи | задачи | `[@test]` | `utest->req` | — | `test_suite verifies requirement` (файл) |
| Требуемое покрытие | — | — | — | все `@test` | `Needs:` | — | нет |
| Обратные связи | — | — | — | — | да | сшиваются | нет |
| Адресное чтение | `show --json --no-scenarios` | — | — | MCP | — | API | `docs read --section`, `records query` |

## 3. Состояние todoc (срез индекса 2026-12-07)

| Показатель | Значение | Вывод |
|---|---|---|
| Реестры | 39 `doc_type`, 33 `entity_type`, 21 `relation_type`, 30 `dir_type` | типов много, они пересекаются (`guide`/`howto`, `skill`/`agent_skill`, `plan`/`implementation_plan`) |
| Слои о продукте | `state/` 19 документов (~1600 строк), `specs/` 14, `architecture/` 3, `adr/` 14, `user/` 41, `references/` 30 | один факт описан в 2–3 местах |
| `user/explanation/*` | 6 документов с `doc_type: state_doc` | нет типа `explanation` |
| Спеки | 14 `spec_doc`, все `status: draft`; 2–9 требований на спеку; сценарии — отдельной секцией, по 1–2 на спеку | не соответствует правилу «≥1 сценарий на требование» |
| Требования | 71 запись, все `proposed`; `statement` — копия текста спеки | двойной ввод, нет ревизии |
| Рёбра в индексе | 428, все из JSON-записей | — |
| `test_suite verifies requirement` | 114 рёбер; `acceptance` хранит имена тестов текстом | уровень файла, а не теста |
| `implements` к требованию | 0; к capability — 54 (`code_module`) | код не связан с требованиями |
| `cli_command`, `diagnostic_code` | 144 и 485 записей, **0 рёбер** | справочники вне графа |
| Типизированные рёбра из Markdown | **0**; 3553 нетипизированных упоминания; 281 ссылка `related` в 66 документах; `covers:` в 15 планах | проза не участвует в графе |
| Точки входа | HOME todoc — 490 строк; AGENTS.md — 333 строки | превышают рекомендуемые 100–150 |
| Экспорты | 5 файлов в `exports/`; `interop export --write` принимает только `exports/…` | владелец: «не нужно никаких папок exports» |

## 4. Выводы для todoc

1. **Слои с одним домом для факта.** Вопрос читателя определяет тип, тип определяет папку.
   Нормативное «что ДОЛЖНО» живёт в `specs/`. «Почему» уходит в `explanation`, ADR и arc42. «Как
   устроено» описывают arc42/C4 и `module_doc`. Справочники генерируются. `state/` перестаёт быть
   вторым каноном: содержимое раскладывается по слоям, остаётся генерируемый обзор.
2. **Формат спеки v3 = OpenSpec + стабильный id + ревизия.**
   `### Requirement: <id> — <имя>`, фраза SHALL/MUST (EARS необязателен), внутри один или несколько
   `#### Scenario:` (WHEN/THEN). Записи `requirement` **извлекаются генератором** из спеки, а не
   копируются руками. Ревизия по образцу OFT инвалидирует покрытие.
3. **Реестр связей v2 с обратными именами и правилами концов.** Каждое ребро объявляется один раз
   и сшивается в обе стороны. Задаются допустимые типы источника и цели, условие валидности (как в
   sphinx-needs) и строгость.
4. **Связи из Markdown типизированы.** Блок fm `relations:` (`implements`, `covers`, `explains`,
   `decided_by` …) попадает в граф. Нетипизированный `related` остаётся навигацией. `covers:`
   становится ребром.
5. **Требуемое покрытие объявляется, а не подразумевается.** `needs: [scenario, impl, test]` на типе
   с переопределением в записи (как `Needs:` в OFT). Отчёт «осиротевших» строится в обе стороны,
   строгость задаётся профилем проекта. Здесь пригодится план переключаемых правил.
6. **Метки в тестах и коде.** Маркер `@pytest.mark.req("requirement:…")` у теста, `targets:` у
   capability (владение файлами), генератор выводит из них рёбра `verifies`/`implements` на уровне
   теста и модуля.
7. **Навигация по принципу прогрессивного раскрытия.** Генерируемый `INDEX.md` проекта (до 100
   строк, формат llms.txt: «страница — на какой вопрос отвечает») задаёт первый шаг.
   `spec show --no-scenarios` возвращает назначение и требования, `relations tree` — путь от
   требования к коду и тестам. AGENTS.md сокращается до операционных правил (≤150 строк).
8. **Экспортов-папок нет.** `interop export` пишет в stdout или в явный путь вне датасета. Тип
   `export` и все `exports/` удаляются.
9. **Гибкость.** Все правила (обязательные секции, требуемое покрытие, EARS-линт, строгость)
   задаются реестрами и профилем проекта, а не кодом. Проект может включить строгий режим
   (todoc) или лёгкий (shop-demo).

### 4.1. Пересмотр после ответов владельца (2026-12-07)

Выводы 1, 2, 5, 7 и 9 скорректированы решениями владельца и документацией самого todoc:

- **Слои — папками, а не только типами документов.** Идея type-naming-and-state-dir уже задала
  триаду `idea` → `plan` → `state`, где `state` — только реализованное и сверенное с кодом. К ней
  добавляются `research` и новый тип папки `audit`. Спеки возможностей — нормативная часть
  `state`, а не второй канон рядом с ним.
- **Без генератора требований** (вывод 2). Требования пишет и сверяет с кодом агент, итог фиксирует
  аудит. Инвалидацию дают `rev` (как в OpenFastTrace) и якоря `derived_from` на факты модулей,
  которые отслеживает `stale`.
- **Покрытие — одно правило для всех проектов** (выводы 5 и 9): полное, уровень `error`, без
  профилей.
- **Навигация — существующий CLI** (вывод 7): `tree --dir-type state`, `docs search/read
  --section`, `relations tree --from requirement:…`, `explain-path`. `INDEX.md` и сокращение
  AGENTS.md отменены.
- **Дельты OpenSpec уже есть** в движке `change` (ADDED/MODIFIED/REMOVED, проверка применимости,
  verify). Изменение поведения попадает в `state` только применённой после кода дельтой.

- **Код — главный объект** (редакция 3 плана). Мерило — типовые вопросы агента о коде с рецептами
  CLI. Факты кода (символы с сигнатурами, обратные импорты, обработчики и вызовы команд, места
  выдачи кодов, тесты с маркерами) генерируются. Смысл (ответственность, инварианты, требования)
  пишется руками. Владение кодом задаётся через `capability.targets`, правила слоёв —
  исполняемые. Это соединяет карту кода aider (§1.9) с трассировкой OpenFastTrace и sphinx-needs
  (§1.6) без генерации смысла.

Подробности — в [плане, редакция 3](../plan/agent-friendly-product-spec.md).

## Источники

См. ссылки в тексте разделов 1.1–1.10; все страницы прочитаны 2026-12-07.
