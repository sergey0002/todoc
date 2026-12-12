---
id: doc:projects/todoc/audits/process-skills-limits.md
title: "Аудит скилов процесса софта: учтены ли лимиты схем, валидаторов и CLI"
doc_type: audit_report
lang: ru
tags: [audit, audit-report, skills, flows, rules, agent-flow, work-queue, limits]
created: 2026-12-12
updated: 2026-12-12
---

# Аудит скилов процесса софта: учтены ли лимиты схем, валидаторов и CLI

## Охват и метод

**Коммит:** `7cdcd8b` (master после PR #224). Пробы записи шли на копии датасета (`.cache/sp/demo`,
проект `shop-demo`), живой `demo/` не менялся.

**Скилы, которые создают или меняют сущности процесса:**

- профиль документирования софта в `projects/core/harness/skill/`: `doc-flow-capture`,
  `doc-rule-capture`, `doc-spec-write`, `doc-release-notes`, `doc-task-report`;
- хранилище `projects/core/harness/skills/process/`: `flow-runner`, `queue-builder`,
  `incident-postmortem`, `release-flow`;
- диспетчер `projects/core/harness/skill/SKILL.md` (маршрутизация к скилам и флоу).

**Источники лимитов, с которыми сверяли скилы:**

- JSON Schema типов `flow`, `rule`, `domain_event`, `agent_flow` (`.todoc/entity_types/*/schema.json`);
- промпты типов `types prompt <тип> --op create|edit`;
- семантический валидатор агентных флоу `code:todoc.application.agent_flows` (`QUIZ_MIN, QUIZ_MAX = 2, 4`);
- лимиты датасета `.todoc/dataset.json` → `limits`: `max_file_bytes` 10 MiB, `max_json_depth` 128,
  `max_query_results` 200, `max_record_create_path` 512;
- линтер скилов `skill-manager validate --strict --lint`: описание от 80 до 1024 символов, тело ≤ 500 строк,
  `name` ≤ 64, обязательны «когда применять» и пример;
- дерево команд Click: каждая команда и каждый `--флаг` из тел скилов (скрипт сверки argv).

**Лимиты из схем:**

| Тип | Поле | Лимит |
|---|---|---|
| `flow` | `record_id` | `^flow:[a-z0-9][a-z0-9-]*$` |
| `flow` | `title` | 3–300 символов |
| `flow` | `states` | не меньше 2 элементов |
| `flow` | `outcomes` | не меньше 1 элемента |
| `flow` | `tree` | **в схеме нет** |
| `rule` | `record_id` | `^rule:…-v<N>$` |
| `rule` | `statement` | 10–1000 символов |
| `rule` | `status` | `active`, `superseded`, `rejected` |
| `rule` | `examples` | не меньше 1; `origin` обязателен |
| `domain_event` | `record_id` | префикс `event:`, а не `domain_event:` |
| `domain_event` | обязательные поля | `past_tense_name` (≥ 3), `producer`, `payload_ref`, `origin` |
| `agent_flow` | `description` | 10–1024 символа |
| `agent_flow` | `tree.nodes` | не меньше 1 |
| `agent_flow` | тип узла | `question`, `action`, `terminal`, `subflow` |
| `agent_flow` | `mode` | `auto`, `ask-user` |
| `agent_flow` | `flow_id` | шаблон `agent_flow:` |

## Вердикт

Сверх схемы скилы учитывают лимиты лишь частично. Сами поля схем в промптах типов описаны верно. Расхождений четыре вида:

1. Скилы не знают, что движок переписывает `record_id`: он добавляет префикс проекта.
2. Скилы не знают, что `records create` проверяет только схему и не запускает семантический валидатор.
3. У бизнес-флоу дерево `tree` не проверяется вообще.
4. Пять скилов профиля документирования софта невидимы для маршрутизации `skills tree` / `skills read`.

Флаги и команды в телах скилов сверены с CLI. Ошибка одна: `state get --key` в `doc-task-report`.

**Статус:** находки 1–15 исправлены (раздел «Исправления»); находка 16 (бюджет чтения скила) открыта частично.

## Находки

