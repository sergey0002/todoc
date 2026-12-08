---
id: "doc:projects/todoc/plan/agent-friendly-product-spec.md"
title: "Система ориентации агента в коде и продукте: карта кода, проверенный state, форматы спек и связей, полнота карты"
doc_type: plan
lang: ru
created: 2026-12-07
updated: 2026-12-08
status: "active"
status_basis: "Создан по запросу владельца (2026-12-07): «сделаем полноценный ресёрч… и подготовим план по новым форматам файлов и связей». Редакция 2 — по ответам на П1–П7 («какой к чертям генератор», П3/П4 — да, «одинаково для всех, полное покрытие», «нет, у нас же cli есть»; state — только реализованное; добавить типы папок research и audit). Редакция 3 — «давай полноценную систему, идеальную для агента, чтобы он отлично по коду ориентировался: форматы спец и прочее». Редакция 4 — «в заметки неподтверждённые переходят, notes — это новый тип папки и файла»; план приведён к скилу todoc-plan (идея, derived_from, covers). Удаление exports/ решено владельцем («Удалить файлы и тип»). Редакция 5 — тип note и «1 да используй план как идею». Утверждён владельцем 2026-12-07: «да да» (маршрут Full Portfolio, хребет architecture-spine)"
tags: ["plan", "sdd", "spec", "code-map", "state", "notes", "traceability", "agent-docs"]
derived_from: ["projects/todoc/ideas/agent-code-orientation.md#section:Предложение@sha256:747587ce9e694cbed57f7eeee9e8032ba7c6184018e57a13eaada6aeb9928385"]
covers: ["doc:projects/todoc/ideas/agent-code-orientation.md"]
related: ["[[agent-friendly-product-spec-formats]]", "[[code-documentation-sdd]]", "[[agent-contract]]", "[[constitution]]"]
---

# Система ориентации агента в коде и продукте — план (редакция 5, утверждён)

**Спека:** `doc:projects/todoc/ideas/agent-code-orientation.md` ([идея](../ideas/agent-code-orientation.md)).
**Хребет:** [architecture-spine](../architecture/architecture-spine.md) (AD-1…AD-19) — выше этого плана; где §4.5.1 и §4.6 расходятся с AD-3/AD-4 (направление рёбер, ключ `endpoints`), действует хребет.
**Поглощает** открытые пункты плана [code-documentation-sdd](code-documentation-sdd.md): очередь и ревью
14 спек (его задача 13) и DoD «coverage = 0», «проба на реальном PR». Закрыть тот план можно
только по фразе владельца (скил `todoc-transitions`).

> **Исполнителю (агенту):** план самодостаточен. Основание —
> [ресёрч](../.research/agent-friendly-product-spec-formats.md) (§4, §4.1) и документы самого
> датасета:
> - [конституция](constitution.md);
> - [идея триады idea → plan → state](../archive/ideas/type-naming-and-state-dir.md);
> - [флоу dev-lifecycle](../flows/agent/dev-lifecycle.md);
> - [скил code-docs-maintainer](../harness/skills/docs/code-docs-maintainer/SKILL.md).
>
> Задачи идут сверху вниз; шаг отмечается чекбоксом в том же коммите, который его делает.
> **Статус — на согласование.** Задача 0 (удаление `exports/`) решена и может идти сразу.

## Зачем редакция 3

Редакции 1–2 описывали документы о продукте. Владелец просит **систему, в которой агент отлично
ориентируется по коду**. Поэтому код становится главным объектом, а документы — слоем смысла над
ним. Мерило системы — 16 типовых вопросов агента (§4.2). Ответ на каждый вопрос:
- лежит в одном каноническом месте;
- достаётся 1–3 вызовами существующего CLI;
- укладывается в ≤6K токенов;
- проверен: факт — генератором фактов кода (`--check`), смысл — ручной сверкой с кодом и
  аудитом.

Что уже есть и на что система опирается (проверено 2026-12-07):

| Есть | Сколько (todoc / skill-manager / session-mining) | Чего не хватает |
|---|---|---|
| `code_module`: путь, слой, LOC, sha, публичные имена, внутренние импорты, тест-файлы + ручные `responsibility`/`invariants`/`gotchas` | 93 / 30 / 21; у двух пакетов ручные поля пусты (51) | сигнатур и вида символа, обратных импортов, внешних импортов, ссылок на владельца-capability |
| `cli_command`: argv, параметры, эффект + ручной `purpose` | 108 / 23 / 13; у пакетов `purpose` пуст (36) | обработчика и вызываемых функций приложения, кодов, которые команда выдаёт, тестов, которые её вызывают |
| `diagnostic_code`: код, `emitted_in` по файлам + ручные `cause`/`fix` | 387 / 66 / 32; у пакетов `cause`/`fix` пусты (98) | функции, которая выдаёт код |
| `config_option`: имя, `read_in` | 37 / 1 / 1; `effect` пуст у всех (39) | смысла настройки |
| `test_suite`: путь, число тестов, импорты | 160 / 20 / 9; без `verifies` — 80 / 20 / 9 | имён тестов, маркеров требований, вызываемых команд |
| `capability` + `spec_doc` + `requirement` | 14 спек `draft`, 71 требование `proposed`; у пакетов нет | сверки с кодом (пример расхождения — §4.11), владения файлами |
| `module_doc` (вид записи, генерируется) | 93 / 30 / 21 | — |
| Слои архитектуры | только проза (`architecture/system-architecture.md`, `state/02`) | машинных правил импорта |
| Навигация CLI | `tree`, `docs search/read`, `records read/query`, `relations tree`, `explain-path` | фильтров рёбер по типу и направлению, входа по пути файла |

## Принятые решения

| # | Решение | Источник |
|---|---|---|
| П1 | Слои папок `idea` → `plan` → `state` + `research` + `audit`; в `state` — только реализованное и сверенное с кодом. Строгость — **проверка, не запрет**: ручной перенос не блокируется, `sync` принимает файл и сообщает ошибку, `validate` — ошибка `folder.doc_type_not_allowed` с подсказкой папки, гейт требует 0; `docs new`/`docs move` предупреждают уже на предпросмотре (§4.3) | владелец; строгость — владелец 2026-12-07: «ошибка в проверке + предупреждение у команд агента» |
| П2 | Требования и смысловые поля — **руками** агентом по коду, CLI и тестам; генератор пишет только факты кода | владелец |
| П3 | `rev` у требования; рост `rev` инвалидирует рёбра реализации и проверки | владелец |
| П4 | `@pytest.mark.req("<id>", rev=N)` в тестах, `targets:` у capability | владелец |
| П5 | Полнота карты — одно правило для всех проектов, уровень `error`, без профилей | владелец |
| П6 | Без `INDEX.md` и без перекройки AGENTS.md; навигация — CLI; пробелы CLI — баг-репорты и общие опции CLI | владелец |
| П7 | Новое поведение — через план; в `state` оно попадает только применённой после кода дельтой `change` (§4.9) | выведено из флоу и движка `change` |
| В1 | Спеки живут в `state/<capability>/spec.md`; тип папки `specs` выводится из оборота | владелец 2026-12-07: «да, переносить» |
| В2 | `competitive-analysis` → `.research/`; `constitution` → `constitution/`; `implementation-plan` → `archive/plan/` | владелец 2026-12-07: «да, все три» |
| В3 | **Не подтверждённое кодом переходит в заметки** `notes/` (новый тип папки `notes` и тип файла `note`, §4.3.1). Нужное продукту, но ещё не реализованное становится идеей | владелец: «в заметки неподтверждённые переходят, notes — новый тип папки и файла» |
| В4 | Скил `todoc-navigate` — рецепты CLI из §4.2 **с пояснениями**: зачем вопрос, какая команда, как читать ответ, что делать при промахе | владелец 2026-12-07: «да, но с пояснениями» |
| П8 | `skill-manager` и `session-mining` — **отдельные проекты**: их карта кода — после todoc, своими планами; в этот план не входят. Генератор фактов, как и сейчас, обновляет их записи сам — ручной работы в пакетах нет | владелец 2026-12-07: «после тудок, это отдельные проекты, не включай в тудок» |
| П9 | Правила полноты M1–M19 действуют только в проекте **с заведённой картой кода** (признак — файл `state/architecture/layers.json`); правило одно для всех, пакеты попадут под него, когда заведут карту | владелец 2026-12-07: «правила работают только там, где карта заведена» |
| П11 | Процессы кода описываются **отдельным типом записи `system_process`** (не расширением бизнес-флоу `flow`) — §4.13 | владелец 2026-12-07: «сделать отдельный тип «процесс системы»» |
| П12 | **Все процессы — без исключения**: каждая точка входа, каждая достижимая публичная функция, каждый исход, каждое побочное действие и каждый жизненный цикл; полноту проверяют правила M13–M17 по графу вызовов из фактов | владелец 2026-12-07: «все процессы должны быть задокументированы без исключения» |
| П13 | Скилы документирования кода — **общие для любого проекта с кодом** (живут в `core`, проект — параметр, без зашитых путей todoc): два новых — `code-docs-describe` (описать и сверить код) и `code-docs-processes` (описать процессы); `code-docs-maintainer` и `doc-spec-write` переделываются под новый формат; все обкатываются на todoc — §4.14 | владелец 2026-12-07: «добавить два новых скила и сделать все общими для любого проекта» |
| П14 | Шаг процесса ссылается на термины глоссария (`steps[].terms`), ссылка **проверяется**: шаг вызывает функцию термина — термин обязан быть указан; термин, не упомянутый ни в процессе, ни в требовании, — нарушение; та же связь `uses_term` разрешена требованиям, модулям и capability — §4.15 | владелец 2026-12-07: «да, ссылки в шагах с проверкой» |
| П15 | **Один глоссарий на проект, два уровня** — у каждого проекта папка `glossary/`: страница `glossary/glossary.md` (термин = раздел, собирается из записей) и записи `glossary/terms/<slug>.json`, id `term:<проект>-<slug>` (запись — истина, нужна для ссылок и проверок). **`core`** держит общий словарь — понятия, нужные любому пользователю todoc в любом проекте; **`todoc`** — внутренние понятия кода движка. Глоссарий — ядро связей (архитектура `entity-catalog`): записи-потребители ссылаются ребром `uses_term`, документы — `[[term:…]]`, в том числе на термины `core` из любого проекта. Россыпь — 10 страниц `core/glossary/*.md`, таблица `state/14-glossary.md`, записи в `todoc/records/terms/` без префикса — переносится и уходит в архив — §4.15 | владелец 2026-12-07: «все термины — записи, страница собирается из них»; «глоссарий — ядро, через которое связываются процессы и документы»; «должен быть один глоссарий на проект»; «два уровня: общий в core + свой в каждом проекте», «привести к замыслу core» |
| П16 | **Работа по документированию идёт по агентным флоу** — по назначению типа `agent_flow`: флоу = методика (маршрут, развилки, короткая инструкция шага, скил шага, проверка выхода, вопрос человеку с рекомендацией); скил = подробное «как и почему»; бланк и инструкции типа (`template`, `prompts`) = что и откуда заполнять; очередь `work_queue` = конкретный прогон по списку документов или процессов между сессиями; ключ `flows` у типа сам предлагает флоу. Пять общих флоу в `core` (проект — параметр): приём документации проекта, разбор одного документа, описание процесса кода, описание бизнес-процесса, термин в глоссарий — §4.16. Волны 6, 7, 11 и пилот волны 10 выполняются по ним | владелец 2026-12-07: «агентный флоу по документированию проекта, разбору документации статической и помещению в наш формат», «применить по назначению» |
| П17 | **Домен программы = `capability` v2** (новый тип не нужен): признак `domain_kind` — `feature` (функция для пользователя) или `platform` (техническая подсистема, которой пользуются другие: хранилище и индекс, запись, история); поддомены — ребро `part_of`; «кто чем пользуется» вычисляет индекс из импортов модулей; общие механизмы-процессы принадлежат доменам `platform`; домен связан с контекстом предметной области бизнес-проекта ребром `realizes` — §4.5.4 | владелец 2026-12-07: «расширить возможность до домена», «связать домен программы с бизнес-контекстом» |
| П18 | **Разбор без потерь и одно место у каждого вида знания**: таблица маршрутизации §4.16.1 дополнена видами, которых в ней не было (план целиком, замер, правило работы, описание тестов, история, обзор, пользовательская история, открытый вопрос, инструкция для агента); **выполненные планы архива — полный разбор** через `doc-intake-one`, как прочие документы (задача 6); **решение живёт только в `adr`** — записи `decision` todoc переносятся в архив, ссылки — на ADR, новые записи `decision` разбор не создаёт | владелец 2026-12-07: «полный разбор, как остальные документы», «один дом — документ-решение» |
| П10 | Проверка на живой правке (сквозной путь §4.9) — в конце плана, на ближайшей реальной задаче todoc, когда все правила включены | владелец 2026-12-07: «в конце плана, на ближайшей реальной задаче» |

Решения В1, В2 и В4 подтверждены владельцем 2026-12-07.

**Маршрут по скилу `todoc-plan`.** Идея одна, но со сквозными развилками: поля fm (`verified`,
`relations:`, `claim`), имена типов (`audit`, `note`, связи v2), флаги CLI (`--edge-type`,
`--from-path`), правила валидатора. По скилу это маршрут `Full Portfolio`:
1. `bmad-architecture-spine` — решения AD-n из §4;
2. `bmad-slice-roadmap` — волны из задач §5;
3. `bmad-wave-plan` — план ближайшей волны.

Этот документ — исходный материал для них. **Маршрут утверждён владельцем 2026-12-07**: «да,
используй план как идею» — `Full Portfolio`, вход — этот план, новых идей не заводится.

## 1. Критерии успеха

1. **20 вопросов (§4.2, §4.13, §4.15, §4.16) — 20/20** в бенчмарке ориентации (задача 11): только вызовы CLI, ≤3
   вызова и ≤6K токенов на вопрос, ответ совпадает с эталоном, сверенным по коду.
2. **Карта кода полная** (§4.7, правила M1–M19). `validate --all` даёт 0 нарушений в каждом
   проекте с картой кода (П9) — в этом плане это todoc; правила включены как `error` и одинаковы везде.
3. **Факты свежие.** `gen_code_docs.py all --check` чисто; факты v2 (§4.4) есть у всех записей,
   которые пишет генератор (у пакетов — тем же генератором, без ручной работы, П8).
