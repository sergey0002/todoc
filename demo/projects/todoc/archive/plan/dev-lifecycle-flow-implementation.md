---
id: "doc:projects/todoc/archive/plan/dev-lifecycle-flow-implementation.md"
title: "Сквозной флоу разработки: от идеи до проверки полноты"
doc_type: plan
lang: ru
created: 2026-12-03
updated: 2026-12-09
status: done
status_basis: "да закрывай"
tags: ["plan", "agent-flow", "folderize", "lifecycle", "audit", "tasks"]
related: ["[[dev-lifecycle-flow]]", "[[agent-flows-implementation]]", "[[folderize-implementation]]", "[[agent-contract]]"]
covers: ["doc:projects/todoc/archive/ideas/dev-lifecycle-flow.md"]
derived_from: ["projects/todoc/archive/ideas/dev-lifecycle-flow.md#section:Предложение@sha256:3c78b6f87cff3ecd34de179db981b958cc7e2f1e1070b0163a31c56c9de1be3e"]
---

# Сквозной флоу разработки: от идеи до проверки полноты — план реализации

> **Исполнителю (агенту):** план самодостаточен — читай его, а не историю сессии.
> Работай по задачам сверху вниз; шаги отмечаются чекбоксами (`- [ ]`) в том же
> коммите, который делает шаг. Начинай всегда с первого неотмеченного.
> Каждая задача — отдельный PR в `master` после полного гейта. Закрытие задач, плана и идеи — только по явной фразе пользователя (`--basis`).

**Суть простыми словами:** агент ведёт фичу по готовому маршруту: записать идею → собрать вокруг неё папку и написать план → перед работой проверить, не устарел ли план → нарезать задачи в папку плана → делать задачи по одной (проверка свежести, тесты, код, документация) → в конце сверить сделанное с идеей и догнать пропуски, и только потом попросить пользователя закрыть всё одной фразой.
**Зачем сейчас:** все кирпичики уже есть (папки-домены, `sync`, исполняемые флоу, якоря свежести), но собирает их агент каждый раз вручную; пропуски находятся после закрытия, а планы устаревают между написанием и работой.
**Что получим на выходе:** три флоу (`dev-lifecycle`, `plan-audit`, `task-exec`) с витринами, привязку к типам идеи, плана и задачи, флаг `--path` у `records create` (задача ложится в папку плана), и один полевой прогон на реальной мини-фиче.
**Чего ТОЧНО НЕ делаем:** не пишем новый движок и не автоматизируем решения агента кодом; не закрываем задачи по одной без пользователя; не добавляем `--subdirs` в `folderize` и не меняем раскладку уже закрытых планов.

**Цель:** эталонный исполняемый процесс разработки поверх `agent_flow`, `folderize`, `stale` и `sync` с двумя барьерами свежести и петлёй проверки полноты.
**Спека:** [идея dev-lifecycle-flow](../ideas/dev-lifecycle-flow.md); опоры — [план agent-flows](agent-flows-implementation.md), [план folderize](folderize-implementation.md), [контракт агента](../../references/agent-contract.md).
**Стек:** Python 3.11+, click; JSON-записи `agent_flow`; без новых runtime-зависимостей. Coverage — 100 % веток всего `src/todoc`.

## 1. Критерии успеха

1. `todoc flows tree --root demo --for-type idea` показывает `agent_flow:dev-lifecycle`; `--for-type plan` — `agent_flow:plan-audit` и `agent_flow:task-exec`; `--for-type task` — `agent_flow:task-exec`.
2. `todoc flows step --id agent_flow:dev-lifecycle --save-cursor` проходит граф до терминала с переходами в подфлоу и обратно (`return_to`); `todoc validate --root demo --all` — 0 диагностик, витрины `flows/agent/*.md` без дрейфа (`todoc stale` — 0).
3. `todoc records create --entity-type task --input-file F --path plan/<slug>/tasks/<task>.json` кладёт задачу в папку плана; `records list --within plan/<slug>/tasks --entity-type task` видит только её.
4. Полевой прогон: одна реальная мини-фича прошла весь маршрут от идеи до терминала `implemented`; ход и найденные шероховатости записаны в §8.

## 2. Вне скоупа

