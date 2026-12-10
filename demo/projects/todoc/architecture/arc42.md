---
id: doc:todoc-arc42
title: "Архитектура todoc (arc42 + C4)"
doc_type: architecture_doc
lang: ru
created: 2026-12-07
updated: 2026-12-10
diataxis: explanation
audience: ["developer", "agent"]
tags: ["architecture", "architecture-doc", "arc42", "c4", "docs"]
---

# Архитектура todoc (arc42 + C4)

Сводное архитектурное описание движка и CLI `todoc` (`src/todoc`) по шаблону arc42 с
диаграммами C4. Подробности по слоям — в [02. Архитектура CLI](../state/02-cli-architecture.md),
хранилище — в [09. Хранилище](../state/09-storage-and-index.md), решения — в
[ADR](../adr/adr-files-are-truth.md), поведение подсистем — в 17 спеках `specs/` (3 из них — черновики).

| arc42 | Раздел этого документа |
|---|---|
| §1 | Введение и цели качества |
| §2 | Ограничения |
| §3 | Контекст и границы |
| §4 | Стратегия решения |
| §5 | Строительные блоки |
| §6 | Runtime-сценарии |
| §7 | Развёртывание |
| §8 | Сквозные концепции |
| §9 | Решения |
| §10 | Сценарии качества |
| §11 | Риски и технический долг |
| §12 | Глоссарий |

## Введение и цели качества

`todoc` — локальный CLI и Python SDK, превращающий обычную папку с Markdown, JSON и CSV
(DATA_ROOT) в типизированную, проверяемую базу знаний для людей и ИИ-агентов: типы
документов и записей, связи, валидация, ограниченный поиск и чтение, review-first запись,
история, очереди работ и флоу. Цели и границы продукта — в
[конституции](../constitution/constitution.md).

Цели качества по приоритету:

1. **Портабельность и сохранность данных** — файлы пользователя единственная истина, папка
   переносится целиком (P1, P2).
2. **Предсказуемость для агента** — один конверт ответа, стабильные коды, детерминированный
   результат без сети и моделей (P5, P11).
3. **Безопасность записи** — ничего не пишется без предпросмотра и проверки хэша (P6).
4. **Ограниченный контекст** — ответы с бюджетом, проекциями и курсорами (P7).
5. **Самодокументируемость ошибок** — точное место и подсказка у каждой диагностики (P8, P15).

## Ограничения

- Python ≥ 3.11, локальная установка (`pip install -e .`), без сервера и демона.
- Зависимости ядра: `click`, `jsonschema`, `markdown-it-py`, `pathspec` и пакет
  `skill-manager` (из `packages/skill-manager` до первого релиза).
- Офлайн по умолчанию: ни сканирование, ни поиск, ни валидация не ходят в сеть ([[adr-offline-deterministic-core]]).
- Исполняемый код — только из установленного пакета; DATA_ROOT — недоверенные данные
  (типы и запросы — JSON, P3, P10).
- Гейты качества локальные, CI нет ([[adr-no-ci]]): `validate`, `linkcheck`, полный pytest,
  покрытие 100 % строк и ветвей `src/todoc`.
- Совместимость с Obsidian: `.md` + YAML front matter + относительные ссылки (P14).

## Контекст и границы

Внутри границы — движок `todoc`: CLI, SDK, application-слой и адаптеры. Снаружи — люди и
агенты, файловая система с DATA_ROOT, необязательный git, харнесы агентов, куда
устанавливаются скилы, и внешние форматы, в которые идёт экспорт.

```mermaid
C4Context
  title todoc — контекст
  Person(user, "Пользователь", "Ведёт базу знаний, читает и правит документы")
  Person(agent, "ИИ-агент", "Вызывает CLI/SDK, читает конверт и guidance")
  System(todoc, "todoc", "CLI и SDK: типы, валидация, поиск, review-first запись, история")
  System_Ext(fs, "DATA_ROOT", "Папка: Markdown, JSON, CSV и .todoc/")
  System_Ext(git, "git", "Необязательный бэкенд истории и источник --git-range")
  System_Ext(harness, "Харнес агента", ".kilo/skills и др.: куда ставится скил todoc")
  System_Ext(obsidian, "Obsidian и редакторы", "Открывают ту же папку как vault")
  System_Ext(ext, "Внешние форматы", "Rasa, глоссарии: результат interop export")
  Rel(user, todoc, "CLI")
  Rel(agent, todoc, "CLI / Python SDK")
  Rel(todoc, fs, "читает, пишет после --apply")
  Rel(todoc, git, "читает историю")
  Rel(todoc, harness, "skills attach")
  Rel(obsidian, fs, "правит напрямую")
  Rel(todoc, ext, "interop export")
```