| # | Утверждение | Вердикт | Доказательство (код / тест / проба CLI) | Действие |
|---|---|---|---|---|
| 1 | Скилы `doc-flow-capture` и `doc-rule-capture` и промпты `flow`/`rule` велят ставить id `flow:<slug>` и ребро `belongs_to` на `flow:<slug>` | опровергнуто: в проекте id становится `flow:<проект>-<slug>`, и ребро на `flow:<slug>` отвергается | `code:todoc.application.project_scope::namespace_record_id`. `cli:records create --entity-type flow` (`flow:refund`) → создан `flow:shop-demo-refund` без предупреждения. `cli:records create --entity-type rule` (`belongs_to flow:refund`) → `relation.dangling_target` без подсказки о префиксе | Баг: preview должен показывать итоговый id (warning `record.id_namespaced`), а `dangling_target` — подсказывать id с префиксом. В скилы добавить «id ссылок брать из `created`/`records list`» |
| 2 | `doc-rule-capture` шаг 4: «прежней записи ничего не менять (append-only)» | противоречит схеме: в `status` есть `superseded`, но скил запрещает его ставить. В итоге две версии правила обе `active` | `cli:records create` v2 с `supersedes` → `cli:records list --entity-type rule`: v1 и v2 обе `active`. `cli:validate --all` → 0 диагностик. `cli:docs flow render` → Lineage перечисляет обе версии | Решение владельца: либо разрешить единственную правку `status → superseded`, либо валидатору выводить статус из ребра `supersedes`. Сейчас никто не проверяет, что активна одна версия |
| 3 | Таблица решений и flowchart витрины флоу строятся из записи `flow` | частично: их строит `tree`, а промпт `flow --op create` и скил `doc-flow-capture` о `tree` молчат. Скил к тому же говорит, что строки таблицы — это `examples` правил | `cli:docs flow render --id flow:shop-demo-refund` → секции `steps`, `table`, `mermaid` пустые. `cli:flows clone --from flow:shop-demo-refund` → `record.schema_violation` «/tree/nodes: [] should be non-empty» | Описать `tree` в промпте `flow` и в скиле. Отказ `clone` должен объяснять, что у источника нет дерева |
| 4 | `docs flow render --write … --apply` пишет валидную витрину | опровергнуто: если у флоу нет `tree`, файл записывается с `ok: true` и сразу ломает `validate` | `cli:docs flow render --write projects/shop-demo/flows/refund.md --apply` → `ok: true`, диагностик нет. Затем `cli:validate --all` → 2 × `markdown.section.missing` («Таблица решений», «Диаграмма исходов») | Баг: render обязан проверять `required_sections` типа `flow_doc` до записи (отказ или пустые секции с пометкой «нет») |
| 5 | Лимиты агентного флоу проверяются при создании: 2–4 варианта у `ask-user`, `default_branch`, тупики, `skill` | опровергнуто: `records create` проверяет только схему; семантика ловится лишь потом, в `validate --all` | `cli:records create --entity-type agent_flow` (5 вариантов, `default_branch` в никуда, тупик, нет скила) → preview и apply `ok: true`. `cli:validate --all` → `agent_flow.default_branch_invalid`, `agent_flow.dead_end` (error), `agent_flow.quiz_options`, `agent_flow.skill_missing` (warning) | Баг: прогонять `agent_flows` в preview `records create`/`flows clone`. Промпт `agent_flow --op create` уже говорит «после записи — validate», а скила-автора нет (см. № 9) |
| 6 | `tree` бизнес-флоу проверяется так же, как у `agent_flow` | опровергнуто: в схеме `flow` нет `tree`, семантической проверки тоже нет | `cli:records create --entity-type flow` с дублем id узла, типом `weird`, ребром на `ghost`, `default_branch` в никуда и `ask-user` с одним вариантом → apply `ok: true`, `validate --all` → 0 диагностик по записи. `cli:docs flow walk` выдаёт шаг `type: weird` | Баг: применить к `flow.tree` проверки `agent_flows` (общий движок графа) и добавить `tree` в схему `flow` |
| 7 | Скилы профиля софта доступны через маршрутизацию диспетчера (`skills tree` → `skills read`) | опровергнуто: они лежат в `harness/skill/`, а хранилище — `harness/skills/` | `cli:skills read --path doc-flow-capture/SKILL.md` → `skills.not_found`. `cli:skills tree --query "флоу правило"` → пусто. Ссылки есть только в `core/HOME.md` | Баг: перенести 5 скилов в `harness/skills/docs/` (через `docs move` нельзя: отказ для SKILL.md) или подключить второй корень. Регресс закрытого [[bug-two-skill-stores-no-unified-listing]] |
| 8 | Описания скилов проходят линт «когда применять» и «пример» | частично: у 5 скилов профиля `skills.lint_when` («Применять, когда» не ловит `WHEN_RE`); у всех 9 скилов процесса `skills.lint_no_example`; у `incident-postmortem` описание без «Use when» | `cli:skill-manager validate --strict --lint` (оба корня) | Переписать описания в форме «Use when …» или «Применяй, когда …», либо расширить `WHEN_RE` до «применять, когда». Примеры — по одному блоку кода на скил |
| 9 | Для каждого типа процесса есть скил-автор | опровергнуто: нет скила для `domain_event` (обязательны `past_tense_name`, `producer`, `payload_ref`, `origin`; префикс `event:`) и нет скила для авторинга `agent_flow`. `flow-runner` только проходит флоу, `clone` упомянут одной строкой | инвентарь `harness/skills` и `harness/skill`; схемы выше | Решение владельца: новый скил `doc-event-capture` и раздел «авторинг» в `flow-runner` (или отдельный `agent-flow-author`) с лимитами 2–4, `default_branch`, достижимым терминалом и `description` ≤ 1024 |
| 10 | `doc-task-report` шаг 2: `todoc state get --root KB --key context.current_project` | опровергнуто: у `state get` позиционный `KEY`, флага `--key` нет | `cli:state get --key …` → `usage.error`. Сверка argv скрипта по дереву Click: остальные вызовы всех 10 скилов валидны | Исправить на `todoc state get context.current_project --root KB` |
| 11 | `incident-postmortem` пишет постмортем по типам датасета | частично: «по конвенции проекта (doc_type проекта)» — без `types prompt postmortem` и без записи `incident` (обязательны `symptom`, `root_cause`, `lesson`, `origin`) | тело скила; схема `incident` | Сослаться на `types prompt postmortem --op create` и `incident --op create`; связать ребром `fixes` с `release` |
| 12 | `queue-builder` учитывает лимит размера очереди | не учтено: очередь растёт попытками и квитанциями, а при `max_file_bytes` (10 MiB) движок отказывает с `queue.file_too_large`. В скиле и `requests.md` об этом ни слова | `code:todoc.application.queues::_check_size` | Pitfall в скил: отказ `queue.file_too_large` → завести новую очередь (продолжение), не чистить историю |
| 13 | `doc-flow-capture`, `doc-rule-capture`: лимиты полей (`states` ≥ 2, `statement` 10–1000, `status` enum, обязательный `origin`) | частично: в скилах нет ни одного из них. Промпт `rule` даёт `"<status>"` без списка значений; промпт `flow` не говорит про «минимум 2 состояния» | схемы выше; `types prompt rule --op create` | В промптах типов перечислять enum и min/max из схемы (генерировать из `schema.json`, как уже генерируется блок «Минимум для создания») |
| 14 | `flow-runner`, `queue-builder`: команды, флаги, коды отказов | доказано: все argv валидны, коды `flows.disabled`, `flows.node_not_found`, `flows.no_cursor`, `queue.semantic_write_required` существуют, лимит квиза 2–4 совпадает с `QUIZ_MIN/QUIZ_MAX` | сверка argv по дереву Click; `code:todoc.application.agent_flows` | — |
| 15 | Размеры скилов | доказано: самый длинный скил процесса — 57 строк (`team-task`), лимит 500; описания ≤ 1024 | `wc -l`; `skill-manager validate --strict` без ошибок в `harness/skills` | — |