4. **Смысл проверен.** Каждое требование, каждая ручная запись и каждый документ `state` имеют
   блок `verified`. Аудит сверки лежит в `audits/` todoc. `stale` = 0.
5. **Слои папок** (§4.3) объявляют `allowed_doc_types`; `folder.doc_type_not_allowed` = 0.
6. **Архитектура исполняема.** `state/architecture/layers.json` задаёт разрешённые импорты.
   `architecture.layer_violation` = 0.
7. **Изменения через `change`** (§4.9) описаны во флоу и скилах. Закрыть план без обновления
   `state` нельзя: `plan.state_not_updated`.
8. **Процессы описаны без исключений** (§4.13): M13–M18 = 0 в todoc; один глоссарий на проект (общий — в `core`, свой — в `todoc`), каждый термин — запись с префиксом проекта, раздел глоссария своего проекта и хотя бы один потребитель, M19 = 0 (§4.15); у каждой команды есть ответ на Q17 и Q18.
9. **Экспорты удалены:** ни одного `exports/`, нет типа `export`, `interop export` пишет в stdout.
10. **Гейт зелёный:**
   - `validate` 0, linkcheck 0, `stale` 0 ×5;
   - `gen … --check` чисто;
   - pytest зелёный;
   - `bug_acceptance --gate` без новых `open`.

## 2. Вне скоупа

- Генерация требований, спек или смысловых полей (П2). spec-as-source.
- Номера строк в фактах: агент получает строку через `rg` по квалифицированному имени (§4.1, п. 3).
- Типовой анализ и динамический граф вызовов (трассировка исполнения). Статический граф вызовов
  функций — в скоупе как факты генератора (П12, §4.13); вызовы, которых AST не видит, объявляются в
  `layers.json` → `dynamic_calls`.
- Описание каждой приватной функции отдельным шагом: она покрыта публичной функцией-владельцем (§4.13).
- Эмбеддинги и семантический поиск по коду (`plan/after/search-embeddings-vector.after.md`).
- `INDEX.md`, llms.txt-карты, перекройка AGENTS.md/HOME (П6).
- Веб-панель (отдельный план `web-panel-php-js-over-cli.md`).
- Карта кода пакетов `skill-manager` и `session-mining` — отдельные проекты, после todoc, своими планами (П8).

## 3. Глобальные ограничения

- Файлы — истина, индекс — производная (ADR-0001). Факты пишет только `gen_code_docs.py`, смысл —
  только агент или человек. Генератор не трогает ручные поля и наоборот.
- Запись — review-first (предпросмотр → `--apply --if-hash`) или прямая правка + `sync`.
- **Гейт всегда зелёный, без временных профилей.** Каждая проверка входит одним коммитом с
  контентом, уже приведённым к ней. Правила полноты M1–M19 включаются по одному, когда нарушений
  0 во всех проектах с картой кода (П9).
- Новых зависимостей нет (AST — стандартный `ast`); офлайн и детерминизм (ADR-0005).
- Архивация и терминальные статусы — только по фразе владельца.
- Документ в `state` правится только по факту кода: из аудита или применённой дельты `change`.

## 4. Архитектура и файловая карта

### 4.1. Принципы системы

1. **Вопрос → одно место → рецепт CLI.** Для каждого типового вопроса заранее известно, где
   канонический ответ и каким вызовом его взять (§4.2). Дублей нет: остальные места ссылаются.
2. **Факты генерируются, смысл пишется руками.** Машинное — символы, импорты, обработчики, места
   выдачи кодов, тесты — извлекает `gen_code_docs.py` через AST. Смысл — ответственность,
   инварианты, подводные камни, требования, причины и исправления кодов, эффект настроек —
   пишет агент после чтения кода и сверяет (П2).
3. **Ссылки по имени, а не по строке.** Факты хранят квалифицированные имена
   (`todoc.application.move.plan_move`, `todoc.cli.docs_move`). Строку агент находит через
   `rg -n "def plan_move"`. Так факты не меняются при каждой правке соседнего кода.
4. **Ребро объявляется один раз.** Ручные рёбра — в записях и fm документов. Рёбра из фактов
   строит индекс по указателю, объявленному в реестре связей (`fact_source`, §4.6). Обратные рёбра
   сшиваются автоматически.
5. **Всё проверяется:**
   - полнота — правилами `validate` (§4.7);
   - свежесть фактов — `gen … --check`;
   - свежесть смысла — якорями `derived_from` на `#/facts` и `stale`;
   - правдивость — аудитом и `rev`.
6. **`state` = только проверенное** (§4.3).
7. **Ограниченные ответы** (P7). Одна карточка записи — не больше ~2K токенов; длинное — через
   `--fields`, `--section` и курсоры.
8. **Без новых хранилищ:** всё лежит в файлах датасета и в пересобираемом индексе.

### 4.2. Вопросы агента → где ответ → вызов CLI

`P` — проект (`--project P` или `TODOC_PROJECT=P`). Знак † отмечает общие опции, которые
добавляет задача 3 (§4.10): `relations tree --edge-type/--direction/--from-path` и вложенные
`--fields` у `records read`. Остальные вызовы работают уже сейчас.

| # | Вопрос | Канонический ответ | Вызов CLI |
|---|---|---|---|
| Q1 | Что это за продукт, из каких доменов (функции и подсистемы) и кто чем пользуется? | `state/README.md` + записи `capability` (`domain_kind`, `part_of`, вычисленное `uses_domain`) | `records list --entity-type capability --fields record_id,title,summary,domain_kind` → `relations tree --from capability:P-X --edge-type uses_domain\|part_of` † |
| Q2 | Где в коде возможность X? | `capability.targets` → модули; `entry_points` → команды | `relations tree --from capability:P-X --edge-type owns\|exposes --depth 1` † |
| Q3 | Что делает команда, где обработчик, что она вызывает? | `cli_command`: `purpose`, `facts.handler`, `facts.calls`, `facts.emits` | `records read --id cli_command:P-docs-move --fields purpose,facts.handler,facts.calls,facts.emits` † |
| Q4 | Где определён символ S и что он делает? | `code_module.facts.symbols[]` (имя, вид, сигнатура, первая строка докстроки) | `docs search --query S --within projects/P/records/code_modules` → `records read --fields facts.symbols` † → `rg -n` |
| Q5 | Что модуль обещает, что в нём опасно? | `code_module`: `responsibility`, `invariants`, `gotchas`, `extension` | `records read --id code_module:… --fields responsibility,invariants,gotchas,extension` † |
| Q6 | Что система ДОЛЖНА делать в X? | `state/<cap>/spec.md` (требования SHALL + сценарии) | `docs read --id <спека> --section Требования` |
| Q7 | Чем реализовано и чем проверено требование R? | рёбра `implemented_by`, `verified_by` | `relations tree --from requirement:R --edge-type implemented_by\|verified_by` † |
| Q8 | Что сломается, если поменять файл F? | обратные импорты, тесты, требования, команды, устаревающие документы | `relations tree --from-path F --direction in --edge-type imports\|tests\|implements\|calls\|derived_from --depth 3` † |
| Q9 | Какие тесты запустить после правки F? | `test_suite` с ребром `tests` на F и его обратные импорты + тесты требований F | тот же вызов, `--entity-type test_suite` †; `next_actions` содержит argv `pytest` |
| Q10 | Откуда код диагностики и как его чинить? | `diagnostic_code`: `facts.emitted_by`, `cause`, `fix` | `records read --id diagnostic_code:P-move-target-exists` |
| Q11 | Что делает настройка и где она читается? | `config_option`: `effect`, `facts.read_by` | `records read --id config_option:…` |
| Q12 | Почему так сделано? | ADR, ребро `decided_by` от capability, требования или модуля | `relations tree --from <id> --edge-type decided_by` † → `docs read --id <adr>` |
| Q13 | Какие правила слоёв нельзя нарушать? | `state/architecture/layers.json` + arc42 | `docs read --id <layers>`; нарушения — `validate --all` |
| Q14 | Как правильно добавить команду, код, настройку, тип или модуль? | рецепты `howto` с `audience: developer` (примеры проверяет doctest-харнесс) | `docs list --doc-type howto --attribute audience developer --fields id,title` |
| Q15 | Что сейчас меняется рядом (конфликты)? | планы и `change` с `covers` на capability или требование | `relations tree --from capability:P-X --edge-type covered_by` † |
| Q16 | Что известно сломанным в этой области? | `bug_report` с ребром `affects` | `relations tree --from code_module:… --edge-type affected_by` † |

Рецепты Q1–Q16 с пояснениями — содержимое скила `todoc-navigate` (В4) и раздела «Навигация» в
`references/agent-contract.md`. Если вопрос не решается за ≤3 вызова, это пробел системы: баг-репорт
или правка рецепта.

### 4.3. Слои папок и устройство `state`

| Тип папки | Где | `allowed_doc_types` | Статусы | Вопрос |
|---|---|---|---|---|
| `idea` | `ideas/`, `ideas/<slug>/` | `idea` | `captured`, `planned`, `in_progress` | что можно сделать потом |
| `plan` | `plan/`, `ideas/<slug>/plan/` | `plan`, `after_plan`, `roadmap` | `active`, `in_progress`, `deferred` | что утверждено к переходу |
| `state` | `state/` и всё под ним | `state_doc`, `spec_doc`, `architecture_doc` | `active`, `deprecated` | как работает **сейчас** |
| `notes` (**новый как полноценный тип**) | `notes/` на любой глубине | `note` | `open`, `verified`, `refuted`, `promoted` (закрытые → `archive/`) | что утверждается, но **не подтверждено** кодом |
| `research` | `.research/` | `research_report`, `research_note`, `competitive_analysis` | любые | что известно снаружи |
| `audit` (**новый**) | `audits/` на любой глубине | `audit_report` | `active`, `done` | совпадает ли факт с кодом |
| `archive` | `archive/` | любые | терминальные | что закрыто |

**Как действует ограничение (решение владельца 2026-12-07).** Это проверка после факта, а не запрет:
файлы — истина, раскладывать руками можно как угодно.
- Ручной перенос или правка ничем не блокируются; `sync` принимает файл и возвращает ошибку
  `folder.doc_type_not_allowed` (как и другие ошибки валидатора — файл не откатывается).
- `validate` показывает ту же ошибку; `suggested_fixes` называет папку, где этот вид разрешён
  (по `allowed_doc_types` описателей, ближайшую в том же проекте), и готовую команду `docs move`.
- Гейт перед коммитом требует 0 таких ошибок (критерий 5).
- `docs new` и `docs move` на предпросмотре добавляют то же предупреждение в `diagnostics` и
  `guidance` («этот вид сюда не кладут, его место — …»); `--apply` не отказывает — решение за
  человеком, а гейт поймает нарушение.
- Вид документа берётся из шапки (`doc_type` в fm). Если вида в шапке нет и его назначает правило
  папки, при переносе вид меняется вместе с папкой — нарушения нет.

Терминальные статусы `idea` и `plan` уводят документ в `archive/`. JSON-записи (`entity_type`)
ключом `allowed_doc_types` не ограничиваются.

```
projects/<slug>/state/
  README.md                    state_doc: продукт, таблица возможностей (Q1)
  architecture/
    arc42.md                   architecture_doc: контекст, слои, поток данных (из architecture/ и state/02)
    layers.json                машинные правила импорта (Q13, правило M11)
  <capability>/
    spec.md                    spec_doc v3: назначение, требования SHALL + сценарии (Q6)
    <тема>.md                  state_doc: как устроена возможность (по необходимости)
```

**Контракт `state`** (для всего под `state/`):
1. Только `active` или `deprecated`.
2. В fm блок
   `verified: {commit: <sha>, date: <YYYY-MM-DD>, by: agent|human, audit: "doc:…"}`.
3. Якоря `derived_from` на `#/facts` модулей, о которых документ говорит. Когда код меняется,
   генератор обновляет факты, `stale` помечает документ, и агент сверяет его заново.
4. Секции `state_doc`: `## Назначение`, `## Реализованное поведение`, `## Контракты и инварианты`.

**Контракт `audit_report`.** Секции:
- `## Охват и метод` — коммит, что и какими командами сверяли;
- `## Вердикт`;
- `## Находки` — таблица «утверждение | вердикт | доказательство (код / тест / проба CLI) |
  действие»;
- `## Действия`.

Старый формат (P0/P1/P2) остаётся допустимым через `any_of_sections`.

#### 4.3.1. Заметки `notes/` и тип `note`

Заметка — **одно** неподтверждённое утверждение или наблюдение. Сюда попадает всё, что сверка
выносит из `state`, спек и записей, а также непроверенные факты из чатов, Jira и исследований.

```markdown
---
doc_type: note
status: open                          # open | verified | refuted | promoted
claim: "`docs move` применяет перенос по `--if-plan-hash`"
source: "doc:projects/todoc/specs/move-folderize/spec.md#requirement-req-001"   # документ, аудит, чат, код
scope: "capability:todoc-move-folderize"
verify_by: "проба `docs move --apply --if-plan-hash …` + чтение `todoc.cli.docs_move`"
found_in: "doc:projects/todoc/audits/state-verification-2026-12.md"
---
# Заметка: <утверждение коротко>

## Утверждение
## Почему не подтверждено
## Как проверить
## Итог                                 # «Не проверено.» до закрытия, затем — что получилось
```

**Реализовано 2026-12-07** (редакция 5): `demo/.todoc/doc_types/note/` — `type.json` v1.0
(описание с «когда НЕ применять», четыре обязательных раздела, статусы, `status_basis`,
`status_phases`), `schema.json` (обязательны `claim` 10–300 симв., `source`, `verify_by`;
необязательны `scope`, `found_in`; `verified`/`refuted` требуют `evidence`, `promoted` —
`promoted_to`), `template.md` и четыре промпта (создание через `docs new --attributes-file`,
закрытие в два шага, «заметку не удаляют»). Тип папки `notes` описан заново. Первая заметка —
`notes/small-corpus-read-vs-search.md`.

Переходы (скил `todoc-transitions`):

| Итог проверки | Статус | Что дальше |
|---|---|---|
| Подтверждено кодом | `verified` | строка аудита → правка `state` (§4.9, строка «аудит»); заметка → `archive/` |
| Опровергнуто | `refuted` | основание в «Итог»; при необходимости — исправление источника; → `archive/` |
| Не реализовано, но нужно продукту | `promoted` | `docs new --doc-type idea` с ребром `derived_from` на заметку; → `archive/` |

