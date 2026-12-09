# todoc

Переносимый типизированный слой знаний поверх обычных файлов: source-native валидатор,
типизированные записи, ограниченный поиск и чтение. CLI-first и agent-first.

Файлы — источник истины. Индекс и кэш — производные и пересобираемые.

<!-- counters:begin (tools/gen_code_docs.py counters) -->
| Показатель | Значение |
|---|---|
| Команд CLI | 108 листовых (38 команд и групп верхнего уровня); справочник — [`references/cli/`](demo/projects/todoc/HOME.md#документация-кода-generated) |
| Python Agent API | `todoc.sdk` — `open_session()`, план-first мутации (PTC) |
| Тестов | 3473 (гейт CI: покрытие строк и ветвей `src/todoc` — 100%) |
| Зависимости | `click`, `jsonschema`, `markdown-it-py`, `pathspec` |
| Демо-датасет | [`demo/`](demo/projects/todoc/HOME.md): документов — 2095 (+ 74 в `.todocignore`), записей — 1426; типы — 34 `dir_type`, 43 `doc_type`, 34 `entity_type`, 21 `relation_type` |
<!-- counters:end -->

## Установка

Нужен Python **3.11+**. Полное руководство — [`demo/projects/todoc/user/tutorials/installation.md`](demo/projects/todoc/user/tutorials/installation.md).

```bash
pip install -e packages/skill-manager -e .          # editable (разработка)
pip install ./packages/skill-manager .              # обычная установка
pip install -e packages/skill-manager -e ".[dev]"   # + pytest и coverage
todoc --version                                     # todoc, version 0.1.0
```

Механика скилов — отделяемый пакет [`skill-manager`](packages/skill-manager/README.md);
до его публикации в PyPI он ставится из клона в той же команде.

Без установки: `PYTHONPATH=src:packages/skill-manager/src python3 -m todoc --version`.

## Быстрый старт

```bash
# 1. Создать датасет (создаёт только .todoc/, данные не трогает)
todoc init --apply --root ./knowledge

# 2. Проверить конфигурацию и состояние
todoc check-config --root ./knowledge
todoc index rebuild --apply --root ./knowledge
todoc status --root ./knowledge

# 3. Найти и прочитать
todoc docs search --root ./knowledge --query "refresh token" --limit 3
todoc docs read --root ./knowledge --id doc:notes/design.md --section "Decision"

# 4. Валидировать всё
todoc validate --root ./knowledge --all
```

Корень можно задать один раз через переменную окружения: `export TODOC_ROOT=./knowledge`.

## Работа агентов с системой

Канонические правила — в самой системе и переносятся с датасетом:
`demo/projects/todoc/references/agent-contract.md` (контракт CLI и конвенции, включая именование),
стартовые промпты типов (`todoc types prompt <тип> --op create`), карта
`demo/projects/todoc/HOME.md`, скил [SKILL.md](SKILL.md). Сжатая шпаргалка поверх них —
в [AGENTS.md](AGENTS.md) (временный файл на время тестирования). Кратко:

```bash
todoc docs search --root demo --query "…" --limit 5          # найти
todoc docs read --root demo --id doc:… --section "…"          # прочитать (bounded)
todoc records create --root demo --type … --input-file F --preview  # создать запись (review-first)
todoc sync --apply --root demo <путь>                        # финализировать прямую правку файла (updated, history, index, validate)
todoc types prompt <тип> --op create --root demo              # стартовый промпт типа
todoc validate --root demo --all                              # 0 диагностик — обязательный гейт
```

Дефекты и недочёты, найденные при эксплуатации, фиксируются баг-репортами
в `demo/projects/todoc/bugs/` (один документ = один баг, статус и критичность во front matter,
репорты не удаляются): `todoc docs new --doc-type bug_report --title "BUG-NNN: суть" --dir bugs`.

### Скилы (открытый стандарт Agent Skills)

Хранилище — `demo/projects/core/harness/skills/`: папка со SKILL.md = скил (опционально `references/`,
`scripts/`); иерархия разделов = дерево решений. Канон правил —
`demo/projects/todoc/references/agent-contract.md` → «Скилы».

```bash
todoc skills tree --root demo                    # оглавление на лету (live-scan, bounded)
todoc skills tree --root demo --all              # + мьютнутые (!-папки) с пометкой [!]
todoc skills read --root demo --path <из дерева> # тело скила (path-confinement, --budget)
todoc skills attach --apply --to .claude/skills --root demo   # диспетчер-скил todoc платформе
todoc skills import --apply --root demo --src <папка/репо> --into <раздел>   # офлайн-импорт
```

- **Подключение к любому агенту:** платформам с нативными скилами — одна папка
  диспетчера `todoc` (`skills attach`); остальным — строка роутинга в AGENTS.md.
  Витрина в платформы **не монтируется** — L1-контекст несёт ровно один скил
  (~100 токенов) при vault любого размера.
- **Чужой скил — «просто закинул папку»:** скопировать папку в vault →
  `todoc validate --root demo --all` (live-скан подхватит); целые пакеты — только
  папки со SKILL.md, плагинная обвязка (hooks/, манифесты) не переносится; либо
  одной командой `skills import`. Чужие скрипты — аудировать (скил
  `coding/review/security-review`).
- После мьюта/импорта: `todoc index rebuild --apply --root demo`.

## Все команды

### Датасет и проверка

| Команда | Назначение |
|---|---|
| `init --root PATH` | создать `.todoc/`: датасет, правила, типы, шаблоны |
| `check-config` | загрузить конфигурацию и реестр типов |
| `check [--strict]` | сводка: документы, ошибки, предупреждения |
| `scan` | обход датасета без публикации индекса |
| `sync [PATHS...] [--dirty] [--if-hash H] [--allow-derived] [--no-history]` | финализация после прямой правки файлов: бамп `updated:`, фиксация ревизии в `history`, защита автособираемых витрин (`guidance`), пересборка индекса и валидация |
| `validate [--all]` | полная валидация с точными локациями |
| `index status` / `index rebuild` | состояние и пересборка поколения индекса |
| `explain-path PATH` | почему путь получил свой тип (`rule_source`) и совпавшее правило `.todocignore` |
| `ignore check [PATHS...] [--stdin]` | диагностика правил каскадного `.todocignore` (`source_file`, `line`, `pattern`) |
| `doctor [--check IDS]` | диагностика окружения (только чтение) |
| `status` | снимок последнего поколения |

### Документы

| Команда | Назначение |
|---|---|
| `docs move (--from PATH\|--id ID) --to TARGET [--apply --if-hash H]` | перенос одного Markdown с автоправкой связей; default preview; `revert --change ID` с отдельным preview/hash |
| `docs new --title T [--dir D\|--path P] [--type T] [--template T\|FILE]` | создать документ из шаблона типа (create-only) |
| `docs search --query Q [--type T] [--dir-type D] [--scope active\|archive\|all] [--limit N] [--within P] [--budget B]` | лексический поиск с фрагментами (по умолчанию `--scope active` скрывает `archive`); слова из конфига папки-предка дают буст +2 |
| `docs read --id ID[#раздел] [--section S\|--anchor A\|--line-range N-M\|--pointer P\|--columns C --rows R --where K=V]` | чтение с проекцией; fragment в id — синоним `--section` (конфликт — usage.error) |
| `docs tree [--within P] [--dir-type D] [--scope active\|archive\|all] [--match Q] [--max-depth N]` | дерево папок и документов с типами; `--match` фильтрует папки скорингом конфигов |
| `docs suggest --query Q [--dir-type D] [--scope active\|archive\|all] [--limit N]` | «куда положить / где искать»: скоринг папок по `.config.json` (score ≥ 0.25, reason у каждого кандидата) |
| `docs edit --id ID --patch-file F [--preview\|--apply] [--if-hash H]` | построчная правка после предпросмотра |
| `docs flow render --id flow:X [--section state\|table\|mermaid\|lineage\|terms] [--write PATH]` | витрина флоу из записи: state machine, таблица решений (колонка «Режим»), mermaid, lineage, термины по `uses_term`; `--write` — материализация с fm `derived_from` (дрейф ловит `stale`; ручной файл без `derived_from` не перезаписывается) |
| `docs flow walk --id flow:X [--at NODE] [--all-paths]` | проход дерева решений: ветви по приоритету, props развилок (`mode`/`default_branch`), все ациклические пути до терминалов |
| `docs status --id ID [--set V]` | чтение/смена статуса md-документа: fm `status`, набор — `allowed_statuses` doc_type; set бампает `updated:` и пишет ревизию; документ без поля статуса не получает его молча |
| `records status --id ID [--set V]` | чтение/смена поля `status` JSON-записи (набор — enum схемы entity_type); меняется только `status`, атомарно, с ревизией |
| `interop export --kind dmn|asl|rasa --id ID [--write PATH]` | выгрузка записи во внешний формат: без `--write` — артефакт в ответе (`data.result.artifact`); `--write` — сырой артефакт в файл только вне базы знаний (путь от текущего каталога, предпросмотр → `--apply --if-hash`); путь внутри базы — `interop.write_inside_dataset` |

#### Конфиги папок (`.config.json`)

Папка (в т.ч. раздел vault скилов) может описать себя файлом `.config.json`.
Конфиг — не документ: сканер исключает его из индекса, поиска и счётчиков;
неизвестные поля игнорируются с диагностикой, битый JSON/тип/порядок даёт
коды `folder.config.*` в `validate`, но вывод продолжает работать (fail-open).

| Поле | Тип | Смысл |
|---|---|---|
| `schema_version` | int (1) | версия схемы конфига |
| `title` | строка ≤80 | заголовок (русский — по конвенции демо) |
| `aliases` | строка, разделитель `\|` | точные синонимы: совпадение подстрокой даёт максимальный score в `docs suggest` |
| `description` | строка ≤500 | описание папки |
| `order` | int | порядок сортировки разделов (меньше — выше) |
| `tags` | список строк ≤80 | тематические теги; слово запроса из тега даёт буст в `docs search` |
| `icon`, `lang` | строки ≤50 / ≤10 | опциональные украшения |

```bash
todoc docs suggest --root demo --query "идея про релиз"   # → skills/process через alias «релиз»
todoc explain-path --root demo plan                        # папка: dir_type + мета конфига-предка
```

### Записи и отношения

| Команда | Назначение |
|---|---|
| `records create --type T --input-file F [--preview\|--apply]` | создать запись (create-only) |
| `records list [--type T] [--scope active\|archive\|all] [--since D] [--until D] [--relation TYPE=ID] [--limit N]` | список с фильтрами (по умолчанию `--scope active`) |
| `records query --query-file F [--scope active\|archive\|all]` | декларативный запрос (`$in`, `$gte`, `$lte`, `scope`) |
| `records aggregate --metric FIELD --type T [--scope active\|archive\|all] [--group-by F]` | сумма с единицами, формулой и provenance |
| `records read --id ID [--view NAME]` | запись целиком или проекция; `mentioned_in{file,line,fragment}` — витрины и упоминания md |
| `relations graph --from ID [--type T] [--depth N] [--limit N]` | обход типизированного графа; упоминания md — рёбра `via:mention` |
| `relations tree --from ID [--type T] [--depth N] [--limit N]` | вложенное дерево: группировка по type_id, out/in, cycle-защита, mention помечен |
| `records undo-relation --id ID --pointer /relations/N [--apply] [--if-hash H]` | точечный откат ребра из ревизий журнала (preview по умолчанию) |

### Типы и ремонт

| Команда | Назначение |
|---|---|
| `types list` | все типы датасета |
| `types create --kind K --id TYPE_ID [--description D] [--preview\|--apply]` | создать каркас нового типа (`1–2` слова в `snake_case`) |
| `types show TYPE_ID` | описатель типа + пути шаблона, CRUD-промптов и схемы записи |
| `types prompt TYPE_ID [--op read\|create\|edit\|delete]` | стартовый промпт типа под операцию |
| `types guide [--format markdown\|json] [--out PATH]` | сгенерированное описание типовой системы |
| `fix --diagnostic ID [--preview\|--apply] [--if-hash H]` | применить один предложенный фикс |
| `trace tail [--level L] [--command C] [--session S] [--since D] [--until D]` | хвост операционного JSONL-лога вызовов CLI (вне `DATA_ROOT`) с фильтрами и курсором |
| `trace stats [--session S] [--since D] [--until D] [--top N]` | сводка вызовов, ошибок, `truncated`-ответов, индекса и сессий |
| `trace clear [--preview\|--apply] [--if-plan-hash H] [--global]` | review-first очистка активного и ротированных `.jsonl` логов |

### Глобальные опции

| Опция | Значение |
|---|---|
| `--root TEXT` | DATA_ROOT (повторяется для нескольких датасетов) или `TODOC_ROOT` |
| `--output [json\|table\|markdown]` | по умолчанию `json` |
| `--no-input` | запрет интерактива |
| `--log-level off\|error\|warning\|notice\|all` | уровень операционного лога (по умолчанию `notice` в CLI; или `TODOC_LOG_LEVEL` / `state set log.level`) |
| `--log-file PATH` | явный путь к JSONL-логу строго вне `DATA_ROOT` (или `TODOC_LOG_FILE`) |
| `--log-stderr` | дублировать JSONL-запись вызова в `stderr` (или `TODOC_LOG_STDERR=1`) |
| `--session-id ID` | идентификатор сессии агента для сквозной корреляции (или `TODOC_SESSION_ID`) |
| `--version` | версия |

## Контракт вывода

Каждая команда возвращает конверт:

```json
{"schema_version": 1, "ok": true, "data": {}, "diagnostics": [], "next_actions": []}
```

В stdout при `--output json` — ровно один JSON-текст. `next_actions[].argv` — готовые массивы
аргументов следующего шага.

| Код выхода | Смысл |
|---|---|
| 0 | успех |
| 1 | операционная ошибка |
| 2 | ошибка использования |
| 3 | ошибка валидации |
| 4 | отказ в доступе |
| 5 | конфликт (хеш/перезапись) |
| 6 | незавершённая генерация |

## Типовые сценарии

```bash
# Ремонт битой ссылки: ID берём из того же вывода validate
todoc validate --root KB --all
todoc fix --root KB --diagnostic diag_0042 --preview
todoc fix --root KB --diagnostic diag_0042 --apply

# Документ из шаблона типа: промпт операции → создание → проверка структуры
todoc types prompt --root KB guide --op create
todoc docs new --root KB --doc-type guide --title "Как читать конверт" --dir guides
todoc validate --root KB --all

# Запись с предпросмотром
todoc records create --root KB --entity-type note --input-file note.json --preview
todoc records create --root KB --entity-type note --input-file note.json --apply

# Агрегация с единицами измерения
todoc records aggregate --root KB --entity-type metric --metric value --group-by aspect

# Сохранённый запрос
todoc records query --root KB --query-file KB/.todoc/queries/decisions-accepted.json
```

## Демо-датасет

[`demo/`](demo/projects/todoc/README.md) — готовый DATA_ROOT со всей документацией проекта, разложенной по типам
папок и документов: 30 `dir_types`, 39 `doc_types`, 33 `entity_types`, 21 `relation_types`,
записи, JSON Schema для каждого типа записи, сохранённые запросы и CSV-инвентарь.

```bash
todoc validate --root demo --all                       # 0 диагностик
todoc types list --root demo
todoc docs search --root demo --query "портабельность" --limit 3
todoc records aggregate --root demo --entity-type metric --metric value --group-by aspect
todoc relations graph --root demo --from decision:no-lsp --depth 2
```

## Структура репозитория

```
SKILL.md              точка входа Agent Skill
README.md             этот файл
pyproject.toml        пакет, зависимости, console entry point
src/todoc/            код: cli, application, domain, ports, adapters, typing_system, output
tests/                тесты: unit, cli, integration (покрытие 100%; число — в таблице выше)
docs/
├── README.md         карта документации: всё содержимое — в demo/projects/*
└── research/skills-audit/  снимки сторонних репозиториев (материал аудита скилов)
references/           справка по подсистемам (входит в Skill)
assets/               шаблон DATA_ROOT для Skill
bench/                бенчмарк качества: 30 критериев, скрипт, результаты
tools/                служебные скрипты репозитория: генератор фактов кода, линкчекер, пробы багов
demo/                 демо-датасет (DATA_ROOT) и источник истины документации:
                      projects/todoc (state, планы, спеки, факты кода), projects/core (скилы,
                      гайды), projects/skill-manager, projects/session-mining, projects/shop-demo
```

В корне нет отдельных документов. Вся документация — в демо-датасете и ведётся самим `todoc`
(проект `todoc`: состояние — `demo/projects/todoc/state/`, планы — `plan/`, спеки — `specs/`;
гайды — `demo/projects/core/guides/`); `docs/README.md` — карта ссылок.

## Документация

| Что читать | Где |
|---|---|
| Установка и первый запуск | [`demo/projects/todoc/user/tutorials/installation.md`](demo/projects/todoc/user/tutorials/installation.md) |
| Карта всей документации | [`docs/README.md`](docs/README.md) |
| Текущее состояние системы | [`demo/projects/todoc/state/README.md`](demo/projects/todoc/state/README.md) |
| Справочник CLI для агента | [`demo/projects/todoc/state/03-cli-reference.md`](demo/projects/todoc/state/03-cli-reference.md) |
| Как агенту работать безопасно | [`demo/projects/todoc/state/12-agent-operations.md`](demo/projects/todoc/state/12-agent-operations.md) |
| Известные проблемы | [`demo/projects/todoc/state/11-known-issues.md`](demo/projects/todoc/state/11-known-issues.md) |
| Бенчмарк качества и сравнение с конкурентами | [`demo/projects/todoc/audits/benchmark.md`](demo/projects/todoc/audits/benchmark.md) |
| Отчёт по остаткам: что открыто и в каком порядке | [`demo/projects/todoc/state/16-leftovers-report.md`](demo/projects/todoc/state/16-leftovers-report.md) |
| Норматив (что строить) | [`demo/projects/todoc/constitution/constitution.md`](demo/projects/todoc/constitution/constitution.md) |
| План реализации (как строить, в архиве) | [`demo/projects/todoc/archive/plan/implementation-plan.md`](https://github.com/sergey0002/todoc/blob/master/docs/plan/implementation-plan.md) |
| Конкурентный анализ | [`demo/projects/todoc/.research/competitive-analysis.md`](demo/projects/todoc/.research/competitive-analysis.md) |
| Аудит реализации (завершённый снимок) | [`docs/state/audit-implementation-2026-11-24.md`](docs/state/audit-implementation-2026-11-24.md); разбор — [журнал приёма](demo/projects/todoc/audits/docs-intake-2026-12-09-docs.md) |
| Пост-MVP направления | `demo/projects/todoc/plan/after/*.after.md` (MCP, память, векторный поиск, веб, импорт, синхронизация) |
| Гайды для агентов | [`cli-for-agents`](demo/projects/core/guides/cli-for-agents.md), [`mcp-for-agents`](demo/projects/core/guides/mcp-for-agents.md), [`markdown-knowledge-base`](demo/projects/core/guides/markdown-knowledge-base.md), [`python-api-for-agents`](demo/projects/core/guides/python-api-for-agents.md) |
| Справка Skill | [`SKILL.md`](SKILL.md) и [`references/`](references/) |

## Очереди работ (`todoc queues`)

Живая очередь `work_queue` — JSON-запись с деревом этапов, всеми попытками
(кто, когда, статус, результат, ошибка), incidents, решениями человека,
квитанциями запросов и привязками к методикам. Она нужна, когда многошаговая
работа должна продолжаться в новой сессии и при сбоях: следующий агент видит,
что сделано, что сломалось и что готово к старту.

```bash
todoc --root demo queues types install            # только для существующего датасета; затем --apply --if-hash
todoc --root demo queues create --input-file draft.json      # preview: diagnostics, plan_hash, next_actions
todoc --root demo queues next --id work_queue:release        # готовые этапы или объяснение блокировки
todoc --root demo queues steps status --queue work_queue:release --id build --set done --input-file done.json
todoc --root demo queues read --id work_queue:release        # прогресс, finish_blockers, привязки
```

- Все переходы — preview, затем `--apply --if-hash`; запрос несёт
  `request_id`, `actor` и `expected_revision`, повтор того же запроса — replay.
- Ошибка этапа идёт по `on_error`: ветка исправления или вопрос человеку
  (incident `awaiting_user`); повтор — явный, прежние попытки сохраняются.
  Возврат к успешной работе — новыми этапами `repeat_of`.
- `based_on` — только источник; обязательная `conforms_to` без проверяющего
  модуля честно `unverified` и блокирует `done`. `task_ref` читается насквозь.
- Generic `records`/`docs edit`/`revert` очередь не меняют. CLI ничего не
  исполняет сам и не обещает exactly-once для внешних эффектов.

Новый `init` ставит пакет типа сам. Как составить очередь с человеком —
скил [`queue-builder`](demo/projects/core/harness/skills/process/queue-builder/SKILL.md); контракт
команд — [`demo/projects/todoc/state/03-cli-reference.md`](demo/projects/todoc/state/03-cli-reference.md#очереди-работ-todoc-queues),
план и прогресс — [`demo/projects/todoc/archive/plan/agent-flow-queue-implementation.md`](demo/projects/todoc/archive/plan/agent-flow-queue-implementation.md).

## Проекты: раскладка `projects/<slug>` и скоуп

Датасет может быть плоским (`legacy_flat`, как `demo/`) или в раскладке
`projects/<slug>/`, где каждый файл принадлежит проекту. `projects/core/` виден
всем проектам на чтение. По соглашению в нём лежат только разделяемые `harness/`,
`guides/`, `glossary/` и `constitution/`, а разработка движка ведётся в отдельном проекте. Плоский датасет работает как раньше, без
скоупа и без `result.groups`.

```bash
todoc project show --root ./knowledge                                      # раскладка, фокус, окно и его источник
todoc project init --root ./knowledge billing --apply --if-hash H          # каркас projects/billing/
todoc project use --root ./knowledge billing auth --apply                  # фокус billing, окно billing|auth|core
todoc docs search --root ./knowledge --query релиз                         # result.groups: фокус → активные → core
todoc project migrate-flat --root ./knowledge --into todoc --extract-core  # превью: карта, ссылки, plan_hash
todoc project migrate-flat --root ./knowledge --into todoc --extract-core --apply --if-hash H
```

- Окно: CLI-флаги (`--project`, `--projects "a|b"`, `--all-projects`, `--no-core`)
  → `TODOC_PROJECT(S)` → `state.json` → дефолт. Путь вне окна — `project.out_of_scope`.
- Запись идёт в фокус, `record_id` получает префикс проекта (`note:billing-0001`);
  неявный `core` только читается (`project.core_readonly`).
- `migrate-flat` — одна транзакция: ссылки, пути в метаданных, `derived_from` и
  правила `.todocignore` переписываются за один проход, корпус проверяется
  виртуально до первой записи, конфликт пути → `migration.target_exists`.

Контракт для агента — [`demo/projects/todoc/references/agent-contract.md`](demo/projects/todoc/references/agent-contract.md),
план и прогресс — [`demo/projects/todoc/archive/plan/multi-project-workspace.md`](demo/projects/todoc/archive/plan/multi-project-workspace.md).

## Тесты

```bash
PYTHONPATH=src:packages/skill-manager/src python3 -m pytest tests
PYTHONPATH=src:packages/skill-manager/src python3 -m coverage run -m pytest tests
PYTHONPATH=src:packages/skill-manager/src python3 -m coverage report -m
```

## Бенчмарк качества

Качество измеримо: 30 критериев (контракт, корректность, детерминизм, безопасность записи,
ограниченное чтение, поиск, устойчивость, производительность, покрытие, портабельность)
проверяются скриптом на копии демо-датасета с 9 намеренно внесёнными дефектами как ground truth.

```bash
python3 bench/run_benchmark.py                     # только todoc
python3 bench/run_benchmark.py --venv /tmp/comp    # + конкуренты (obsidiantools, open-knowledge)
```

Текущий результат: **30.0 из 30**, F1 детекции дефектов 1.00, MRR поиска 1.00,
Число тестов — в таблице показателей вверху; покрытие строк и ветвей — 100%. Критерии — [`bench/criteria.md`](bench/criteria.md),
результаты — [`bench/results/benchmark.md`](bench/results/benchmark.md),
разбор и план улучшений — [`demo/projects/todoc/audits/benchmark.md`](demo/projects/todoc/audits/benchmark.md).

## Ограничения MVP

Нет MCP-сервера, векторного поиска, веб-интерфейса, импорта PDF/DOCX, синхронизации и LSP.
Всё это описано как отдельные AFTER-планы в [`demo/projects/todoc/plan/after/`](demo/projects/todoc/HOME.md#пост-mvp-направления-plan-after).
