---
created: 2026-11-26
updated: 2026-12-16
id: doc:state-skills-vault
title: "Состояние: скилы — vault и жизненный цикл"
doc_type: state_doc
status: active
lang: ru
repo_source: "docs/state/17-skills-and-vault.md"
tags: [state, as-is, скилы, vault, skill-manager, профиль, lock]
---

# 17. Скилы и хранилище

По умолчанию движок сканирует `skills/` внутри DATA_ROOT. `--vault` указывает другое хранилище внутри корня. Скил определяется наличием `SKILL.md`. Front matter содержит `name` и `description`, рядом могут быть каталоги `references/`, `scripts/` и `assets/`. Разделы могут задавать заголовок, описание, порядок и алиасы в `.config.json`.

| Команда | Контракт |
|---|---|
| `skills tree` | Живой обход без индекса. `--query`, `--within`, `--depth`, `--limit`, `--cursor`, `--include-disabled`/`--disabled-only` и проекции; `--all` — алиас `--include-disabled`. Доступны `tree` и `flat`, неизвестный вид даёт fallback к дереву. Выключенные (мьют, `enabled: false` папки, глобальный профиль skill-manager) скрыты по умолчанию; в `meta` — `disabled_mode` и `hidden_disabled`, у выключенных строк — `disabled`/`disabled_by` |
| `skills read --path P` | Проверенное содержимое `data.result.content`. Поддерживает `--line-range`, Unicode-бюджет и `--mode auto\|compact\|guided`: `guided` доклеивает `references/worked-example.md` скила через `\n\n---\n\n` до применения бюджета (`guided_example_included: true`); у скила без образца, с `--line-range` и в `auto`/`compact` отдаётся только `SKILL.md`. Без `--mode` берётся ключ стейта `agent.guidance_mode`, иначе `auto`. Прямое чтение не фильтрует и добавляет `disabled`/`disabled_by`, если скил выключен |
| `skills attach --to DIR` | Предпросмотр установки диспетчера во внешнюю цель. `--apply` выполняет план, `--force` разрешает обновить существующую цель |
| `skills import --src PATH --into SECTION` | Предпросмотр импорта. `--apply` копирует выбранный скил, `--adopt` управляет принятием существующего назначения согласно справке |

**Каскад (`--depth`).** Срез (`--within`, мьют, `--query`) и глубина разделены: глубина ограничивает только строки скилов, а разделы глубже неё сворачиваются. Каждая папка дерева в JSON получает каскадный `count` (скилы среза на всех глубинах) и `collapsed`; свёрнут раздел на границе глубины, под которым есть скрытые скилы. В тексте он печатается как `имя/ — title: description (N) ▸`, а `next_actions` содержит до пяти команд `skills tree --within <раздел> --depth 1` в порядке `order`. Поэтому меню хранилища — `skills tree --depth 1` (только разделы), дальше `--within <раздел> --depth 1` до уровня скилов; диспетчер учит именно этой процедуре.

Папка с префиксом `!` скрывает скил и потомков по умолчанию; `--include-disabled` (старый алиас `--all`) показывает выключенное в том числе по папке `.config.json` с `"enabled": false` и по профилю skill-manager, `--disabled-only` — только выключенное. Оглавление сохраняет структурные `id` и `path` при проекции; у muted сохранён признак `muted`/`[!]`, у выключенных добавляются `disabled`/`disabled_by`. Для подключения агента устанавливается диспетчер, а навигация по хранилищу происходит через CLI.

## Два хранилища в демо

В демо два независимых хранилища: основное `skills/` и legacy `skill/`. Единого обзора нет; смотрите оба явно:

```
todoc --root demo skills tree --vault skills --limit 1000
todoc --root demo skills tree --vault skill --limit 1000
```

`--vault` принимает ровно один путь внутри DATA_ROOT; `all` не является специальным значением. Legacy `skill/` хранит только копию входного скила (диспетчер `SKILL.md` и его `references/`, отсюда предупреждения `skills.bad_name`/`skills.empty_description`); скилы профиля документирования софта (`doc-flow-capture`, `doc-rule-capture`, `doc-spec-write`, `doc-release-notes`, `doc-task-report`) перенесены в `skills/docs/software/` и видны `skills tree`/`skills read` без `--vault` ([[bug-doc-skills-outside-vault-invisible]]). Новые скилы кладутся в `skills/`. Поле `vault` в ответе различает источники при совпадающих путях.