Правила валидатора:
- в `notes/` только `note` (`allowed_doc_types`) — **движок, задача 1**;
- у заметки обязательны `claim`, `source` и `verify_by` — `document.schema_violation` по
  `schema.json` типа (отдельный код `note.fields_missing` не нужен: указатель поля уже в диагностике);
- раздел «Итог» обязателен всегда (`required_sections`); исход требует `status_basis`
  (`status.basis_missing`) и `evidence` / `promoted_to` (`document.schema_violation`) — вместо
  `note.outcome_missing`;
- на заметку нельзя ссылаться ребром `implemented_by` или `verified_by`: неподтверждённое не
  становится нормой (`relation.condition_failed`).

Прежнее содержимое `notes/` todoc заметками в этом смысле не было и **перенесено 2026-12-07**:
- `agent-contract.md`, `how-to-read-this-demo.md`, `token-economy.md` — в `references/`
  (`doc_type: reference`: это проверенные правила и справка, а не гайды; папка `references/` уже есть);
- `unified-cli-release.md` — в `reports/` (`task_report`: разделы легли один в один, тип
  `release_note` без правила и документов не понадобился).

Перенос шёл через `docs move` (ссылки переписаны); `agent-contract.md` перенесён вручную с
переписыванием относительных ссылок — `docs move` отказал `move.wikilink_ambiguous` из-за
одноимённой записи `records/documents/agent-contract.json` (BUG-127). Тип `note` раньше носили и
файлы `change open`: теперь у них свои типы `change_proposal` / `change_tasks` (движок и демо),
заодно закрыт BUG-113 (полные метаданные `id`/`lang`/`created`/`updated`).

ADR остаются в `adr/`: решения — история с `supersedes`, а не факт AS-IS. Пользовательские
документы `user/` описывают использование; их примеры проверяет doctest-харнесс.

### 4.4. Карта кода: факты v2 (генерирует `gen_code_docs.py`, AST)

Все факты детерминированы и проверяются `gen … --check`. Новые поля:

| Запись | Новые факты | Как извлекаются |
|---|---|---|
| `code_module` | `symbols[]`: `{name, qualname, kind: class\|function\|const, public, signature, doc}`; `imported_by[]`; `imports_external[]`; `defines_commands[]` | верхнеуровневые `def`/`class`/присваивания, `public` по `__all__` или отсутствию `_`; сигнатура — `ast.unparse` аргументов и аннотации результата; `doc` — первая строка докстроки; `imported_by` — обратный индекс `imports_internal`; `imports_external` — корни внешних импортов (`click`, `pathspec` …) |
| `cli_command` | `handler: {module, function}`; `calls[]`: квалифицированные имена функций приложения; `emits[]`: коды в теле обработчика | декорированная функция `@<group>.command(...)`; импорты внутри тела обработчика (`from todoc.application.move import plan_move`) и использованные имена; строковые литералы, совпавшие с каталогом кодов |
| `code_module` (граф вызовов, П12) | `symbols[].calls[]` — квалифицированные имена внутренних функций, которые вызывает функция; `symbols[].emits[]` — коды в теле; `symbols[].effects[]` — вызванные примитивы-действия из `layers.json` → `effects`; `entry_points[]` модуля (SDK, `todoc.testing`, `__main__`) | разрешение имён по импортам модуля и `self.`-методам класса; вызовы из `layers.json` → `dynamic_calls` добавляются как есть; повтор — побайтно тот же результат |
| `diagnostic_code` | `emitted_by[]`: `module.function` (вместо одних файлов) | литерал кода внутри тела функции |
| `config_option` | `read_by[]`: `module.function` | литерал имени внутри тела функции |
| `test_suite` | `tests[]`: `{name, reqs: [{id, rev}], commands: [["docs","move"], …]}` | функции `test_*`; маркеры `req` у функции и `pytestmark`; последовательности строковых литералов в вызовах, совпавшие с путями команд из записей `cli_command` |

Пример факта `code_module` (сокращено):

```json
{
  "record_id": "code_module:todoc-application-move",
  "facts": {
    "path": "src/todoc/application/move.py", "layer": "application", "loc": 410,
    "symbols": [
      {"name": "plan_move", "qualname": "todoc.application.move.plan_move", "kind": "function", "public": true,
       "signature": "(ctx: DatasetContext, *, source: str | None = None, doc_id: str | None = None, target: str, keep_id: bool = False, pin_type: bool = False) -> MovePlan",
       "doc": "Build a read-only move plan with link rewrites."},
      {"name": "apply_move", "qualname": "todoc.application.move.apply_move", "kind": "function", "public": true, "signature": "(ctx, plan, *, if_plan_hash: str, …)", "doc": "…"}
    ],
    "imports_internal": ["code_module:todoc-application-move-rewrite", "code_module:todoc-application-write"],
    "imported_by": ["code_module:todoc-cli", "code_module:todoc-application-folderize"],
    "imports_external": [],
    "test_files": ["tests/unit/test_move.py", "tests/unit/test_move_guards.py"]
  },
  "responsibility": "…", "invariants": ["…"], "gotchas": ["…"], "extension": "…",
  "verified": {"commit": "…", "date": "…", "by": "agent", "audit": "doc:projects/todoc/audits/state-verification-2026-12.md"}
}
```

Сигнатура и `doc` в примере показывают формат, а не точные значения. Значения пишет генератор.

### 4.5. Смысловой слой (руками, сверяется с кодом)

| Где | Ручные поля | Правило |
|---|---|---|
| `capability` v2 (домен программы, §4.5.4) | `title`, `summary`, `spec_path` (в `state`), **`domain_kind`** (`feature` / `platform`), **`targets`** (glob-ы файлов, которыми capability владеет), **`entry_points`** (команды), `status`, `verified`; рёбра `part_of`, `realizes` | каждый файл кода принадлежит ровно одной capability (M1); общая инфраструктура — capability `P-platform` |
| `code_module` | `responsibility` (одна фраза: зачем модуль), `invariants[]`, `gotchas[]`, `extension` (как правильно расширять), `verified` | заполнено у каждого модуля (M3) |
| `cli_command` | `purpose`, `examples[]` (исполняет doctest-харнесс), `verified` | у каждой команды (M4) |
| `diagnostic_code` | `cause`, `fix` | у каждого кода (M6) |
| `config_option` | `effect`, `default` | у каждой настройки (M7) |
| `requirement` v2 | `title`, `statement` (= тело секции спеки), `rev`, `status`, `priority`, `kind`, `verified`; рёбра `belongs_to`, `implemented_by` (модуль или команда, с `rev`), `refines`, `decided_by` | §4.5.1 |
| `spec_doc` v3 | §4.5.2 | — |
| `term` | `code_names[]` — имена классов и функций, которые воплощают термин; `verified` (§4.15) | имя существует в `facts.symbols` (M12) |
| `state/architecture/layers.json` | слои и разрешённые импорты | §4.5.3 |
| fm документов | `relations:` (типизированные рёбра), `covers:` (у планов и `change`) | §4.6 |

#### 4.5.1. Запись `requirement` v2

```json
{
  "record_id": "requirement:todoc-move-folderize-001",
  "entity_type": "requirement",
  "title": "перенос с пересчётом ссылок",
  "capability": "capability:todoc-move-folderize",
  "statement": "`docs move` SHALL без `--apply` возвращать предпросмотр с `plan_hash`, …, а применять только с `--apply --if-hash`.",
  "rev": 1, "status": "active", "priority": "P1", "kind": "functional",
  "source_path": "projects/todoc/state/move-folderize/spec.md",
  "verified": {"commit": "…", "date": "…", "by": "agent", "audit": "doc:projects/todoc/audits/state-verification-2026-12.md"},
  "relations": [
    {"type_id": "belongs_to", "target": {"kind": "record", "id": "capability:todoc-move-folderize"}},
    {"type_id": "implemented_by", "target": {"kind": "record", "id": "cli_command:todoc-docs-move"}, "rev": 1},
    {"type_id": "implemented_by", "target": {"kind": "record", "id": "code_module:todoc-application-move"}, "rev": 1}
  ]
}
```

Проверки:
- `requirement.statement_drift` — `statement` ≠ тело секции в спеке;
- `requirement.revision_mismatch` — ребро или маркер теста с другим `rev`;
- `requirement.state_mismatch`:
  - `active` разрешён только при `source_path` под `state`;
  - `proposed` — только в дельте `change`, идее или плане.

Поле `acceptance` удаляется: проверку указывает маркер в тесте.

#### 4.5.2. Формат `spec_doc` v3

```markdown
---
doc_type: spec_doc
status: active
capability: capability:todoc-move-folderize
verified: {commit: …, date: …, by: agent, audit: "doc:projects/todoc/audits/state-verification-2026-12.md"}
derived_from: ["projects/todoc/records/code_modules/application-move.json#/facts@sha256:…"]
---
# Move & folderize

## Назначение
Одна-две фразы: зачем возможность.

## Требования

### Requirement: todoc-move-folderize-001 — перенос с пересчётом ссылок
`docs move` SHALL без `--apply` возвращать предпросмотр с `plan_hash` и ничего не менять, …

#### Scenario: предпросмотр не пишет
- **WHEN** агент вызывает `docs move --from a.md --to b.md`
- **THEN** ответ содержит `plan_hash`, файлы датасета не меняются, `next_actions` содержит argv с `--apply --if-hash`

## Не цели
## Открытые вопросы
```

Правила формата:
- заголовок требования начинается с id записи;
- одно поведение на требование;
- в требовании SHALL/MUST, описание ≤500 символов, минимум один `#### Scenario:` WHEN/THEN.

Пользовательские истории и критерии успеха — материал плана, в `state` их нет. Владение кодом и
интерфейсы спека не перечисляет: они берутся из `capability.targets` и графа (Q2).

#### 4.5.3. Исполняемые правила слоёв `layers.json`

```json
{
  "schema_version": 1,
  "layers": {
    "cli":          {"paths": ["src/todoc/cli.py"], "may_import": ["*"]},
    "sdk":          {"paths": ["src/todoc/sdk/**"], "may_import": ["application", "domain", "output", "errors"]},
    "application":  {"paths": ["src/todoc/application/**"], "may_import": ["domain", "ports", "adapters", "typing_system", "errors", "composition", "service"], "forbid_external": ["click"]},
    "domain":       {"paths": ["src/todoc/domain/**"], "may_import": ["errors"], "forbid_external": ["click"]},
    "adapters":     {"paths": ["src/todoc/adapters/**"], "may_import": ["domain", "ports", "errors"]}
  }
}
```

Значения в примере показывают формат. Настоящие слои и разрешения агент выводит из фактического
кода при сверке. Существующие нарушения либо чинятся, либо фиксируются явным исключением
`exceptions: [{module, imports, reason, adr}]`. `validate` проверяет `facts.imports_internal` и
`imports_external` каждого модуля по правилам (M11).

#### 4.5.4. Домены программы (`capability` v2, П17)

Домен — область программы со своими модулями, командами, требованиями, процессами и терминами
(«хранилище, индекс и кэш» — это «работа с БД» todoc). Отдельного типа нет: домен — запись
`capability`, 14 записей todoc переиспользуются.

| Поле или связь | Что значит | Кто пишет |
|---|---|---|
| `domain_kind` | `feature` — функция, которую видит пользователь (поиск, перенос, скилы); `platform` — техническая подсистема, которой пользуются другие домены (хранилище и индекс, запись, история) | руками, по коду |
| `targets`, `entry_points` | модули и команды домена; каждый модуль и команда — ровно у одного домена (M1, M2) | руками, по коду |
| `part_of` → `capability` | поддомен: «индекс», «кэш разбора» → «хранилище» | руками |
| `uses_domain` → `capability` | домен пользуется другим доменом | **вычисляет индекс** из импортов модулей `targets` (AD-5), руками не пишется |
| `realizes` → `bounded_context` | домен реализует контекст предметной области бизнес-проекта («заказы» → домен заказов); у todoc бизнес-контекстов нет, связь пустая | руками |
| `belongs_to` ← `system_process` | процессы домена; механизм (`kind: mechanism`) принадлежит домену `platform` | руками |

Проверки (семейство `architecture.*`, AD-9; входят в M11):
- домен `platform` не пользуется доменом `feature` — `architecture.domain_inversion`;
- механизм принадлежит домену `platform`, у поддомена тот же `domain_kind`, что у родителя, циклов
  `part_of` нет — `capability.domain_invalid`.

Гипотеза раскладки todoc (проверяется по коду в задаче 5, ответ — по импортам):
- `platform`: хранилище и индекс, запись и `sync`, история, валидация, типы и конфигурация, форматы,
  записи и связи, стейт и контекст, проекты, новая `todoc-platform` (ошибки, сервис, сборка, вывод, SDK);
- `feature`: обзор, поиск и чтение; перенос документов; скилы; флоу и очереди; выгрузки.

Цепочка бизнес-проекта замыкается: шаг бизнес-процесса → процесс системы → домен программы →
модули; и домен → контекст предметной области, к которому относится бизнес-процесс.

### 4.6. Связи v2

Каждый `relation_type/type.json` получает поля:
- `inverse` — имя обратного ребра;
- `source_types` и `target_types`;
- `target_condition` — например, `status == active`;
- `fact_source` — для рёбер из фактов: тип записи и JSON Pointer.

Индекс строит и сшивает обратные рёбра.

| Ребро | Обратное | Источник → цель | Откуда |
|---|---|---|---|
| `owns` | `owned_by` | capability → code_module | `capability.targets` (glob → модули) |
| `exposes` | `exposed_by` | capability → cli_command | `capability.entry_points` |
| `belongs_to` | `has_part` | requirement → capability | вручную |
| `implemented_by` | `implements` | requirement → code_module, cli_command (с `rev`) | вручную |
| `verified_by` | `verifies` | requirement → test_suite (с `rev`) | `fact_source: test_suite /facts/tests/*/reqs` |
| `imports` | `imported_by` | code_module → code_module | `fact_source: code_module /facts/imports_internal` |
| `tests` | `tested_by` | test_suite → code_module | `fact_source: test_suite /facts/imports_internal` |
| `invokes` | `invoked_by` | test_suite → cli_command | `fact_source: test_suite /facts/tests/*/commands` |
| `handled_by` | `handles` | cli_command → code_module | `fact_source: cli_command /facts/handler/module` |
| `calls` | `called_by` | cli_command → code_module | `fact_source: cli_command /facts/calls` (имя → модуль) |
| `emits` | `emitted_by` | code_module → diagnostic_code | `fact_source: diagnostic_code /facts/emitted_by` |
| `reads` | `read_by` | code_module → config_option | `fact_source: config_option /facts/read_by` |
| `refines` | `refined_by` | requirement → requirement | вручную |
| `decided_by` | `decides` | capability, requirement, code_module → adr (П18: только ADR) | вручную / fm `relations:` |
| `explains` | `explained_by` | state_doc, architecture_doc, howto → capability, requirement, code_module | fm `relations:` |
| `documents` | `documented_by` | howto, troubleshooting → cli_command, diagnostic_code | fm `relations:` |
| `covers` | `covered_by` | plan, change, task → capability, requirement, idea | fm `covers:` |
| `affects` | `affected_by` | bug_report → code_module, cli_command, capability | fm `relations:` |
| `supersedes`, `depends_on`, `derived_from`, `fixes` | как сейчас + обратные | без изменений | — |