- Код, который сам решает развилки (`auto`-узлы решает агент по фактам; движок только показывает шаг).
- `folderize --subdirs`: пустые подпапки git не хранит; подпапка появляется с первым файлом (`docs new --path <домен>/…`, `records create --path …`).
- Массовая смена статуса записей (`records status` с несколькими `--id`): закрытие N задач — N вызовов; отдельная задача, если станет больно.
- Перекладка уже закрытых планов и задач в папки-домены.
- Счётчик «открытых задач плана» в `plan portfolio`: агент считает через `records list --within`.

## 3. Глобальные ограничения

- Правила `AGENTS.md` репозитория: навигация через CLI, прямая правка + `todoc sync --apply`, новые документы — `docs new`, имена файлов — английский kebab-case, `created`/`updated` руками не трогать.
- Любая запись — review-first: предпросмотр → `--apply --if-hash` (или `--save-plan` → `plan apply --plan-file`).
- Терминальные статусы (`done`, `cancelled`) — только с `--basis "<фраза пользователя>"` ([[design-q-terminal-status-guard]]); без фразы — предупреждение `status.basis_missing`, гейт данных его не пропускает.
- Тип и имена флоу: `agent_flow:<kebab-slug>`; id узлов `^[A-Za-z0-9][A-Za-z0-9_-]*$`; узел `end` не использовать (зарезервирован в mermaid).
- Архитектурный тест: `cli.py` и `application/*` не импортируют `todoc.adapters.history.*` и `todoc.application.registry`.
- Без CI в репозитории; все гейты — локально до коммита.

## 4. Архитектура и файловая карта

Процесс — данные, а не код: три записи `agent_flow` в `records/agent_flows/` и их витрины. Код меняется в одном месте — размещение новой записи по явному пути (`records create --path`), как уже умеет `flows clone --path`. Остальное — привязка флоу к типам и документация.

### 4.1. Решения по открытым вопросам идеи

| Вопрос идеи | Решение |
|---|---|
| Где папка плана | По правилу идеи: план одной идеи — внутри её папки (`ideas/<idea>/plan/<plan>.md`, папка `plan` получает `dir_type: plan` по маске `**/plan`); план нескольких идей — `plan/<plan>/` со ссылками `covers` на все идеи. Узел `folderize-idea` выбирает ветку по числу идей в `covers`. |
| Быстрая ветка для микро-задач | Да (ответ самой идеи): первый узел `q-scale` — `ask-user` «микро-правка в 1–2 файла без плана / фича»; микро-ветка сразу идёт в `task-exec` без папок-доменов. |
| Когда задача «закрыта» внутри цикла | Задача после зелёного гейта получает `stage: verified` и остаётся `in_progress`; `done` всем задачам, плану и идее ставится одним шагом в конце, после фразы пользователя на узле `q-close` (требование [[design-q-terminal-status-guard]]; решение пользователя 2026-12-03: «Одним вопросом в конце»). |
| Точка отсчёта «мир изменился» | Последний коммит, менявший файл плана (`git log -1 --format=%H -- <путь плана>`) или предыдущей задачи; проверка — `todoc stale --path <папка плана> --git-range <база>..HEAD` плюс `todoc stale --path <план>` по якорям. |
| Связь задачи с планом | Ребро `implements` на зеркало плана `document:<slug>` (как у существующих задач): `folderize` переписывает `source_path` зеркала, ребро не рвётся. Ссылка на `doc:` id в `relations` записи при переносе не переписывается — не использовать. |

### 4.2. Графы флоу

**`agent_flow:plan-audit`** — барьер свежести плана перед нарезкой задач (можно звать отдельно).

