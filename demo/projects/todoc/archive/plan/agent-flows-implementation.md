---
id: "doc:projects/todoc/archive/plan/agent-flows-implementation.md"
title: "Агентные флоу agent_flow: тип, пошаговый раннер todoc flows и скил flow-runner"
doc_type: plan
lang: ru
created: 2026-12-02
updated: 2026-12-07
status: done
status_basis: "Подтверждено пользователем до введения поля status_basis (2026-12-03); основание — в истории PR и сессий"
tags: ["plan", "agent-flow", "flow", "quiz", "harness", "skills", "cli"]
related: ["[[projects/todoc/archive/ideas/agent-flows]]", "[[agent-flow-queue]]", "[[decision-tree-formats]]", "[[agent-contract]]"]
covers: ["doc:projects/todoc/archive/ideas/agent-flows.md"]
derived_from: ["projects/todoc/archive/ideas/agent-flows.md#section:Предложение@sha256:14ff8bfa7c550f37f1bf40df0b883e1abe8c872224f360581a8276dd46c77ab3"]
---

# Агентные флоу `agent_flow`: тип, пошаговый раннер `todoc flows` и скил `flow-runner` — план реализации

> **Исполнителю (агенту):** план самодостаточен — читай его, а не историю сессии.
> Работай по задачам сверху вниз; шаги отмечаются чекбоксами в том же
> коммите, который делает шаг. Начинай всегда с первого неотмеченного.
> Каждая задача — отдельный PR в `master` после полного гейта. Закрытие плана и идеи — только по явной фразе пользователя.

**Суть простыми словами:** агент получает «маршрутные карты» для многошаговой работы (мозговой штурм, ТРИЗ, подготовка идеи). Карта — JSON-запись `agent_flow`: узлы-шаги и рёбра-переходы. Команда `todoc flows step` выдаёт ровно один текущий шаг: что сделать, какой скил прочитать, чем проверить, и — на развилке, где решает человек, — готовый квиз с вариантами из рёбер.
**Зачем сейчас:** длинные ветвистые процессы внутри `SKILL.md` агент проходит с пропусками; бизнес-флоу `flow` описывают внешний софт и не годятся как маршрут работы самого агента; очереди `work_queue` уже умеют ссылаться на `agent_flow`, но такого типа нет (ссылка всегда «не поддерживается»).
**Что получим на выходе:** тип `agent_flow` в пакете движка (ставится при `init` и командой `flows types install`), проверку целостности графа в `validate`, команды `flows tree|step|clone|types install`, привязку флоу к типам документов (поле `flows` и подсказка при чтении), разрешение ссылок `agent_flow` в очередях, скил `flow-runner` и два пилотных флоу в демо.
**Чего ТОЧНО НЕ делаем:** не исполняем шаги за агента (CLI только навигирует), не храним прогресс прохождения в данных (курсор — сессионный `state.json`), не вводим новые режимы кроме `auto | ask-user`, не делаем обратное клонирование `agent_flow → flow` и проверку соответствия очереди флоу (`conforms_to`).

**Цель:** исполняемый тип `agent_flow` поверх формата `flow` и пошаговый навигатор, который ведёт агента по графу шаг за шагом с квизом на развилках.
**Спека:** [идея agent-flows](../ideas/agent-flows.md); опоры — [идея живой очереди](../ideas/agent-flow-queue.md), [ресёрч форматов деревьев решений](../../.research/decision-tree-formats.md), [контракт агента](../../references/agent-contract.md).
**Стек:** Python 3.11+, click, jsonschema; без новых runtime-зависимостей. Coverage — 100 % веток всего `src/todoc`.

## 1. Критерии успеха