Блок fm в Markdown:

```yaml
relations:
  - {type: explains, target: "capability:todoc-move-folderize"}
  - {type: affects, target: "code_module:todoc-application-move"}
```

### 4.7. Полнота карты: единые правила (все проекты с картой кода, `error`, П9)

| # | Правило | Код |
|---|---|---|
| M1 | Каждый файл кода принадлежит ровно одной capability (`targets`) | `map.file_unowned`, `map.file_multi_owned` |
| M2 | Каждая команда входит в `entry_points` ровно одной capability | `map.command_unowned` |
| M3 | У каждого модуля есть `responsibility`; `invariants`, `gotchas` и `extension` — по сверке, пустой список допустим, если указан `verified` | `map.module_intent_missing` |
| M4 | У каждой команды есть `purpose`, хотя бы один тест вызывает её (`invoked_by`), и хотя бы одно требование её реализует | `map.command_purpose_missing`, `map.command_untested`, `map.command_unspecified` |
| M5 | У каждого `active`-требования есть `implemented_by` и `verified_by` текущего `rev` | `map.requirement_uncovered`, `requirement.revision_mismatch` |
| M6 | У каждого кода диагностики есть `cause` и `fix` | `map.diagnostic_undocumented` |
| M7 | У каждой настройки есть `effect` | `map.config_effect_missing` |
| M8 | Каждый `test_suite` несёт хотя бы один маркер `req` | `map.test_unlinked` |
| M9 | Каждый модуль реализует хотя бы одно требование (прямо или через команду, которая его вызывает) | `map.module_unspecified` |
| M10 | Всё под `state` проверено (§4.3); неподтверждённое лежит в `notes/` (§4.3.1) | `state.unverified_status`, `state.unverified`, `document.schema_violation` (схема `note`), `status.basis_missing` |
| M11 | Импорты соблюдают `layers.json` | `architecture.layer_violation` |
| M12 | Ссылки на код в ручных полях существуют: `term.code_names`, имена в `extension`, `targets`, `steps[].code` процессов | `map.code_name_missing` |
| M13 | Каждая точка входа (команда, функция SDK и `todoc.testing`, `python -m todoc`, скрипт `tools/*`) запускает хотя бы один процесс (§4.13) | `process.entry_point_uncovered` |
| M14 | Каждая публичная функция, достижимая из точки входа, — в шаге процесса; недостижимых публичных функций нет | `process.function_uncovered`, `map.function_unreachable` |
| M15 | Каждый код, который может выдать шаг, — в его `outcomes` или в `results` процесса | `process.outcome_undocumented` |
| M16 | Каждое побочное действие шага (`layers.json` → `effects`) — в его `writes` | `process.effect_undocumented` |
| M17 | У каждого типа со статусами есть процесс `lifecycle`, у каждого разрешённого перехода — шаг | `process.lifecycle_missing`, `process.transition_missing` |
| M18 | Шаг процесса, вызывающий функцию термина, ссылается на термин (§4.15) | `process.term_missing` |
| M19 | Каждый термин имеет потребителя (ребро `uses_term` или упоминание `[[term:…]]`, из любого проекта); терминов вне записей нет; запись лежит в `glossary/terms/` своего проекта с префиксом проекта в id; глоссарий проекта собран из записей (§4.15) | `map.term_unused`, `glossary.inline_table`, `glossary.misplaced_term`, `gen … --check` |

Правила зашиты в валидатор и одинаковы для всех проектов. В проектах без кода (core, shop-demo) они
выполняются тривиально. Отчёт `gen_code_docs.py coverage` показывает ту же матрицу для работы, но
решение выносит `validate`.

### 4.8. Свежесть и правдивость: что происходит при правке кода

1. Агент меняет `src/…`.
2. `gen_code_docs.py all` обновляет факты. Изменились символы, импорты, коды или тесты.
3. `stale` помечает всё с якорями `derived_from` на изменившиеся факты: `module_doc`, документы
   `state`, требования.
4. `validate` показывает новые нарушения M1–M19. Примеры: новый код без `cause`/`fix`, новый
   модуль без владельца, импорт против `layers.json`, новая функция или исход без шага процесса.
5. Агент по флоу [doc-sync](../flows/agent/doc-sync.md):
   - сверяет смысл с диффом;
   - правит ручные поля и шаги затронутых процессов (§4.13);
   - если поменялось поведение требования — `rev+1` и маркеры тестов;
   - выполняет `stale --reanchor`.

Гейт пропускает только согласованное состояние.

### 4.9. Путь изменения (П7)

| Ситуация | Путь | Что попадает в `state` |
|---|---|---|
| Новая или изменённая функция | `dev-lifecycle` «фича»: идея → план (`covers:` — затронутые capability и требования) → `change open` → TO-BE-требования **дельтами** `## ADDED/MODIFIED/REMOVED: Requirement: <id>` на `state/<cap>/spec.md` со статусом `proposed` → `task-exec` (код, тесты с маркером нового `rev`) → `doc-sync` → `change validate` → `change apply` → записи `requirement`: `rev+1`, `active`, `verified` → `change verify` + `validate` (M1–M19) → закрытие по фразе → `change archive` | только применённая после кода дельта |
| Баг: код разошёлся со `state` | баг-репорт (`affects` → модуль) → фикс кода и теста → авто-закрытие репорта | ничего: `state` уже прав |
| Утверждение не подтверждено кодом | заметка `note` (`open`) в `notes/` с `claim`, `source`, `verify_by` → проверка → `verified` (в `state` через аудит) / `refuted` / `promoted` (в идею) | ничего до подтверждения |
| Аудит: `state` разошёлся с кодом | находка в `audit_report` → прямая правка `state` + `sync`; `verified.audit` указывает на аудит; смысл поменялся → `rev+1` | исправленный факт |
| Рефакторинг без изменения поведения | `dev-lifecycle` «микро»: `task-exec` → `doc-sync` (факты, якоря, смысловые поля модулей) | при необходимости — `targets` и `layers.json` |

Шаг `close` флоу `dev-lifecycle` проверяет `plan.state_not_updated`: если у плана есть `covers:`
на требования, а применённого `change` (или правки по аудиту) нет, план не закрывается.

### 4.10. Навигация: общие опции CLI вместо новых документов

Новых команд нет. Добавляются общие опции существующих команд:

| Опция | Где | Зачем |
|---|---|---|
| `--edge-type a\|b`, `--direction in\|out\|both` | `relations tree`, `relations graph` | Q2, Q7, Q8: только нужные рёбра и сторона |
| `--from-path <файл кода>` | `relations tree` | Q8–Q9: вход по пути `src/…` → запись `code_module` |
| `--project` | `status`, `relations tree` (сейчас только `TODOC_PROJECT`) | единообразие окна — баг-репорт BUG-126 |
| `--fields` с вложенными путями (`facts.symbols`) | `records read` (сейчас опции нет) | Q3–Q5 без полной записи |
| `next_actions` с argv `pytest …` | `relations tree --entity-type test_suite` | Q9 |

### 4.11. Сквозной пример: `docs move` (проверено по коду 2026-12-07)

| Вопрос | Ответ сегодня | Ответ в системе |
|---|---|---|
| Q3 обработчик | искать в `cli.py` (6827 строк) | `facts.handler = todoc.cli.docs_move`; `facts.calls = [todoc.application.move.plan_move, …apply_move, …digest]` |
| Q4 сигнатура `plan_move` | `rg` + чтение файла | `facts.symbols[plan_move].signature` |
| Q7 требование и тесты | спека `draft`, тесты перечислены текстом «и ещё 14» | `requirement:todoc-move-folderize-001` → `implemented_by` (команда, модуль), `verified_by` (`unit-move`, `unit-move-rewrite`, `cli-docs-move`) с `rev` |
| Q8 последствия правки `move.py` | неизвестно | `imported_by`: `cli`, `folderize`; тесты: 10 файлов; требования `move-folderize-001..004` |

**Расхождение, найденное при подготовке примера** (будущая строка аудита). Требование
`move-folderize-001` в [спеке](../specs/move-folderize/spec.md) говорит «применять только с
`--apply --if-plan-hash`». В коде (`docs_move`) канонический флаг — `--if-hash`, а
`--if-plan-hash` помечен `deprecated`. Ещё пример: заголовок `state/03-cli-reference` говорит
«27 команд», а листовых команд 108. Эти расхождения — довод за ручную сверку (П2).

### 4.13. Процессы системы (П11, П12)

**Процесс** — что происходит в коде от входа до результата: шаги, решения, записи, исходы. Формат —
новый тип записи `system_process` (П11). Он отделён от бизнес-флоу `flow` (актор и состояния
продукта) и от маршрута агента `agent_flow` (шаги работы агента). Истина — JSON-запись
`records/processes/<slug>.json`, id `process:<проект>-<slug>`. Отдельного Markdown-двойника нет;
диаграмму последовательности печатает опция существующей команды чтения (новых команд нет, §4.10).

**Полнота — без исключений (П12).** «Все процессы» проверяется машиной, а не на глаз:

| Что должно быть описано | Как проверяется | Код |
|---|---|---|
| Каждая точка входа: 108 команд CLI, публичные функции SDK `todoc.sdk` и `todoc.testing`, `python -m todoc`, скрипты `tools/*` | точка входа есть в `trigger` хотя бы одного процесса | `process.entry_point_uncovered` (M13) |
| Каждая публичная функция кода, достижимая из точки входа | названа в `steps[].code` хотя бы одного процесса; приватные (`_…`) покрываются публичной функцией-владельцем | `process.function_uncovered` (M14) |
| Публичная функция, недостижимая ни из одной точки входа | мёртвый код или пропущенная точка входа — баг-репорт и удаление либо новая точка входа | `map.function_unreachable` (M14) |
| Каждый код диагностики, который может выдать шаг (сам или через вызываемые функции) | есть в `steps[].outcomes` этого шага или в `results` процесса | `process.outcome_undocumented` (M15) |
| Каждое побочное действие шага: запись файла, событие истории, публикация индекса, блокировка, запись стейта, вывод в stdout | есть в `steps[].writes`; список примитивов-действий — ключ `effects` в `state/architecture/layers.json` | `process.effect_undocumented` (M16) |
| Каждый жизненный цикл: 11 типов со статусами (`idea`, `plan`, `note`, `state_doc`, `roadmap`, `after_plan`, `change`, `task`, `requirement`, `decision`, `rule`) | процесс `kind: lifecycle` на тип; каждый разрешённый переход — шаг с командой, которая его делает | `process.lifecycle_missing`, `process.transition_missing` (M17) |
| Ссылки на код в шагах | имя существует (как M12) | `map.code_name_missing` |

Достижимость и действия считает генератор фактов по статическому графу вызовов (§4.4, новые
`symbols[].calls`, `symbols[].emits`, `symbols[].effects`). Вызов через реестр или обратный вызов,
который AST не видит, объявляется явно в `layers.json` → `dynamic_calls` (вызывающий → вызываемый) —
это тоже проверяемые данные, а не исключение.

**Виды процессов** (`kind`): `command` — сценарий одной или нескольких команд; `mechanism` —
общий механизм, на который ссылаются другие процессы (`uses_process`): чтение со снимком индекса,
запись review-first с CAS, `sync` ручной правки, публикация индекса, журнал истории и откат,
перенос с переписыванием ссылок, блокировки; `lifecycle` — статусы типа; `tool` — скрипт `tools/*`;
`library` — сценарии SDK и `todoc.testing`.

Формат записи (сокращено):

```json
{
  "record_id": "process:todoc-docs-move",
  "entity_type": "system_process",
  "title": "Перенос документа с переписыванием ссылок",
  "kind": "command",
  "trigger": {"commands": ["cli_command:todoc-docs-move"], "sdk": [], "tools": [], "lifecycle": null},
  "actor": "agent",
  "preconditions": ["документ существует", "целевая папка существует"],
  "steps": [
    {"id": "s1", "title": "Построить план переноса", "code": ["todoc.application.move.plan_move"],
     "terms": ["term:write-plan"],
     "reads": ["files", "index"], "writes": [], "outcomes": ["move.target_exists", "move.target_dir_missing"]},
    {"id": "s2", "title": "Режим: без --apply — показать план и выйти", "decision": {"if": "нет --apply", "then": "end:preview", "else": "s3"}},
    {"id": "s3", "title": "Применить через запись review-first", "code": ["todoc.application.move.apply_move"],
     "uses_process": "process:todoc-write-review-first", "writes": ["files", "history", "index"],
     "outcomes": ["move.plan_stale", "move.wikilink_ambiguous"]}
  ],
  "results": [
    {"id": "preview", "exit_code": 0}, {"id": "applied", "exit_code": 0},
    {"id": "conflict", "exit_code": 5, "codes": ["move.plan_stale"]}
  ],
  "invariants": ["без --apply файлы не меняются"],
  "verified": {"commit": "…", "date": "…", "by": "agent", "audit": "doc:projects/todoc/audits/…"},
  "relations": [{"type_id": "belongs_to", "target": {"kind": "record", "id": "capability:todoc-move-folderize"}}]
}
```

Коды и имена в примере показывают формат; точные значения агент берёт из кода при сверке.

**Связи процесса** — выводятся индексом из полей записи (как `fact_source`, AD-5):
`triggers`/`triggered_by` (команда, функция SDK, скрипт → процесс, из `trigger`), `performs`/
`performed_in` (процесс → `code_module` и функция, из `steps[].code`), `uses_process`/`used_by`
(процесс → процесс), `can_emit`/`emitted_in` (процесс → `diagnostic_code`, из `outcomes`), `uses_term` (процесс → `term`, из
`steps[].terms`, §4.15), вручную —
`belongs_to` (процесс → capability; механизм — только домену `platform`, §4.5.4) и `verifies` (test_suite → процесс).