| Узел | Тип, режим | Что делает | Рёбра |
|---|---|---|---|
| `start` | action, auto | База = последний коммит плана; `todoc stale --root KB --path <план>`; `todoc stale --root KB --path <папка плана> --git-range <база>..HEAD`; пересечения файловой карты с активными планами (`todoc plan portfolio --root KB`) | → `q-drift` |
| `q-drift` | question, auto | Есть дрейф якорей, изменённые файлы из карты плана или конфликт с соседним планом? | нет → `fresh`; да → `q-fix` |
| `q-fix` | question, ask-user | Как обновить план? | «точечно актуализировать» [рек.] → `patch`; «пересобрать план» → `rebuild`; «продолжить без правок» → `accepted` |
| `patch` | action, auto, скил `process/todoc-plan` | Правка затронутых разделов, `todoc sync --apply`, `todoc stale --reanchor` | → `start` |
| `fresh` | terminal, check `todoc stale --root KB --path <план>` | План свежий | — |
| `rebuild` | terminal | План возвращается на подготовку | — |
| `accepted` | terminal, check `todoc validate --root KB --all` | Дрейф принят: `todoc stale --ack --reason "<фраза пользователя>"` | — |

**`agent_flow:task-exec`** — одна задача (можно звать отдельно, например для хотфикса).

| Узел | Тип, режим | Что делает | Рёбра |
|---|---|---|---|
| `entry-audit` | action, auto | Прочитать задачу и её раздел плана; `todoc stale --path <папка плана> --git-range <база задачи>..HEAD` | → `q-entry` |
| `q-entry` | question, auto | Целевые файлы или контракты изменились после плана/предыдущей задачи? | нет → `implement`; да → `q-adjust` |
| `q-adjust` | question, ask-user | Задача устарела. Что делаем? | «поправить задачу» [рек.] → `adjust`; «вернуться к аудиту плана» → `back-to-plan` |
| `adjust` | action, auto | Правка задачи и раздела плана, `sync` | → `implement` |
| `implement` | action, auto, скил `process/superpowers/test-driven-development` | Падающий тест → код строго в границах задачи | → `verify` |
| `verify` | action, auto, скил `process/superpowers/verification-before-completion` | Гейты проекта из AGENTS.md (тесты, покрытие, validate, linkcheck) | → `q-green` |
| `q-green` | question, auto | Гейт зелёный? | нет → `fix`; да → `report` |
| `fix` | action, auto, скил `process/superpowers/systematic-debugging` | Починка по `guidance` ошибки | → `verify` |
| `report` | action, auto | Документация и строка хода работ в §8 плана, `sync`; задаче `stage: verified` (`records edit`) | → `verified` |
| `verified` | terminal, check `todoc validate --root KB --all` | Задача проверена | — |
| `back-to-plan` | terminal | Нужен аудит плана | — |

**`agent_flow:dev-lifecycle`** — главный маршрут.

| Узел | Тип, режим | Что делает | Рёбра |
|---|---|---|---|
| `q-scale` | question, ask-user | Масштаб работы? | «фича» [рек.] → `idea`; «микро-правка в 1–2 файла» → `micro` |
| `micro` | subflow `agent_flow:task-exec` | Хотфикс без папок-доменов | → `micro-done` |
| `micro-done` | terminal | Правка сделана | — |
| `idea` | subflow `agent_flow:idea-prep` | Огранка идеи | → `folderize-idea` |
| `folderize-idea` | action, auto | Одна идея: `todoc folderize --id doc:ideas/<slug>.md` (предпросмотр → apply); несколько — без переноса | → `draft-plan` |
| `draft-plan` | action, auto, скил `process/todoc-plan` | `docs new --doc-type plan --path ideas/<slug>/plan/<slug>-implementation.md` (или `plan/<slug>.md` для N идей), `covers`, якорь `derived_from`; зеркало плана `document:<slug>` | → `q-approve` |
| `q-approve` | question, ask-user | План согласован? | «утвердить» [рек.] → `mark-planned`; «правки» → `draft-plan` |
| `mark-planned` | action, auto | Идее `planned` с фразой пользователя (`docs status --set planned --basis`) | → `audit` |
| `audit` | subflow `agent_flow:plan-audit` | Барьер свежести 1 | «план свежий / дрейф принят» → `make-tasks`; «пересобрать» → `draft-plan` |
| `make-tasks` | action, auto | План одной идеи уже в её папке; план N идей — `todoc folderize` → `plan/<slug>/`. Задачи — `records create --entity-type task --path <папка плана>/tasks/<task>.json` с `implements` → `document:<slug>`; плану `in_progress` | → `exec` |
| `exec` | subflow `agent_flow:task-exec` | Барьер свежести 2 + реализация | «задача проверена» → `q-open`; «нужен аудит плана» → `audit` |
| `q-open` | question, auto | В папке плана есть задачи без `stage: verified`? (`records list --within <папка>/tasks --entity-type task`) | да → `exec`; нет → `completeness` |
| `completeness` | action, auto | Построчная сверка «Сути» и «Предложения» идеи, §1 и §6 плана с кодом, тестами и документацией; поиск `TODO`/`TBD`; `todoc stale --path <папка>` | → `q-gaps` |
| `q-gaps` | question, auto | Найдены пробелы? | да → `add-tasks`; нет → `q-close` |
| `add-tasks` | action, auto | Новые задачи на пробелы в ту же папку | → `exec` |
| `q-close` | question, ask-user | Сводка готовности в 4 пунктах. Закрываем? | «закрыть план, идею и задачи» [рек.] → `close`; «доработать» → `add-tasks` |
| `close` | action, auto, скил `process/todoc-transitions` | `records status --set done --basis "<фраза>"` каждой задаче; `docs status --set done --basis "<фраза>"` плану и идее; `state/`, `HOME.md`, счётчики; `sync` | → `implemented` |
| `implemented` | terminal, check `todoc validate --root KB --all` | Фича реализована | — |