1. `todoc init` создаёт тип `agent_flow`; в существующем датасете `flows types install` (превью → `--apply --if-hash`) ставит тот же пакет; `check-config` и `validate --all` на демо — 0 диагностик.
2. `validate` ловит битый граф `agent_flow`: дубль узла, висячее ребро, тупик (не-терминал без выхода), недостижимый терминал, неверный `default_branch`, `subflow` без цели или с несуществующей целью, квиз `ask-user` с числом вариантов вне 2–4, ненайденный скил шага; явные циклы возврата разрешены.
3. `flows step --id agent_flow:X [--at N]` возвращает один узел (`prompt`, `mode`, `skill`, `check`), исходящие варианты с пометкой рекомендуемого и готовый квиз для `ask-user`; `--save-cursor` пишет позицию в сессионный стейт (`flow.active`, стек через `>` для `subflow`), вызов без `--id` продолжает с сохранённой позиции; ответ шага — не больше 1500 символов JSON на пилотных флоу.
4. `flows tree` — оглавление активных флоу с описаниями (`--within`, `--query`, `--for-type`, `--include-disabled`); `flows clone --from flow:… --to agent_flow:… [--path …]` создаёт агентный флоу из бизнес-флоу.
5. Тип документа может объявить `"flows": [...]`; `docs read`, `records read` и `types prompt --op read` для такого типа подсказывают доступные флоу (`guidance` + `next_actions`); ссылки `kind: agent_flow` в очередях разрешаются как записи.
6. Скил `process/flow-runner`, маршрутизация в корневых `SKILL.md`, пилоты `agent_flow:idea-prep` и `agent_flow:triz` в демо; полный гейт зелёный, полевой прогон записан в §8.

## 2. Вне скоупа

- Исполнение шагов, запуск `props.check` и автоматический выбор ветки: CLI только показывает шаг; решает и действует агент.
- Обратное клонирование `agent_flow → flow`, проверка соответствия очереди флоу (`conforms_to` остаётся «не проверено»), сопоставление узлов очереди с узлами флоу.
- Отдельная команда `flows render`: витрину и обход даёт существующая `docs flow render|walk`, она начинает принимать `agent_flow:*` (одна реализация вместо двух).
- Отдельный тип витрины `agent_flow_doc`: витрина, записанная `--write`, получает тип по правилам папки, как витрина `flow`.
- `records create --path` для любых типов: произвольная папка задаётся в `flows clone --path` или ручным размещением файла (тип опознаётся по `entity_type`, принцип `P4`).
- Флоу `karpathy-wiki`, `deep-research`, `brainstorm`, `dev-lifecycle` — после пилотов (последний — отдельная идея `dev-lifecycle-flow`).

## 3. Глобальные ограничения

- Пакет `agent_flow` — неизменяемый набор файлов в `src/todoc/data/agent_flow/`, как пакет `work_queue`: одинаков для `init` и установщика; изменённый пользователем пакет установщик не перезаписывает (конфликт).
- Курсор флоу — сессионный стейт вне данных (`state.json`); датасет `flows step` не меняет даже с `--save-cursor`.
- Флоу не принадлежат движку как очереди: `records create|edit` работают с ними обычным образом.
- Архитектурный тест: `cli.py` и `application/*` не импортируют `todoc.adapters.history.*` и `todoc.application.registry`.
- Окно проектов: `flows tree` и поиск флоу учитывают видимость проектов, как `records list`.

## 4. Архитектура и файловая карта

### 4.1. Запись `agent_flow`

```json
{
  "schema_version": 1,
  "record_id": "agent_flow:idea-prep",
  "entity_type": "agent_flow",
  "title": "Подготовка идеи",
  "description": "Распаковать сырую мысль до идеи: суть, проблема, принципы. Когда: пользователь принёс сырую мысль.",
  "actor": "agent",
  "enabled": true,
  "states": ["начало", "готово"],
  "outcomes": ["идея записана", "отложено"],
  "tags": ["idea"],
  "tree": {
    "nodes": [
      {"id": "start", "type": "action", "prompt": "Собери контекст", "props": {"mode": "auto", "skill": "process/todoc-capture"}},
      {"id": "q-scope", "type": "question", "prompt": "Что делаем с мыслью?", "props": {"mode": "ask-user", "default_branch": "write"}},
      {"id": "sub", "type": "subflow", "prompt": "ТРИЗ", "props": {"flow_id": "agent_flow:triz"}},
      {"id": "write", "type": "terminal", "prompt": "Идея записана", "props": {"check": "todoc validate --all"}}
    ],
    "edges": [{"from": "q-scope", "when": "записать", "to": "write", "priority": 1, "hint": "сразу в идею"}]
  }
}
```