**Вопросы агента** (дополняют §4.2):

| # | Вопрос | Где ответ | Вызов CLI |
|---|---|---|---|
| Q17 | Что происходит, когда вызывают команду X, по шагам? | `system_process` с `trigger` = X, его `steps` и `uses_process` | `relations tree --from cli_command:P-X --edge-type triggers --depth 2` † → `records read --id process:…` |
| Q18 | Где процесс может упасть и что он успевает записать? | `steps[].outcomes`, `steps[].writes`, `results` | `records read --id process:… --fields steps.outcomes,steps.writes,results` † |

**Объём.** Оценка до сверки: ~108 сценариев команд (многие — один-два шага плюс ссылка на
механизм), ~10 механизмов, 11 жизненных циклов, ~5 скриптов, сценарии SDK — порядка 130–150
записей. Пишутся руками по коду (П2), по одной capability за коммит, через `work_queue`.

### 4.14. Скилы документирования кода (П13)

Скил — пошаговая инструкция агента; по ней любой агент в любой сессии описывает код одинаково и
не теряет шагов. Все четыре — в `projects/core/harness/skills/docs/`, тип `agent_skill`, разделы
When to Use / Procedure / Pitfalls / Verification, пишутся по скилу `superpowers/writing-skills`.
Проект — параметр (`--project <P>`, пути `projects/<P>/…`), без зашитых путей и имён todoc; в проекте
без карты кода (AD-12) скил начинает с заведения `state/architecture/layers.json`.

| Скил | Когда | Что делает | Чем проверяется | Задача |
|---|---|---|---|---|
| `code-docs-describe` (новый) | описать код с нуля или сверить описание с кодом | владение (`targets`, `entry_points`), ручные поля модулей, команд, кодов, настроек, требования с `rev`: прочитать код → найти тест → проба CLI → строка аудита → `verified`; недоказанное — заметка `note` | M1–M12 = 0 по области, `stale` = 0, строка аудита на каждую запись | 5 (пишется), 6, 8 (обкатка) |
| `code-docs-processes` (новый) | описать процессы или дополнить после правки кода | от точки входа: механизмы → жизненные циклы → сценарии команд; шаги с функциями, терминами, `writes`, `outcomes`, `uses_process`; разбор пропусков M13–M17 и `map.function_unreachable` | M13–M17 = 0 по области | 12 (пишется и обкатывается) |
| `code-docs-maintainer` (переделка, перенос из `todoc` в `core`) | после правки кода | факты v2 и граф вызовов → устаревшее → ручные поля, шаги процессов, `rev`, маркеры, `layers.json` (§4.8) → гейты | гейт §4.8 | 10 |
| `doc-spec-write` (переделка) | новое или изменённое требование | спека v3 в `state/<cap>/spec.md` или дельта `change`; `rev`, `verified`, сценарии WHEN/THEN | `requirement.*` = 0 | 10 |

Скилы планирования (`todoc-plan`, `todoc-transitions`, `todoc-capture`) и памятка навигации
`todoc-navigate` — в задаче 10. Флоу `doc-sync` ссылается на `code-docs-maintainer` и
`code-docs-processes`.

### 4.16. Агентные флоу документирования (П16)

**Зачем.** Скилы (§4.14) говорят, *как* делать шаг, но порядок шагов, развилки и проверки агент держит в
голове — между сессиями и между агентами он теряется. Тип `agent_flow` создан ровно для этого: у
каждого шага короткая инструкция (`prompt`), скил (`props.skill`), проверка выхода (`props.check`),
режим `auto` или `ask-user` с вариантами и рекомендованной веткой, вложенный флоу (`subflow`).
Исполняет `flows step` (скил `flow-runner`), курсор живёт в стейте и переживает сессию. Значит,
методика документирования — это флоу, а не текст в плане.

**Кто за что отвечает** (уже принятое в todoc разделение, флоу его только применяют):

| Слой | Что в нём | Пример |
|---|---|---|
| Флоу `agent_flow` | маршрут: шаги, развилки, когда спросить человека, чем проверить выход; инструкция шага — 1–3 предложения | «классифицируй документ → докажи по коду → запиши в тип» |
| Скил | подробная методика шага и спорные случаи | `code-docs-describe`, `code-docs-processes` |
| Бланк и инструкции типа | поля, разделы, откуда брать факты, запрещённые заглушки, самопроверка (`types prompt <тип> --op create`) | `spec_doc`, `requirement`, `system_process`, `term`, `note` |
| Очередь `work_queue` | конкретный прогон: список документов или процессов, исполнитель, статус, ошибки, продолжение в новой сессии (скил `queue-builder`) | «38 документов todoc к разбору», «108 сценариев команд» |
| Ключ `flows` у типа | открыв или создавая запись типа, агент получает предложение пройти флоу (`flows.available`) | `system_process` → описание процесса кода |

**Где лежат: флоу и его скилы — одной папкой.** Папка флоу — раздел хранилища скилов `core`:
запись флоу (JSON) лежит в ней рядом со своими скилами шагов в подпапках. Проверено на копии демо
2026-12-07 без правок движка: `validate` 0, `flows tree` видит флоу, `flows step` отдаёт путь скила
шага, `skills tree` показывает скилы в разделе флоу.

```
projects/core/harness/skills/docs/doc-intake/      раздел хранилища = пакет флоу
  docs-intake.json         agent_flow: приём документации проекта (зовёт doc-intake-one)
  doc-intake-one.json      agent_flow: разбор одного документа
  intake-read/SKILL.md     скил шага «прочитать и записать источник»
  intake-claims/SKILL.md   скил шага «разделить на утверждения» + references/claim-kinds.md
  intake-route/SKILL.md    скил шага «разложить по типам» + references/routing.md
  intake-close/SKILL.md    скил шагов «связать» и «закрыть источник»
projects/core/harness/skills/docs/process-code/    process-code.json
projects/core/harness/skills/docs/process-business/ process-business.json
projects/core/harness/skills/docs/glossary-term/   glossary-term.json
```

Правило: скил, нужный только одному флоу, живёт в папке этого флоу (`props.skill` =
`docs/doc-intake/intake-route`). Скил, который нужен нескольким флоу или вызывается сам по себе
(`code-docs-describe`, `code-docs-processes`, `doc-spec-write`, `todoc-capture`), остаётся на своём месте,
флоу ссылается на него путём. Витрину флоу файлом не храним — `docs flow render` печатает её в ответ.
Общие для любого проекта, проект — параметр (AD-15); дерево — по формату `agent_flow`:

| Флоу | Когда | Шаги (сокращённо) | Скилы шагов | Проверка выхода |
|---|---|---|---|---|
| `docs-intake` — приём документации проекта | проект впервые приходит в todoc или накопилась сторонняя документация (README, `docs/`, вики, ADR, описания API) | инвентарь источников (путь, дата, о чём) → очередь `work_queue` по документам → для каждого `doc-intake-one` → `glossary-term` по найденным терминам → гейт | `queue-builder`, `todoc-docs` | `validate` 0, linkcheck 0, `stale` 0, в очереди нет открытых шагов |
| `doc-intake-one` — разбор одного документа | шаг очереди приёма или одиночный документ | прочитать целиком → выделить утверждения → отнести каждое к виду: как работает сейчас / требование / решение / инструкция / будущее / внешнее знание → «как работает сейчас» и требования доказать по коду, тесту, пробе CLI → доказанное в `state` и `requirement` по бланку типа, недоказанное — `note`, будущее — `idea`, решение — `adr`, инструкция — `howto`, внешнее — `research` → процессы — во вложенный флоу → `derived_from` на источник → источник помечен разобранным | `code-docs-describe`, `todoc-capture`, `doc-spec-write` | `validate` 0 по созданным путям; у каждого утверждения есть место (тип) или заметка |
| `process-code` — описание процесса кода | процесс системы: точка входа без процесса (M13), правка кода, шаг очереди волны 11 | точка входа → граф вызовов из фактов → механизмы через `uses_process` → шаги с функциями, терминами, записями, исходами → недостижимое — баг-репорт → проба CLI → `verified` | `code-docs-processes` | M13–M18 = 0 по процессу |
| `process-business` — описание бизнес-процесса | процесс продукта для людей (как «оформление заказа») | рамка: что запускает, вход, выход, участники, исходы → главный успешный сценарий → развилки и исключения правилами с примерами → события и состояния → шаги, которые делает система, — ссылка на процесс кода → термины → витрина | `doc-flow-capture` | `validate` 0; из старта достижим исход; у каждой развилки есть правило |
| `glossary-term` — термин в глоссарий | в документе, процессе или коде встретилось понятие | есть запись? (`docs search` по названию и синонимам) → уровень `core` или проект (правило §4.15) → запись по бланку `term` → ссылка из потребителя → пересборка глоссария | `todoc-docs` | `validate` 0, `gen … glossary --check` 0 |

Привязка к типам (`flows` в описателе): `system_process` → `process-code`; `flow` → `process-business`;
`term` → `glossary-term`; тип папки `project` → `docs-intake`.

**Правила.**
- Флоу не заменяет ручной работы (П2): каждый шаг делает агент по коду, генератора смысла нет.
- Инструкция шага короткая; методика и спорные случаи — в скиле, поля и заглушки — в бланке типа.
  Одно и то же правило не пишется в двух местах.
- У терминальных узлов — `props.check`; у развилок `ask-user` — 2–4 варианта и рекомендация.
- Флоу пишется первым шагом волны, которая им пользуется, вместе со скилом (AD-15), и обкатывается на
  её работе; шероховатости правят флоу в том же коммите.
- Разовые скрипты импорта документов, которыми раньше переносили документацию в демо, больше не
  пишутся — их место занимает `docs-intake`.

#### 4.16.1. Флоу разбора одного документа `doc-intake-one`

Вход: путь источника (в базе — обычно `inbox/`, или вне её — `docs/` репозитория, вики, README) и
журнал разбора. Журнал — `audit_report` в `audits/docs-intake-<дата>-<источник>.md` по контракту аудита
(§4.3): «Охват и метод» (источники, коммит), «Вердикт», «Находки» — строка на каждое утверждение
(утверждение | вердикт | доказательство | куда легло), «Действия». Журнал создаёт `docs-intake` на весь
прогон; одиночный запуск создаёт его сам.

| # | Узел | Тип, режим | Инструкция шага | Скил | Результат |
|---|---|---|---|---|---|
| 1 | `read` | action, auto | Прочитай источник целиком; запиши в журнал путь, дату, коммит или хэш, автора | `intake-read` | строка источника в журнале |
| 2 | `q-whole` | question, auto | Документ целиком одного вида: решение, исследование, инструкция, обучение, разбор проблем, баг, действующий план, дорожная карта или идея? | — | да → 3, нет → 4 |
| 3 | `place-whole` | action, auto | Перенеси документ целиком в его тип по бланку (`types prompt <тип> --op create`); у инструкции выполни примеры, у решения проверь, что оно действует | `intake-route` | документ в своём типе (таблица ниже) → 9 |
| 4 | `claims` | action, auto | Раздели на утверждения: одна мысль — одна строка, место в источнике и вид из списка видов | `intake-claims` | таблица «Находки» |
| 5 | `verify` | action, auto | Утверждения о текущей работе, требования и инструкции докажи: код по имени, тест, проба команды; вердикт — доказано, частично, опровергнуто, нет доказательств | `code-docs-describe` | вердикт и доказательство в каждой строке |
| 6 | `q-conflict` | question, auto | Есть опровергнутые утверждения? | — | да → 7, нет → 8 |
| 7 | `q-resolve` | question, ask-user | Документ расходится с кодом. Как поступим? — «ошибается документ: отбросить, строка в журнале»; «ошибается код: баг-репорт»; «неясно: заметка» **[Рекомендуется, по умолчанию]** | `todoc-capture` | решение по каждому расхождению |
| 8 | `route` | action, auto | Разложи утверждения по таблице маршрутизации; сначала найди дубль и дополни существующий документ, новый — только по бланку типа | `intake-route`, `doc-spec-write`, `todoc-capture` | документы и записи по типам |
| 9 | `q-terms` | question, auto | Встретились понятия, которых нет в глоссарии? | — | да → 10, нет → 11 |
| 10 | `terms` | subflow | для каждого понятия | — | `agent_flow:glossary-term` |
| 11 | `q-process` | question, auto | В документе есть описание процесса (сценарий, последовательность, схема)? Бизнес-процесс, процесс кода или нет? | — | → 12, 13 или 14 |
| 12 | `proc-business` | subflow | — | — | `agent_flow:process-business` |
| 13 | `proc-code` | subflow | — | — | `agent_flow:process-code` |
| 14 | `link` | action, auto | Свяжи: у созданного — `derived_from` на источник, если он в базе; рёбра `uses_term`, `implements`, `covers`; у каждой строки журнала заполнено «куда легло» | `intake-close` | связи и полный журнал |
| 15 | `close` | action, auto | Закрой источник: из `inbox/` — в архив со статусом «разобран»; вне базы — строка журнала с коммитом; `sync --apply` по всем путям | `intake-close` | источник закрыт |
| 16 | `done` | terminal | Документ разобран, всё легло на место | — | check: `todoc validate --root KB --all` |
| 17 | `parked` | terminal | Источник отложен: нечитаем или вне скоупа; причина — в журнале | — | — |

**Таблица маршрутизации** (`intake-route/references/routing.md`; папки — внутри проекта `<P>`):