### 4.3. Карта файлов

- Modify: `src/todoc/cli.py` — опция `--path` у `records create` (тот же разбор, что у `flows clone --path`: `normalize_scope`, `place_in_project`, `resolve_output_within`, расширение `.json`).
- Create: `demo/records/agent_flows/plan-audit.json`, `task-exec.json`, `dev-lifecycle.json`; витрины `demo/flows/agent/plan-audit.md`, `task-exec.md`, `dev-lifecycle.md` (`todoc docs flow render --id … --write …`).
- Modify: `demo/.todoc/doc_types/idea/type.json` (`flows` + `agent_flow:dev-lifecycle`), `demo/.todoc/doc_types/plan/type.json` (`flows`: `plan-audit`, `task-exec`), `demo/.todoc/entity_types/task/type.json` (`flows`: `task-exec`).
- Modify: `demo/skills/process/flow-runner/SKILL.md` (пример сквозного маршрута), `demo/skills/process/todoc-plan/SKILL.md` и `demo/skills/process/todoc-execute/SKILL.md` (ссылка на флоу), `demo/notes/agent-contract.md`, `docs/state/03-cli-reference.md` и `docs/state/08-records-and-relations.md` (`records create --path`), `docs/state/cli.md` (генерируется), копии `demo/state/`.
- Test: `tests/cli/test_records_create_path.py`, `tests/unit/test_flow_runner_skill.py` (`test_demo_pilots_are_wired`: новые флоу и привязки), `tests/cli/test_flows_cli.py` (сквозной проход по копии демо).

## 5. Задачи

### Задача 1: `records create --path` — запись в папку-домен

**Файлы:** Modify `src/todoc/cli.py` (`records_create`, ~l.3314–3360); Test `tests/cli/test_records_create_path.py`.

**Интерфейсы:** Produces `todoc records create … --path <rel>.json`; без `--path` — как сейчас (`path_template` типа).

- [x] **Шаг 1: падающие тесты:** запись ложится по `--path` (вложенная папка `plan/x/tasks/a.json`); `records list --within plan/x/tasks` её видит; путь вне DATA_ROOT, в `.todoc/`, игнорируемый, занятый, без `.json` — отказ с кодом как у `flows clone --path`; в проекте путь размещается в `projects/<slug>/`; предпросмотр показывает целевой путь, `--if-hash` ловит дрейф.
- [x] **Шаг 2:** реализация: передать `target_path` в `create_record_plan` (параметр уже есть, `src/todoc/application/write.py:288`).
- [x] **Шаг 3:** `render_cli_reference.py`; строка в `docs/state/03` и `08`; `refresh_demo_state.py`; полный гейт; PR.

### Задача 2: флоу `plan-audit` и `task-exec`

**Файлы:** Create `demo/records/agent_flows/plan-audit.json`, `task-exec.json`, витрины; Modify `plan/type.json`, `task/type.json`; Test `tests/unit/test_flow_runner_skill.py`.