| Вход | Выход |
|---|---|
| argv CLI или вызов SDK | JSON-конверт v2 (`ok`, `data`, `diagnostics`, `next_actions`, `guidance`), код выхода 0–6 |
| Файлы DATA_ROOT и `.todoc/` | Записанные файлы (только после `--apply`), события истории, поколение индекса |
| Переменные `TODOC_ROOT`, `TODOC_PROJECT(S)`, стейт сессии | Операционный журнал вызовов (`trace`) вне DATA_ROOT |

## Стратегия решения

- **Source-native** вместо базы данных: индекс, кэш и граф выводятся из файлов ([[adr-files-are-truth]]).
- **CLI-first**: один контракт для всех транспортов; SDK и будущие адаптеры — тонкие слои
  над теми же use-case функциями ([[adr-cli-first]]).
- **Review-first + CAS** для каждой записи ([[adr-review-first-cas]]); многофайловые операции —
  транзакции с откатом.
- **Append-only журнал** со снимками «до» для отката без git ([[adr-append-only-history]]).
- **Декларативные типы**: правила, схемы, шаблоны и промпты — данные в `.todoc/`.
- **Стабильные коды + каталог подсказок** вместо текстов в коде ([[adr-guidance-p15]]).
- **Порты для хранилища** (индекс, кэш, история) и composition root — замена реализаций
  без изменения use-case.

## Строительные блоки

### Контейнеры (C4 Container)

```mermaid
C4Container
  title todoc — контейнеры
  Person(agent, "Агент или пользователь")
  System_Boundary(b, "todoc") {
    Container(cli, "CLI", "Python, Click", "cli.py: листовые команды, разбор флагов, коды выхода")
    Container(sdk, "Python SDK", "todoc.sdk", "Сессии readonly/readwrite, пакетные планы")
    Container(engine, "Движок", "application/ + domain/ + typing_system/", "Use-case: чтение, поиск, запись, история, очереди, проекты")
    Container(output, "Вывод", "output/", "Конверт v2, представления, guidance")
    Container(adapters, "Адаптеры", "adapters/", "Сканер, форматы, блокировки, журнал истории")
  }
  ContainerDb(data, "DATA_ROOT", "файлы", "Документы, записи, changes/ — истина")
  ContainerDb(meta, ".todoc/", "JSON", "Конфигурация и типы; index/, cache/ — производное; history/ — журнал")
  Container_Ext(sm, "skill-manager", "Python-пакет", "Механика Agent Skills: сканер, стандарт, импорт")
  Rel(agent, cli, "argv → JSON")
  Rel(agent, sdk, "вызовы Python")
  Rel(cli, engine, "use-case")
  Rel(sdk, engine, "use-case")
  Rel(cli, output, "конверт")
  Rel(engine, adapters, "разбор, запись, журнал")
  Rel(engine, sm, "скилы")
  Rel(adapters, data, "чтение и запись")
  Rel(adapters, meta, "индекс, история")
```

### Компоненты по слоям (C4 Component)

```mermaid
C4Component
  title todoc — компоненты (src/todoc)
  Component(cli, "cli.py", "Click", "Команды и делегирование")
  Component(comp, "composition.py, service.py", "Composition root", "build_service, DatasetContext, HistoryRecorder")
  Component(app, "application/*", "49 модулей", "read, search, write, sync, move, history, queues, staleness, project_scope …")
  Component(types, "typing_system/*", "5 модулей", "Дескрипторы типов, резолвер правил, схема метаданных, промпты")
  Component(dom, "domain/*", "3 модуля", "Модели и раскладка проектов")
  Component(ports, "ports/*, application/storage.py", "Протоколы", "IndexRead/Write, ParseCache, HistoryStore, HistoryBackend")
  Component(ad, "adapters/*", "15 модулей", "filesystem, formats, history")
  Component(out, "output/*", "7 модулей", "envelope, views, guidance, saved_plan")
  Rel(cli, comp, "контекст датасета")
  Rel(cli, app, "use-case")
  Rel(cli, out, "конверт")
  Rel(comp, ad, "собирает реализации портов")
  Rel(app, ports, "хранилище")
  Rel(app, types, "типы")
  Rel(app, dom, "модели")
  Rel(app, ad, "форматы, сканер, блокировки")
  Rel(ad, ports, "реализует")
```