- Обязательные поля: `schema_version`, `record_id` (`^agent_flow:[a-z0-9][a-z0-9-]*$`, в проекте — с префиксом проекта), `entity_type`, `title`, `description`, `tree`. `actor` по умолчанию `agent`, `enabled` — `true`.
- Узлы: `question | action | terminal | subflow`; стартовый узел — первый в списке (как у `flow`). `props`: `mode` (`auto | ask-user`, по умолчанию `auto`), `default_branch`, `skill`, `check`, `flow_id`. Ребро: `{from, to, when?, priority?, hint?}`.
- Путь по умолчанию — `records/agent_flows/{slug}.json`; файл может лежать в любой папке.

### 4.2. Проверка графа (`application/agent_flows.py`, вызывается из `validate`)

| Код | Серьёзность | Условие |
|---|---|---|
| `agent_flow.node_duplicate` | error | два узла с одним `id` |
| `agent_flow.edge_dangling` | error | `from` или `to` ребра — несуществующий узел |
| `agent_flow.dead_end` | error | у не-терминального узла нет исходящих рёбер |
| `agent_flow.no_terminal` | error | из старта не достижим ни один терминал (циклы разрешены) |
| `agent_flow.default_branch_invalid` | error | `default_branch` — не цель исходящего ребра этого узла |
| `agent_flow.subflow_target` | error | у `subflow` нет `props.flow_id`, цель — не запись `agent_flow` или это сам флоу |
| `agent_flow.quiz_options` | warning | у `question` c `ask-user` меньше 2 или больше 4 исходящих рёбер |
| `agent_flow.skill_missing` | warning | `props.skill` не найден в хранилище скилов (`skills/` или слои проектов) |
| `agent_flow.type_flow_unknown` | error | дескриптор типа объявляет в `flows` несуществующий `agent_flow` |

### 4.3. Команды

```bash
todoc flows types install --root KB [--apply --if-hash H]
todoc flows tree  --root KB [--within DIR] [--query TEXT] [--for-type TYPE] [--include-disabled] [--limit N] [--cursor C]
todoc flows step  --root KB [--id agent_flow:X] [--at NODE] [--save-cursor]
todoc flows clone --root KB --from flow:X|agent_flow:X --to agent_flow:Y [--path DIR/FILE.json] [--apply --if-hash H]
todoc docs flow render|walk --id agent_flow:X   # существующие команды принимают и agent_flow
```

- **`flows step`**, ответ: `{flow: {id, title, path}, node: {id, type, prompt, mode, skill, check, flow_id}, options: [{to, when, hint, priority, recommended, terminal}], quiz: {question, options: [{label, to, recommended, hint}], allow_custom: true} | null, terminal, subflow: {id, start} | null, return_to: {id, at, options} | null, cursor: "…" | null}`.
  - Квиз — только у `question` с `ask-user`; рекомендуемый вариант — `default_branch`, иначе ребро с наименьшим `priority`; он первый в списке и помечен `recommended`.
  - `subflow`: `subflow.start` — стартовый узел вложенного флоу, `next_actions` — шаг внутрь.
  - Стек курсора: `"agent_flow:a@sub > agent_flow:b@q1"`. Шаг по флоу верхнего кадра заменяет узел; шаг в флоу, на который указывает `subflow`-узел верхнего кадра, добавляет кадр; терминал вложенного флоу — `return_to` (родитель, его узел и исходящие варианты), с `--save-cursor` кадр снимается; флоу вне стека — стек начинается заново.
  - Без `--id`: продолжить с верхнего кадра `flow.active`; стейта нет — `flows.no_cursor`.
  - Отказы: `flows.not_found`, `flows.node_not_found`, `flows.disabled` (выключенный флоу; подсказка — включить `enabled: true`), `flows.no_cursor`, `project.out_of_scope`.
- **`flows tree`**: `items: [{id, title, description, path, enabled, nodes, tags, for_types}]`, сортировка по пути; `for_types` — типы, чьи дескрипторы объявляют флоу; `--query` — все слова в `id`, `title`, `description`, тегах; для `table|markdown` — оглавление по папкам.
- **`flows clone`**: копия `states`, `outcomes`, `tree`, `tags`; новые `record_id`, `entity_type: agent_flow`, `actor: agent`, `enabled: true`, `description` из исходного или «Клон <id>: <title>»; `relations` и `origin` не копируются. Запись — через `create_record_plan` с явным путём (`.json`, внутри датасета и окна проекта). Отказы: `flows.not_found`, `record.duplicate_id`, `record.target_exists`, `usage.error`.