| Вид утверждения | Вердикт | Тип | Куда |
|---|---|---|---|
| Как работает сейчас: поведение команды или функции | доказано | `requirement` + раздел спеки `spec_doc` v3 | `records/requirements/`, `state/<capability>/spec.md` |
| Как работает сейчас: сквозное (данные, форматы, конфиг) | доказано | `state_doc` | `state/` |
| Как работает сейчас: устройство, слои | доказано | `architecture_doc` | `state/architecture/` |
| Как работает сейчас | частично | доказанная часть — как выше, остальное — `note` | как выше + `notes/` |
| Как работает сейчас | нет доказательств | `note` (`claim`, `source`, `verify_by`) | `notes/` |
| Как работает сейчас | опровергнуто | по ответу шага 7: строка журнала, `bug_report` или `note` | —, `bugs/`, `notes/` |
| Требование или план на будущее, TODO | — | `idea` (дубль — дополнить существующую) | `ideas/` |
| Решение и его причины | действует | `adr` (MADR) — единственное место решения (П18); запись `decision` не создаётся, дубль — дополнить ADR | `adr/` |
| Решение | отменено | `adr` со статусом отмены | `archive/` |
| План, дорожная карта, идея целиком (действующие) | — | остаётся в своём типе (`plan`, `roadmap`, `idea`); отмеченные выполненными пункты — как «как работает сейчас» (сверить по коду) | `plan/`, `ideas/` |
| Выполненный план (архив) | — | полный разбор по этой таблице; план остаётся в архиве источником, созданное получает `derived_from` на него | — |
| Замер, результат проверки (тесты, покрытие, бенчмарк, время) | воспроизведён | `metric` (`name`, `aspect`, `value`, `source` — команда, коммит, дата); счётчики, которые считает генератор, не копируются | `records/metrics/` |
| Правило работы людей и агентов | — | для агента — `references/agent-contract.md` или скил шага; принцип продукта — `constitution`; где класть новый код — `layers.json` + рецепт `howto` разработчика; бизнес-правило предметной области — `rule` | по виду |
| Описание тестов («что проверяет набор») | — | цель набора в `test_suite` и маркеры требований (задачи 7, 8); список тестов не копируется | `records/test_suites/` |
| История: как было раньше, когда поменяли | — | изменения выпуска — `release_note`; прочее — только строка журнала (история есть в git и архиве) | `—` |
| Обзор, карта разделов, счётчики | — | `state/README.md` и `HOME.md`; числа — из генератора | по виду |
| Пользовательская история, критерий приёмки сделанного | доказано | сценарий WHEN/THEN своего требования; недоказанное — `note` | спека capability |
| Открытый вопрос | — | `note` (вопрос, источник, кто может ответить) или раздел «Открытые вопросы» спеки | `notes/` |
| Инструкция для агента (не для человека) | примеры выполнены | скил или раздел контракта агента, не `user/howto` | `harness/skills/`, `references/` |
| Инструкция «как сделать» | примеры выполнены | `howto` | `user/howto/` |
| Обучение по шагам | примеры выполнены | `tutorial` | `user/tutorials/` |
| Разбор типовых проблем | — | `troubleshooting` | `user/troubleshooting/` |
| Объяснение идеи или концепции | — | `explanation` (тип из задачи 1) | `user/explanation/` |
| Справочник: списки команд, опций, кодов, реестры документов (баги, остатки) | — | **не переносится** — справочники генерируются из кода, реестры — запросом `docs list`; расхождения → `note` или `bug_report` | `references/` (сгенерировано) |
| Понятие | — | `term` через `glossary-term` | `glossary/terms/` своего уровня |
| Процесс (редко — см. ниже) | — | `system_process` или `flow` через вложенные флоу; текст документа — только подсказка, шаги берутся из кода | `records/processes/`, `records/flows/` |
| Известная проблема | — | `bug_report` | `bugs/` |
| Внешнее знание, сравнение | — | `research_note`, `competitor_card` | `.research/`, `competitors/` |
| Устарело, повтор, мусор | — | ничего, только строка журнала с причиной | — |

**Правила разбора.**
- У каждого вида знания одно место (П18): решение — только `adr`, замер — `metric`, правило агента —
  контракт агента или скил. Найден второй экземпляр — дополнить первый, второй в архив.
- Ничего не теряется молча: у каждого утверждения строка в журнале с местом или причиной отказа.
- Процессы в существующей документации почти не описаны (проверено 2026-12-07: в todoc — три
  схемы «чтение / запись / sync» в arc42, остальное — устройство подсистем и планы). Поэтому
  процессы кода пишутся от кода — флоу `process-code` по точкам входа (задача 12), а не из
  документов; найденная в документе схема — подсказка для этого флоу, а не источник истины.
- В `state` и `requirement` — только доказанное (AD-11); всё прочее о текущей работе — `note`.
- Дубль сначала: `docs search` / `records list` по смыслу; есть документ — дополнить, не плодить.
- Новый документ — только по бланку и инструкции своего типа (`types prompt <тип> --op create`),
  предпросмотр → `--apply`; ручная правка — `sync --apply`.
- Справочники из кода не копируются руками; сгенерированное не правится.
- Источник не трогается до шага `close`; вне базы он не переносится, остаётся строкой журнала.
- Документ не на своём месте ловит проверка папок (§4.3): `route` кладёт сразу правильно.

**Вопрос агента:**

| # | Вопрос | Где ответ | Вызов CLI |
|---|---|---|---|
| Q20 | Как описать или перенести в todoc документацию проекта? | флоу `docs-intake` и его вложенные флоу | `flows tree --query документирование` → `flows step --id agent_flow:docs-intake` |

### 4.15. Глоссарий — один на проект, два уровня, ядро связей (П14, П15)

**Где лежит.** У проекта с терминами одна папка `projects/<P>/glossary/` — движок уже знает её как
тип папки `glossary`, а для `core` это один из четырёх разрешённых разделов (идея
[multi-project-workspace](../archive/ideas/multi-project-workspace.md): `core` держит только
`harness/`, `guides/`, `glossary/`, `constitution/`). В папке:

- `glossary.md` — **страница для человека**: термин — раздел (заголовок = название, якорь = slug), в
  разделе определение, синонимы, где в коде, какие процессы и документы его используют. Страница
  помечена `generated: true` и собирается из записей — держать в согласии руками не нужно, правку мимо
  записей отклоняет `sync`. Сборка — тем же генератором, что справочники команд и кодов
  (`gen_code_docs.py glossary`, входит в `all`, `--check` в гейте);
- `terms/<slug>.json` — **запись на термин для машины**, id `term:<P>-<slug>` (префикс проекта —
  правило мульти-проекта для id записей, `term:core-actor` в той же идее; движок подставляет его сам при
  `records create --project <P>`). Поля: `definition`, `aliases`, `term_type`, `responsible`,
  `artifacts`; план добавляет `code_names[]` и `verified`. `source_path` → `glossary/glossary.md` своего
  проекта, `source_anchor` → раздел. Схема `term` это уже допускает (шаблон `source_path` —
  `glossary/<slug>.md`, id — любой slug), менять её не нужно.

**Два уровня.**

| Уровень | Что в нём | Кто видит | Примеры |
|---|---|---|---|
| `core` — общий словарь | понятия, нужные любому пользователю todoc в любом проекте: то, что встречается в выводе CLI, в скилах `core`, в гайдах и в инструкциях пользователя | все проекты, всегда (`core` всегда в окне чтения) | тип документа, тип папки, запись, связь, конверт ответа, план записи, диагностика, DATA_ROOT |
| проект (`todoc`) | внутренние понятия кода движка, которых пользователь CLI не видит | только при работе с проектом | кэш разбора, атомарная запись, индекс-карта модулей |
| другие проекты | предметные термины проекта | при работе с проектом | `shop-demo`: заказ, оплата |

Правило выбора уровня: термин встречается в выводе CLI, в скиле или гайде `core`, в `user/` — `core`;
только в коде и внутренних документах движка — `todoc`. Один термин — на одном уровне; проект не
дублирует термин `core`, а ссылается на него (`uses_term` → `term:core-…`). Предметный проект может
уточнить общее понятие своим термином с `part_of` → термин `core`.

**Ядро связей** — архитектура уже принята и реализована идеей «справочник сущностей»
([entity-catalog](../archive/ideas/entity-catalog.md), исполнена 43/43); план её наполняет и делает
обязательной. Отличие одно — по решению владельца витрина не «1 термин = 1 файл», а один глоссарий
на проект с разделами (идея предусматривала и это: `source_anchor` для больших страниц).

| Связь | Кто ссылается | Как |
|---|---|---|
| `uses_term` | записи: процессы (из `steps[].terms`), требования, модули, capability, флоу, правила, изменения — в том числе на термины `core` из любого проекта | ребро хранит потребитель, термин не правится при каждом новом использовании |
| `[[term:…]]` | документы: `state`, спеки, howto, ADR, планы, скилы | упоминание; движок проверяет цель (`markdown.record_not_found`), `records read --id term:X` отдаёт `mentioned_in` {file, line} |
| `part_of` | термин → термин, в том числе термин проекта → термин `core` | иерархия словаря |

Из термина одним вызовом видны процессы, записи и документы, которые его используют; из процесса
или документа — его термины. В разделе глоссария эти связи печатает генератор.

**Что сейчас — расхождения с замыслом `core`:**
1. `todoc/state/14-glossary.md` — страница-таблица на 35 терминов и «Сокращения», написана руками;
   27 терминов есть только здесь, сослаться на них нельзя;
2. `core/glossary/*.md` — 10 отдельных страниц, по одной на термин (место верное, форма — нет);
3. их 10 записей лежат в другом проекте — `todoc/records/terms/` — и без префикса проекта в id
   (`term:write-plan`); 8 из них есть и в таблице п. 1 — определения в двух местах.

Конституция (`todoc/plan/constitution.md`) расхождением не считается: это конституция продукта todoc
(миссия, требования FR/NFR, принципы), а не общие правила всех проектов, — её место в `todoc`.

**Что делает план (задача 8):**
- 10 существующих терминов — уровень `core` (все видны пользователю CLI): записи переезжают в
  `core/glossary/terms/`, id `term:<slug>` → `term:core-<slug>`, все ссылки (`uses_term`, `[[term:…]]`,
  `relations`) переписываются; `validate` = 0 подтверждает, что битых ссылок нет;
- 27 терминов таблицы и сокращения → записи по правилу уровня (`core/glossary/terms/` или
  `todoc/glossary/terms/`); сокращения — `term_type: concept`, сокращение в `aliases`; у всех записей —
  `code_names` (у терминов `core` — если понятие видно в коде todoc), `verified`, `part_of`, где есть
  иерархия;
- `gen_code_docs.py glossary --project <P>` собирает `core/glossary/glossary.md` и
  `todoc/glossary/glossary.md`;
- таблица `state/14-glossary.md` и 10 страниц `core/glossary/*.md` — в архив, ссылки на них
  переписываются на глоссарий проекта или на `[[term:…]]`; папка `todoc/records/terms/` пустеет и
  удаляется;
- потребители: шаги процессов — `steps[].terms` (П14); требования, модули, capability — `uses_term`;
  документы `state`, спеки, howto, скилы — `[[term:…]]` при первом употреблении термина в разделе.

Задача 4 проверяет на фикстуре, что ребро `uses_term` и упоминание `[[term:core-…]]` из записи и
документа другого проекта разрешаются и попадают в `relations tree` и `mentioned_in` термина `core`;
если нет — это баг движка, чинится в задаче 4 до переноса.

**Проверки** (входят в правила полноты, AD-12):

| # | Правило | Код |
|---|---|---|
| M18 | Шаг, в `code` которого есть функция из `code_names` термина, указывает этот термин в `steps[].terms` | `process.term_missing` |
| M19 | Каждый термин имеет хотя бы одного потребителя (`uses_term` или `[[term:…]]`, из любого проекта); таблиц терминов в Markdown нет; запись `term` лежит в `glossary/terms/` своего проекта, id с префиксом проекта; глоссарий проекта совпадает с записями | `map.term_unused`, `glossary.inline_table`, `glossary.misplaced_term`, `gen … --check` |

**Вопрос агента:**

| # | Вопрос | Где ответ | Вызов CLI |
|---|---|---|---|
| Q19 | Что значит термин T, где он в коде, в каких процессах и документах участвует? | `term`: `definition`, `code_names`; обратные `uses_term`; `mentioned_in` | `records read --id term:T` (в ответе `mentioned_in`; T — `core-<slug>` или `<проект>-<slug>`, `docs search --query` по названию находит запись) → `relations tree --from term:T --direction in --edge-type uses_term --depth 1` † |

### 4.12. Файловая карта

| Файл | Изменение | Задача |
|---|---|---|
| `src/todoc/cli.py` (`interop export`); `doc_types/export/`; `projects/*/exports/` | stdout по умолчанию; удалить | 0 |
| `src/todoc/typing_system/descriptors.py`, `src/todoc/config.py`, `dir_types/*`, `rules/*` | `allowed_doc_types`, типы `audit` и `notes`, полноценный `doc_type: note` (`doc_types/note/`), зарезервированные `ideas`/`audits`/`notes`, описания | 1 |
| `tools/gen_code_docs.py` (`modules`, `commands`, `diagnostics`, `config`, `tests`) | факты v2 (§4.4) | 2 |
| `entity_types/{code_module,cli_command,diagnostic_code,config_option,test_suite}/schema.json` | поля фактов v2, ручные `extension`, `verified` | 2, 4 |
| `relation_types/*/type.json`, индексатор связей (`src/todoc/application/…relations…`) | связи v2, `fact_source`, рёбра из fm, обратные | 3 |
| `src/todoc/cli.py` (`relations tree/graph`, `records read`, `status`) | `--edge-type`, `--direction`, `--from-path`, `--project`, вложенные `--fields` | 3 |
| `entity_types/{capability,requirement,term}/schema.json`, `relation_types/uses_term/type.json` (концы), `doc_types/{spec_doc,state_doc,audit_report}/` | v2/v3, `verified` | 4 |
| `src/todoc/application/validator.py` (+ модуль `code_map.py`) | M1–M19, контракт `state`, `requirement.*`, `process.*`, `architecture.layer_violation`, `plan.state_not_updated` | 4, 5, 11, 12 |
| `projects/todoc/state/**`, `projects/todoc/specs/**` → `state/<cap>/spec.md`, `architecture/` → `state/architecture/` | перенос и сверка | 6 |
| `projects/todoc/audits/state-verification-2026-12.md`, `audits/docs-intake-<дата>-archive-plans.md` | аудит сверки и журнал разбора архива планов | 6 |
| `projects/todoc/records/decisions/*.json` → архив; ссылки → `adr/` | одно место решения (П18) | 6 |
| `projects/todoc/records/**` (ручные поля) | `targets`, `entry_points`, `effect`, `verified`, `rev` | 5–8 |
| `pyproject.toml`, `tests/conftest.py`, `tests/**` | маркер `req` | 7 |
| `projects/core/harness/skills/docs/{code-docs-describe,code-docs-processes}/SKILL.md` | новые общие скилы (§4.14) | 5, 12 |
| `projects/todoc/harness/skills/docs/code-docs-maintainer/` → `projects/core/harness/skills/docs/code-docs-maintainer/`; `projects/core/harness/skill/doc-spec-write/` | перенос в `core`, общие для любого проекта (§4.14) | 10 |
| флоу `dev-lifecycle`, `doc-sync`; скилы `todoc-plan`, `todoc-transitions`, новый `todoc-navigate`; `references/agent-contract.md` | §4.8, §4.9, §4.2 | 10 |
| `entity_types/system_process/` (`type.json`, `schema.json`, `template.json`, промпты), `relation_types/{triggers,performs,uses_process,can_emit}/`, `projects/todoc/records/processes/**` | тип процесса и записи процессов (§4.13) | 4, 12 |
| `projects/core/glossary/{glossary.md,terms/*.json}`, `projects/todoc/glossary/{glossary.md,terms/*.json}` (`glossary.md` — `generated`), `tools/gen_code_docs.py glossary --project`; `projects/todoc/records/terms/*.json` → `core/glossary/terms/` с id `term:core-*` и переписанными ссылками; `state/14-glossary.md`, `core/glossary/*.md` (10 страниц) → архив; проверка `glossary.misplaced_term`; фикстура межпроектных `uses_term`/`[[term:core-…]]` | один глоссарий на проект, два уровня (§4.15) | 4, 8 |
| `bench/` или `tests/docs/` — бенчмарк ориентации | 20 вопросов с эталонами | 11 |