## Исправления

Владелец: «Чини» — исправлено в той же ветке. По находкам:

| # | Что сделано | Где |
|---|---|---|
| 1 | Превью `records create` отдаёт итоговый `record_id` (с префиксом проекта); `relation.dangling_target` подсказывает «did you mean `<kind>:<проект>-<slug>`?». Скилы и промпты велят брать id из превью | `code:todoc.cli::records_create`, `code:todoc.application.write::_check_new_record_relations`; `test:unit-search-write`, `test:cli-cli` |
| 2 | Решение: у прежней версии меняется только `status: superseded`. `validate` предупреждает `relation.superseded_target_active`, витрина помечает неактивную версию `(superseded)`, таблица решений берёт активную | `code:todoc.application.validator::validate_relations`, `code:todoc.application.flow_view`; промпты `rule` create/edit; скил `doc-rule-capture` |
| 3 | `tree` описан в промпте `flow` и в скиле `doc-flow-capture` (с примером); `flows clone` без дерева — отказ `flows.source_no_tree` с подсказкой | `code:todoc.cli::flows_clone`; `test:cli-flows-cli` |
| 4 | Витрина бизнес-флоу без данных пишет обязательные секции с пометкой «нет» — `--write` больше не ломает `validate` | `code:todoc.application.flow_view::_missing_sections`; `test:unit-flow-render` |
| 5 | Структурные ошибки графа (`agent_flow.*` уровня error) отказывают уже в превью `records create`/`flows clone`; предупреждения и межзаписные проверки — в `validate` | `code:todoc.application.write::_check_graph`; `test:unit-search-write` |
| 6 | `tree` добавлен в схему `flow` (типы узлов `question / action / terminal`), `validate` гоняет по нему те же проверки графа | `.todoc/entity_types/flow/schema.json`, `code:todoc.application.validator` |
| 7 | 5 скилов перенесены в хранилище: `harness/skills/docs/software/` (раздел «Документирование софта»), видны `skills tree` / `skills read`; `HOME.md` и маршрутизация входного скила обновлены | `projects/core/harness/skills/docs/software/` |
| 8 | Описания переписаны в форме «Use when …», примеры добавлены. Без примера остались `flow-runner` и `queue-builder`: пример не помещается в бюджет чтения (находка 16) | скилы процесса |
| 9 | Новые скилы `docs/software/doc-event-capture` и `process/agent-flow-author` с лимитами схем и графа | хранилище скилов |
| 10 | `state get context.current_project`; найдена и исправлена ещё одна ошибка — `docs list --query` в `intake-read` (стало `docs search`). Регрессия: тест сверяет argv каждого скила хранилища | `test:unit-flow-runner-skill::test_every_core_vault_skill_uses_real_argv` |
| 11 | `incident-postmortem` ведёт запись `incident` (обязательные поля) и постмортем по `types prompt postmortem` | скил |
| 12 | Pitfall про `queue.file_too_large` в `queue-builder` | скил |
| 13 | Лимиты схем перечислены в промптах `flow`, `rule`, `domain_event`. Попутно в 13 промптах типов исправлен путь бланка (`doc_types/release-note/` → `doc_types/release_note/`) | `.todoc/entity_types/*/prompts`, `.todoc/doc_types/*/prompts` |

### Находка 16: бюджет чтения скила

`todoc skills read` по умолчанию отдаёт 4000 символов файла (`--budget 4000`); длиннее —
`truncated: true` и второй вызов. Новые и правленые скилы процесса уложены в бюджет
(`flow-runner`, `doc-flow-capture`, `agent-flow-author`, `queue-builder`). Остаются длиннее бюджета:
`process/team-task`, `process/todoc-plan`, `process/todoc-backlog`, `process/context/context-write`,
`docs/todoc-docs`, `coding/review/adr`; сторонние пакеты `process/bmad/*` и `process/superpowers/*`
не правим (чужие скилы). Сжатие своих скилов — отдельная задача.

## Что дальше

- Находка 16: сжать `team-task`, `todoc-plan`, `todoc-backlog`, `context-write`, `todoc-docs`, `adr`
  до 4000 символов или вынести подробности в `references/`.