| Слой | Модулей | Строк | Ответственность | Примеры записей `code_module` (документы модулей — ниже) |
|---|---|---|---|---|
| Корень (`cli.py`, `composition.py`, `service.py`, `config.py`, `errors.py`) | 7 | 7732 | Команды, сборка зависимостей, контекст датасета, ошибки с кодами | [cli](../records/code_modules/cli.json), [composition](../records/code_modules/composition.json), [service](../records/code_modules/service.json) |
| `application/` | 49 | 15540 | Use-case всех подсистем | [read](../records/code_modules/application-read.json), [write](../records/code_modules/application-write.json), [move](../records/code_modules/application-move.json), [queues](../records/code_modules/application-queues.json) |
| `typing_system/` | 5 | 1048 | Типы и правила | [resolver](../records/code_modules/typing-system-resolver.json), [descriptors](../records/code_modules/typing-system-descriptors.json) |
| `domain/` | 3 | 269 | Модели, раскладка `projects` | [models](../records/code_modules/domain-models.json), [projects](../records/code_modules/domain-projects.json) |
| `ports/` | 2 | 39 | Протокол бэкенда истории | [history](../records/code_modules/ports-history.json) |
| `adapters/` | 15 | 1853 | Файловая система, форматы, журнал | [scanner](../records/code_modules/adapters-filesystem-scanner.json), [markdown](../records/code_modules/adapters-formats-markdown.json), [store](../records/code_modules/adapters-history-store.json) |
| `output/` | 7 | 747 | Конверт, представления, подсказки | [envelope](../records/code_modules/output-envelope.json), [guidance](../records/code_modules/output-guidance.json) |
| `sdk/` | 3 | 865 | Публичный Python API агентов | [session](../records/code_modules/sdk-session.json) |
| `testing/` | 2 | 170 | Fake-адаптеры для тестов | [fakes](../records/code_modules/testing-fakes.json) |

Всего 93 модуля, 28 263 строки (по фактам генератора `tools/gen_code_docs.py`). Подсистемы
`application/` и их поведение описаны спеками: чтение и поиск —
[search-read](../specs/search-read/spec.md), запись — [write-sync](../specs/write-sync/spec.md),
перенос — [move-folderize](../specs/move-folderize/spec.md), история —
[history](../specs/history/spec.md), хранилище — [storage-index](../specs/storage-index/spec.md),
типы — [types-config](../specs/types-config/spec.md), проекты —
[projects](../specs/projects/spec.md), очереди и флоу — [flows-queues](../specs/flows-queues/spec.md).

### Документы модулей (C4 «код», `module_doc`)

На каждый из 93 модулей — документ в `code/<слой>/<модуль>.md`: ответственность, устройство,
инварианты, подводные камни, связи. Текст зависит от фактов записи `code_module` через
`derived_from`, поэтому изменение модуля делает документ устаревшим в `todoc stale`.