## 5. Задачи

### Задача 0. Удалить `exports/` и тип `export` (решено владельцем)

- [ ] Тест-контракт:
  - `interop export` без `--write` → текст в `data.result.text`;
  - `--write` внутри датасета → `interop.write_inside_dataset`;
  - явный путь вне датасета пишется.
- [ ] `cli.py`: убрать `_export_target` и ограничение `exports/`; обновить help и справочник
      генератором фактов.
- [ ] Удалить файлы:
  - `projects/todoc/exports/rasa-glossary.md`;
  - `projects/shop-demo/exports/*.md` (4 файла);
  - тип `doc_types/export/`.
- [ ] Переписать ссылки:
  - HOME и README todoc и shop-demo;
  - `state/13`, `state/19`;
  - `user/howto/interop-export.md`, `specs/interop-trace/spec.md`;
  - `references/cli/interop.md`, `references/agent-contract.md`;
  - упоминания в двух планах.
- [ ] Гейт, коммит.

### Задача 1. Слои папок

- [ ] Тест-контракт:
  - `explain-path …/audits` → `audit` на любой глубине;
  - документ чужого типа → `folder.doc_type_not_allowed` (severity `error`) с `suggested_fixes`
    (разрешённая папка и команда `docs move`);
  - ручной перенос в чужую папку: `sync --apply` принимает файл и возвращает ту же ошибку;
  - `docs new` и `docs move` в чужую папку: предупреждение уже на `--preview`, `--apply` не отказывает;
  - тип папки без `allowed_doc_types` ничего не ограничивает;
  - JSON-записи не ограничиваются.
- [ ] `descriptors.py` (`allowed_doc_types`), проверка в валидаторе; предупреждение в предпросмотре
      `docs new` и `docs move` (общая функция с валидатором).
- [ ] `config.py`: зарезервированные `ideas`/`audits`, описания по §4.3, `init_dataset`.
- [x] Полноценный `doc_type: note` в демо: поля (`schema.json`), секции, статусы, промпты
      create/read/edit/delete, проверки схемой и `status_basis` (§4.3.1) — 2026-12-07.
- [ ] Тип папки `notes` зарезервированным в движке (`notes/` на любой глубине, `config.py`).
- [ ] Демо: описатели и правила, `audit_report` по §4.3.
- [ ] Перенос нарушителей:
  - не-планы из `plan/` — по В2;
  - аудиты — в `audits/` и `archive/audits/`;
  - `state/15-benchmark` → `audits/benchmark.md`;
  - `user/explanation/*` → новый `doc_type: explanation`;
  - [x] текущие `notes/*` todoc → `references/`, `reports/` (§4.3.1) — 2026-12-07.
- [ ] Гейт, коммит.

### Задача 2. Факты v2 в генераторе

- [ ] Тест-контракт на маленьком фикстурном пакете:
  - `symbols` с сигнатурами и видом;
  - `imported_by`, `imports_external`;
  - `handler`, `calls`, `emits` у команды;
  - `emitted_by` и `read_by` на уровне функции;
  - граф вызовов `symbols[].calls`, `emits`, `effects`, `entry_points`; `dynamic_calls` из `layers.json` (§4.13);
  - `tests[].reqs` и `tests[].commands`;
  - повторный прогон без изменений — побайтно тот же результат.
- [ ] Схемы записей фактов. Генератор не трогает ручные поля (тест).
- [ ] Прогон по трём проектам, `--check` в гейте, `module_doc` показывает сигнатуры.
- [ ] Гейт, коммит.

### Задача 3. Связи v2 и навигационные опции CLI

- [ ] Тест-контракт:
  - рёбра из `fact_source` и из fm `relations:`/`covers:` есть в индексе;
  - обратные рёбра под своими именами;
  - `relation.endpoint_invalid`, `relation.condition_failed`;
  - `relations tree --edge-type --direction --from-path` и `--project`;
  - вложенные `--fields` у `records read`.
- [ ] Реестр связей v2 (§4.6); индексатор; опции CLI (§4.10); BUG-126 на `--project` и его
      закрытие.
- [ ] `covers:` планов и изменений — рёбра; дописать `covers` там, где его нет.
- [ ] Гейт, коммит.

### Задача 4. Схемы смыслового слоя и контракт `state`

- [ ] Тест-контракт на временном датасете:
  - `state.unverified_status`, `state.unverified`;
  - `requirement.statement_drift`, `requirement.revision_mismatch`, `requirement.state_mismatch`;
  - `architecture.layer_violation`;
  - `map.code_name_missing`;
  - `process.*` и `map.function_unreachable` на фикстуре (§4.13);
  - `process.term_missing`, `map.term_unused`, `glossary.inline_table`, `glossary.misplaced_term`; сборка глоссария проекта побайтно повторяется; межпроектные `uses_term` и `[[term:core-…]]` разрешаются (§4.15).
- [ ] Тип `system_process` по `user/howto/create-type.md`: `types create` → схема → шаблон →
      `check-config` → промпты → проба `records create` с отказом без `trigger`/`steps`.
- [ ] Схемы и промпты:
  - `capability` v2, `requirement` v2, `spec_doc` v3, `state_doc`, `term.code_names`;
  - формат `layers.json`.
  - Промпты create и edit описывают ручную сверку: «прочитай код, найди тест, выполни пробу CLI,
    запиши строку аудита».
- [ ] Проверки срабатывают только на `state` и `requirement`. Включаются одним пакетом с задачей 6,
      когда контент todoc приведён.

### Задача 5. Владение кодом todoc (M1, M2)

- [ ] Первым шагом — общий скил `code-docs-describe` (§4.14) и флоу `doc-intake-one` (§4.16); дальше задачи 5, 6, 8 идут строго по ним, а
      найденные шероховатости правят скил в том же коммите.
- [ ] Домены (§4.5.4): `domain_kind` и `part_of` у 14 capability и `todoc-platform` по коду; связи `part_of`
      (расширить `endpoints` на `capability`, AD-4), `realizes` (новая, `capability` → `bounded_context`),
      вычисляемое `uses_domain`; проверки `architecture.domain_inversion`, `capability.domain_invalid`.
- [ ] `targets` и `entry_points` у 14 capability и новой `todoc-platform` (`errors`, `service`,
      `composition`, `output`, `config`, `sdk` — по сверке). Каждый из 93 модулей и каждая из 108
      команд — ровно у одного владельца.
- [ ] `layers.json` todoc по фактическим импортам; нарушения — починить или оформить исключением с
      ADR.
- [ ] Включить M1, M2, M11. Гейт, коммит.

### Задача 6. Ручная сверка todoc → проверенный `state` (П2)

- [ ] Аудит `audits/state-verification-2026-12.md` (коммит базы в `## Охват и метод`).
- [ ] Очередь `work_queue` по документам `state/` и спекам todoc; каждый — по флоу `doc-intake-one` (§4.16).
- [ ] По каждой capability — один коммит:
  1. Прочитать модули из `targets`.
  2. Проверить команды пробой CLI.
  3. Найти тесты.
  4. Каждое требование:
     - подтвердить; исправить (как `--if-plan-hash` → `--if-hash`); не подтверждённое — в
       заметку `notes/` по В3 (`claim`, `source`, `verify_by`);
     - переписать спеку в v3 руками;
     - перенести её в `state/<cap>/spec.md`;
     - записи `requirement` v2 (`rev: 1`, `active`, `verified`, `implemented_by`).
- [ ] 19 документов `state/` — сверка и раскладка:

  | Документ | Действие |
  |---|---|
  | `01-overview`, `README` | → `state/README.md` |
  | `02-cli-architecture` + `architecture/*` | → `state/architecture/arc42.md` (без дублей) |
  | `03-cli-reference` | → сверенный контракт конверта и кодов выхода; справка остаётся в `references/` |
  | `04`–`10`, `12`, `17`, `18` | поведение — в спеки своих capability, сквозное — `state_doc` |
  | `11-known-issues` | удалить: реестр отдаёт `docs list --doc-type bug_report` |
  | `13-demo-dataset` | оставить после сверки |
  | `14-glossary` | термины → записи `term` уровня `core` или `todoc`, глоссарии проектов собираются из них (§4.15), таблица — в архив |
  | `16-leftovers-report` | TO-BE → идеи (если в плане продукта) или заметки (если не проверено), документ удалить |
  | `19-interop-exports` | после задачи 0 переписать и сверить |

- [ ] Выполненные планы архива — полный разбор (П18): очередь `work_queue` из 26 планов
      `archive/plan/` и 20 этапов `archive/refactoring-cli/` (~18 тыс. строк), каждый — по
      `doc-intake-one` после разбора `state/` и спек (знание о текущей работе к этому времени
      сверено, дубли находятся). Решения → `adr` (действующие) или архивный `adr` (отменённые),
      «как работает» → сверка по коду, история → строка журнала. Не входят: 23 идеи архива (их
      содержание поглощено разбираемыми планами — дубль проверяется по ссылке плана на идею; идея без
      плана идёт в ту же очередь) и 12 записей задач (статусы, знаний нет). Журнал —
      `audits/docs-intake-<дата>-archive-plans.md`.
- [ ] Решения — одно место (П18): 10 записей `decision` todoc сверить с 14 ADR (недостающее дописать в
      ADR), записи — в архив, ссылки — на ADR. Тип `decision` в реестре остаётся (им пользуются
      бенчмарк и тесты как примером записи); бенчмарк `records list --type decision` перепроверить.
- [ ] Якоря `derived_from` у всего под `state`; включить M10 и проверки задачи 4. `stale` = 0.
      Гейт, коммит пакета.

### Задача 7. Маркеры требований в тестах todoc (П4, M5, M8)

- [ ] Регистрация маркера `req`. Неизвестный id или неверный `rev` роняет сбор тестов
      (`conftest.py` читает записи `requirement`).
- [ ] Маркеры руками: тест, названный доказательством в аудите, получает маркер. Модуль тестов
      целиком — `pytestmark`. 160 файлов `test_suite` todoc.
- [ ] Удалить старые рёбра `verifies` на уровне файла и тексты `acceptance`. Включить M5 и M8.
      Гейт, коммит.

### Задача 8. Смысловой слой todoc до полноты (M3, M4, M6, M7, M9, M12)

- [ ] `effect` у 37 настроек. `extension` и `verified` у 93 модулей (проверить существующие
      `responsibility`/`invariants`/`gotchas` по коду). `examples` у команд, которые нужны
      рецептам Q14.
- [ ] Команды без теста-вызова и модули без требования: дописать требования (руками, по коду) или
      тесты.
- [ ] Рецепты `howto` для разработчика (Q14): добавить команду, код диагностики, настройку, тип,
      модуль, изменить требование. Примеры проходят doctest-харнесс.
- [ ] Первым шагом глоссария — флоу `glossary-term` (§4.16), привязка `flows` у `term`.
- [ ] Глоссарий (§4.15), два уровня: 10 записей `todoc/records/terms/` → `core/glossary/terms/`, id
      `term:core-<slug>`, ссылки переписаны; 27 терминов таблицы и сокращения → записи по правилу уровня
      (`code_names`, `verified`, `part_of`); `gen_code_docs.py glossary` собирает `core/glossary/glossary.md`
      и `todoc/glossary/glossary.md`; таблица и 10 страниц `core/glossary/*.md` — в архив, ссылки
      переписаны; `uses_term` у требований, модулей, capability; `[[term:…]]` в документах `state`,
      спеках и скилах.
- [ ] Включить M3, M4, M6, M7, M9, M12, M19 для todoc-уровня данных. Гейт, коммит.

### Задача 9. ~~skill-manager и session-mining — полная карта~~ — вынесена

Пакеты — отдельные проекты; их карта — после todoc, своими планами (П8, владелец 2026-12-07).
Номер задачи не переиспользуется.

### Задача 10. Флоу, скилы, контракт агента

- [ ] `dev-lifecycle`:
  - шаги `change-open` и `state-apply`;
  - проверка `plan.state_not_updated` в `close`;
  - запись `agent_flow`, `flows check`, `docs flow render`.
- [ ] `doc-sync`: шаги §4.8 (ручные поля, шаги процессов, `rev`, маркеры, `layers.json`); ссылки на `code-docs-maintainer` и `code-docs-processes` в `core`.
- [ ] Скилы:
  - `todoc-plan` — дельты требований;
  - `todoc-transitions` — закрытие только после `state-apply`;
  - `code-docs-maintainer` — перенос в `core`, проект — параметр; факты v2, граф вызовов, смысловой слой и шаги процессов (§4.14);
  - `doc-spec-write` — спека v3 в `state/<cap>/spec.md`, `rev`, `verified`, дельты `change` (§4.14);
  - флоу `docs-intake` (§4.16) и привязка к типу папки `project`; пилот задачи — разбор одной сторонней
    документации по нему;
  - новый `todoc-navigate` — рецепты Q1–Q20 с пояснениями: зачем вопрос, команда, как читать ответ, что делать при промахе (В4);
  - `todoc-capture` — маршрут «заметка» ведёт в `notes/` с `claim`/`source`/`verify_by`;
  - `todoc-transitions` — переходы заметки (§4.3.1).
- [ ] `references/agent-contract.md`: раздел «Навигация по коду» со ссылкой на скил.
- [ ] Пилот: одна реальная фича todoc по новому пути. Гейт, коммит.