### 4.4. Привязки

- Поле дескриптора `flows` (`doc_type`, `entity_type`, `dir_type`) — список `agent_flow:*`; `check-config` проверяет форму, `validate` — существование.
- `docs read` (по `doc_type` и `dir_type` документа), `records read` (по `entity_type`) и `types prompt --op read`: включённые флоу типа — элемент `guidance` `flows.available` со списком `{id, title, description}` и `next_actions` `flows step --id …`.
- Очереди: `kind: agent_flow` с `record_id` разрешается как запись `agent_flow` (`resolved | missing | changed`), вместо `unsupported / capability_absent`.
- Стейт: ключ `flow.active` в белом списке v1.

### 4.5. Карта файлов

- Create: `src/todoc/data/agent_flow/{type.json, schema.json, template.json, prompts/{read,create,edit,delete}.md}`, `src/todoc/application/agent_flows.py` (активы, проверка графа, шаг, стек курсора, оглавление, клон).
- Modify: `src/todoc/config.py` (пакет при `init`), `src/todoc/application/queues.py` (общий установщик пакета), `src/todoc/application/validator.py` (вызов проверки), `src/todoc/application/flow_view.py` (узел `subflow`), `src/todoc/application/write.py` (явный путь в `create_record_plan`), `src/todoc/application/state.py` (`flow.active`), `src/todoc/application/queue_bindings.py`, `src/todoc/typing_system/descriptors.py` (`flows`), `src/todoc/cli.py` (группа `flows`, `docs flow` для `agent_flow`, подсказки чтения), `src/todoc/data/guidance/ru.json`.
- Docs: `docs/state/17-skills-and-vault.md` (раздел «Агентные флоу»), `03`, `02`, `cli.md`, `README.md`, копии `demo/state/`, корневой `SKILL.md`, `demo/skill/SKILL.md`, `src/todoc/data/agent-skill/todoc/SKILL.md`, `demo/skills/process/flow-runner/SKILL.md`, шпаргалка, `demo/notes/agent-contract.md`, `demo/HOME.md`.
- Test: `tests/unit/test_agent_flows.py`, `tests/cli/test_flows_cli.py`, правки `test_queue_bindings.py`, `test_capability_registry.py`.

## 5. Задачи

### Задача 1: пакет типа и проверка графа

**Файлы:** пакет `src/todoc/data/agent_flow/`, `application/agent_flows.py` (активы и проверка), `config.py`, `validator.py`, `flow_view.py`, `descriptors.py`; тесты `tests/unit/test_agent_flows.py`.

- [x] **Шаг 1: падающие тесты**: схема (обязательные поля, `subflow`, `props`); каждый код §4.2 и чистый граф с циклом возврата; `init` создаёт пакет; `validate` выдаёт коды с указателем; поле `flows` принимается `check-config` и проверяется `validate`; витрина рисует `subflow`.
- [x] **Шаг 2: реализация** по §4.1–4.2.
- [x] **Шаг 3:** полный гейт; PR.

### Задача 2: команды `todoc flows`

**Файлы:** `application/agent_flows.py` (шаг, стек, оглавление, клон), `queues.py` (общий установщик), `write.py`, `state.py`, `cli.py`, `ru.json`; тесты `tests/cli/test_flows_cli.py`.

- [x] **Шаг 1: падающие тесты** CLI: `types install` (превью, применение, повтор — уже установлено, изменённый пакет — конфликт); `tree` с фильтрами и пагинацией; `step` — действие, вопрос `auto`, квиз `ask-user` с рекомендуемым вариантом, терминал, `subflow`, стек курсора (вход, возврат, сброс), продолжение без `--id`, отказы; `clone` (превью, применение, `--path`, дубль, неизвестный источник); `docs flow render|walk --id agent_flow:…`.
- [x] **Шаг 2: реализация** по §4.3; демо: `flows types install --apply`.
- [x] **Шаг 3:** `render_cli_reference.py`; счётчики (листовых 104 → 108, верхнего уровня 37 → 38); полный гейт; PR.