- Корень: [cli](../code/root/cli.md), [composition](../code/root/composition.md), [config](../code/root/config.md), [errors](../code/root/errors.md), [`__init__`](../code/root/init.md), [`__main__`](../code/root/main.md), [service](../code/root/service.md).
- `application/`: [action_log](../code/application/action-log.md), [agent_flows](../code/application/agent-flows.md), [changes](../code/application/changes.md), [context](../code/application/context.md), [documents](../code/application/documents.md), [filters](../code/application/filters.md), [fingerprint](../code/application/fingerprint.md), [flow_view](../code/application/flow-view.md), [folder_config](../code/application/folder-config.md), [folderize](../code/application/folderize.md), [history](../code/application/history.md), [`__init__`](../code/application/init.md), [interop](../code/application/interop.md), [metadata_patch](../code/application/metadata-patch.md), [migrate](../code/application/migrate.md), [modules](../code/application/modules.md), [move_rewrite](../code/application/move-rewrite.md), [move](../code/application/move.md), [paging](../code/application/paging.md), [plan_bind](../code/application/plan-bind.md), [policy](../code/application/policy.md), [portfolio](../code/application/portfolio.md), [project_admin](../code/application/project-admin.md), [project_scope](../code/application/project-scope.md), [query](../code/application/query.md), [queue_assets](../code/application/queue-assets.md), [queue_bindings](../code/application/queue-bindings.md), [queue_execution](../code/application/queue-execution.md), [queue_model](../code/application/queue-model.md), [queue_reads](../code/application/queue-reads.md), [queues](../code/application/queues.md), [ranker](../code/application/ranker.md), [read](../code/application/read.md), [registry](../code/application/registry.md), [related_search](../code/application/related-search.md), [search](../code/application/search.md), [skills](../code/application/skills.md), [source_commit](../code/application/source-commit.md), [staleness](../code/application/staleness.md), [state](../code/application/state.md), [storage](../code/application/storage.md), [sync](../code/application/sync.md), [tags](../code/application/tags.md), [temporal](../code/application/temporal.md), [tree_projection](../code/application/tree-projection.md), [validator](../code/application/validator.md), [visibility](../code/application/visibility.md), [write_guard](../code/application/write-guard.md), [write](../code/application/write.md).
- `typing_system/`: [descriptors](../code/typing-system/descriptors.md), [document_metadata](../code/typing-system/document-metadata.md), [`__init__`](../code/typing-system/init.md), [prompts](../code/typing-system/prompts.md), [resolver](../code/typing-system/resolver.md).
- `domain/`: [`__init__`](../code/domain/init.md), [models](../code/domain/models.md), [projects](../code/domain/projects.md).
- `ports/`: [history](../code/ports/history.md), [`__init__`](../code/ports/init.md).
- `adapters/`: [filesystem.ignore](../code/adapters/filesystem-ignore.md), [`filesystem.__init__`](../code/adapters/filesystem-init.md), [filesystem.locks](../code/adapters/filesystem-locks.md), [filesystem.scanner](../code/adapters/filesystem-scanner.md), [formats.csvfmt](../code/adapters/formats-csvfmt.md), [`formats.__init__`](../code/adapters/formats-init.md), [formats.jsonfmt](../code/adapters/formats-jsonfmt.md), [formats.markdown](../code/adapters/formats-markdown.md), [formats.metadata](../code/adapters/formats-metadata.md), [history.backends](../code/adapters/history-backends.md), [`history.__init__`](../code/adapters/history-init.md), [history.journal](../code/adapters/history-journal.md), [history.objects](../code/adapters/history-objects.md), [history.store](../code/adapters/history-store.md), [`__init__`](../code/adapters/init.md).
- `output/`: [capabilities](../code/output/capabilities.md), [envelope](../code/output/envelope.md), [filter_options](../code/output/filter-options.md), [guidance](../code/output/guidance.md), [`__init__`](../code/output/init.md), [saved_plan](../code/output/saved-plan.md), [views](../code/output/views.md).
- `sdk/`: [`__init__`](../code/sdk/init.md), [session](../code/sdk/session.md), [types](../code/sdk/types.md).
- `testing/`: [fakes](../code/testing/fakes.md), [`__init__`](../code/testing/init.md).

## Runtime-сценарии

### Чтение

```mermaid
sequenceDiagram
  participant A as Агент
  participant C as cli.py
  participant S as DatasetContext
  participant I as Индекс (.todoc/index)
  participant F as Файлы
  A->>C: todoc docs search --query …
  C->>S: контекст (конфигурация, окно проектов)
  S->>F: строгое сканирование: хэши, папки, конфигурация
  S->>I: SnapshotQuery(отпечаток, коллекции)
  alt снимок свежий
    I-->>S: части поколения (хэши сверены)
  else устарел или недоступен
    S->>F: проекция в памяти
  end
  S-->>C: фильтр → сортировка → страница
  C-->>A: конверт: items, meta (complete, cursor), guidance
```

Чтение и предпросмотр не публикуют индекс и не пишут кэш или историю.

### Запись (review-first)

