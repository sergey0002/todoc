# Полный справочник CLI

Справочник сгенерирован из дерева Click. Листовых команд: 108.

Порядок опций, форматы ответа и примеры описаны в [контракте CLI](03-cli-reference.md).

## Указатель

- [`todoc`](#todoc)
- [`blame`](#blame)
- [`change`](#change)
- [`change apply`](#change-apply)
- [`change archive`](#change-archive)
- [`change list`](#change-list)
- [`change open`](#change-open)
- [`change revert`](#change-revert)
- [`change show`](#change-show)
- [`change validate`](#change-validate)
- [`change verify`](#change-verify)
- [`check`](#check)
- [`check-config`](#check-config)
- [`context`](#context)
- [`diff`](#diff)
- [`docs`](#docs)
- [`docs edit`](#docs-edit)
- [`docs flow`](#docs-flow)
- [`docs flow render`](#docs-flow-render)
- [`docs flow walk`](#docs-flow-walk)
- [`docs links`](#docs-links)
- [`docs list`](#docs-list)
- [`docs move`](#docs-move)
- [`docs new`](#docs-new)
- [`docs read`](#docs-read)
- [`docs search`](#docs-search)
- [`docs status`](#docs-status)
- [`docs suggest`](#docs-suggest)
- [`docs tree`](#docs-tree)
- [`doctor`](#doctor)
- [`explain-path`](#explain-path)
- [`fix`](#fix)
- [`flows`](#flows)
- [`flows clone`](#flows-clone)
- [`flows step`](#flows-step)
- [`flows tree`](#flows-tree)
- [`flows types`](#flows-types)
- [`flows types install`](#flows-types-install)
- [`folderize`](#folderize)
- [`history`](#history)
- [`history adopt`](#history-adopt)
- [`history export`](#history-export)
- [`history gc`](#history-gc)
- [`ignore`](#ignore)
- [`ignore check`](#ignore-check)
- [`index`](#index)
- [`index rebuild`](#index-rebuild)
- [`index status`](#index-status)
- [`init`](#init)
- [`interop`](#interop)
- [`interop export`](#interop-export)
- [`log`](#log)
- [`plan`](#plan)
- [`plan apply`](#plan-apply)
- [`plan bind`](#plan-bind)
- [`plan portfolio`](#plan-portfolio)
- [`project`](#project)
- [`project add`](#project-add)
- [`project focus`](#project-focus)
- [`project init`](#project-init)
- [`project list`](#project-list)
- [`project migrate-flat`](#project-migrate-flat)
- [`project remove`](#project-remove)
- [`project show`](#project-show)
- [`project use`](#project-use)
- [`queues`](#queues)
- [`queues create`](#queues-create)
- [`queues edit`](#queues-edit)
- [`queues history`](#queues-history)
- [`queues list`](#queues-list)
- [`queues next`](#queues-next)
- [`queues read`](#queues-read)
- [`queues status`](#queues-status)
- [`queues steps`](#queues-steps)
- [`queues steps decide`](#queues-steps-decide)
- [`queues steps list`](#queues-steps-list)
- [`queues steps read`](#queues-steps-read)
- [`queues steps report`](#queues-steps-report)
- [`queues steps retry`](#queues-steps-retry)
- [`queues steps status`](#queues-steps-status)
- [`queues types`](#queues-types)
- [`queues types install`](#queues-types-install)
- [`queues validate`](#queues-validate)
- [`records`](#records)
- [`records aggregate`](#records-aggregate)
- [`records create`](#records-create)
- [`records edit`](#records-edit)
- [`records list`](#records-list)
- [`records query`](#records-query)
- [`records read`](#records-read)
- [`records status`](#records-status)
- [`records undo-relation`](#records-undo-relation)
- [`relations`](#relations)
- [`relations graph`](#relations-graph)
- [`relations search`](#relations-search)
- [`relations tree`](#relations-tree)
- [`revert`](#revert)
- [`scan`](#scan)
- [`show`](#show)
- [`skills`](#skills)
- [`skills attach`](#skills-attach)
- [`skills import`](#skills-import)
- [`skills read`](#skills-read)
- [`skills tree`](#skills-tree)
- [`stale`](#stale)
- [`state`](#state)
- [`state get`](#state-get)
- [`state list`](#state-list)
- [`state set`](#state-set)
- [`state unset`](#state-unset)
- [`status`](#status)
- [`sync`](#sync)
- [`tag`](#tag)
- [`tags`](#tags)
- [`tags list`](#tags-list)
- [`tags set`](#tags-set)
- [`timeline`](#timeline)
- [`trace`](#trace)
- [`trace clear`](#trace-clear)
- [`trace stats`](#trace-stats)
- [`trace tail`](#trace-tail)
- [`tree`](#tree)
- [`types`](#types)
- [`types create`](#types-create)
- [`types guide`](#types-guide)
- [`types list`](#types-list)
- [`types metadata`](#types-metadata)
- [`types prompt`](#types-prompt)
- [`types show`](#types-show)
- [`validate`](#validate)

## Команды

### todoc

```text
Usage: todoc [OPTIONS] [COMMAND] [ARGS]...

  todoc — portable typed knowledge substrate (validator + bounded search/read).

Options:
  --root TEXT                     DATA_ROOT (repeatable). Or set TODOC_ROOT.
  --output [json|table|markdown]  [default: json]
  --no-input                      Non-interactive mode (never prompts).
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --version                       Show the version and exit.
  --help                          Show this message and exit.

Commands:
  blame         List changes to a file or one of its sections.
  change        Записи изменений: жизненный цикл, проверка применимости, bundle-применение.
  check         Short health summary + general diagnostics (multi-root isolated).
  check-config  Validate dataset configs before use.
  context       Весь контекст задачи одним вызовом, в пределах бюджета в символах.
  diff          Разница между двумя ревизиями файла; без rev_b — против текущего состояния.
  docs          Document operations.
  doctor        Report checks and optionally repair the derived index.
  explain-path  Show resolved type/rule for a path — документы И папки (с .config.json-метой...
  fix           Preview/apply a supported fix (review-first).
  flows         Агентные флоу (agent_flow): оглавление, пошаговый проход с квизом, клон из...
  folderize     Превратить документ или запись в одноимённую папку с .config.json (preview →...
  history       Обслуживание истории: сборка мусора, миграция, бэкап.
  ignore        Диагностика каскадных правил .todocignore и системных исключений.
  index         Index status/rebuild (derived, rebuildable).
  init          Create portable .todoc/ control files (never scans/moves user data).
  interop       Экспорт витрин во внешние форматы (DMN 1.3 / ASL / Rasa NLU YML).
  log           List matching history events in reverse journal order.
  plan          Plan-first mutations from a saved batch plan (DESIGN-Q02, Stage 17).
  project       Проекты датасета (projects/<slug>/) и окно чтения: фокус, активные проекты, core.
  queues        Очереди работ (work_queue): чтение, превью и применение переходов, история.
  records       Typed records operations.
  relations     Typed relations.
  revert        Откат файла к ревизии.
  scan          Deterministic traversal without writing indexes.
  show          Содержимое файла на ревизии (или текущее, если rev не задан).
  skills        Skills vault (open Agent Skills standard): tree/read/attach/import.
  stale         Report documents whose dependencies drifted, acknowledge a drift, or re-anchor...
  state         Агентский стейт сессии (v1): state.json вне данных, XDG_STATE_HOME.
  status        Quick state snapshot (distinct from doctor).
  sync          Finalize direct file edits: bump updated, record history, refresh index, and...
  tag           Метка на ревизии: привязка истории к релизу.
  tags          Tag catalog and tag writes for documents, records and folders (BUG-056).
  timeline      List journal events and fact intervals in chronological order.
  trace         Просмотр, агрегация и очистка операционного журнала вызовов CLI.
  tree          Дерево по типам: только папки и файлы нужных типов, промежуточные папки схлопнуты.
  types         Type catalog.
  validate      Detailed file/rule/location report.
```

### blame

```text
Usage: todoc blame [OPTIONS]

  List changes to a file or one of its sections.

Options:
  --root TEXT
  --output [json|table|markdown]  [default: json]
  --no-input
  --path TEXT                     [required]
  --section TEXT
  --fields TEXT
  --exclude-fields TEXT
  --limit INTEGER RANGE           [default: 50; 1<=x<=1000]
  --cursor TEXT
  --view TEXT
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --help                          Show this message and exit.
```

### change

```text
Usage: todoc change [OPTIONS] [COMMAND] [ARGS]...

  Записи изменений: жизненный цикл, проверка применимости, bundle-применение.

Options:
  --root TEXT                     Dataset root (repeatable).
  --output [json|table|markdown]
  --no-input
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --help                          Show this message and exit.

Commands:
  apply     Bundle-транзакция: без --apply показывает план, с --apply пишет всё или ничего.
  archive   Показывает план архивации и применяет его по --apply.
  list      List active and archived changes, with filters applied before pagination.
  open      Открывает изменение и снимает базовую линию.
  revert    Откат применения к базовой линии изменения.
  show      Запись изменения и её дельты.
  validate  Применимость дельт к живому состоянию: цель, якорь, base_hash, структура после.
  verify    Completeness / correctness / coherence — детерминированно, без модели.
```

### change apply

```text
Usage: todoc change apply [OPTIONS] CHANGE_ID

  Bundle-транзакция: без --apply показывает план, с --apply пишет всё или ничего.

Options:
  --root TEXT
  --output [json|table|markdown]  [default: json]
  --no-input
  --preview
  --apply
  --if-hash TEXT                  PATH=sha256:… — отказ, если файл ушёл.
  --project TEXT                  Focus project for this call (overrides TODOC_PROJECT and state).
  --projects TEXT                 Active projects separated by |; the first non-core one is the
                                  focus.
  --all-projects                  Read every project (read-only window).
  --no-core                       Do not join the core project implicitly.
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --save-plan FILE                Save this preview to FILE (outside the dataset); apply it later
                                  with `todoc plan apply --plan-file FILE`.
  --help                          Show this message and exit.
```

### change archive

```text
Usage: todoc change archive [OPTIONS] CHANGE_ID

  Показывает план архивации и применяет его по --apply.

Options:
  --root TEXT
  --output [json|table|markdown]  [default: json]
  --no-input
  --tag TEXT
  --preview
  --apply
  --if-hash TEXT                  Canonical CAS precondition hash.
  --if-plan-hash TEXT             Deprecated: use --if-hash. (DEPRECATED)
  --project TEXT                  Focus project for this call (overrides TODOC_PROJECT and state).
  --projects TEXT                 Active projects separated by |; the first non-core one is the
                                  focus.
  --all-projects                  Read every project (read-only window).
  --no-core                       Do not join the core project implicitly.
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --save-plan FILE                Save this preview to FILE (outside the dataset); apply it later
                                  with `todoc plan apply --plan-file FILE`.
  --help                          Show this message and exit.
```

### change list

```text
Usage: todoc change list [OPTIONS]

  List active and archived changes, with filters applied before pagination.

Options:
  --root TEXT
  --output [json|table|markdown]  [default: json]
  --no-input
  --status TEXT
  --view TEXT
  --fields TEXT
  --exclude-fields TEXT
  --limit INTEGER RANGE           [default: 50; 1<=x<=1000]
  --cursor TEXT
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --help                          Show this message and exit.
```

### change open

```text
Usage: todoc change open [OPTIONS]

  Открывает изменение и снимает базовую линию.

Options:
  --root TEXT
  --output [json|table|markdown]  [default: json]
  --no-input
  --title TEXT                    [required]
  --blocked-by TEXT
  --artifact TEXT
  --preview
  --apply
  --if-hash TEXT                  Canonical CAS precondition hash.
  --if-plan-hash TEXT             Deprecated: use --if-hash. (DEPRECATED)
  --project TEXT                  Focus project for this call (overrides TODOC_PROJECT and state).
  --projects TEXT                 Active projects separated by |; the first non-core one is the
                                  focus.
  --all-projects                  Read every project (read-only window).
  --no-core                       Do not join the core project implicitly.
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --save-plan FILE                Save this preview to FILE (outside the dataset); apply it later
                                  with `todoc plan apply --plan-file FILE`.
  --help                          Show this message and exit.
```

### change revert

```text
Usage: todoc change revert [OPTIONS] CHANGE_ID

  Откат применения к базовой линии изменения. Без --apply — только план.

Options:
  --root TEXT
  --output [json|table|markdown]  [default: json]
  --no-input
  --preview
  --apply
  --project TEXT                  Focus project for this call (overrides TODOC_PROJECT and state).
  --projects TEXT                 Active projects separated by |; the first non-core one is the
                                  focus.
  --all-projects                  Read every project (read-only window).
  --no-core                       Do not join the core project implicitly.
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --help                          Show this message and exit.
```

### change show

```text
Usage: todoc change show [OPTIONS] CHANGE_ID

  Запись изменения и её дельты.

Options:
  --root TEXT
  --output [json|table|markdown]  [default: json]
  --no-input
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --help                          Show this message and exit.
```

### change validate

```text
Usage: todoc change validate [OPTIONS] CHANGE_ID

  Применимость дельт к живому состоянию: цель, якорь, base_hash, структура после.

Options:
  --root TEXT
  --output [json|table|markdown]  [default: json]
  --no-input
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --help                          Show this message and exit.
```

### change verify

```text
Usage: todoc change verify [OPTIONS] CHANGE_ID

  Completeness / correctness / coherence — детерминированно, без модели.

Options:
  --root TEXT
  --output [json|table|markdown]  [default: json]
  --no-input
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --help                          Show this message and exit.
```

### check

```text
Usage: todoc check [OPTIONS]

  Short health summary + general diagnostics (multi-root isolated).

Options:
  --root TEXT
  --output [json|table|markdown]  [default: json]
  --no-input
  --strict                        Warnings become failures.
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --help                          Show this message and exit.
```

### check-config

```text
Usage: todoc check-config [OPTIONS]

  Validate dataset configs before use.

  Reports unknown descriptor fields, malformed structure rules and declared template/prompt files
  that are missing on disk — a config that silently accepts a rule it never enforces is worse than
  one that refuses it.

Options:
  --root TEXT
  --output [json|table|markdown]  [default: json]
  --no-input
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --help                          Show this message and exit.
```

### context

```text
Usage: todoc context [OPTIONS]

  Весь контекст задачи одним вызовом, в пределах бюджета в символах.

Options:
  --root TEXT
  --output [json|table|markdown]  [default: json]
  --no-input
  --change TEXT
  --tag TEXT
  --budget INTEGER RANGE          [default: 8000; x>=1]
  --with-diff
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --help                          Show this message and exit.
```

### diff

```text
Usage: todoc diff [OPTIONS] [REV_A] [REV_B]

  Разница между двумя ревизиями файла; без rev_b — против текущего состояния.

Options:
  --root TEXT
  --output [json|table|markdown]  [default: json]
  --no-input
  --path TEXT                     [required]
  --context INTEGER RANGE         [x>=0]
  --budget INTEGER RANGE          [x>=1]
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --help                          Show this message and exit.
```

### docs

```text
Usage: todoc docs [OPTIONS] [COMMAND] [ARGS]...

  Document operations.

Options:
  --root TEXT                     Dataset root (repeatable).
  --output [json|table|markdown]
  --no-input
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --help                          Show this message and exit.

Commands:
  edit     Review-first patch edit (preview default, --apply to write).
  flow     Витрина и навигатор дерева решений флоу (entity-catalog T1/T2).
  links    Audit broken local Markdown links with source coordinates.
  list     List current document metadata.
  move     Preview or apply a single Markdown move with automatic link rewrites.
  new      Create a document from its type's starter template (create-only, no-overwrite).
  read     Bounded projection read (section/pointer/columns).
  search   Search document text or apply metadata filters with --attr-NAME 'value1|value2'.
  status   Чтение/смена статуса md-документа: fm `status`, набор — allowed_statuses его doc_type.
  suggest  Rank folders using their declared titles, tags and aliases.
  tree     Compact derived outline (folders + documents).
```

### docs edit

```text
Usage: todoc docs edit [OPTIONS]

  Review-first patch edit (preview default, --apply to write).

Options:
  --root TEXT
  --output [json|table|markdown]  [default: json]
  --no-input
  --id TEXT                       [required]
  --patch-file TEXT               [required]
  --if-hash TEXT
  --preview
  --apply
  --project TEXT                  Focus project for this call (overrides TODOC_PROJECT and state).
  --projects TEXT                 Active projects separated by |; the first non-core one is the
                                  focus.
  --all-projects                  Read every project (read-only window).
  --no-core                       Do not join the core project implicitly.
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --save-plan FILE                Save this preview to FILE (outside the dataset); apply it later
                                  with `todoc plan apply --plan-file FILE`.
  --help                          Show this message and exit.
```

### docs flow

```text
Usage: todoc docs flow [OPTIONS] [COMMAND] [ARGS]...

  Витрина и навигатор дерева решений флоу (entity-catalog T1/T2).

Options:
  --root TEXT                     Dataset root (repeatable).
  --output [json|table|markdown]
  --no-input
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --help                          Show this message and exit.

Commands:
  render  Витрина флоу из записи: state machine, шаги (agent_flow), таблица решений, mermaid,...
  walk    Пройти дерево решений флоу: ветви по приоритету, props развилок, пути до терминалов.
```

### docs flow render

```text
Usage: todoc docs flow render [OPTIONS]

  Витрина флоу из записи: state machine, шаги (agent_flow), таблица решений, mermaid, lineage,
  термины.

Options:
  --root TEXT
  --output [json|table|markdown]  [default: json]
  --no-input
  --id TEXT                       [required]
  --section [state|steps|table|mermaid|lineage|terms]
                                  Одна секция витрины вместо полного markdown.
  --write TEXT                    Материализовать витрину в файл (fm derived_from).
  --preview
  --apply
  --if-hash TEXT                  Canonical CAS precondition hash.
  --if-plan-hash TEXT             Deprecated: use --if-hash. (DEPRECATED)
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --save-plan FILE                Save this preview to FILE (outside the dataset); apply it later
                                  with `todoc plan apply --plan-file FILE`.
  --help                          Show this message and exit.
```

### docs flow walk

```text
Usage: todoc docs flow walk [OPTIONS]

  Пройти дерево решений флоу: ветви по приоритету, props развилок, пути до терминалов.

Options:
  --root TEXT
  --output [json|table|markdown]  [default: json]
  --no-input
  --id TEXT                       [required]
  --at TEXT                       Старт обхода с узла дерева (id узла).
  --all-paths                     Все ациклические пути до терминалов вместо основного.
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --help                          Show this message and exit.
```

### docs links

```text
Usage: todoc docs links [OPTIONS]

  Audit broken local Markdown links with source coordinates.

Options:
  --root TEXT
  --output [json|table|markdown]
  --limit INTEGER RANGE           [1<=x<=1000]
  --no-input
  --within TEXT
  --cursor TEXT
  --fields TEXT
  --exclude-fields TEXT
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --help                          Show this message and exit.
```

### docs list

```text
Usage: todoc docs list [OPTIONS]

  List current document metadata. Filter with --attr-NAME 'value1|value2'.

Options:
  --root TEXT
  --output [json|table|markdown]
  --no-input
  --doc-type TEXT                 Effective document type; separate alternatives by |.
  --type TEXT                     Deprecated: use --doc-type. (DEPRECATED)
  --dir-type TEXT                 Effective directory type; separate alternatives by |.
  --scope [active|archive|all]    Archive visibility scope (default: active).
  --within TEXT
  --tag TEXT
  --tag-in TEXT                   Match at least one tag, separated by |.
  --tag-all TEXT                  Match every tag, separated by |.
  --file-format [markdown|json|csv|opaque]
  --attribute <TEXT TEXT>...
  --filter-file FILE
  --filter-fields                 List declared and observed metadata fields in this scope.
  --status TEXT
  --status-missing
  --status-not TEXT               Exclude these statuses, separated by |; documents without status
                                  stay. Not combinable with --status/--status-missing.
  --origin [document|record]      Authored documents or JSON mirrors under records/.
  --fields TEXT
  --exclude-fields TEXT
  --fields-help
  --view TEXT
  --limit INTEGER RANGE           [default: 50; 1<=x<=1000]
  --cursor TEXT
  --include-disabled              Also show disabled items, marked disabled: true with disabled_by.
  --disabled-only                 Only disabled items (mute !, folder enabled: false, skill-manager
                                  profile, toggle field).
  --project TEXT                  Focus project for this call (overrides TODOC_PROJECT and state).
  --projects TEXT                 Active projects separated by |; the first non-core one is the
                                  focus.
  --all-projects                  Read every project (read-only window).
  --no-core                       Do not join the core project implicitly.
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --help                          Show this message and exit.
```

### docs move

```text
Usage: todoc docs move [OPTIONS]

  Preview or apply a single Markdown move with automatic link rewrites.

Options:
  --root TEXT
  --output [json|table|markdown]
  --no-input
  --from TEXT
  --id TEXT
  --to TEXT                       [required]
  --preview
  --apply
  --if-hash TEXT                  Canonic CAS precondition hash (plan).
  --if-plan-hash TEXT             Deprecated: use --if-hash. (DEPRECATED)
  --keep-id
  --pin-type
  --verbose
  --project TEXT                  Focus project for this call (overrides TODOC_PROJECT and state).
  --projects TEXT                 Active projects separated by |; the first non-core one is the
                                  focus.
  --all-projects                  Read every project (read-only window).
  --no-core                       Do not join the core project implicitly.
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --save-plan FILE                Save this preview to FILE (outside the dataset); apply it later
                                  with `todoc plan apply --plan-file FILE`.
  --help                          Show this message and exit.
```

### docs new

```text
Usage: todoc docs new [OPTIONS]

  Create a document from its type's starter template (create-only, no-overwrite).

Options:
  --root TEXT
  --output [json|table|markdown]  [default: json]
  --no-input
  --title TEXT                    [required]
  --dir TEXT
  --path TEXT                     Явный относительный путь вместо --dir + slug.
  --doc-type TEXT                 Тип документа: шаблон и структура из папки типа.
  --type TEXT                     Deprecated: use --doc-type. (DEPRECATED)
  --template TEXT                 Тип документа или путь к файлу шаблона.
  --attributes-file TEXT          JSON object with custom document metadata.
  --preview                       Show the write plan without creating the file.
  --apply
  --if-hash TEXT                  Canonical CAS precondition hash.
  --if-plan-hash TEXT             Deprecated: use --if-hash. (DEPRECATED)
  --project TEXT                  Focus project for this call (overrides TODOC_PROJECT and state).
  --projects TEXT                 Active projects separated by |; the first non-core one is the
                                  focus.
  --all-projects                  Read every project (read-only window).
  --no-core                       Do not join the core project implicitly.
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --save-plan FILE                Save this preview to FILE (outside the dataset); apply it later
                                  with `todoc plan apply --plan-file FILE`.
  --help                          Show this message and exit.
```

### docs read

```text
Usage: todoc docs read [OPTIONS]

  Bounded projection read (section/pointer/columns).

Options:
  --root TEXT
  --output [json|table|markdown]  [default: json]
  --no-input
  --id TEXT
  --section TEXT
  --anchor TEXT
  --line-range TEXT
  --pointer TEXT
  --columns TEXT
  --rows INTEGER RANGE            [x>=1]
  --where TEXT
  --budget INTEGER RANGE          Maximum Unicode characters of text (not JSON bytes). With an
                                  explicit budget, headings/tags/related require --fields;
                                  coordinates and lines are preserved.  [x>=1]
  --fields TEXT
  --exclude-fields TEXT
  --project TEXT                  Focus project for this call (overrides TODOC_PROJECT and state).
  --projects TEXT                 Active projects separated by |; the first non-core one is the
                                  focus.
  --all-projects                  Read every project (read-only window).
  --no-core                       Do not join the core project implicitly.
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --help                          Show this message and exit.
```

### docs search

```text
Usage: todoc docs search [OPTIONS]

  Search document text or apply metadata filters with --attr-NAME 'value1|value2'.

Options:
  --root TEXT
  --output [json|table|markdown]  [default: json]
  --no-input
  --doc-type TEXT                 Effective document type; separate alternatives by |.
  --type TEXT                     Deprecated: use --doc-type. (DEPRECATED)
  --dir-type TEXT                 Effective directory type; separate alternatives by |.
  --scope [active|archive|all]    Archive visibility scope (default: active).
  --query TEXT
  --budget INTEGER RANGE          Maximum UTF-8 bytes of the serialized result items (envelope
                                  excluded).  [x>=1]
  --limit INTEGER RANGE           [1<=x<=1000]
  --within TEXT
  --cursor TEXT
  --tag TEXT                      Match one exact tag.
  --tag-in TEXT                   Match at least one tag, separated by |.
  --tag-all TEXT                  Match every tag, separated by |.
  --file-format [markdown|json|csv|opaque]
  --attribute <TEXT TEXT>...
  --filter-file FILE
  --fields TEXT
  --exclude-fields TEXT
  --view TEXT
  --include-disabled              Also show disabled items, marked disabled: true with disabled_by.
  --disabled-only                 Only disabled items (mute !, folder enabled: false, skill-manager
                                  profile, toggle field).
  --project TEXT                  Focus project for this call (overrides TODOC_PROJECT and state).
  --projects TEXT                 Active projects separated by |; the first non-core one is the
                                  focus.
  --all-projects                  Read every project (read-only window).
  --no-core                       Do not join the core project implicitly.
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --help                          Show this message and exit.
```

### docs status

```text
Usage: todoc docs status [OPTIONS]

  Чтение/смена статуса md-документа: fm `status`, набор — allowed_statuses его doc_type.

  План «скилы-взаимодействия» З2: точечная замена строки статуса без перестройки документа,
  `updated:` бампается (единый писатель created/updated), history-ревизия. Документ без поля status
  не получает его молча — set отказ (docs.no_status_field). Несколько `--id` (план bmad, задача 3):
  validate-all-before-write — все документы и допустимость статуса проверяются до первой записи;
  ответ получает список `items`. `--basis` (DESIGN-Q01) пишет основание в `status_basis`; смена
  статуса без него убирает прежнее основание. Терминальный статус без основания у типа со
  `status_basis` проходит, но с предупреждением `status.basis_missing`.

Options:
  --root TEXT
  --output [json|table|markdown]  [default: json]
  --no-input
  --id TEXT                       Документ; повторяемый — все проверяются до первой записи.
                                  [required]
  --set TEXT                      Новое значение статуса (без --set — чтение).
  --basis TEXT                    Основание смены статуса: фраза пользователя или ссылка на решение
                                  (поле status_basis).
  --preview
  --apply
  --if-hash TEXT                  Canonical CAS precondition hash.
  --if-plan-hash TEXT             Deprecated: use --if-hash. (DEPRECATED)
  --project TEXT                  Focus project for this call (overrides TODOC_PROJECT and state).
  --projects TEXT                 Active projects separated by |; the first non-core one is the
                                  focus.
  --all-projects                  Read every project (read-only window).
  --no-core                       Do not join the core project implicitly.
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --save-plan FILE                Save this preview to FILE (outside the dataset); apply it later
                                  with `todoc plan apply --plan-file FILE`.
  --help                          Show this message and exit.
```

### docs suggest

```text
Usage: todoc docs suggest [OPTIONS]

  Rank folders using their declared titles, tags and aliases.

Options:
  --root TEXT
  --query TEXT                    Search for a place to file or find documents.
  --limit INTEGER RANGE           [1<=x<=1000]
  --output [json|table|markdown]
  --no-input
  --within TEXT
  --dir-type TEXT                 Effective directory type; separate alternatives by |.
  --scope [active|archive|all]    Archive visibility scope (default: active).
  --fields TEXT
  --exclude-fields TEXT
  --cursor TEXT
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --help                          Show this message and exit.
```

### docs tree

```text
Usage: todoc docs tree [OPTIONS]

  Compact derived outline (folders + documents).

Options:
  --root TEXT
  --output [json|table|markdown]
  --no-input
  --within TEXT
  --dir-type TEXT                 Effective directory type; separate alternatives by |.
  --scope [active|archive|all]    Archive visibility scope (default: active).
  --depth, --max-depth INTEGER RANGE
                                  [x>=0]
  --limit INTEGER RANGE           [1<=x<=1000]
  --cursor TEXT
  --view TEXT
  --fields TEXT
  --exclude-fields TEXT
  --match TEXT                    Фильтр папок Фазой A скоринга (.config.json): score ≥ 0.25,
                                  порядок score → order → путь.
  --tag TEXT                      Documents with this tag (a|b — any of them); folders stay above a
                                  match.
  --tag-in TEXT                   Match at least one tag, separated by |.
  --tag-all TEXT                  Match every tag, separated by |.
  --project TEXT                  Focus project for this call (overrides TODOC_PROJECT and state).
  --projects TEXT                 Active projects separated by |; the first non-core one is the
                                  focus.
  --all-projects                  Read every project (read-only window).
  --no-core                       Do not join the core project implicitly.
  --include-disabled              Also show disabled items, marked disabled: true with disabled_by.
  --disabled-only                 Only disabled items (mute !, folder enabled: false, skill-manager
                                  profile, toggle field).
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --help                          Show this message and exit.
```

### doctor

```text
Usage: todoc doctor [OPTIONS]

  Report checks and optionally repair the derived index.

Options:
  --root TEXT
  --output [json|table|markdown]  [default: json]
  --no-input
  --check TEXT                    Comma-separated check ids.
  --scope TEXT                    Группа проверок: dataset | environment | all.
  --fix                           Preview rebuilding a missing, stale, or corrupt index.
  --preview
  --apply
  --if-hash TEXT                  Canonical CAS precondition hash.
  --if-plan-hash TEXT             Deprecated: use --if-hash. (DEPRECATED)
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --save-plan FILE                Save this preview to FILE (outside the dataset); apply it later
                                  with `todoc plan apply --plan-file FILE`.
  --help                          Show this message and exit.
```

### explain-path

```text
Usage: todoc explain-path [OPTIONS] PATH

  Show resolved type/rule for a path — документы И папки (с .config.json-метой предка).

Options:
  --root TEXT
  --output [json|table|markdown]  [default: json]
  --no-input
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --help                          Show this message and exit.
```

### fix

```text
Usage: todoc fix [OPTIONS]

  Preview/apply a supported fix (review-first).

Options:
  --root TEXT
  --output [json|table|markdown]  [default: json]
  --no-input
  --diagnostic TEXT               [required]
  --preview
  --apply
  --if-hash TEXT                  Canonic CAS precondition hash (plan).
  --if-plan-hash TEXT             Deprecated: use --if-hash. (DEPRECATED)
  --project TEXT                  Focus project for this call (overrides TODOC_PROJECT and state).
  --projects TEXT                 Active projects separated by |; the first non-core one is the
                                  focus.
  --all-projects                  Read every project (read-only window).
  --no-core                       Do not join the core project implicitly.
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --save-plan FILE                Save this preview to FILE (outside the dataset); apply it later
                                  with `todoc plan apply --plan-file FILE`.
  --help                          Show this message and exit.
```

### flows

```text
Usage: todoc flows [OPTIONS] [COMMAND] [ARGS]...

  Агентные флоу (agent_flow): оглавление, пошаговый проход с квизом, клон из flow, пакет типа.

Options:
  --root TEXT                     Dataset root (repeatable).
  --output [json|table|markdown]
  --no-input
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --help                          Show this message and exit.

Commands:
  clone  Агентный флоу из бизнес-флоу (или копия агентного): граф, состояния, исходы; превью по...
  step   Один шаг агентного флоу: узел, скил шага, проверка, варианты и готовый квиз на ask-user.
  tree   Оглавление агентных флоу: что делает каждый и когда применять (по пути).
  types  Пакет типа agent_flow в датасете.
```

### flows clone

```text
Usage: todoc flows clone [OPTIONS]

  Агентный флоу из бизнес-флоу (или копия агентного): граф, состояния, исходы; превью по умолчанию.

Options:
  --root TEXT
  --output [json|table|markdown]  [default: json]
  --no-input
  --from TEXT                     flow:<slug> or agent_flow:<slug> to copy.  [required]
  --to TEXT                       New agent_flow:<slug>.  [required]
  --path TEXT                     Explicit .json path relative to DATA_ROOT (any folder).
  --preview
  --apply
  --if-hash TEXT                  Canonical CAS precondition hash.
  --project TEXT                  Focus project for this call (overrides TODOC_PROJECT and state).
  --projects TEXT                 Active projects separated by |; the first non-core one is the
                                  focus.
  --all-projects                  Read every project (read-only window).
  --no-core                       Do not join the core project implicitly.
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --save-plan FILE                Save this preview to FILE (outside the dataset); apply it later
                                  with `todoc plan apply --plan-file FILE`.
  --help                          Show this message and exit.
```

### flows step

```text
Usage: todoc flows step [OPTIONS]

  Один шаг агентного флоу: узел, скил шага, проверка, варианты и готовый квиз на ask-user.

Options:
  --root TEXT
  --output [json|table|markdown]  [default: json]
  --no-input
  --id TEXT                       agent_flow record id; omitted — resume the saved cursor.
  --at TEXT                       Node id; default — the start node (or the saved node on resume).
  --save-cursor                   Save the position to the session state (flow.active).
  --project TEXT                  Focus project for this call (overrides TODOC_PROJECT and state).
  --projects TEXT                 Active projects separated by |; the first non-core one is the
                                  focus.
  --all-projects                  Read every project (read-only window).
  --no-core                       Do not join the core project implicitly.
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --help                          Show this message and exit.
```

### flows tree

```text
Usage: todoc flows tree [OPTIONS]

  Оглавление агентных флоу: что делает каждый и когда применять (по пути).

Options:
  --root TEXT
  --output [json|table|markdown]  [default: json]
  --no-input
  --within TEXT                   Folder relative to DATA_ROOT.
  --query TEXT                    Every word in id, title, description or tags.
  --for-type TEXT                 Only flows a type offers (descriptor field flows).
  --fields TEXT
  --exclude-fields TEXT
  --limit INTEGER RANGE           [default: 100; 0<=x<=1000]
  --cursor TEXT
  --include-disabled              Also show disabled items, marked disabled: true with disabled_by.
  --disabled-only                 Only disabled items (mute !, folder enabled: false, skill-manager
                                  profile, toggle field).
  --project TEXT                  Focus project for this call (overrides TODOC_PROJECT and state).
  --projects TEXT                 Active projects separated by |; the first non-core one is the
                                  focus.
  --all-projects                  Read every project (read-only window).
  --no-core                       Do not join the core project implicitly.
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --help                          Show this message and exit.
```

### flows types

```text
Usage: todoc flows types [OPTIONS] [COMMAND] [ARGS]...

  Пакет типа agent_flow в датасете.

Options:
  --root TEXT                     Dataset root (repeatable).
  --output [json|table|markdown]
  --no-input
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --help                          Show this message and exit.

Commands:
  install  Установить пакет типа agent_flow (только отсутствующий; изменённый — конфликт).
```

### flows types install

```text
Usage: todoc flows types install [OPTIONS]

  Установить пакет типа agent_flow (только отсутствующий; изменённый — конфликт).

Options:
  --root TEXT
  --output [json|table|markdown]  [default: json]
  --no-input
  --preview
  --apply
  --if-hash TEXT                  Canonical CAS precondition hash.
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --save-plan FILE                Save this preview to FILE (outside the dataset); apply it later
                                  with `todoc plan apply --plan-file FILE`.
  --help                          Show this message and exit.
```

### folderize

```text
Usage: todoc folderize [OPTIONS]

  Превратить документ или запись в одноимённую папку с .config.json (preview → --apply).

Options:
  --root TEXT
  --output [json|table|markdown]
  --no-input
  --path TEXT                     Документ или JSON-запись, путь от DATA_ROOT.
  --id TEXT                       doc_id документа или record_id записи.
  --title TEXT                    Заголовок папки (иначе из title/name/H1/имени файла).
  --description TEXT              Описание папки (иначе из «Сути» или первого абзаца).
  --aliases TEXT                  Алиасы папки через «|».
  --order INTEGER                 Порядок папки среди соседей.
  --keep-id                       Сохранить прежний doc_id в front matter (только Markdown).
  --preview
  --apply
  --if-hash TEXT                  plan_hash из предпросмотра.
  --verbose                       Показать unified diff всех файлов.
  --project TEXT                  Focus project for this call (overrides TODOC_PROJECT and state).
  --projects TEXT                 Active projects separated by |; the first non-core one is the
                                  focus.
  --all-projects                  Read every project (read-only window).
  --no-core                       Do not join the core project implicitly.
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --save-plan FILE                Save this preview to FILE (outside the dataset); apply it later
                                  with `todoc plan apply --plan-file FILE`.
  --help                          Show this message and exit.
```

### history

```text
Usage: todoc history [OPTIONS] [COMMAND] [ARGS]...

  Обслуживание истории: сборка мусора, миграция, бэкап.

Options:
  --root TEXT                     Dataset root (repeatable).
  --output [json|table|markdown]
  --no-input
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --help                          Show this message and exit.

Commands:
  adopt   Миграция: снимок текущего состояния как базовая линия журнала.
  export  Preview a backup manifest and export it into a new directory.
  gc      Удаляет события и снимки согласно плану очистки.
```

### history adopt

```text
Usage: todoc history adopt [OPTIONS]

  Миграция: снимок текущего состояния как базовая линия журнала.

Options:
  --root TEXT
  --output [json|table|markdown]  [default: json]
  --no-input
  --preview
  --apply
  --if-hash TEXT                  Canonical CAS precondition hash.
  --if-plan-hash TEXT             Deprecated: use --if-hash. (DEPRECATED)
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --save-plan FILE                Save this preview to FILE (outside the dataset); apply it later
                                  with `todoc plan apply --plan-file FILE`.
  --help                          Show this message and exit.
```

### history export

```text
Usage: todoc history export [OPTIONS]

  Preview a backup manifest and export it into a new directory.

Options:
  --root TEXT
  --output [json|table|markdown]  [default: json]
  --no-input
  --to TEXT                       [required]
  --preview
  --apply
  --if-hash TEXT                  Canonical CAS precondition hash.
  --if-plan-hash TEXT             Deprecated: use --if-hash. (DEPRECATED)
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --save-plan FILE                Save this preview to FILE (outside the dataset); apply it later
                                  with `todoc plan apply --plan-file FILE`.
  --help                          Show this message and exit.
```

### history gc

```text
Usage: todoc history gc [OPTIONS]

  Удаляет события и снимки согласно плану очистки.

Options:
  --root TEXT
  --output [json|table|markdown]  [default: json]
  --no-input
  --keep-objects INTEGER RANGE    [x>=0]
  --purge-before TEXT
  --dry-run, --preview            Preview without modifying history.
  --apply                         Apply history cleanup.
  --if-hash TEXT                  Canonical CAS precondition hash.
  --if-plan-hash TEXT             Deprecated: use --if-hash. (DEPRECATED)
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --save-plan FILE                Save this preview to FILE (outside the dataset); apply it later
                                  with `todoc plan apply --plan-file FILE`.
  --help                          Show this message and exit.
```

### ignore

```text
Usage: todoc ignore [OPTIONS] [COMMAND] [ARGS]...

  Диагностика каскадных правил .todocignore и системных исключений.

Options:
  --root TEXT                     Dataset root (repeatable).
  --output [json|table|markdown]
  --no-input
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --help                          Show this message and exit.

Commands:
  check  Проверить, какие пути исключены каскадом .todocignore или системными правилами.
```

### ignore check

```text
Usage: todoc ignore check [OPTIONS] [PATHS]...

  Проверить, какие пути исключены каскадом .todocignore или системными правилами.

Options:
  --stdin                         Читать пути построчно из stdin.
  --root TEXT
  --output [json|table|markdown]  [default: json]
  --no-input
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --help                          Show this message and exit.
```

### index

```text
Usage: todoc index [OPTIONS] [COMMAND] [ARGS]...

  Index status/rebuild (derived, rebuildable).

Options:
  --root TEXT                     Dataset root (repeatable).
  --output [json|table|markdown]
  --no-input
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --help                          Show this message and exit.

Commands:
  rebuild  Preview or publish a rebuilt index.
  status
```

### index rebuild

```text
Usage: todoc index rebuild [OPTIONS]

  Preview or publish a rebuilt index.

Options:
  --root TEXT
  --force                         Recompute even when the corpus digest is unchanged.
  --output [json|table|markdown]  [default: json]
  --no-input
  --preview
  --apply
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --help                          Show this message and exit.
```

### index status

```text
Usage: todoc index status [OPTIONS]

Options:
  --root TEXT
  --output [json|table|markdown]  [default: json]
  --no-input
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --help                          Show this message and exit.
```

### init

```text
Usage: todoc init [OPTIONS]

  Create portable .todoc/ control files (never scans/moves user data).

Options:
  --root TEXT                     DATA_ROOT to initialize.  [required]
  --dataset-id TEXT               Идентификатор датасета. По умолчанию случаен; явное значение
                                  делает демо-датасет и фикстуры воспроизводимыми.
  --output [json|table|markdown]  [default: json]
  --no-input
  --document-metadata             Install the shared schema for managed documents.
  --preview
  --apply
  --if-hash TEXT                  Canonical CAS precondition hash.
  --if-plan-hash TEXT             Deprecated: use --if-hash. (DEPRECATED)
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --save-plan FILE                Save this preview to FILE (outside the dataset); apply it later
                                  with `todoc plan apply --plan-file FILE`.
  --help                          Show this message and exit.
```

### interop

```text
Usage: todoc interop [OPTIONS] [COMMAND] [ARGS]...

  Экспорт витрин во внешние форматы (DMN 1.3 / ASL / Rasa NLU YML).

Options:
  --root TEXT                     Dataset root (repeatable).
  --output [json|table|markdown]
  --no-input
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --help                          Show this message and exit.

Commands:
  export  Запись-источник → артефакт внешнего формата (derived-артефакт, review-first).
```

### interop export

```text
Usage: todoc interop export [OPTIONS]

  Запись-источник → артефакт внешнего формата (derived-артефакт, review-first).

  Без --write артефакт печатается в stdout; с --write — markdown-документ в exports/ с fm
  derived_from на записи-источники (дрейф ловит `todoc stale`). Перезапись поверх CAS разрешена
  только для derived-целей; записи не трогаются.

Options:
  --root TEXT
  --output [json|table|markdown]  [default: json]
  --no-input
  --kind [dmn|asl|rasa]           [required]
  --id TEXT                       record_id источника (для rasa можно опустить — весь глоссарий).
  --write PATH                    Путь экспорта относительно корня (только exports/…); без него
                                  артефакт печатается в stdout.
  --preview
  --apply
  --if-hash TEXT                  Canonical CAS precondition hash.
  --if-plan-hash TEXT             Deprecated: use --if-hash. (DEPRECATED)
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --save-plan FILE                Save this preview to FILE (outside the dataset); apply it later
                                  with `todoc plan apply --plan-file FILE`.
  --help                          Show this message and exit.
```

### log

```text
Usage: todoc log [OPTIONS]

  List matching history events in reverse journal order.

Options:
  --root TEXT
  --output [json|table|markdown]  [default: json]
  --no-input
  --path TEXT
  --section TEXT                  Только события, пересекающие этот заголовок.
  --change TEXT
  --history-tag, --tag TEXT
  --kind TEXT
  --since TEXT
  --until TEXT
  --limit INTEGER RANGE           [1<=x<=1000]
  --cursor TEXT
  --fields TEXT
  --exclude-fields TEXT
  --view TEXT
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --help                          Show this message and exit.
```

### plan

```text
Usage: todoc plan [OPTIONS] [COMMAND] [ARGS]...

  Plan-first mutations from a saved batch plan (DESIGN-Q02, Stage 17).

Options:
  --root TEXT                     Dataset root (repeatable).
  --output [json|table|markdown]
  --no-input
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --help                          Show this message and exit.

Commands:
  apply      Apply a saved plan: a preview saved with --save-plan, or an SDK batch plan.
  bind       Bind ideas to a plan: covers, derived_from anchors and optional idea status...
  portfolio  Read-only overview of plans and ideas: comparable phases and plan/idea coverage...
```

### plan apply

```text
Usage: todoc plan apply [OPTIONS]

  Apply a saved plan: a preview saved with --save-plan, or an SDK batch plan.

  A saved preview (DESIGN-Q02, option b) replays its command line with ``--apply --if-hash <hash>``:
  exactly the previewed change, or ``write.hash_mismatch`` (exit 5) when the data changed since the
  preview.

Options:
  --root TEXT
  --output [json|table|markdown]  [default: json]
  --no-input
  --plan-file TEXT                Saved preview of a write command (--save-plan) or a todoc.sdk
                                  BatchPlan (BatchPlan.to_dict()).  [required]
  --expected-digest TEXT          CAS digest the plan must match.
  --idempotency-key TEXT          Replay guard: same key re-applies idempotently.
  --project TEXT                  Focus project for this call (overrides TODOC_PROJECT and state).
  --projects TEXT                 Active projects separated by |; the first non-core one is the
                                  focus.
  --all-projects                  Read every project (read-only window).
  --no-core                       Do not join the core project implicitly.
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --help                          Show this message and exit.
```

### plan bind

```text
Usage: todoc plan bind [OPTIONS]

  Bind ideas to a plan: covers, derived_from anchors and optional idea status (preview by default).

Options:
  --root TEXT
  --output [json|table|markdown]  [default: json]
  --no-input
  --plan TEXT                     Plan or roadmap document id.  [required]
  --idea TEXT                     Idea document id (repeatable).  [required]
  --section TEXT                  Anchor this idea section instead of the whole file.
  --set-status TEXT               Also set this status on every idea.
  --preview
  --apply
  --if-hash TEXT                  plan_hash from the preview (required with --apply).
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --save-plan FILE                Save this preview to FILE (outside the dataset); apply it later
                                  with `todoc plan apply --plan-file FILE`.
  --help                          Show this message and exit.
```

### plan portfolio

```text
Usage: todoc plan portfolio [OPTIONS]

  Read-only overview of plans and ideas: comparable phases and plan/idea coverage (BUG-069).

Options:
  --root TEXT
  --output [json|table|markdown]  [default: json]
  --no-input
  --doc-type TEXT                 Document types, separated by | (default: plan|idea|after_plan).
  --phase TEXT                    Keep items in these phases (open|deferred|done|dropped|unknown);
                                  coverage is not filtered.
  --fields TEXT
  --exclude-fields TEXT
  --limit INTEGER RANGE           [default: 200; 1<=x<=1000]
  --cursor TEXT
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --help                          Show this message and exit.
```

### project

```text
Usage: todoc project [OPTIONS] [COMMAND] [ARGS]...

  Проекты датасета (projects/<slug>/) и окно чтения: фокус, активные проекты, core.

Options:
  --root TEXT                     Dataset root (repeatable).
  --output [json|table|markdown]
  --no-input
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --help                          Show this message and exit.

Commands:
  add           Добавить проекты в окно, не меняя фокус (пустой фокус получает первый).
  focus         Сменить фокус (проект записи по умолчанию) и добавить его в окно.
  init          Создать каркас projects/<slug>/ (.config.json, HOME.md, harness/, ideas/,...
  list          Проекты из projects/*: паспорт, маркеры focus/active/core, число документов.
  migrate-flat  Перенести плоский датасет в projects/<into>/ одной транзакцией (preview →...
  remove        Убрать проекты из окна (core защищён; фокус переходит к следующему активному).
  show          Текущее окно чтения: раскладка, фокус, активные проекты и источник (env, state,...
  use           Заменить окно: первый проект — фокус, остальные — активные (core подключается...
```

### project add

```text
Usage: todoc project add [OPTIONS] SLUGS...

  Добавить проекты в окно, не меняя фокус (пустой фокус получает первый).

Options:
  --root TEXT
  --output [json|table|markdown]  [default: json]
  --no-input
  --preview
  --apply
  --if-hash TEXT                  Canonical CAS precondition hash.
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --save-plan FILE                Save this preview to FILE (outside the dataset); apply it later
                                  with `todoc plan apply --plan-file FILE`.
  --help                          Show this message and exit.
```

### project focus

```text
Usage: todoc project focus [OPTIONS] SLUG

  Сменить фокус (проект записи по умолчанию) и добавить его в окно.

Options:
  --root TEXT
  --output [json|table|markdown]  [default: json]
  --no-input
  --preview
  --apply
  --if-hash TEXT                  Canonical CAS precondition hash.
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --save-plan FILE                Save this preview to FILE (outside the dataset); apply it later
                                  with `todoc plan apply --plan-file FILE`.
  --help                          Show this message and exit.
```

### project init

```text
Usage: todoc project init [OPTIONS] SLUG

  Создать каркас projects/<slug>/ (.config.json, HOME.md, harness/, ideas/, plan/, state/, tasks/).

Options:
  --root TEXT
  --output [json|table|markdown]  [default: json]
  --no-input
  --title TEXT                    Title in .config.json and HOME.md (default: the slug).
  --description TEXT
  --preview
  --apply
  --if-hash TEXT                  Canonical CAS precondition hash.
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --save-plan FILE                Save this preview to FILE (outside the dataset); apply it later
                                  with `todoc plan apply --plan-file FILE`.
  --help                          Show this message and exit.
```

### project list

```text
Usage: todoc project list [OPTIONS]

  Проекты из projects/*: паспорт, маркеры focus/active/core, число документов.

Options:
  --root TEXT
  --output [json|table|markdown]
  --no-input
  --fields TEXT
  --exclude-fields TEXT
  --limit INTEGER RANGE           [0<=x<=1000]
  --cursor TEXT
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --help                          Show this message and exit.
```

### project migrate-flat

```text
Usage: todoc project migrate-flat [OPTIONS]

  Перенести плоский датасет в projects/<into>/ одной транзакцией (preview → --apply --if-hash).

Options:
  --root TEXT
  --output [json|table|markdown]  [default: json]
  --no-input
  --into TEXT                     Slug of the project receiving the flat content.  [required]
  --extract-core                  Move shared harness/guides/glossary/constitution (and skills/,
                                  skill/) to projects/core/.
  --preview
  --apply
  --if-hash TEXT                  Canonical CAS precondition hash (required with --apply).
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --save-plan FILE                Save this preview to FILE (outside the dataset); apply it later
                                  with `todoc plan apply --plan-file FILE`.
  --help                          Show this message and exit.
```

### project remove

```text
Usage: todoc project remove [OPTIONS] SLUGS...

  Убрать проекты из окна (core защищён; фокус переходит к следующему активному).

Options:
  --root TEXT
  --output [json|table|markdown]  [default: json]
  --no-input
  --preview
  --apply
  --if-hash TEXT                  Canonical CAS precondition hash.
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --save-plan FILE                Save this preview to FILE (outside the dataset); apply it later
                                  with `todoc plan apply --plan-file FILE`.
  --help                          Show this message and exit.
```

### project show

```text
Usage: todoc project show [OPTIONS]

  Текущее окно чтения: раскладка, фокус, активные проекты и источник (env, state, default).

Options:
  --root TEXT
  --output [json|table|markdown]  [default: json]
  --no-input
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --help                          Show this message and exit.
```

### project use

```text
Usage: todoc project use [OPTIONS] SLUGS...

  Заменить окно: первый проект — фокус, остальные — активные (core подключается сам).

Options:
  --root TEXT
  --output [json|table|markdown]  [default: json]
  --no-input
  --preview
  --apply
  --if-hash TEXT                  Canonical CAS precondition hash.
  --with-related                  Also connect related_projects of the first project.
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --save-plan FILE                Save this preview to FILE (outside the dataset); apply it later
                                  with `todoc plan apply --plan-file FILE`.
  --help                          Show this message and exit.
```

### queues

```text
Usage: todoc queues [OPTIONS] [COMMAND] [ARGS]...

  Очереди работ (work_queue): чтение, превью и применение переходов, история.

Options:
  --root TEXT                     Dataset root (repeatable).
  --output [json|table|markdown]
  --no-input
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --help                          Show this message and exit.

Commands:
  create    Создать очередь из черновика (payload: record_id, title, goal, tree, …).
  edit      Изменить очередь структурированными операциями payload.ops (одна ревизия).
  history   События очереди: переходы (semantic) и прочие записи её файла (sync, move).
  list      Очереди датасета: статус, ревизия, прогресс (без попыток и квитанций).
  next      Готовые к старту этапы в порядке дерева; пустой ответ объясняет причину.
  read      Сводка очереди: статус, прогресс, условия завершения, привязки (без попыток и...
  status    Без --set — только чтение статуса; с --set — превью/применение смены статуса очереди.
  steps     Этапы очереди: чтение, статус, повтор, решения по инцидентам, поздние отчёты.
  types     Пакет типа work_queue в датасете.
  validate  Проверить одну очередь: структура, инварианты, привязки (exit 3 при ошибках).
```

### queues create

```text
Usage: todoc queues create [OPTIONS]

  Создать очередь из черновика (payload: record_id, title, goal, tree, …).

Options:
  --root TEXT
  --output [json|table|markdown]  [default: json]
  --no-input
  --input-file TEXT               JSON request: request_id, actor, expected_revision, payload.
  --preview
  --apply
  --if-hash TEXT                  Canonical CAS precondition hash.
  --if-plan-hash TEXT             Deprecated: use --if-hash. (DEPRECATED)
  --project TEXT                  Focus project for this call (overrides TODOC_PROJECT and state).
  --projects TEXT                 Active projects separated by |; the first non-core one is the
                                  focus.
  --all-projects                  Read every project (read-only window).
  --no-core                       Do not join the core project implicitly.
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --save-plan FILE                Save this preview to FILE (outside the dataset); apply it later
                                  with `todoc plan apply --plan-file FILE`.
  --help                          Show this message and exit.
```

### queues edit

```text
Usage: todoc queues edit [OPTIONS]

  Изменить очередь структурированными операциями payload.ops (одна ревизия).

Options:
  --root TEXT
  --output [json|table|markdown]  [default: json]
  --no-input
  --id TEXT                       [required]
  --input-file TEXT               JSON request: request_id, actor, expected_revision, payload.
  --preview
  --apply
  --if-hash TEXT                  Canonical CAS precondition hash.
  --if-plan-hash TEXT             Deprecated: use --if-hash. (DEPRECATED)
  --project TEXT                  Focus project for this call (overrides TODOC_PROJECT and state).
  --projects TEXT                 Active projects separated by |; the first non-core one is the
                                  focus.
  --all-projects                  Read every project (read-only window).
  --no-core                       Do not join the core project implicitly.
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --save-plan FILE                Save this preview to FILE (outside the dataset); apply it later
                                  with `todoc plan apply --plan-file FILE`.
  --help                          Show this message and exit.
```

### queues history

```text
Usage: todoc queues history [OPTIONS]

  События очереди: переходы (semantic) и прочие записи её файла (sync, move).

Options:
  --root TEXT
  --output [json|table|markdown]  [default: json]
  --no-input
  --id TEXT                       [required]
  --step TEXT                     Only events of this step (node id).
  --limit INTEGER RANGE           [0<=x<=1000]
  --cursor TEXT
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --help                          Show this message and exit.
```

### queues list

```text
Usage: todoc queues list [OPTIONS]

  Очереди датасета: статус, ревизия, прогресс (без попыток и квитанций).

Options:
  --root TEXT
  --output [json|table|markdown]  [default: json]
  --no-input
  --status TEXT                   Queue status: open|in_progress|paused|done|cancelled.
  --actor TEXT                    Actor id that created the queue or ran an attempt.
  --within TEXT                   Folder relative to DATA_ROOT.
  --fields TEXT
  --exclude-fields TEXT
  --limit INTEGER RANGE           [0<=x<=1000]
  --cursor TEXT
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --help                          Show this message and exit.
```

### queues next

```text
Usage: todoc queues next [OPTIONS]

  Готовые к старту этапы в порядке дерева; пустой ответ объясняет причину.

Options:
  --root TEXT
  --output [json|table|markdown]  [default: json]
  --no-input
  --id TEXT                       [required]
  --limit INTEGER RANGE           [0<=x<=1000]
  --cursor TEXT
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --help                          Show this message and exit.
```

### queues read

```text
Usage: todoc queues read [OPTIONS]

  Сводка очереди: статус, прогресс, условия завершения, привязки (без попыток и квитанций).

Options:
  --root TEXT
  --output [json|table|markdown]  [default: json]
  --no-input
  --id TEXT                       [required]
  --fields TEXT                   Extra: tree, on_error, based_on, conforms_to, incidents, receipts,
                                  steps.
  --exclude-fields TEXT
  --budget INTEGER RANGE          Max newest items of incidents/receipts/steps.  [1<=x<=10000]
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --help                          Show this message and exit.
```

### queues status

```text
Usage: todoc queues status [OPTIONS]

  Без --set — только чтение статуса; с --set — превью/применение смены статуса очереди.

Options:
  --root TEXT
  --output [json|table|markdown]  [default: json]
  --no-input
  --id TEXT                       [required]
  --set [paused|in_progress|done|cancelled]
                                  Change the queue status (needs --input-file).
  --input-file TEXT               JSON request: request_id, actor, expected_revision, payload.
  --preview
  --apply
  --if-hash TEXT                  Canonical CAS precondition hash.
  --if-plan-hash TEXT             Deprecated: use --if-hash. (DEPRECATED)
  --project TEXT                  Focus project for this call (overrides TODOC_PROJECT and state).
  --projects TEXT                 Active projects separated by |; the first non-core one is the
                                  focus.
  --all-projects                  Read every project (read-only window).
  --no-core                       Do not join the core project implicitly.
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --save-plan FILE                Save this preview to FILE (outside the dataset); apply it later
                                  with `todoc plan apply --plan-file FILE`.
  --help                          Show this message and exit.
```

### queues steps

```text
Usage: todoc queues steps [OPTIONS] [COMMAND] [ARGS]...

  Этапы очереди: чтение, статус, повтор, решения по инцидентам, поздние отчёты.

Options:
  --root TEXT                     Dataset root (repeatable).
  --output [json|table|markdown]
  --no-input
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --help                          Show this message and exit.

Commands:
  decide  Решение по инциденту этапа: route | retry | stop (payload: incident_id, decision,...
  list    Этапы очереди: статус, активация, готовность, actor последней попытки.
  read    Этап: определение, вычисленный статус, блокеры, последняя попытка, инциденты.
  report  Отчёт факта по попытке, начатой до паузы/отмены (payload: attempt_id, observed_at,...
  retry   Повторить failed/cancelled этап (payload: expected_status, reason, effect_resolution).
  status  Без --set — чтение этапа; с --set — старт, ожидание, завершение, ошибка или отмена...
```

### queues steps decide

```text
Usage: todoc queues steps decide [OPTIONS]

  Решение по инциденту этапа: route | retry | stop (payload: incident_id, decision, reason).

Options:
  --root TEXT
  --output [json|table|markdown]  [default: json]
  --no-input
  --queue TEXT                    [required]
  --id TEXT                       [required]
  --input-file TEXT               JSON request: request_id, actor, expected_revision, payload.
  --preview
  --apply
  --if-hash TEXT                  Canonical CAS precondition hash.
  --if-plan-hash TEXT             Deprecated: use --if-hash. (DEPRECATED)
  --project TEXT                  Focus project for this call (overrides TODOC_PROJECT and state).
  --projects TEXT                 Active projects separated by |; the first non-core one is the
                                  focus.
  --all-projects                  Read every project (read-only window).
  --no-core                       Do not join the core project implicitly.
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --save-plan FILE                Save this preview to FILE (outside the dataset); apply it later
                                  with `todoc plan apply --plan-file FILE`.
  --help                          Show this message and exit.
```

### queues steps list

```text
Usage: todoc queues steps list [OPTIONS]

  Этапы очереди: статус, активация, готовность, actor последней попытки.

Options:
  --root TEXT
  --output [json|table|markdown]  [default: json]
  --no-input
  --queue TEXT                    [required]
  --status TEXT                   Effective step status.
  --actor TEXT                    Actor id of the last attempt.
  --fields TEXT
  --exclude-fields TEXT
  --limit INTEGER RANGE           [0<=x<=1000]
  --cursor TEXT
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --help                          Show this message and exit.
```

### queues steps read

```text
Usage: todoc queues steps read [OPTIONS]

  Этап: определение, вычисленный статус, блокеры, последняя попытка, инциденты.

Options:
  --root TEXT
  --output [json|table|markdown]  [default: json]
  --no-input
  --queue TEXT                    [required]
  --id TEXT                       [required]
  --fields TEXT                   Add 'attempts' for the full attempt history of this step.
  --exclude-fields TEXT
  --budget INTEGER RANGE          Max newest attempts.  [1<=x<=10000]
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --help                          Show this message and exit.
```

### queues steps report

```text
Usage: todoc queues steps report [OPTIONS]

  Отчёт факта по попытке, начатой до паузы/отмены (payload: attempt_id, observed_at, result|error).

Options:
  --root TEXT
  --output [json|table|markdown]  [default: json]
  --no-input
  --queue TEXT                    [required]
  --id TEXT                       [required]
  --input-file TEXT               JSON request: request_id, actor, expected_revision, payload.
  --preview
  --apply
  --if-hash TEXT                  Canonical CAS precondition hash.
  --if-plan-hash TEXT             Deprecated: use --if-hash. (DEPRECATED)
  --project TEXT                  Focus project for this call (overrides TODOC_PROJECT and state).
  --projects TEXT                 Active projects separated by |; the first non-core one is the
                                  focus.
  --all-projects                  Read every project (read-only window).
  --no-core                       Do not join the core project implicitly.
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --save-plan FILE                Save this preview to FILE (outside the dataset); apply it later
                                  with `todoc plan apply --plan-file FILE`.
  --help                          Show this message and exit.
```

### queues steps retry

```text
Usage: todoc queues steps retry [OPTIONS]

  Повторить failed/cancelled этап (payload: expected_status, reason, effect_resolution).

Options:
  --root TEXT
  --output [json|table|markdown]  [default: json]
  --no-input
  --queue TEXT                    [required]
  --id TEXT                       [required]
  --input-file TEXT               JSON request: request_id, actor, expected_revision, payload.
  --preview
  --apply
  --if-hash TEXT                  Canonical CAS precondition hash.
  --if-plan-hash TEXT             Deprecated: use --if-hash. (DEPRECATED)
  --project TEXT                  Focus project for this call (overrides TODOC_PROJECT and state).
  --projects TEXT                 Active projects separated by |; the first non-core one is the
                                  focus.
  --all-projects                  Read every project (read-only window).
  --no-core                       Do not join the core project implicitly.
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --save-plan FILE                Save this preview to FILE (outside the dataset); apply it later
                                  with `todoc plan apply --plan-file FILE`.
  --help                          Show this message and exit.
```

### queues steps status

```text
Usage: todoc queues steps status [OPTIONS]

  Без --set — чтение этапа; с --set — старт, ожидание, завершение, ошибка или отмена этапа.

Options:
  --root TEXT
  --output [json|table|markdown]  [default: json]
  --no-input
  --queue TEXT                    [required]
  --id TEXT                       [required]
  --set [in_progress|waiting|blocked|done|failed|cancelled]
                                  Change the step status (needs --input-file).
  --input-file TEXT               JSON request: request_id, actor, expected_revision, payload.
  --preview
  --apply
  --if-hash TEXT                  Canonical CAS precondition hash.
  --if-plan-hash TEXT             Deprecated: use --if-hash. (DEPRECATED)
  --project TEXT                  Focus project for this call (overrides TODOC_PROJECT and state).
  --projects TEXT                 Active projects separated by |; the first non-core one is the
                                  focus.
  --all-projects                  Read every project (read-only window).
  --no-core                       Do not join the core project implicitly.
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --save-plan FILE                Save this preview to FILE (outside the dataset); apply it later
                                  with `todoc plan apply --plan-file FILE`.
  --help                          Show this message and exit.
```

### queues types

```text
Usage: todoc queues types [OPTIONS] [COMMAND] [ARGS]...

  Пакет типа work_queue в датасете.

Options:
  --root TEXT                     Dataset root (repeatable).
  --output [json|table|markdown]
  --no-input
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --help                          Show this message and exit.

Commands:
  install  Установить пакет типа work_queue (только отсутствующий; изменённый — конфликт).
```

### queues types install

```text
Usage: todoc queues types install [OPTIONS]

  Установить пакет типа work_queue (только отсутствующий; изменённый — конфликт).

Options:
  --root TEXT
  --output [json|table|markdown]  [default: json]
  --no-input
  --preview
  --apply
  --if-hash TEXT                  Canonical CAS precondition hash.
  --if-plan-hash TEXT             Deprecated: use --if-hash. (DEPRECATED)
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --save-plan FILE                Save this preview to FILE (outside the dataset); apply it later
                                  with `todoc plan apply --plan-file FILE`.
  --help                          Show this message and exit.
```

### queues validate

```text
Usage: todoc queues validate [OPTIONS]

  Проверить одну очередь: структура, инварианты, привязки (exit 3 при ошибках).

Options:
  --root TEXT
  --output [json|table|markdown]  [default: json]
  --no-input
  --id TEXT                       [required]
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --help                          Show this message and exit.
```

### records

```text
Usage: todoc records [OPTIONS] [COMMAND] [ARGS]...

  Typed records operations.

Options:
  --root TEXT                     Dataset root (repeatable).
  --output [json|table|markdown]
  --no-input
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --help                          Show this message and exit.

Commands:
  aggregate      Sum a numeric field with units and source records for each group.
  create         Create-only new JSON record (preview default).
  edit           Preview or apply a structured patch to a typed record.
  list           List records with optional filters.
  query          Run a saved QuerySpec and optional metadata conditions.
  read           Read one record and its source references.
  status         Чтение/смена статуса JSON-записи: меняется ТОЛЬКО поле `status`.
  undo-relation  Точечный откат ребра из ревизий журнала (preview по умолчанию).
```

### records aggregate

```text
Usage: todoc records aggregate [OPTIONS]

  Sum a numeric field with units and source records for each group.

Options:
  --root TEXT
  --output [json|table|markdown]  [default: json]
  --no-input
  --metric TEXT                   [required]
  --group-by TEXT
  --entity-type TEXT              Entity type to aggregate.
  --type TEXT                     Deprecated: use --entity-type. (DEPRECATED)
  --scope [active|archive|all]    Archive visibility scope.  [default: active]
  --view TEXT
  --fields TEXT
  --exclude-fields TEXT
  --limit INTEGER RANGE           [default: 50; 1<=x<=1000]
  --cursor TEXT
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --help                          Show this message and exit.
```

### records create

```text
Usage: todoc records create [OPTIONS]

  Create-only new JSON record (preview default).

Options:
  --root TEXT
  --output [json|table|markdown]  [default: json]
  --no-input
  --entity-type TEXT              Entity type of the new record.
  --type TEXT                     Deprecated: use --entity-type. (DEPRECATED)
  --input-file TEXT               [required]
  --path TEXT                     Explicit .json path relative to DATA_ROOT (e.g. a plan folder);
                                  default — the type's path_template.
  --preview
  --apply
  --if-hash TEXT                  Canonical CAS precondition hash.
  --if-plan-hash TEXT             Deprecated: use --if-hash. (DEPRECATED)
  --project TEXT                  Focus project for this call (overrides TODOC_PROJECT and state).
  --projects TEXT                 Active projects separated by |; the first non-core one is the
                                  focus.
  --all-projects                  Read every project (read-only window).
  --no-core                       Do not join the core project implicitly.
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --save-plan FILE                Save this preview to FILE (outside the dataset); apply it later
                                  with `todoc plan apply --plan-file FILE`.
  --help                          Show this message and exit.
```

### records edit

```text
Usage: todoc records edit [OPTIONS]

  Preview or apply a structured patch to a typed record.

Options:
  --root TEXT
  --output [json|table|markdown]
  --id TEXT                       [required]
  --patch-file TEXT               [required]
  --if-hash TEXT
  --preview
  --apply
  --project TEXT                  Focus project for this call (overrides TODOC_PROJECT and state).
  --projects TEXT                 Active projects separated by |; the first non-core one is the
                                  focus.
  --all-projects                  Read every project (read-only window).
  --no-core                       Do not join the core project implicitly.
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --save-plan FILE                Save this preview to FILE (outside the dataset); apply it later
                                  with `todoc plan apply --plan-file FILE`.
  --help                          Show this message and exit.
```

### records list

```text
Usage: todoc records list [OPTIONS]

  List records with optional filters.

Options:
  --root TEXT
  --output [json|table|markdown]  [default: json]
  --no-input
  --entity-type TEXT
  --type TEXT                     Deprecated: use --entity-type. (DEPRECATED)
  --scope [active|archive|all]    Archive visibility scope.  [default: active]
  --since TEXT
  --until TEXT
  --relation TEXT
  --within TEXT                   Only records under these folders, separated by |.
  --limit INTEGER RANGE           [1<=x<=1000]
  --attribute <TEXT TEXT>...
  --filter-file FILE
  --tag-in TEXT                   Match at least one tag, separated by |.
  --tag-all TEXT                  Match every tag, separated by |.
  --view TEXT
  --fields TEXT
  --exclude-fields TEXT
  --cursor TEXT
  --include-disabled              Also show disabled items, marked disabled: true with disabled_by.
  --disabled-only                 Only disabled items (mute !, folder enabled: false, skill-manager
                                  profile, toggle field).
  --project TEXT                  Focus project for this call (overrides TODOC_PROJECT and state).
  --projects TEXT                 Active projects separated by |; the first non-core one is the
                                  focus.
  --all-projects                  Read every project (read-only window).
  --no-core                       Do not join the core project implicitly.
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --help                          Show this message and exit.
```

### records query

```text
Usage: todoc records query [OPTIONS]

  Run a saved QuerySpec and optional metadata conditions.

Options:
  --root TEXT
  --output [json|table|markdown]  [default: json]
  --no-input
  --query-file TEXT
  --scope [active|archive|all]    Archive visibility scope (overrides QuerySpec scope; default:
                                  active).
  --as-of TEXT                    Только записи, бывшие правдой на этот момент.
  --within TEXT                   Only records under these folders, separated by |.
  --attribute <TEXT TEXT>...
  --filter-file FILE
  --tag-in TEXT                   Match at least one tag, separated by |.
  --tag-all TEXT                  Match every tag, separated by |.
  --view TEXT
  --fields TEXT
  --exclude-fields TEXT
  --cursor TEXT
  --include-disabled              Also show disabled items, marked disabled: true with disabled_by.
  --disabled-only                 Only disabled items (mute !, folder enabled: false, skill-manager
                                  profile, toggle field).
  --project TEXT                  Focus project for this call (overrides TODOC_PROJECT and state).
  --projects TEXT                 Active projects separated by |; the first non-core one is the
                                  focus.
  --all-projects                  Read every project (read-only window).
  --no-core                       Do not join the core project implicitly.
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --help                          Show this message and exit.
```

### records read

```text
Usage: todoc records read [OPTIONS]

  Read one record and its source references.

Options:
  --root TEXT
  --output [json|table|markdown]  [default: json]
  --no-input
  --id TEXT                       [required]
  --view TEXT
  --record-view TEXT
  --project TEXT                  Focus project for this call (overrides TODOC_PROJECT and state).
  --projects TEXT                 Active projects separated by |; the first non-core one is the
                                  focus.
  --all-projects                  Read every project (read-only window).
  --no-core                       Do not join the core project implicitly.
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --help                          Show this message and exit.
```

### records status

```text
Usage: todoc records status [OPTIONS]

  Чтение/смена статуса JSON-записи: меняется ТОЛЬКО поле `status`.

  План «скилы-взаимодействия» З2: записи иначе create-only; набор — enum статуса из схемы
  entity_type (до записи — records.status_not_allowed, файл не трогается); атомарная запись поверх
  CAS-хэша, history-ревизия. `--basis` (DESIGN-Q01) пишет `status_basis`; смена статуса без него
  убирает прежнее основание; терминальный статус без основания — предупреждение
  `status.basis_missing`, не отказ.

Options:
  --root TEXT
  --output [json|table|markdown]  [default: json]
  --no-input
  --id TEXT                       [required]
  --set TEXT                      Новое значение статуса (без --set — чтение).
  --basis TEXT                    Основание смены статуса: фраза пользователя или ссылка на решение
                                  (поле status_basis).
  --preview
  --apply
  --if-hash TEXT                  Canonical CAS precondition hash.
  --if-plan-hash TEXT             Deprecated: use --if-hash. (DEPRECATED)
  --project TEXT                  Focus project for this call (overrides TODOC_PROJECT and state).
  --projects TEXT                 Active projects separated by |; the first non-core one is the
                                  focus.
  --all-projects                  Read every project (read-only window).
  --no-core                       Do not join the core project implicitly.
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --save-plan FILE                Save this preview to FILE (outside the dataset); apply it later
                                  with `todoc plan apply --plan-file FILE`.
  --help                          Show this message and exit.
```

### records undo-relation

```text
Usage: todoc records undo-relation [OPTIONS]

  Точечный откат ребра из ревизий журнала (preview по умолчанию).

Options:
  --root TEXT
  --output [json|table|markdown]  [default: json]
  --no-input
  --id TEXT                       [required]
  --pointer TEXT                  Путь ребра: /relations/N  [required]
  --preview
  --apply
  --if-hash TEXT                  Canonic CAS precondition hash (plan).
  --if-plan-hash TEXT             Deprecated: use --if-hash. (DEPRECATED)
  --expected-hash TEXT            Deprecated: use --if-hash. (DEPRECATED)
  --project TEXT                  Focus project for this call (overrides TODOC_PROJECT and state).
  --projects TEXT                 Active projects separated by |; the first non-core one is the
                                  focus.
  --all-projects                  Read every project (read-only window).
  --no-core                       Do not join the core project implicitly.
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --save-plan FILE                Save this preview to FILE (outside the dataset); apply it later
                                  with `todoc plan apply --plan-file FILE`.
  --help                          Show this message and exit.
```

### relations

```text
Usage: todoc relations [OPTIONS] [COMMAND] [ARGS]...

  Typed relations.

Options:
  --root TEXT                     Dataset root (repeatable).
  --output [json|table|markdown]
  --no-input
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --help                          Show this message and exit.

Commands:
  graph   Browse directed typed relations and source mentions.
  search  Набор документов или записей и всё, что с ними связано (связи, упоминания, related,...
  tree    Return a page of relation traversal with ancestor context.
```

### relations graph

```text
Usage: todoc relations graph [OPTIONS]

  Browse directed typed relations and source mentions.

Options:
  --root TEXT
  --output [json|table|markdown]  [default: json]
  --no-input
  --from TEXT                     [required]
  --entity-type TEXT
  --type TEXT                     Deprecated: use --entity-type. (DEPRECATED)
  --depth INTEGER RANGE           [0<=x<=100]
  --limit INTEGER RANGE           [1<=x<=1000]
  --cursor TEXT
  --view TEXT
  --fields TEXT
  --exclude-fields TEXT
  --project TEXT                  Focus project for this call (overrides TODOC_PROJECT and state).
  --projects TEXT                 Active projects separated by |; the first non-core one is the
                                  focus.
  --all-projects                  Read every project (read-only window).
  --no-core                       Do not join the core project implicitly.
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --help                          Show this message and exit.
```

### relations search

```text
Usage: todoc relations search [OPTIONS]

  Набор документов или записей и всё, что с ними связано (связи, упоминания, related, covers).

Options:
  --root TEXT
  --output [json|table|markdown]  [default: json]
  --no-input
  --from TEXT                     Набор по doc_id, пути или record_id; несколько через |.
  --doc-type TEXT                 Набор: тип документа; через |.
  --entity-type TEXT              Набор: тип записи; вместе с --doc-type — объединение.
  --status TEXT                   Набор: статус документа или записи; через |.
  --tag-in TEXT                   Набор: хотя бы один тег; через |.
  --within TEXT                   Набор: только из этих папок; через |.
  --query TEXT                    Набор: все слова есть в заголовке, пути или тегах.
  --relation-type TEXT            Типы связей (mention, related, covers и типы датасета); через |.
                                  Не указано — все.
  --related-type TEXT             Тип связанной сущности (тип документа или записи); через |. Не
                                  указано — все.
  --detail [minimal|brief|full]   [default: brief]
  --depth INTEGER RANGE           [default: 1; 0<=x<=100]
  --view [graph|tree]             [default: graph]
  --limit INTEGER RANGE           Вершин набора на страницу.  [default: 20; 1<=x<=200]
  --cursor TEXT
  --scope [active|archive|all]    Архив: active (по умолчанию), archive, all.
  --project TEXT                  Focus project for this call (overrides TODOC_PROJECT and state).
  --projects TEXT                 Active projects separated by |; the first non-core one is the
                                  focus.
  --all-projects                  Read every project (read-only window).
  --no-core                       Do not join the core project implicitly.
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --help                          Show this message and exit.
```

### relations tree

```text
Usage: todoc relations tree [OPTIONS]

  Return a page of relation traversal with ancestor context.

Options:
  --root TEXT
  --output [json|table|markdown]  [default: json]
  --no-input
  --from TEXT                     [required]
  --entity-type TEXT
  --type TEXT                     Deprecated: use --entity-type. (DEPRECATED)
  --depth INTEGER RANGE           [default: 1; 0<=x<=100]
  --limit INTEGER RANGE           [default: 100; 1<=x<=1000]
  --cursor TEXT
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --help                          Show this message and exit.
```

### revert

```text
Usage: todoc revert [OPTIONS] [REV]

  Откат файла к ревизии. Без --apply — только план (review-first).

Options:
  --root TEXT
  --output [json|table|markdown]  [default: json]
  --no-input
  --path TEXT
  --change TEXT
  --if-hash TEXT                  Canonic CAS precondition hash.
  --if-plan-hash TEXT             Deprecated: use --if-hash. (DEPRECATED)
  --preview
  --apply
  --expected-hash TEXT            Deprecated: use --if-hash. (DEPRECATED)
  --project TEXT                  Focus project for this call (overrides TODOC_PROJECT and state).
  --projects TEXT                 Active projects separated by |; the first non-core one is the
                                  focus.
  --all-projects                  Read every project (read-only window).
  --no-core                       Do not join the core project implicitly.
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --help                          Show this message and exit.
```

### scan

```text
Usage: todoc scan [OPTIONS]

  Deterministic traversal without writing indexes.

Options:
  --root TEXT
  --output [json|table|markdown]  [default: json]
  --no-input
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --help                          Show this message and exit.
```

### show

```text
Usage: todoc show [OPTIONS] [REV]

  Содержимое файла на ревизии (или текущее, если rev не задан).

Options:
  --root TEXT
  --output [json|table|markdown]  [default: json]
  --no-input
  --path TEXT                     [required]
  --budget INTEGER RANGE          [x>=1]
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --help                          Show this message and exit.
```

### skills

```text
Usage: todoc skills [OPTIONS] [COMMAND] [ARGS]...

  Skills vault (open Agent Skills standard): tree/read/attach/import.

Options:
  --root TEXT                     Dataset root (repeatable).
  --output [json|table|markdown]
  --no-input
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --help                          Show this message and exit.

Commands:
  attach  Диспетчер-скил todoc → одна точка входа для любого агента.
  import  Офлайн-импорт чужих скилов: папки со SKILL.md, обвязка пакетов не переносится.
  read    Read one bounded skill source and its metadata.
  tree    Оглавление хранилища скилов на лету (live-scan, без индекса — P1).
```

### skills attach

```text
Usage: todoc skills attach [OPTIONS]

  Диспетчер-скил todoc → одна точка входа для любого агента.

  Копирует пакетную папку `todoc/` в платформенный каталог скилов, подставляя DATA_ROOT вместо
  {ROOT}. Витрина скилов в платформу НЕ монтируется — L1-контекст несёт ровно один скил (~100
  токенов) при vault любого размера.

Options:
  --to TEXT                       Каталог скилов платформы (.claude/skills/, .agents/skills/,
                                  .cursor/skills/, ...).  [required]
  --root TEXT                     DATA_ROOT, вшиваемый в тело диспетчера ({ROOT}).
  --force                         Перезаписать существующий скил todoc.
  --output [json|table|markdown]  [default: json]
  --no-input
  --preview
  --apply
  --if-hash TEXT                  Canonical CAS precondition hash.
  --if-plan-hash TEXT             Deprecated: use --if-hash. (DEPRECATED)
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --save-plan FILE                Save this preview to FILE (outside the dataset); apply it later
                                  with `todoc plan apply --plan-file FILE`.
  --help                          Show this message and exit.
```

### skills import

```text
Usage: todoc skills import [OPTIONS]

  Офлайн-импорт чужих скилов: папки со SKILL.md, обвязка пакетов не переносится.

Options:
  --root TEXT
  --src TEXT                      Локальная папка-скил или репо-пакет (**/SKILL.md).  [required]
  --skill TEXT                    Копировать один скил (по имени папки).
  --into TEXT                     Раздел vault, куда класть (напр. coding/review).  [required]
  --vault TEXT                    [default: skills]
  --dry-run, --preview            Показать план без записи.
  --adopt                         Источник уже в vault: валидировать и отчитаться без копии.
  --output [json|table|markdown]  [default: json]
  --no-input
  --apply
  --if-hash TEXT                  Canonical CAS precondition hash.
  --if-plan-hash TEXT             Deprecated: use --if-hash. (DEPRECATED)
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --save-plan FILE                Save this preview to FILE (outside the dataset); apply it later
                                  with `todoc plan apply --plan-file FILE`.
  --help                          Show this message and exit.
```

### skills read

```text
Usage: todoc skills read [OPTIONS]

  Read one bounded skill source and its metadata.

Options:
  --root TEXT
  --vault TEXT                    [default: skills]
  --path TEXT                     Skill folder or relative path to SKILL.md.
  --line-range TEXT               Inclusive line range A-B.
  --budget INTEGER RANGE          Maximum Unicode characters of skill content.  [default: 4000;
                                  x>=1]
  --mode [auto|compact|guided]    guided appends references/worked-example.md; auto|compact read
                                  SKILL.md only (default: state agent.guidance_mode, else auto).
  --output [json|table|markdown]
  --no-input
  --project TEXT                  Focus project for this call (overrides TODOC_PROJECT and state).
  --projects TEXT                 Active projects separated by |; the first non-core one is the
                                  focus.
  --all-projects                  Read every project (read-only window).
  --no-core                       Do not join the core project implicitly.
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --help                          Show this message and exit.
```

### skills tree

```text
Usage: todoc skills tree [OPTIONS]

  Оглавление хранилища скилов на лету (live-scan, без индекса — P1).

Options:
  --root TEXT
  --vault TEXT                    Vault dir relative to DATA_ROOT.  [default: skills]
  --within TEXT                   Срез раздела: префикс пути секции (напр. coding/git).
  --query TEXT                    Lowercase-подстрока по name+description+пути (кириллица работает).
  --all                           Показать мьютнутые (!-папки) с пометкой [!].
  --limit INTEGER RANGE           Bounded output (P7).  [default: 100; 1<=x<=1000]
  --max-depth, --depth INTEGER RANGE
                                  Глубина печатаемого дерева.  [default: 6; x>=0]
  --view TEXT                     [default: tree]
  --fields TEXT
  --exclude-fields TEXT
  --cursor TEXT
  --output [json|table|markdown]  [default: json]
  --no-input
  --project TEXT                  Focus project for this call (overrides TODOC_PROJECT and state).
  --projects TEXT                 Active projects separated by |; the first non-core one is the
                                  focus.
  --all-projects                  Read every project (read-only window).
  --no-core                       Do not join the core project implicitly.
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --help                          Show this message and exit.
```

### stale

```text
Usage: todoc stale [OPTIONS]

  Report documents whose dependencies drifted, acknowledge a drift, or re-anchor (BUG-011).

Options:
  --root TEXT
  --output [json|table|markdown]  [default: json]
  --no-input
  --path TEXT                     Only this owner document/record (with --git-range: or folder).
  --severity TEXT                 Filter diagnostics by severity.
  --ack TEXT                      Acknowledge staleness of this owner.
  --reason TEXT                   Why the drift is not relevant (required with --ack).
  --preview
  --apply                         Write the acknowledgement (default: preview).
  --if-hash TEXT                  Canonic CAS precondition hash.
  --expected-hash TEXT            Deprecated: use --if-hash. (DEPRECATED)
  --anchor TEXT                   Print the current anchor of path[#/pointer|#section:H] (read-only,
                                  repeatable).
  --section TEXT                  Section heading for a single --anchor target.
  --reanchor TEXT                 Rewrite drifted anchors of this markdown owner to current hashes
                                  (preview by default).
  --only TEXT                     With --reanchor: only dependencies on this path.
  --git-range TEXT                BASE..HEAD: markdown documents that mention files changed in the
                                  range but were not changed themselves (read-only).
  --project TEXT                  Focus project for this call (overrides TODOC_PROJECT and state).
  --projects TEXT                 Active projects separated by |; the first non-core one is the
                                  focus.
  --all-projects                  Read every project (read-only window).
  --no-core                       Do not join the core project implicitly.
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --help                          Show this message and exit.
```

### state

```text
Usage: todoc state [OPTIONS] [COMMAND] [ARGS]...

  Агентский стейт сессии (v1): state.json вне данных, XDG_STATE_HOME.

Options:
  --root TEXT                     Dataset root (repeatable).
  --output [json|table|markdown]
  --no-input
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --help                          Show this message and exit.

Commands:
  get    Прочитать переменную стейта (value: null — не установлена).
  list   List dataset-scoped session variables.
  set    Показать или применить изменение переменной стейта.
  unset  Показать или применить удаление переменной стейта.
```

### state get

```text
Usage: todoc state get [OPTIONS] KEY

  Прочитать переменную стейта (value: null — не установлена).

Options:
  --root TEXT
  --output [json|table|markdown]  [default: json]
  --no-input
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --help                          Show this message and exit.
```

### state list

```text
Usage: todoc state list [OPTIONS]

  List dataset-scoped session variables.

Options:
  --root TEXT
  --output [json|table|markdown]
  --no-input
  --prefix TEXT
  --fields TEXT
  --exclude-fields TEXT
  --limit INTEGER RANGE           [1<=x<=1000]
  --cursor TEXT
  --view TEXT
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --help                          Show this message and exit.
```

### state set

```text
Usage: todoc state set [OPTIONS] KEY VALUE

  Показать или применить изменение переменной стейта.

Options:
  --root TEXT
  --output [json|table|markdown]  [default: json]
  --no-input
  --preview
  --apply
  --if-hash TEXT                  Canonical CAS precondition hash.
  --if-plan-hash TEXT             Deprecated: use --if-hash. (DEPRECATED)
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --save-plan FILE                Save this preview to FILE (outside the dataset); apply it later
                                  with `todoc plan apply --plan-file FILE`.
  --help                          Show this message and exit.
```

### state unset

```text
Usage: todoc state unset [OPTIONS] KEY

  Показать или применить удаление переменной стейта.

Options:
  --root TEXT
  --output [json|table|markdown]  [default: json]
  --no-input
  --preview
  --apply
  --if-hash TEXT                  Canonical CAS precondition hash.
  --if-plan-hash TEXT             Deprecated: use --if-hash. (DEPRECATED)
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --save-plan FILE                Save this preview to FILE (outside the dataset); apply it later
                                  with `todoc plan apply --plan-file FILE`.
  --help                          Show this message and exit.
```

### status

```text
Usage: todoc status [OPTIONS]

  Quick state snapshot (distinct from doctor).

Options:
  --root TEXT
  --output [json|table|markdown]  [default: json]
  --no-input
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --help                          Show this message and exit.
```

### sync

```text
Usage: todoc sync [OPTIONS] [PATHS]...

  Finalize direct file edits: bump updated, record history, refresh index, and validate.

Options:
  --root TEXT                     Dataset root directory.
  --output [json|table|markdown]  [default: json]
  --out TEXT                      Write envelope inside DATA_ROOT.
  --no-input
  --dirty                         Synchronize all locally modified/created/deleted data files.
  --if-hash TEXT                  Optimistic precondition hash before direct edit.
  --allow-derived                 Allow syncing generated views despite derived_from.
  --no-history                    Skip writing local history snapshot/journal event.
  --preview
  --apply
  --project TEXT                  Focus project for this call (overrides TODOC_PROJECT and state).
  --projects TEXT                 Active projects separated by |; the first non-core one is the
                                  focus.
  --all-projects                  Read every project (read-only window).
  --no-core                       Do not join the core project implicitly.
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --save-plan FILE                Save this preview to FILE (outside the dataset); apply it later
                                  with `todoc plan apply --plan-file FILE`.
  --help                          Show this message and exit.
```

### tag

```text
Usage: todoc tag [OPTIONS] NAME

  Метка на ревизии: привязка истории к релизу.

Options:
  --root TEXT
  --output [json|table|markdown]  [default: json]
  --no-input
  --rev TEXT                      По умолчанию — последнее событие журнала.
  --message TEXT
  --preview
  --apply
  --if-hash TEXT                  Canonical CAS precondition hash.
  --if-plan-hash TEXT             Deprecated: use --if-hash. (DEPRECATED)
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --save-plan FILE                Save this preview to FILE (outside the dataset); apply it later
                                  with `todoc plan apply --plan-file FILE`.
  --help                          Show this message and exit.
```

### tags

```text
Usage: todoc tags [OPTIONS] [COMMAND] [ARGS]...

  Tag catalog and tag writes for documents, records and folders (BUG-056).

Options:
  --root TEXT                     Dataset root (repeatable).
  --output [json|table|markdown]
  --no-input
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --help                          Show this message and exit.

Commands:
  list  Tag catalog: each tag with counts of documents, records, folders and JSON mirrors...
  set   Set, add or remove tags of a document, record or folder (preview by default).
```

### tags list

```text
Usage: todoc tags list [OPTIONS]

  Tag catalog: each tag with counts of documents, records, folders and JSON mirrors (read-only).

Options:
  --root TEXT
  --output [json|table|markdown]  [default: json]
  --no-input
  --kind TEXT                     Entity kinds, separated by | (document|record|folder).
  --within TEXT                   Only entities under this path.
  --match TEXT                    Keep tags containing this substring (case-insensitive).
  --sort [count|tag]              [default: count]
  --limit INTEGER RANGE           [default: 200; 1<=x<=1000]
  --cursor TEXT
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --help                          Show this message and exit.
```

### tags set

```text
Usage: todoc tags set [OPTIONS]

  Set, add or remove tags of a document, record or folder (preview by default).

Options:
  --root TEXT
  --output [json|table|markdown]  [default: json]
  --no-input
  --id TEXT                       doc:<id or path> | <record_id> | folder:<path>.  [required]
  --tags TEXT                     Tags, separated by |.
  --mode [replace|add|remove]     [default: replace]
  --preview                       Show the change without writing (default).
  --apply
  --if-hash TEXT                  Canonical CAS precondition hash from the preview.
  --project TEXT                  Focus project for this call (overrides TODOC_PROJECT and state).
  --projects TEXT                 Active projects separated by |; the first non-core one is the
                                  focus.
  --all-projects                  Read every project (read-only window).
  --no-core                       Do not join the core project implicitly.
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --save-plan FILE                Save this preview to FILE (outside the dataset); apply it later
                                  with `todoc plan apply --plan-file FILE`.
  --help                          Show this message and exit.
```

### timeline

```text
Usage: todoc timeline [OPTIONS]

  List journal events and fact intervals in chronological order.

Options:
  --root TEXT
  --output [json|table|markdown]  [default: json]
  --no-input
  --as-of TEXT                    Состояние на этот момент (ISO-8601).
  --path TEXT                     Только события и факты этого файла.
  --limit INTEGER RANGE           [default: 200; 0<=x<=1000]
  --cursor TEXT
  --fields TEXT
  --exclude-fields TEXT
  --view TEXT
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --help                          Show this message and exit.
```

### trace

```text
Usage: todoc trace [OPTIONS] [COMMAND] [ARGS]...

  Просмотр, агрегация и очистка операционного журнала вызовов CLI.

Options:
  --root TEXT                     Dataset root (repeatable).
  --output [json|table|markdown]
  --no-input
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --help                          Show this message and exit.

Commands:
  clear  Review-first removal of operational log and rotated backups.
  stats  Aggregate operational trace statistics (errors, truncation, duration, sessions).
  tail   Bounded newest-first tail of operational CLI trace entries.
```

### trace clear

```text
Usage: todoc trace clear [OPTIONS]

  Review-first removal of operational log and rotated backups.

Options:
  --root TEXT
  --output [json|table|markdown]  [default: json]
  --no-input
  --global                        Clear global.jsonl instead of dataset trace.
  --preview
  --apply
  --if-plan-hash TEXT
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --help                          Show this message and exit.
```

### trace stats

```text
Usage: todoc trace stats [OPTIONS]

  Aggregate operational trace statistics (errors, truncation, duration, sessions).

Options:
  --root TEXT
  --output [json|table|markdown]  [default: json]
  --no-input
  --global                        Aggregate global.jsonl instead of dataset trace.
  --level TEXT                    Minimum severity filter (error|warning|notice|all).
  --command TEXT                  Filter by command name (repeatable or '|').
  --session TEXT                  Filter by session_id (repeatable or '|').
  --since TEXT                    Lower ISO-8601 date/time bound.
  --until TEXT                    Upper ISO-8601 date/time bound.
  --top INTEGER RANGE             [default: 10; 1<=x<=100]
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --help                          Show this message and exit.
```

### trace tail

```text
Usage: todoc trace tail [OPTIONS]

  Bounded newest-first tail of operational CLI trace entries.

Options:
  --root TEXT
  --output [json|table|markdown]  [default: json]
  --no-input
  --global                        Read global.jsonl instead of dataset trace.
  --level TEXT                    Minimum severity filter (error|warning|notice|all).
  --command TEXT                  Filter by command name (repeatable or '|').
  --session TEXT                  Filter by session_id (repeatable or '|').
  --since TEXT                    Lower ISO-8601 date/time bound.
  --until TEXT                    Upper ISO-8601 date/time bound.
  --fields TEXT
  --exclude-fields TEXT
  --fields-help
  --limit INTEGER RANGE           [default: 50; 1<=x<=1000]
  --cursor TEXT
  --view TEXT                     [default: flat]
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --help                          Show this message and exit.
```

### tree

```text
Usage: todoc tree [OPTIONS]

  Дерево по типам: только папки и файлы нужных типов, промежуточные папки схлопнуты.

Options:
  --root TEXT
  --output [json|table|markdown]
  --no-input
  --within TEXT                   Поддерево (папки через |); по умолчанию весь DATA_ROOT.
  --lineage-for TEXT              Цепочка подходящих предков папки от корня до неё (вместо
                                  --within).
  --dir-type TEXT                 Эффективный тип папки-узла; остальные папки схлопываются
                                  (skipped_dirs). Через |.
  --doc-type TEXT                 Тип документа; через |.
  --entity-type TEXT              Тип JSON-записи; вместе с --doc-type — объединение. Через |.
  --format TEXT                   Формат файла: markdown|json|csv.
  --tag-in TEXT                   Хотя бы один тег из списка через |.
  --tag-all TEXT                  Все теги из списка через |.
  --keep-empty                    Показывать подходящие папки без элементов.
  --max-depth INTEGER RANGE       Глубина по сжатому дереву (корень — 0).  [x>=0]
  --limit INTEGER RANGE           Максимум строк: папки + элементы.  [1<=x<=1000]
  --scope [active|archive|all]    Архив: active (по умолчанию), archive, all.
  --include-disabled              Also show disabled items, marked disabled: true with disabled_by.
  --disabled-only                 Only disabled items (mute !, folder enabled: false, skill-manager
                                  profile, toggle field).
  --project TEXT                  Focus project for this call (overrides TODOC_PROJECT and state).
  --projects TEXT                 Active projects separated by |; the first non-core one is the
                                  focus.
  --all-projects                  Read every project (read-only window).
  --no-core                       Do not join the core project implicitly.
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --help                          Show this message and exit.
```

### types

```text
Usage: todoc types [OPTIONS] [COMMAND] [ARGS]...

  Type catalog.

Options:
  --root TEXT                     Dataset root (repeatable).
  --output [json|table|markdown]
  --no-input
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --help                          Show this message and exit.

Commands:
  create    Создать дескриптор нового типа (строго snake_case, preview по умолчанию).
  guide     Generated type reference (stdout or --out).
  list      List registered types with their kind and descriptor summary.
  metadata  Preview adoption of the common document metadata schema.
  prompt    Starter prompt of a type for one CRUD operation (read/create/edit/delete).
  show
```

### types create

```text
Usage: todoc types create [OPTIONS]

  Создать дескриптор нового типа (строго snake_case, preview по умолчанию).

Options:
  --root TEXT
  --output [json|table|markdown]  [default: json]
  --no-input
  --kind [dir_type|doc_type|entity_type|relation_type]
                                  [required]
  --id TEXT                       1–2 слова в snake_case (<= 40 символов).  [required]
  --description TEXT              Краткое описание типа.
  --preview
  --apply
  --if-plan-hash TEXT
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --help                          Show this message and exit.
```

### types guide

```text
Usage: todoc types guide [OPTIONS]

  Generated type reference (stdout or --out).

Options:
  --root TEXT
  --output [json|table|markdown]  [default: json]
  --no-input
  --format [markdown|json]
  --out TEXT
  --preview
  --apply
  --if-hash TEXT                  Canonical CAS precondition hash.
  --if-plan-hash TEXT             Deprecated: use --if-hash. (DEPRECATED)
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --save-plan FILE                Save this preview to FILE (outside the dataset); apply it later
                                  with `todoc plan apply --plan-file FILE`.
  --help                          Show this message and exit.
```

### types list

```text
Usage: todoc types list [OPTIONS]

  List registered types with their kind and descriptor summary.

Options:
  --root TEXT
  --output [json|table|markdown]
  --no-input
  --kind [dir_type|doc_type|entity_type|relation_type]
  --fields TEXT
  --exclude-fields TEXT
  --limit INTEGER RANGE           [1<=x<=1000]
  --cursor TEXT
  --view TEXT
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --help                          Show this message and exit.
```

### types metadata

```text
Usage: todoc types metadata [OPTIONS]

  Preview adoption of the common document metadata schema.

Options:
  --root TEXT
  --output [json|table|markdown]
  --limit INTEGER RANGE           [1<=x<=1000]
  --cursor TEXT
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --help                          Show this message and exit.
```

### types prompt

```text
Usage: todoc types prompt [OPTIONS] TYPE_ID

  Starter prompt of a type for one CRUD operation (read/create/edit/delete).

Options:
  --kind [doc_type|entity_type]
  --op [read|create|edit|delete]  [default: create]
  --root TEXT
  --output [json|table|markdown]  [default: json]
  --no-input
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --help                          Show this message and exit.
```

### types show

```text
Usage: todoc types show [OPTIONS] TYPE_ID

Options:
  --kind [dir_type|doc_type|entity_type|relation_type]
  --root TEXT
  --output [json|table|markdown]  [default: json]
  --no-input
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --help                          Show this message and exit.
```

### validate

```text
Usage: todoc validate [OPTIONS]

  Detailed file/rule/location report.

Options:
  --root TEXT
  --output [json|table|markdown]  [default: json]
  --no-input
  --all
  --lint                          Add skill quality warnings (skills.lint_*) of the skills vaults.
  --log-level off|error|warning|notice|all
                                  Operational log level.
  --log-file TEXT                 Explicit JSONL path outside DATA_ROOT.
  --log-stderr                    Mirror operational JSONL log line to stderr.
  --session-id TEXT               Session correlation ID (or TODOC_SESSION_ID).
  --help                          Show this message and exit.
```