### Задача 3: привязки к типам, очередям и подсказки при чтении

**Файлы:** `cli.py` (`docs read`, `records read`, `types prompt`, `flows tree --for-type`), `queue_bindings.py`, `ru.json`; тесты в `tests/cli/test_flows_cli.py`, `tests/unit/test_queue_bindings.py`.

- [x] **Шаг 1: падающие тесты**: подсказка `flows.available` и `next_actions` у трёх команд чтения; выключенный флоу не предлагается; ссылки очереди `agent_flow` — `resolved | missing | changed`.
- [x] **Шаг 2: реализация** по §4.4.
- [x] **Шаг 3:** полный гейт; PR.

### Задача 4: скил `flow-runner`, пилоты, документация, полевой прогон

- [x] **Шаг 1:** скил `demo/skills/process/flow-runner/SKILL.md` (протокол прохождения, квиз, `subflow`, финальные гейты); секция «Agent flows routing» в корневых `SKILL.md`; пилоты `agent_flow:idea-prep` и `agent_flow:triz` в демо; поле `flows` у типа `idea` в демо.
- [x] **Шаг 2:** раздел в `docs/state/17`, `03`, контракт агента, шпаргалка, `HOME`; `refresh_demo_state.py`; `sync`; полевой прогон на демо (чтение; клон — на копии) — в §8.
- [x] **Шаг 3:** полный гейт; PR; отчёт пользователю с предложением закрыть план и идею.

## 6. Definition of Done

- [x] Тип `agent_flow` в пакете движка: `init` и `flows types install`; проверка графа в `validate` по §4.2.
- [x] `flows tree|step|clone`, квиз из рёбер, стек курсора в сессионном стейте; `docs flow render|walk` принимают `agent_flow`.
- [x] Поле `flows` у типов и подсказки при чтении; ссылки `agent_flow` в очередях разрешаются.
- [x] Скил `flow-runner`, маршрутизация в корневых `SKILL.md`, два пилота в демо; документация и счётчики актуальны.
- [x] Полный pytest, 100 % веток, `validate --all` 0, `stale` 0, `linkcheck` 0/0, cliref и demo_state актуальны, полевой прогон в §8.

## 7. Риски и митигации

| Риск | В × В | Митигация | Владелец |
|---|---|---|---|
| Новый тип в `init` ломает эталоны и счётчики типов в тестах | С × С | Пакет пишется тем же путём, что `work_queue`; эталоны обновляются осознанно в задаче 1 | Задача 1 |
| Стек курсора расходится с реальным путём агента | С × С | Стек — подсказка, не истина: любой `--id` вне стека начинает его заново; `--at` всегда главнее | Задача 2 |
| Скилы шагов в проектах лежат в слоях `projects/*/harness/skills` | С × Н | Поиск скила по `skills/` и слоям проектов; ненайденный — предупреждение, не ошибка | Задача 1 |
| Подсказки при чтении раздувают ответ | Н × С | Только у типов с полем `flows`, только включённые флоу, только `{id, title, description}` | Задача 3 |

## 8. Прогресс и отклонения

### 8.0. Ход работ