### Задача 12. Процессы todoc без исключений (П11, П12, П14, M13–M18)

- [ ] Первым шагом — общий скил `code-docs-processes` (§4.14), флоу `process-code` и `process-business` (§4.16),
      привязка `flows` у `system_process` и `flow`; очередь `work_queue` по точкам входа; дальше записи — строго по
      флоу. `process-business` обкатывается на «оформлении заказа» учебного магазина.
- [ ] Сначала механизмы (`kind: mechanism`): чтение, запись review-first, `sync`, индекс, история и
      откат, перенос со ссылками, блокировки — на них ссылаются остальные.
- [ ] Жизненные циклы 11 типов (`kind: lifecycle`).
- [ ] Сценарии команд — по одной capability за коммит; скрипты `tools/*`; сценарии SDK и `todoc.testing`.
- [ ] В каждом шаге — термины `steps[].terms` (M18); термин, которого нет в глоссарии, — сначала запись `term`.
- [ ] Каждая запись — по коду и пробе CLI, строка аудита, `verified`; недоказанное — в заметку `note`.
- [ ] Недостижимые публичные функции: баг-репорт и удаление мёртвого кода или новая точка входа.
- [ ] M13–M18 = 0 в todoc; Q17/Q18/Q19 добавлены в скил `todoc-navigate`. Гейт, коммит по capability.

### Задача 11. Включение полноты и бенчмарк ориентации

- [ ] Все M1–M19 — `error` во всех проектах с картой кода (П9). Проверка: нарушений 0 в todoc, в проектах без
      `state/architecture/layers.json` правила молчат (тест), гейт зелёный.
- [ ] Бенчмарк: 20 вопросов (§4.2, §4.13, §4.15, §4.16) с эталонными ответами, сверенными по коду. Метрики — вызовы,
      токены, правильность. Результат — в `audits/benchmark.md`. Цель — 20/20 за ≤3 вызова и ≤6K
      токенов.
- [ ] Промахи — баг-репорты CLI или правка рецептов. Повторный прогон. Гейт, коммит.
- [ ] Проверка на живой правке (П10): ближайшая реальная задача todoc проходит весь путь §4.9 — идея →
      план → `change open` → код и тесты с маркером → `change apply` → `state` обновлён → закрытие по фразе.
      Итог и найденные шероховатости — в `audits/benchmark.md`, промахи — баг-репорты.

## 6. Definition of Done

- Критерии успеха 1–10 выполнены и подтверждены выводом гейта в разделе 8.
- Аудит сверки todoc закрыт (`done`) по фразе владельца; проверка на живой правке (П10) пройдена.
- Флоу, скилы и `references/agent-contract.md` описывают §4.2, §4.8 и §4.9.
- Ресёрч и план связаны рёбрами (`derived_from` / `covers`).
- Полный pytest зелёный; `bug_acceptance --gate` без новых `open`.

## 7. Риски и митигации

| Риск | Митигация |
|---|---|
| Объём ручной работы: 71 требование, 19 документов и сверка ручных полей todoc (пакеты вынесены, П8) | одна capability или одна группа записей за коммит; аудит — журнал прогресса; задачи 6–8 ведутся через `work_queue` между сессиями |
| Полнота `error` блокирует работу | правила включаются по одному, только при 0 нарушений во всех проектах с картой кода (П9); до этого — отчёт `coverage` |
| Факты шумят в диффах | имена вместо строк (§4.1, п. 3); сигнатуры меняются только при реальной смене API |
| Эвристика `tests[].commands` пропускает вызовы | совпадение только с известными путями команд; пропуск ловит M4 (`map.command_untested`) — тогда агент добавляет маркер или тест |
| Ложное чувство контроля | маркер ставится только на тест-доказательство из аудита; `rev` инвалидирует; бенчмарк с эталонами |
| `state` снова дрейфует | якоря на факты + `stale` и M10 в гейте; правка `state` — только из аудита или `change` |
| `layers.json` вскрывает много нарушений | исключения с ADR; ужесточение — отдельными планами |
| Многословие спек | одно поведение на требование, ≤500 символов; истории — в планах |
| 130–150 записей процессов руками | механизмы сначала, сценарии команд ссылаются на них (`uses_process`) и остаются короткими; одна capability за коммит; `work_queue` |
| Статический граф вызовов не видит реестры и обратные вызовы | такие вызовы объявляются в `layers.json` → `dynamic_calls`; пропуск всплывает как `map.function_unreachable` у функции, которая на деле вызывается |
| Процесс устаревает после правки кода | имя функции в шаге проверяет M12; новый код или исход без шага ловят M14–M16 в той же правке |
| Конфликт с веб-панелью | панель читает CLI JSON; новые поля аддитивны |

## 8. Прогресс и отклонения

- `2026-12-07` — редакция 1 по ресёрчу
  [agent-friendly-product-spec-formats](../.research/agent-friendly-product-spec-formats.md). Задача
  0 решена: «Удалить файлы и тип».
- `2026-12-07` — редакция 2 по ответам на П1–П7: слои папок, без генератора требований, единое
  покрытие, навигация CLI, путь `change`.
- `2026-12-07` — **редакция 3**: «полноценная система, идеальная для агента, чтобы он отлично по
  коду ориентировался». Изменения:
  - мерило — 16 вопросов агента с рецептами CLI (§4.2);
  - карта кода: факты v2 (символы с сигнатурами, обратные импорты, обработчики и вызовы команд,
    места выдачи кодов на уровне функций, тесты с маркерами и вызываемыми командами);
  - владение кодом через `capability.targets`;
  - исполняемые правила слоёв `layers.json`;
  - рёбра из фактов через `fact_source`;
  - 12 правил полноты карты;
  - общие опции `relations tree` вместо новых документов.

  При подготовке найдены расхождения `state`/спек с кодом (§4.11). В1–В4 приняты по
  рекомендациям до решения владельца.
- `2026-12-07` — **редакция 4**: «в заметки неподтверждённые переходят, notes — это новый тип
  папки и файла».
  - В3 заменён: неподтверждённое уходит в заметки `notes/`, контракт заметки описан в §4.3.1.
  - План приведён к скилу `todoc-plan`:
    - проверены дубли (`docs search --doc-type idea`);
    - создана идея `ideas/agent-code-orientation.md` (`captured`);
    - у плана появились шапка «Спека», `derived_from` с якорем на «Предложение» и `covers`;
    - шаг 0 нашёл пересечение с `code-documentation-sdd` — его открытые пункты поглощены.
  - Маршрут `Full Portfolio` предложен владельцу.
  - Идея перейдёт в `planned` только после утверждения плана (скил `todoc-plan`, флоу
    `dev-lifecycle`, шаг `mark-planned`).
- `2026-12-07` — **редакция 5**: владелец — «1 да используй план как идею 2 тип документа заметка
  добавить тип файла м д по всем правилам».
  - Маршрут `Full Portfolio` утверждён; вход — этот план (шапка «Маршрут по скилу»).
  - Тип `note` сделан по `user/howto/create-type.md` (`types create` → `type.json`/`schema.json`/
    `template.md` → `check-config` → промпты → проба `docs new` с отказом без полей) — §4.3.1.
  - Коллизии типа `note` сняты: `changes/*/proposal.md` и `tasks.md` получили типы
    `change_proposal` / `change_tasks` (движок `changes.py` + `config.py`, демо, тест; BUG-113),
    `inbox/triage-queue.md` — `guide`, прежние `notes/*` перенесены (§4.3.1).
  - Заведён BUG-127: `docs move` и одноимённая запись `records/documents/<stem>.json`.
- `2026-12-07` — **утверждён**: владелец — «да да» (план утверждён, идея `agent-code-orientation` →
  `planned`; ветку — в master).
  - Хребет `bmad-architecture-spine` создан: [architecture-spine](../architecture/architecture-spine.md),
    AD-1…AD-11, 6 швов. Отклонения от плана, которые правятся при нарезке волн: рёбра хранятся у
    источника (`implements`, `verifies`), имена `implemented_by`/`verified_by` — только обратные
    (AD-3); концы ребра — прежний ключ `endpoints` (AD-4).
  - Следующий шаг — `bmad-slice-roadmap` по задачам 0–11.
- `2026-12-07` — ответы владельца: пакеты — отдельные проекты, после todoc (П8, задача 9 вынесена);
  правила полноты — только где заведена карта кода (П9, хребет AD-12); проверка на живой правке — в
  конце, на реальной задаче (П10, задача 11); В1, В2 подтверждены, В4 — «с пояснениями».
- `2026-12-07` — процессы: отдельный тип `system_process` (П11), все процессы без исключения (П12) —
  §4.13, правила M13–M17, факты графа вызовов (задача 2), тип (задача 4), новая задача 12, Q17/Q18;
  хребет — AD-13, AD-14.
- `2026-12-07` — скилы документирования кода (П13, §4.14): новые `code-docs-describe` (задача 5) и
  `code-docs-processes` (задача 12), перенос `code-docs-maintainer` и переделка `doc-spec-write` (задача 10);
  все общие для любого проекта с кодом, обкатка на todoc; хребет — AD-15.
- `2026-12-07` — глоссарий: термины в шагах процессов с проверкой (П14, M18), все ~50 терминов —
  записи `term`, страница собирается из них, дубли в архив (П15, M19, Q19) — §4.15; хребет — AD-16.
- `2026-12-07` — §4.15 переписан по уже принятой архитектуре справочника сущностей (`entity-catalog`):
  витрины `core/glossary/` — не дубли, а витрины записей (остаются, получают `derived_from`); сводная
  страница не заводится; связь документов с терминами — упоминания `[[term:…]]` и `mentioned_in`;
  в таблице 35 терминов (не ~50), 8 уже записями. Основание — замечание владельца «глоссарий —
  ядро, через которое связываются процессы и документы». AD-16 исправлен.
- `2026-12-07` — владелец: «должен быть один глоссарий на проект». §4.15: глоссарий проекта —
  одна страница `references/glossary.md`, собирается из записей `term`, термин — раздел (`source_anchor`);
  10 страниц `core/glossary/` и таблица `state/14-glossary.md` — в архив. AD-16 исправлен.
- `2026-12-07` — владелец разобрал проект `core` и выбрал два уровня: «общий словарь в core + свой
  в каждом проекте», «привести к замыслу core». §4.15: папка `glossary/` в каждом проекте (страница
  `glossary.md` + записи `terms/`), id `term:<проект>-<slug>`; 10 существующих терминов — `core`,
  записи переезжают из `todoc/records/terms/` и получают префикс; правило выбора уровня; проверка
  `glossary.misplaced_term`; межпроектные ссылки на термины `core` проверяются в задаче 4. Конституция
  остаётся в `todoc`: при проверке оказалось, что это конституция продукта todoc, а не общие правила
  проектов (в вопросе владельцу это было названо расхождением ошибочно). AD-16 исправлен.
- `2026-12-07` — владелец: «разбей на этапы и задачи». Скил `bmad-slice-roadmap`: дорожная карта
  [roadmap-agent-code-orientation](roadmap-agent-code-orientation.md) — 13 волн по задачам этого плана;
  задача 4 разложена по волнам 5, 6, 7, 11 (общую подготовку делает самая ранняя волна, которой она
  нужна), задача 8 — на глоссарий (волна 6) и смысловой слой (волна 9), задача 11 — на бенчмарк
  (волна 12) и живую проверку (волна 13). Идея остаётся в `covers` этого плана. Следующий шаг —
  `bmad-wave-plan` для волны 1.
- `2026-12-07` — владелец спросил, как ограничение папок сочетается с ручной раскладкой, и выбрал
  «ошибка в проверке + предупреждение у команд агента». П1 и §4.3: проверка, не запрет — ручной
  перенос не блокируется, `sync` и `validate` возвращают `folder.doc_type_not_allowed` с подсказкой
  папки, гейт требует 0; `docs new`/`docs move` предупреждают на предпросмотре и не отказывают. AD-8
  дополнен, карточка волны 2 уточнена.
- `2026-12-07` — владелец: «агентный флоу по документированию проекта, разбору документации статической и
  помещению в наш формат», «применить по назначению». П16, §4.16: пять общих флоу в `core`
  (`docs-intake`, `doc-intake-one`, `process-code`, `process-business`, `glossary-term`), привязка
  `flows` к типам, прогон через `work_queue`; Q20. Волны 5 (флоу `doc-intake-one`), 6 (`glossary-term`),
  7 (очередь разбора), 10 (`docs-intake`, пилот), 11 (`process-code`, `process-business`). AD-17.
- `2026-12-07` — владелец: «нужен флоу обработки одного документа со скилами и шагами — какие шаги,
  какие типы файлов, как складывать; скилы флоу хранятся в подпапках этого флоу?». §4.16: флоу и его
  скилы — одной папкой в хранилище скилов `core` (проверено на копии демо без правок движка); общие
  скилы остаются на месте и подключаются путём; §4.16.1 — 17 узлов `doc-intake-one`, журнал разбора
  `audit_report`, таблица маршрутизации «вид утверждения × вердикт → тип → папка», правила разбора. AD-17.
- `2026-12-07` — владелец спросил, нужна ли сущность «домен программы» (например, работа с БД), и
  выбрал «расширить возможность до домена» и «связать домен с бизнес-контекстом». П17, §4.5.4:
  `capability` v2 — домен (`domain_kind` feature/platform, `part_of`, вычисляемое `uses_domain`,
  `realizes` → `bounded_context`), механизмы — у доменов `platform`; Q1 расширен; задача 5. Там же:
  процессы кода пишутся от кода — в существующей документации их почти нет (§4.16.1). AD-18.
- `2026-12-07` — владелец спросил, корректно ли разберутся документы (планы, `state`) и хватит ли
  сущностей. Проверка датасета: типов хватает (39 типов документов, 33 типа записей), не хватало правил
  разбора — 9 видов содержимого без строки в таблице маршрутизации (план целиком, замер, правило работы,
  описание тестов, история, обзор, пользовательская история, открытый вопрос, инструкция для агента), 46
  выполненных планов архива никто не разбирал, решения жили дважды (14 ADR и 10 записей `decision`).
  Владелец: «полный разбор, как остальные документы», «один дом — документ-решение». П18; §4.16.1
  (шаг 2, 12 новых строк маршрутизации, правило «одно место»); §4.6 `decided_by` → только ADR; задача 6
  (очередь архива планов, перенос записей `decision`); §4.12; AD-19.