```mermaid
sequenceDiagram
  participant A as Агент
  participant C as cli.py
  participant W as application (write/move/…)
  participant F as Файлы
  participant H as Журнал истории
  participant I as Индекс
  A->>C: команда без --apply
  C->>W: построить план
  W-->>A: diff + хэш + next_actions[0].argv
  A->>C: та же команда --apply --if-hash H
  C->>W: перестроить план, сверить H (CAS)
  alt хэш расходится
    W-->>A: exit 5 (write.hash_mismatch / *.plan_stale)
  else совпал
    W->>F: атомарная запись (блокировка write.busy)
    W->>H: событие + снимок «до»
    W->>I: публикация поколения
    W-->>A: applied, committed
  end
```

Отказ после записи файла сообщает, какой этап уже завершён (`committed=true`, exit 6) —
операцию достраивают (`index rebuild --apply`), а не повторяют.

### Финализация ручной правки (`sync`)

Правка редактором → `todoc sync --apply <путь>`: валидация файла, поле `updated`, событие
истории (`external.change`, если правка была мимо CLI), обновление индекса. Невалидный файл
не финализируется (`sync.validation_failed`).

## Развёртывание

Один процесс на вызов, без сервера. Установка — `pip install -e .` (и
`packages/skill-manager`) в виртуальное окружение; запуск — `todoc` или `python -m todoc`.
DATA_ROOT — любая локальная папка; служебные данные — в её `.todoc/`, операционный журнал
вызовов — в `~/.local/state/todoc/logs/` (вне DATA_ROOT). Скил для агента ставится в харнес
командой `skills attach` (например `.kilo/skills/todoc/`). Пошагово — в
[учебнике по установке](../user/tutorials/installation.md).

## Сквозные концепции

- **Конверт и коды выхода** — единый ответ всех команд; 0 успех, 2 usage, 3 валидация,
  4 доступ, 5 конфликт, 6 неполная операция ([объяснение](../user/explanation/envelope-and-guidance.md)).
- **Диагностики** — `code`, `severity`, `path`, `location`, `evidence`, `suggested_fixes`;
  справочник 387 кодов — [diagnostics.md](../references/diagnostics.md).
- **guidance** — подсказки из каталога `data/guidance/ru.json` по коду (P15).
- **Политика путей** — всё относительно DATA_ROOT, запрет `..`, симлинков служебных папок,
  hard-excludes (`.todoc`, `.git`), каскад `.todocignore`.
- **Окно проектов** — `core` (только чтение) + проект-фокус; запись только в фокус
  ([объяснение](../user/explanation/projects-and-window.md)).
- **CAS и транзакции** — хэш плана, атомарные записи, блокировка записи, откат многофайловых
  операций ([объяснение](../user/explanation/review-first-and-cas.md)).
- **Отпечаток и поколения индекса** — свежесть снимка по хэшам источников
  ([объяснение](../user/explanation/history-and-index.md)).
- **Устаревание** — `derived_from` с хэшами источников, `stale`, `--reanchor`.
- **Операционное логирование** — JSONL-журнал вызовов вне DATA_ROOT (`trace`).

## Решения

| ADR | Решение |
|---|---|
| [0001](../adr/adr-files-are-truth.md) | Файлы — истина, индекс производный |
| [0002](../adr/adr-cli-first.md) | CLI-first контракт без демона |
| [0003](../adr/adr-review-first-cas.md) | Review-first запись с CAS |
| [0004](../adr/adr-append-only-history.md) | Append-only журнал истории со снимками «до» |
| [0005](../adr/adr-offline-deterministic-core.md) | Офлайн и детерминированное ядро |
| [0006](../adr/adr-no-ci.md) | Гейты локально, без CI |
| [0007](../adr/adr-guidance-p15.md) | Самодокументируемые ошибки: guidance по стабильным кодам |
| [0008](../adr/adr-no-lsp.md) | Не подключать LSP-сервер |
| [0009](../adr/adr-record-schemas.md) | Валидация записей по JSON Schema 2020-12 |
| [0010](../adr/adr-strict-json.md) | Строгий JSON |
| [0011](../adr/adr-token-links.md) | Ссылки и заголовки — из токенов парсера |
| [0012](../adr/adr-mvp-scope.md) | Узкий MVP |
| [0013](../adr/adr-demo-dataset.md) | Демо-датасет как живой пример |
| [0014](../adr/adr-portability.md) | Портабельность — отдельный критерий |
| [0015](../adr/adr-status-basis.md) | Основание терминального статуса — предупреждение |
| [0016](../adr/adr-save-plan.md) | Сохранённый предпросмотр для применения |
| [0017](../adr/adr-thin-cli-transport.md) | Тонкий CLI-транспорт, логика в `application/` |
| [0018](../adr/adr-deprecated-synonyms.md) | Устаревшие формы CLI — канон и синоним с предупреждением |
| [0019](../adr/adr-python-sdk-plane.md) | Python SDK — аддитивная плоскость |