## Агентные флоу

Скил описывает один приём, а длинный ветвистый процесс (ТРИЗ, подготовка идеи, ресёрч) хранится записью `agent_flow` и проходится по одному шагу: `todoc flows step` отдаёт текущий узел и имя скила этого шага (`props.skill`), так что в контексте одновременно один скил. Единый протокол прохождения — скил `process/flow-runner`; корневые `SKILL.md` (диспетчер) содержат раздел «Agent Flows routing». Предупреждение `agent_flow.skill_missing` в `validate` значит, что скил шага не найден ни в `skills/`, ни в слоях проектов. В демо восемь флоу: `agent_flow:idea-prep` (с вложенным `agent_flow:triz`), `triz`, `brainstorm` (с вложенной подготовкой идеи), `deep-research`, `karpathy-wiki` и сквозной флоу разработки `agent_flow:dev-lifecycle` (идея → план → проверка свежести → задачи в папке плана → выполнение → сверка полноты → закрытие одной фразой пользователя) с подфлоу `agent_flow:plan-audit` и `agent_flow:task-exec`; витрины — `flows/agent/*.md` (`doc_type: agentflow_doc`). Тип `idea` предлагает подготовку идеи, штурм и сквозной флоу, `plan` — `plan-audit` и `task-exec`, `task` — `task-exec`, `research_report` — исследование и сборку вики. Контракт команд — [03. CLI](03-cli-reference.md#агентные-флоу-todoc-flows).

**Флоу команды и роли.** Флоу `agent_flow:team-task` (`projects/todoc/records/agent_flows/team-task.json`) — работа команды субагентов: у каждого рабочего узла роль `props.agent`, `todoc flows step` возвращает её в `node.agent`; шаги `task-exec` тоже получили роли (`coder`, `planner`, `orchestrator`). Скилы ролей — `process/team-task` (оркестратор), `process/task-audit` (аудитор) в `core/harness/skills/`; остальные роли используют существующие скилы. Узел `context` — подфлоу `agent_flow:context-pack` (волна 19): запись флоу лежит в папке своих скилов `process/context/` рядом с `context-gather`, `context-write` и `context-verify` (контекст-менеджер).

**Конфиг Kilo из ролей.** `tools/gen_kilo_agents.py --root demo --project todoc --out .kilo/agents [--models .kilo/model-classes.json] [--check]` собирает по файлу агента Kilo на роль: шапка `description`, `mode`, `model` (по `model_class` роли из локального `.kilo/model-classes.json`, пример — `.kilo/model-classes.example.json`; без файла ключа нет и Kilo наследует модель главного агента), `temperature`, `steps`, `permission {edit, bash, task}`; тело — пометка генератора, разделы роли и общий хвост «как работать в базе». Генератор пишет и удаляет только файлы со своей пометкой, `--check` ничего не пишет и даёт 1 при расхождении (тест `test_kilo_agents_up_to_date`). Править роль — в базе, не в `.kilo/agents/`.

## Реализация

Механика скилов живёт в отделяемом пакете `skill-manager`
(`packages/skill-manager/`, README там же; версия
`0.1.0.dev0`, свой CLI `skill-manager`, без зависимости от todoc). todoc
зависит от него по имени (`skill-manager>=0.1.0.dev0,<0.2` в `pyproject.toml`);
до публикации в PyPI пакет ставится из клона, а `tools/todoc` добавляет
`packages/skill-manager/src` в `PYTHONPATH` сам.

`src/todoc/application/skills.py` — адаптер, единственный модуль todoc,
который импортирует пакет (тест `tests/unit/test_skills_adapter.py`). Пакет
выполняет сканирование и проверки стандарта, срез и каскад дерева, текстовое
дерево, проверенное чтение, установку диспетчера и импорт. Адаптер добавляет
то, что принадлежит todoc: слои проектов (`projects/<slug>/harness/skills`,
затенение, `disabled_harness`), `.todocignore` и `.config.json` разделов, пути
от DATA_ROOT, формулы `plan_hash`, форму диагностик с `dataset_id`/`id` и
перевод ошибок пакета в ошибки todoc с тем же кодом и классом выхода
(`to_todoc_error`). Front matter читает парсер todoc.

Возможности пакета, которых нет в CLI todoc:

| Возможность пакета | Почему не выставлена в todoc |
|---|---|
| lock-файл `.skill-manager/lock.json`, `install --update` (трёхстороннее обновление), `check` | Импорт todoc пишет только копию: служебная папка пакета не появляется в датасете, а обновление установленных скилов — отдельное решение (фаза D плана). |
| `place` (кандидаты раздела для нового скила) | Размещение в todoc делает агент по `skills tree`; команда добавится вместе с ролями и наборами (фаза D). |
| `index` (оглавление и блок AGENTS.md) | Оглавление хранилища в todoc — живой `skills tree`; производные файлы пишутся только по явному решению. |
| `validate --strict`, SARIF, `--format agnix` | `todoc validate` вызывает `validate_vault` пакета (сканер, дубликаты, роли, правила, наборы оценок), `todoc validate --lint` добавляет предупреждения `skills.lint_*`; строгие проверки, SARIF и форма agnix доступны через `skill-manager validate`. |
| `project` и профиль `.skill-manager/profile.json` (монтирование `copy`/`shim`/`dispatch` в Claude Code, OpenCode, Kilo; видимость `on`/`name-only`/`user-only`/`off`; отчёт о бюджете листинга) | Фаза D плана: пишет нативные файлы харнесов вне датасета; запускается как `skill-manager project --vault demo/skills --target claude`. Обёртка `shim` по умолчанию зовёт `skill-manager read`; для todoc в профиле задаётся `read_command`. Todoc читает профиль только для видимости скилов (`disabled` глобальные записи `kind: skill` без `role`/`target`), см. [04](04-config-and-types.md). |
| Роли `roles/<name>/ROLE.md`, `role list\|show`, `tree\|router\|read --role`, файлы агентов (`.claude/agents`, `.opencode/agents`, `.kilo/agent`) | Фаза D плана: роли и их проекция — механика скилов; todoc получит `--role` через адаптер, когда понадобится в контракте агента. |
| `enable\|disable`, `profile`, варианты `variant add\|list\|activate`, `metadata.version` и `source.rev` в `check` | Профиль `.skill-manager/profile.json` хранилища пишет пакет (preview → `--apply`); todoc читает из него глобальные `disabled` записи `kind: skill` для скрытия скила (`disabled_by: profile`), суженные `role`/`target` не учитывает и битый профиль отдаёт предупреждением `skills.profile_invalid`, не ломая выборку. Мьют `!` и `disabled_harness` проекта работают по-прежнему. Служебная папка `.skill-manager/` исключена из индекса документов. |
| Правила `rules/<name>/RULE.md`, `rule list\|read`, проекция правил в `project` (`.claude/rules/`, блок `AGENTS.md`, раздел «Rules» агентов) | Фаза D плана (решение 4): todoc читает правила через адаптер, когда понадобится; своего типа `doc_type: rules` не вводит (идея `ideas/toggleable-rules` переформулирована). |
| `eval show\|export\|import` | Фаза D плана: команды только в CLI пакета; сами наборы `evals/evals.json` и `evals/triggers.json` проверяет и `todoc validate` (`skills.evals_*`), файлы `evals/` переносятся `install` вместе со скилом. |
| Внешние сканеры из профиля (`scanners`, SARIF) в `install`/`check`, `install --fail-on`, `LockEntry.scans` | Фаза D плана: только в CLI пакета. `todoc skills install` вызывает `plan_install`/`apply_install` без сканеров. |

После плана toggleable-rules (задача 4) эталоны `tests/cli/golden/skills/*`
обновлены осознанно: в `meta` ответов `skills tree` добавлены `disabled_mode` и
`hidden_disabled`, у выключенных строк — `disabled`/`disabled_by` (у muted также
сохранены `muted` и маркер `[!]`); справочник обновлён генератором. `skills tree`
обоих хранилищ демо и `validate --all` проходят без диагностик.

[Полные опции](../references/cli/skills.md) · [Контракт агента](../references/agent-contract.md)