- **Задача 1 (PR #162):** пакет `src/todoc/data/agent_flow/` (тип, схема, образец, 4 препромпта) ставится при `init` рядом с `work_queue`; `application/agent_flows.py` — проверка графа (коды §4.2) и перекрёстные проверки (`subflow`, скилы шагов в `skills/` и слоях проектов, поле `flows` дескрипторов) в `validate`; поле `flows` в `KIND_FIELDS` трёх видов типов с проверкой формы в `check-config`; витрина рисует `subflow` формой `[[…]]`. 10 юнит-тестов; полный прогон 3007 тестов, 100 % веток.
- **Задача 2 (PR #163):** группа `todoc flows` — `types install` (общий установщик пакета с `work_queue`: `TypeBundle`, коды `flows.*`), `tree`, `step` (квиз, `subflow`, стек курсора `flow.active`, `return_to`, продолжение без `--id`), `clone` (`--path` в любую папку, в проектах — внутри фокус-проекта); `docs flow render|walk` принимают `agent_flow`; ключ стейта `flow.active`; подсказки 13 новых кодов в `guidance/ru.json`. В демо пакет поставлен `flows types install --apply`. Счётчики: 108 листовых, 38 верхнего уровня, 21 группа.
- **Уточнение:** отказы `flows step` и `flows clone` — обычные коды (`flows.not_found`, `flows.disabled`, `flows.node_not_found`, `flows.no_cursor`); при шаге без `--save-cursor` стек считается от сохранённого, но не пишется.
- **Задача 3 (PR #164):** `docs read` (по `doc_type` и `dir_type`), `records read` (по `entity_type`) и `types prompt --op read` добавляют элемент `guidance` `flows.available` со списком включённых флоу типа и `next_actions` `flows step --id …`; выключенные и несуществующие флоу не предлагаются, повторы схлопываются. Ссылки очередей `kind: agent_flow` разрешаются как записи `agent_flow` (`resolved | changed | missing`; запись другого типа — `missing`); подсказка `queue.binding_unsupported` больше не упоминает `agent_flow`.
- **Задача 4 (PR #165):** скил `skills/process/flow-runner/SKILL.md`; раздел «Agent Flows routing» в корневом `SKILL.md`, `demo/skill/SKILL.md` и диспетчере пакета; пилоты `agent_flow:triz` и `agent_flow:idea-prep` в `records/agent_flows/` (созданы `records create` с preview → apply); поле `flows: ["agent_flow:idea-prep"]` у демо-типа `idea`; разделы в `docs/state/03`, `08`, `17` (копии обновлены), контракт агента, шпаргалка, `todoc-docs`, `HOME` (39 скилов). Тест `test_roadmap_doc_type` копирует только `.todoc` демо; тип `idea` ссылается на `agent_flow:idea-prep`, и без данных `validate` справедливо отвечает `agent_flow.type_flow_unknown`, поэтому тест убирает поле `flows` из скопированных описаний типов (доделки 2026-12-03; сначала копировал флоу со скилами, но у новых флоу скилы тянут ссылки за пределы своей папки). Новый тест `tests/unit/test_flow_runner_skill.py` проверяет argv скила, разделы маршрутизации и связность пилотов.
- **Полевой прогон (демо; запись — на копии):**

  | Проверка | Результат |
  |---|---|
  | `flows tree` | 2 флоу; у `idea-prep` `for_types: [idea]` |
  | `docs read --id doc:ideas/agent-flows.md` | `guidance` `flows.available` → `agent_flow:idea-prep`, последний `next_actions` — `flows step --id agent_flow:idea-prep` |
  | `types prompt idea --op read` | `flows.available` есть |
  | `flows step --id agent_flow:idea-prep --at q-shape` | квиз из 3 вариантов, первый «понятна — записать» рекомендован |
  | шаг в `triz` → `agent_flow:triz@contradiction` | стек `agent_flow:idea-prep@triz > agent_flow:triz@contradiction` |
  | терминал `triz@record` | `return_to` → `idea-prep@triz`, вариант `draft`; курсор в стейте вернулся к родителю |
  | `flows step --save-cursor` без `--id` | продолжение с `idea-prep@draft` |
  | `flows clone --from agent_flow:triz --to agent_flow:triz-lite --path harness/flows/triz-lite.json` | preview в произвольную папку, `next_actions` с `--apply --if-hash` |
  | `flows clone --from flow:order-placement --to agent_flow:order` | preview без диагностик, путь `records/agent_flows/order.json` |
  | `docs flow render --id agent_flow:idea-prep` | витрина с диаграммой жизненного цикла |
  | `validate --all` | 0 диагностик |
- **Доделки после закрытия (2026-12-03, PR #167):** флоу `agent_flow:brainstorm` (с вложенной подготовкой идеи), `agent_flow:deep-research`, `agent_flow:karpathy-wiki`; привязки: `idea` → подготовка идеи и штурм, `research_report` → исследование и сборка вики. Витрина агентного флоу — отдельный демо-тип `agentflow_doc` (имя `agent_flow_doc` нарушает правило «тип — 1–2 слова»; `generated: true`, правило по front matter); `docs flow render` даёт агентному флоу раздел «Шаги» и таблицу всех развилок с «[Рекомендуется]», `--section steps`; `--write` пишет полную шапку (`id`, `title`, `lang`, `created` сохраняется, `updated`) — раньше витрина не проходила схему метаданных демо — и `doc_type: agentflow_doc`, если тип есть. Подписи Mermaid экранируются (скобки, кавычки, `<…>`), узел `end` → `end_`. Пять витрин собраны в `flows/agent/`. Проверка графа при создании `deep-research` поймала шаг без перехода к финалу — исправлено до коммита.

### 8.1. Аудит идеи (2026-12-02)

| # | Утверждение идеи | Факт в коде и демо | Решение в плане |
|---|---|---|---|
| A1 | `agent_flow` — наследник `flow`, тот же формат `tree` | `flow` — тип только демо (`demo/.todoc/entity_types/flow`), не пакет движка; узлы `question | action | terminal`, режимы `auto | ask-user` (`flow_view.py`), проверки графа нет вовсе | `agent_flow` — пакет движка, как `work_queue` (`init` + установщик); формат совместим, плюс `subflow`; проверка графа — новая (§4.2) |
| A2 | `todoc flows render` | `docs flow render --write` уже рисует витрину с `derived_from` и якорями `/tree` | Не дублируем: `docs flow render|walk` принимают `agent_flow` (§2) |
| A3 | `records create --path/--dir` | `create_record_plan` берёт путь только из `path_template` | Явный путь — в `flows clone --path`; общий флаг для всех типов — вне скоупа |
| A4 | Курсор в `state.json`, стек через `>` | Белый список ключей v1 (`state.py`), значение — строка до 256 символов | Ключ `flow.active`; глубина стека ограничена длиной значения, переполнение — `state.invalid_value` |
| A5 | Поле `flows` в `KIND_FIELDS` и выдача через `guidance` (`P15`) | `KIND_FIELDS` отвергает неизвестные ключи; `guidance` — список `{code, hint, skills, docs}` | Новый ключ `flows`; элемент `flows.available` с полем `flows` (§4.4) |
| A6 | Квиз — `ask_user` / MCP Elicitation, 2–4 варианта | CLI не вызывает UI; агент строит квиз сам | CLI отдаёт готовую структуру квиза; число вариантов вне 2–4 — предупреждение валидатора |
| A7 | Связь с очередями — открытый вопрос идеи `agent-flow-queue` | `queue_bindings.py` знает `kind: agent_flow`, но всегда отвечает `unsupported / capability_absent` | Разрешение как записи (§4.4); `conforms_to` остаётся «не проверено» |
| A8 | Корневой `SKILL.md` — секция «Agent Flows routing» | Корневых скилов три: `SKILL.md`, `demo/skill/SKILL.md`, `src/todoc/data/agent-skill/todoc/SKILL.md` (диспетчер `skills attach`) | Секция во всех трёх (задача 4) |
| A9 | Открытый вопрос: витрина — `flow_doc` или `agent_flow_doc` | Витрина `flow` не пишет `doc_type`: тип даёт папка | Новый тип витрины не вводим (§2) |
| A10 | Примеры: ТРИЗ, Карпаты, ресёрч, штурм, `idea-prep`, `dev-lifecycle` | Ни одного флоу нет | Пилоты `idea-prep` (с `subflow` в `triz`) и `triz`; остальные — после |

### 8.2. Аудит плана

| Проверка | Итог |
|---|---|
| Каждый критерий §1 покрыт задачей | §1.1–1.2 — задача 1; §1.3–1.4 — задача 2; §1.5 — задача 3; §1.6 — задача 4 |
| Коды отказов | новые `flows.not_found`, `flows.node_not_found`, `flows.disabled`, `flows.no_cursor` и коды §4.2 — с подсказками в `guidance/ru.json`; остальные уже есть |
| Пишущие команды | `flows types install` и `flows clone` — превью → `--apply --if-hash`, в `_WRITE_COMMANDS`; `flows step --save-cursor` пишет только сессионный стейт |
| Счётчики | 104 → 108 листовых, 37 → 38 верхнего уровня |
| Совместимость | `docs flow render|walk` для `flow` без изменений; ответ очереди меняется только для ссылок `agent_flow` |