- [x] **Шаг 1: падающий тест:** `test_demo_pilots_are_wired` ждёт 7 флоу; у `plan` — `plan-audit`, `task-exec`; у `task` — `task-exec`; все скилы узлов существуют в `demo/skills`; у каждого `ask-user` — 2–4 исходящих ребра и `default_branch`.
- [x] **Шаг 2:** записи по таблицам §4.2 через `records create --entity-type agent_flow --input-file …` (предпросмотр → apply); привязка в `type.json`.
- [x] **Шаг 3:** витрины `todoc docs flow render --root demo --id agent_flow:<slug> --write flows/agent/<slug>.md` (предпросмотр → apply); проход `flows step` до каждого терминала на демо (только чтение, без `--save-cursor`).
- [x] **Шаг 4:** `validate --all` 0, `stale` 0, тесты; PR.

### Задача 3: флоу `dev-lifecycle` и привязка к идее

**Файлы:** Create `demo/records/agent_flows/dev-lifecycle.json`, витрина; Modify `idea/type.json`; Test `tests/unit/test_flow_runner_skill.py`, `tests/cli/test_flows_cli.py`.

- [x] **Шаг 1: падающие тесты:** у `idea` — `idea-prep`, `brainstorm`, `dev-lifecycle`; на копии демо `flows step --save-cursor` проходит `q-scale → idea (subflow) → … → exec (subflow) → q-open`, а `return_to` из подфлоу предлагает рёбра родителя (`audit`: «план свежий / дрейф принят» и «пересобрать»; `exec`: «задача проверена» и «нужен аудит плана»).
- [x] **Шаг 2:** запись по §4.2, витрина, привязка.
- [x] **Шаг 3:** полный гейт; PR.

### Задача 4: скилы, контракт агента и полевой прогон

**Файлы:** Modify скилы и документы из §4.3.

- [x] **Шаг 1:** `flow-runner` — пример сквозного маршрута и правило «`done` только на `close` с фразой пользователя»; `todoc-plan` — шаг «план одной идеи кладётся в её папку»; `todoc-execute` — ссылка на `task-exec`; абзац в контракте агента; `sync --apply`.
- [x] **Шаг 2:** полевой прогон на реальной мини-фиче (выбрать с пользователем; кандидат — мелкая правка из открытых багов): весь маршрут, курсор `flow.active`, итог и шероховатости — в §8.
- [x] **Шаг 3:** полный гейт; PR; отчёт пользователю с предложением закрыть план и идею.

## 6. Definition of Done

- [x] Критерии §1.1–1.4 подтверждены командами, вывод — в §8.
- [x] Полный гейт: pytest, 100 % веток, `check-config`, `validate --all` = 0, `linkcheck` (демо и репозиторий) = 0, `stale` = 0, `render_cli_reference --check`, `refresh_demo_state --check`, `bug_acceptance --gate`, `git diff --check`.
- [x] Счётчики README и `docs/state/02` не меняются (новых команд нет — только опция).
- [x] Ни одна задача, план или идея не переведены в `done` без фразы пользователя.

## 7. Риски и митигации

| Риск | В × В | Митигация |
|---|---|---|
| Граф слишком длинный — агент теряет нить | С × С | Модульность: `plan-audit` и `task-exec` живут отдельно; курсор `flow.active` хранит стек; витрины показывают граф целиком |
| Перенос идеи в папку ломает якоря и ссылки | Н × В | `folderize` переписывает ссылки, `covers`, `related`, `derived_from` и `source_path` зеркал (проверено по `move_rewrite.py`); после переноса — `stale` и `linkcheck` в узле |
| `--git-range` даёт шум на больших диапазонах | С × Н | Ограничение `--path <папка плана>`: в отчёт попадают только документы домена, которые упоминают изменённые файлы |
| Агент закрывает задачи по одной без пользователя | С × В | `stage: verified` вместо `done` внутри цикла; `done` только на `close`; `status.basis_missing` ловит гейт |
| Полевой прогон превращается в большую фичу | С × С | Выбор мини-фичи с пользователем; ветка `micro` для однофайловых правок |

## 8. Прогресс и отклонения

### 8.0. Ход работ