## Сценарии качества

| Цель | Сценарий | Мера и проверка |
|---|---|---|
| Сохранность | Агент применяет правку, а человек тем временем изменил файл | exit 5, файл не изменён; тесты CAS по командам |
| Портабельность | Папку скопировали в другое место и удалили `.todoc/index/` | `index rebuild --apply` восстанавливает тот же ответ; пути относительные |
| Предсказуемость | Тот же запрос на тех же файлах | одинаковый конверт; golden-тесты контракта |
| Ограниченный контекст | Поиск по корпусу из ~1800 документов | страница с `limit`, курсор, `--budget` для текста |
| Самодокументируемость | Агент вызывает команду с ошибкой | `ok: false`, код, место, `guidance.mode: on_error` с подсказкой |
| Качество кода | Изменение в `src/todoc` | полный pytest и покрытие 100 % строк и ветвей |

## Риски и технический долг

- **Расслоение не строгое.** Архитектурный тест
  `tests/unit/test_storage_contracts.py::test_application_use_cases_import_only_storage_ports_and_composition`
  запрещает `cli.py`, `service.py` и `application/` импортировать адаптеры **хранилища**
  (`todoc.adapters.history`, реализацию индекса) и знать раскладку файлов индекса. Адаптеры
  форматов и файловой системы (`parse_markdown`, `parse_json`, `atomic_write`,
  `directory_lock`) application-слой импортирует напрямую — по разбору импортов на
  2026-12-07 это 30 из 49 модулей. `application/write.py` лениво импортирует
  `output.envelope`, а `output/` — `application.action_log`. Схема слоёв в
  [02](../state/02-cli-architecture.md) — целевая, тест закрепляет только границу хранилища.
- **Размер `cli.py`** (~6800 строк) — правило «только Click и делегирование» держит
  логику в `application/`, но файл трудно читать.
- **Флаги окна проектов** есть не у всех команд чтения — [[bug-scope-flags-inconsistent]].
- **Разные имена поля хэша** у пишущих команд — [[bug-if-hash-token-differs-per-command]].
- Открытые баг-репорты перечислены в [HOME проекта](../HOME.md); известные проблемы —
  [11. Известные проблемы](../state/11-known-issues.md).

## Глоссарий

| Термин | Значение |
|---|---|
| DATA_ROOT | Папка базы знаний: файлы данных и `.todoc/` |
| Конверт | JSON-ответ команды: `ok`, `data`, `diagnostics`, `next_actions`, `guidance` |
| Предпросмотр / применение | Два шага review-first записи: план без записи и `--apply --if-hash` |
| CAS | Compare-and-swap: запись при совпадении хэша состояния |
| Поколение индекса | Целостный опубликованный снимок `.todoc/index/` |
| Окно проектов | Набор проектов, видимых команде: `core` + фокус |
| `derived_from` | Якоря зависимостей документа с хэшами источников |
| guidance | Подсказки по кодам диагностик из каталога |

Полный словарь — [глоссарий ядра](../../core/glossary/glossary.md).

## Связи

- [Архитектура: слои и адаптеры](system-architecture.md), [модель данных](data-model.md)
- [02. Архитектура CLI](../state/02-cli-architecture.md), [09. Хранилище](../state/09-storage-and-index.md)
- [Конституция](../constitution/constitution.md), [ADR](../adr/adr-files-are-truth.md)
- [План документации кода](../plan/code-documentation-sdd.md)
- [Справочник CLI](../references/cli/docs.md) (по группе на файл), [справочник диагностик](../references/diagnostics.md)