План создан 2026-12-03 по просьбе пользователя «далее Сквозной флоу разработки … создай планы подготовь их аудит подготовь их к реализации».

- 2026-12-03 — реализация начата по фразе пользователя «да». Задача 1: `records create --path` (8 тестов в `tests/cli/test_records_create_path.py`: размещение во вложенной папке, `records list --within`, отказы `usage.error`, `docs.invalid_scope`, `record.target_exists`, `write.path_ignored`, фокус-проект). Отклонение: в `docs/state/03` раздела про `records create` нет — контракт описан только в `docs/state/08`.
- 2026-12-03 — задачи 2–3 и шаг 1 задачи 4 одним PR. Записи `agent_flow:plan-audit` (7 узлов), `agent_flow:task-exec` (11 узлов), `agent_flow:dev-lifecycle` (18 узлов) созданы через `records create`, витрины — `docs flow render --write`; привязки: `idea` → `dev-lifecycle`, `plan` → `plan-audit`, `task-exec`, `task` → `task-exec`. Тесты: `test_demo_pilots_are_wired` (8 флоу, привязки, `default_branch` у каждого квиза, цели подфлоу) и `test_dev_lifecycle_walks_through_subflows_and_returns` (сквозной проход с возвратом из `plan-audit` и `task-exec`). Отклонения: в тесте 8 флоу, а не 7 (§5 задачи 2 считал до `dev-lifecycle`); узел `report` в `task-exec` использует скил `process/todoc-execute`; в `make-tasks` и `add-tasks` — скил `process/todoc-backlog`. Шаг 2 задачи 4 (полевой прогон) ждёт выбора мини-фичи пользователем.
- 2026-12-03 — задача 4, шаг 2: полевой прогон на задаче 3 плана `toggleable-rules` (выбор пользователя «Следующая задача выключаемых правил»). Маршрут с курсором `flow.active`: `dev-lifecycle@audit` → `plan-audit` (`start` → `q-drift: нет` → `fresh`, возврат) → `make-tasks` (зеркало `document:plan-toggleable-rules`, запись `task:toggleable-rules-t3-records-flows`, план `in_progress`) → `exec` → `task-exec` (`entry-audit` → `q-entry: нет` → `implement` → `verify` → `q-green: да` → `report`, `stage: verified` → `verified`, возврат) → `q-open`; цикл продолжится задачами 4–6 того плана, закрытие — одной фразой на `q-close`. Шероховатости и что исправлено в записях флоу: (1) база `plan-audit` «последний коммит плана» всегда равна HEAD, потому что план правится вместе с каждой задачей, — база теперь «создание плана или последняя задача»; (2) `stale` не видит код вне датасета — в `start` и `entry-audit` добавлен `git diff --stat <база>..HEAD -- <файлы из карты>`; (3) у `make-tasks` и `add-tasks` был скил обзора бэклога `process/todoc-backlog` — заменён на `process/todoc-plan`; (4) у новых планов нет зеркала в `records/documents/` — `make-tasks` велит создать его; (5) план одной идеи, созданный до флоу в `plan/`, не переносится (`folderize` сменил бы id) — задачи такого плана идут в `tasks/`; (6) `docs status --set` без `--apply` — предпросмотр, в подсказку добавлен `--apply`; (7) формат патча `records edit` для `stage: verified` неочевиден — добавлен в `report`; (8) `q-open` смотрел только записи задач и при нарезке задач по одной уводил к сверке полноты — теперь смотрит и неотмеченные задачи раздела 5. Без правки флоу: вход в подфлоу требует явного `--id <подфлоу> --at <старт>` (его даёт `next_actions`); порядок «сначала тест» на шаге `implement` флоу не проверяет — в этом прогоне код задачи 3 написан до тестов, тесты добавлены следом.
- 2026-12-03 — проверка DoD перед закрытием. §1.1: `flows tree --for-type idea` → `brainstorm`, `dev-lifecycle`, `idea-prep`; `plan` → `plan-audit`, `task-exec`; `task` → `task-exec`. §1.2: сквозной проход с возвратом из подфлоу — тест `test_dev_lifecycle_walks_through_subflows_and_returns`; `validate --all` 0, `stale` 0. §1.3: тесты `tests/cli/test_records_create_path.py` (PR #172). §1.4 выполнен частично: полевой прогон прошёл `audit` → `plan-audit` → `make-tasks` → `exec` → `task-exec` → `q-open`; участки `q-scale` → `draft-plan` (план уже был) и `completeness` → `q-close` → `implemented` в поле не пройдены — граф покрыт тестом, а в поле их пройдёт завершение цикла плана `toggleable-rules` (курсор `flow.active` = `agent_flow:dev-lifecycle@q-open`). Гейт PR #175: 3106 passed, 100 % веток, `check-config` 0, `validate --all` 0, `linkcheck` 0/0, `stale` 0, `render_cli_reference`/`refresh_demo_state`/`bug_acceptance` — ок, `git diff --check` чисто. Счётчики команд не менялись (108/38/21). План и идея закрыты фразой пользователя «да закрывай».

### 8.1. Аудит идеи против кода (2026-12-03)

| # | Утверждение идеи | Факт в коде и демо | Решение в плане |
|---|---|---|---|
| A1 | Зависимости: `folderize`, `--within`, `sync`, `agent_flow` + `flows step` | Всё есть: `todoc folderize` (предпросмотр → apply, `.config.json`, переписывание ссылок), `--within` у `docs search|tree|list`, `tree`, `records list|query`, `flows tree`; `todoc sync`; `flows step` с подфлоу, стеком и `--save-cursor` | Опираемся как есть |
| A2 | `folderize … --subdirs plan,.research` | Опции `--subdirs` нет | Не вводим (§2): подпапка появляется с первым файлом |
| A3 | Задачи создаются «внутри `tasks/` домена плана» | `records create` всегда кладёт задачу в `tasks/{slug}.json` (`path_template`), явного пути нет; у `flows clone` `--path` есть | Задача 1: `records create --path` |
| A4 | `todoc flows render --write` | Команда называется `todoc docs flow render --id … --write …` | Используем существующую |
| A5 | Привязать флоу к `idea` и `plan` | У `idea` — `idea-prep`, `brainstorm`; у `plan` поля `flows` нет; дескрипторы `entity_type` тоже принимают `flows` | Задачи 2–3 + привязка `task-exec` к `task` |
| A6 | `props.skill: "test-driven-development"` | Скил лежит в `process/superpowers/test-driven-development`; есть `verification-before-completion`, `systematic-debugging` | Полные пути скилов в узлах |
| A7 | Перевод плана и идеи в `done` в конце | С [[design-q-terminal-status-guard]] терминальный статус требует `--basis` с фразой пользователя; `records status` — один `--id` за вызов | Узел `q-close` (`ask-user`) даёт фразу, `close` ставит `done` всем; задачам внутри цикла — `stage: verified` |
| A8 | «Аудит против мира»: `git log`, `src/`, `stale` | Есть `todoc stale --path <папка> --git-range BASE..HEAD` — документы, которые упоминают изменённые файлы, а сами не менялись | Основа узлов `plan-audit/start` и `task-exec/entry-audit` |
| A9 | Связь задачи с планом `implements` | Существующие задачи ссылаются на зеркало `document:<slug>`; `folderize` переписывает `source_path` зеркала, а `doc:` id в `relations` записей — нет | Ребро только на зеркало (§4.1) |
| A10 | Отчёты в `reports/` домена плана | Правило типа `reports/**` → `task_report` действует только от корня датасета | Ход задачи — строка в §8 плана; отдельный отчёт — `docs new --doc-type task_report --path <папка>/reports/…` (тип из front matter) |

### 8.2. Аудит плана

| Проверка | Итог |
|---|---|
| Каждый критерий §1 покрыт задачей | §1.1 — задачи 2–3; §1.2 — задачи 2–3; §1.3 — задача 1; §1.4 — задача 4 |
| Новые коды отказов | Нет: `records create --path` переиспользует отказы `flows clone --path` |
| Счётчики команд | Не меняются (108/38/21) |
| Решения пользователя | 2026-12-03: задачи закрываются одним вопросом в конце (узел `q-close`) |
| Готовность к реализации | Задача 1 исполнима сразу; задачи 2–3 — данные по таблицам §4.2; задача 4 ждёт выбора мини-фичи с пользователем |
