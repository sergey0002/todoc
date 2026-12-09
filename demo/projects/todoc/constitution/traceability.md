---
id: doc:projects/todoc/constitution/traceability.md
title: "Прослеживание конституции"
doc_type: inventory
lang: ru
created: 2026-12-09
updated: 2026-12-09
---

# Прослеживание конституции

- Тип: `inventory`
- Создан: 2026-12-09
- Идентификатор: `doc:projects/todoc/constitution/traceability.md`

## Суть

Каждый пункт конституции (принципы P, функциональные FR, нефункциональные NFR, вопросы Q) сверен с кодом и связан с возможностью продукта, ADR или спекой. Сверка выполнена при приёме документа по флоу `doc-intake-one` 2026-12-09; журнал — [приём docs/](../audits/docs-intake-2026-12-09-docs.md).

Как читать статус:

- **есть** — поведение подтверждено пробой CLI или чтением кода;
- **частично** — часть пункта есть, недостающее названо;
- **иначе** — сделано по-другому, чем написано; текущее поведение названо;
- **нет** — не реализовано; для SHOULD/MAY и этапов после MVP это ожидаемо.

Доказательства: `cli:` — команда и её ответ, `code:` — файл и символ. Спеки, на которые ссылаются возможности, лежат в `specs/<возможность>/spec.md`.

Итог: 77 пунктов P/FR/NFR — есть 53, частично 11, иначе 6, нет 7 (все 7 — SHOULD/MAY или этапы после MVP). 16 вопросов Q: решено кодом или ADR — 10, открыты продуктовые — 6.

## Принципы

| Пункт | Статус | Где реализовано | Доказательство |
|---|---|---|---|
| P1 Файлы — истина | есть | [[adr-files-are-truth]] | `code:` `src/todoc/application/registry.py` — индекс в `.todoc/index/current/*.json` пересобирается `sync` |
| P2 Портабельность | есть | [[adr-portability]], [[capability:todoc-storage-index]] | `cli:` индекс хранит `path` относительно корня (`projects/core/HOME.md`), `dataset_id` в `.todoc/dataset.json` |
| P3 Декларативность типов | есть | [[adr-record-schemas]] | `code:` `src/todoc/typing_system/descriptors.py` — поверхность дескриптора: `template`, `prompts`, `schema`, `required_sections`; исполняемого кода нет |
| P4 Разделение измерений | есть | [[capability:todoc-types-config]] | `cli:explain-path` → `doc_type`, `format`, `rule_source` раздельно; у записей — `entity_type`, у связей — `type_id` |
| P5 Детерминированное ядро | есть | [[adr-offline-deterministic-core]] | `code:` в `src/todoc` нет сетевых клиентов (`urllib` только для `quote`/`unquote` путей) |
| P6 Review-first запись | есть | [[adr-review-first-cas]] | `cli:` пишущие команды требуют `--preview`, затем `--apply --if-hash` |
| P7 Bounded context | есть | [[capability:todoc-search-read]] | `cli:docs read` → `meta.truncated`, `next_cursor`; опция `--budget` |
| P8 Точные locations | есть | [[capability:todoc-validation]] | `code:todoc-domain-models::Diagnostic` — `path`, `location`, `evidence`, `severity` |
| P9 Явные связи | есть | [[capability:todoc-records-relations]] | `code:` связи в поле `relations` записи, производный `.todoc/index/current/relations.json` |
| P10 Доверие только установленному коду | есть | [[adr-offline-deterministic-core]] | `code:` `descriptors.py` принимает только данные; скилы — из `harness/skills/` как текст |
| P11 CLI — контракт, Skill — диалог | есть | [[adr-cli-first]] | `cli:` вся запись — через команды CLI; скил `todoc` (54 строки) вызывает CLI |
| P12 Offline-first | есть | [[adr-offline-deterministic-core]] | см. P5; эмбеддингов и сети в ядре нет |
| P13 Объяснимость | есть | [[capability:todoc-types-config]] | `cli:explain-path`, `types guide`, `next_actions` в ответах |
| P14 Совместимость без зависимости | есть | [[capability:todoc-formats]] | `code:` `src/todoc/adapters/filesystem/ignore.py` исключает `.obsidian/`; ссылки относительные |
| P15 Прогрессивная опора | есть | [[adr-guidance-p15]] | `cli:types prompt`, поле `guidance` с `on_error`; каталог `data/guidance/ru.json` |

## Функциональные требования

| Пункт | Статус | Где реализовано | Доказательство |
|---|---|---|---|
| FR-1.1 `--root` и `TODOC_ROOT` | есть | [[capability:todoc-projects]] | `code:` `src/todoc/cli.py` — `--root` повторяемый, `TODOC_ROOT`; `cli:doctor` без корня → `data_root` fail |
| FR-1.2 `init` | есть | [[capability:todoc-types-config]] | `cli:init --preview` → план только для `.todoc/`; применение через `--apply --if-hash` |
| FR-1.3 подключение без миграции | есть | [[adr-files-are-truth]] | демо-база подключена как есть; исходники не конвертируются |
| FR-1.4 только относительные пути | есть | [[adr-portability]] | `cli:` `documents.json` — `path` от корня |
| FR-1.5 мульти-корень | есть | [[capability:todoc-projects]] | `cli:check`, `validate`, `scan`, `status` с двумя `--root` → `result.datasets[]` по `dataset_id`; `docs search` с двумя корнями → `docs.multiple_roots` (выбор однозначен) |
| FR-1.6 вложенные области `inherit`/`separate`/`stop` | иначе | [[capability:todoc-projects]] | режимов нет; вложенность решают проекты (`projects/<имя>/`) и окно `--project`/`--projects` |
| FR-3.1 раздельные измерения | есть | [[capability:todoc-types-config]] | см. P4 |
| FR-3.2 декларативные типы | есть | [[adr-record-schemas]] | `cli:types create`, `types show`; JSON Schema 2020-12 у записей |
| FR-3.3 профили папок | есть | [[capability:todoc-types-config]] | `code:` `src/todoc/typing_system/resolver.py` — правила папок, `.todoc/dir_types/` |
| FR-3.4 приоритет разрешения | есть | [[capability:todoc-types-config]] | `code:` `resolver.py` — порядок в шапке модуля; термин [[term:todoc-specificity]] |
| FR-3.5 зарезервированные имена | иначе | [[capability:todoc-types-config]] | `code:` `RESERVED_DIR_TYPES` в `resolver.py` шире списка (`state`, `archive`, `ideas`, `audits`, `notes`); алиаса `harnes` нет намеренно |
| FR-3.6 `ui` и `agent_instructions` | иначе | [[capability:todoc-types-config]] | вместо `agent_instructions` — каталог `prompts/` с подсказками на каждую CRUD-операцию (`cli:types prompt`); поля `ui` нет |
| FR-3.7 грамматика масок | есть | [[capability:todoc-types-config]] | термин [[term:todoc-glob-mask]] |
| FR-3.8 локальный конфиг папки | иначе | [[capability:todoc-types-config]] | файл называется `.config.json` (`src/todoc/application/folder_config.py`); `.todoc.json` принимается как прежнее имя (`CONFIG_NAMES` в `migrate.py`) |
| FR-3.9 `types list/show/guide` | есть | [[capability:todoc-types-config]] | `cli:types --help` → `list`, `show`, `guide`, `create`, `prompt`, `metadata` |
| FR-4.1 Markdown, CSV, JSON | есть | [[capability:todoc-formats]] | `code:` `src/todoc/adapters/formats/{markdown,csvfmt,jsonfmt}.py` |
| FR-4.2 существующие источники — чтение | есть | [[adr-review-first-cas]] | правка существующего — только review-first план |
| FR-4.3 заголовки из токенов | есть | [[adr-token-links]] | `code:` `markdown.py` — `MarkdownIt("commonmark")` |
| FR-4.4 CSV без угадывания диалекта | иначе | [[capability:todoc-formats]] | `code:` `_detect_dialect` в `csvfmt.py` угадывает разделитель (`csv.Sniffer`: `,` `;` табуляция, по умолчанию `,`) без диагностики; защиты от формул нет (экспорта в таблицы тоже нет) |
| FR-4.5 YAML, Excel, SQLite | нет | — | SHOULD; адаптеров нет |
| FR-4.6 совместимость с Obsidian | частично | [[capability:todoc-formats]] | `.obsidian/` исключён (`ignore.py`); сохранность неизвестных полей шапки при правке не проверялась |
| FR-5.1 детерминированный скан | есть | [[capability:todoc-storage-index]] | `code:` `scan_dataset(follow_symlinks=False)` в `src/todoc/adapters/filesystem/scanner.py` |
| FR-5.2 реестры и атомарная публикация | есть | [[capability:todoc-storage-index]] | `cli:` `.todoc/index/current/{folders,documents,records,relations,diagnostics}.json` + `CURRENT.json`; `generation_id`, `config_digest` в `registry.py` |
| FR-5.3 (§6.4) ключ кэша | есть | [[capability:todoc-storage-index]] | термин [[term:todoc-parse-cache]] |
| FR-5.4 (§6.4) outline Markdown | есть | [[capability:todoc-formats]] | `code:` `markdown.py` — `headings` с уровнем и якорем |
| FR-5.3 (§6.5) пайплайн валидации | есть | [[capability:todoc-validation]] | `code:todoc-domain-models::ValidationReport` |
| FR-5.4 (§6.5) issue и `suggested_fixes` | есть | [[capability:todoc-validation]] | `code:todoc-domain-models::Diagnostic` и `SuggestedFix`; [state/06](../state/06-validation-and-diagnostics.md) |
| FR-5.5 `fix` preview/apply | есть | [[capability:todoc-validation]] | `cli:fix --preview` → `plan_hash`, `--apply --if-hash` → ok; неоднозначность → `fix.cannot_apply` |
| FR-5.6 прогрессивное раскрытие | есть | [[capability:todoc-search-read]] | `cli:status`, `tree`, `docs search`, `docs read` |
| FR-5.7 общий `docs search/read` | есть | [[capability:todoc-search-read]] | `cli:docs search` — `--doc-type`, `--dir-type`, `--within`, `--tag`, `--scope` |
| FR-5.8 ограниченные проекции | есть | [[capability:todoc-search-read]] | `cli:docs read` — `--section`, `--anchor`, `--line-range`, `--pointer`, `--columns`, `--rows`, `--where`, `--budget` |
| FR-5.9 связи без разрастания | есть | [[capability:todoc-records-relations]] | `cli:relations graph --depth --limit` |
| FR-6.1 захват через скил | частично | [[capability:todoc-skills]] | скил и `types prompt` есть; подсказки нужных полей даёт `records create --preview`; уточнения ведёт агент |
| FR-6.2 `records create` | есть | [[capability:todoc-write-sync]] | `cli:records create --preview/--apply`; при приёме создано 43 записи `term` |
| FR-6.3 `required_sections`, `external_fetch_policy`, `default_workflow` | частично | [[capability:todoc-types-config]] | `required_sections` есть (`validator.py`); `external_fetch_policy` и `default_workflow` в коде нет |
| FR-6.4 `docs new` | есть | [[capability:todoc-write-sync]] | `cli:docs new --preview/--apply`; этот документ создан так |
| FR-7.1 декларативные связи | частично | [[capability:todoc-records-relations]] | `.todoc/relation_types/*/type.json` — типы концов (`endpoints`); кардинальности и обратной связи нет |
| FR-7.2 граф производный | есть | [[capability:todoc-records-relations]] | `cli:relations graph --from --entity-type --depth --limit` (`--type` устарел) |
| FR-8.1 безопасный запрос | есть | [[capability:todoc-records-relations]] | `cli:records query --filter-file`, `--attribute`; `code:` `src/todoc/application/filters.py` — декларативные фильтры, без `eval` |
| FR-8.2 агрегация с формулой | есть | [[capability:todoc-records-relations]] | `code:` `query.py` — `"formula": f"sum({metric_field})"`; `cli:records aggregate --metric` |
| FR-8.3 сохранённые запросы | есть | [[capability:todoc-records-relations]] | `.todoc/queries/*.json`; `cli:records query --query-file` |
| FR-11.1 родительский `SKILL.md` | есть | [[capability:todoc-skills]] | `.kilo/skills/todoc/SKILL.md`: `name: todoc`, 54 строки |
| FR-11.2 процедуры в скиле, `workflow_id` | частично | [[capability:todoc-skills]] | процедуры — в `harness/skills/`; ключ `trusted_workflows` есть в `dataset.json`, но код его не читает (термин [[term:todoc-trusted-workflow]]) |
| FR-11.3 данные недоверенные | есть | [[adr-offline-deterministic-core]] | см. P10 |
| FR-11.4 дочерние скилы | частично | [[capability:todoc-skills]] | SHOULD; дочерние скилы — в хранилище `harness/skills/`, отдельных `todoc-read`/`todoc-edit` нет |
| FR-10.1 MCP-сервер | нет | — | SHOULD после стабилизации CLI |
| FR-10.2 MCP без состояния | нет | — | SHOULD |
| FR-10.3 MCP prompts | нет | — | MAY |
| FR-9.1 веб поверх CLI | нет | — | этап 9 |
| FR-9.2 дерево, граф, фильтры | частично | [[capability:todoc-search-read]] | веба нет; в CLI есть `tree`, `relations graph`, фильтры |
| FR-9.3 веб не обязателен | есть | — | база работает без веба |
| FR-9.4 статическая публикация | нет | — | MAY |
| FR-12.1 Git для истории | есть | [[adr-append-only-history]] | `cli:history`, `blame`, `diff`, `revert`; Git не обязателен |
| FR-12.2 экспорт и импорт | частично | [[capability:todoc-interop-trace]] | `cli:interop export` — ASL, DMN, Rasa (термин [[term:todoc-interop-formats]]); Markdown-проекции и OKF нет |
| FR-12.3 облачная синхронизация | нет | — | MAY после MVP |

## Нефункциональные требования

| Пункт | Статус | Где реализовано | Доказательство |
|---|---|---|---|
| NFR-1 Безопасность путей | есть | [[capability:todoc-write-sync]] | `code:` `src/todoc/application/write_guard.py`; символические ссылки не обходятся (`scanner.py`) |
| NFR-2 Надёжность | есть | [[capability:todoc-validation]] | стабильные `code` и коды выхода; ошибка одного документа — диагностика, скан продолжается |
| NFR-3 Производительность | частично | [[capability:todoc-storage-index]] | `.todoc/index/stats.json`; корпус для замеров не зафиксирован |
| NFR-4 Наблюдаемость | частично | — | работа офлайн есть; версии парсера и валидатора в ответе не выводятся (`meta` — `command`, `scope`) |
| NFR-5 Тестируемость | частично | [[adr-no-ci]] | pytest и покрытие 100 % — локальные гейты; CI нет по [[adr-no-ci]]; Ruff и mypy в `pyproject.toml` не настроены |
| NFR-6 Совместимость | иначе | — | `requires-python = ">=3.11"` в `pyproject.toml` (конституция рекомендует `>=3.12`); Click |
| NFR-7 Приватность | есть | [[adr-offline-deterministic-core]] | см. P5, P12 |

## Вопросы и решения по умолчанию

| Вопрос | Статус | Чем решён |
|---|---|---|
| [[constitution#q-min-python\|Q1]] Минимальный Python | решён кодом | `>=3.11` (`pyproject.toml`) |
| [[constitution#q-dataset-metadata-location\|Q2]] Где хранить метаданные набора | решён кодом | `.todoc/`; конфиг папки — `.config.json` |
| [[constitution#q-generated-type-guide\|Q3]] Generated type guide | решён кодом | `cli:types guide` печатает в stdout, `--out` пишет |
| [[constitution#q-writes-and-fixes\|Q4]] Запись и исправления | решён [[adr-review-first-cas]] | review-first с CAS |
| [[constitution#q-identity-granularity\|Q5]] Идентичность | решён [[adr-files-are-truth]], [[adr-portability]] | `dataset_id` + `document_id`/`record_id` |
| [[constitution#q-identity-granularity\|Q5]]a Связи и граф | решён кодом | типизированные `relations` в записи + производный граф; междатасетных связей нет |
| [[constitution#q-harness-name\|Q6]] `harnes`/`harness` | решён кодом | только `harness`, алиаса нет (`resolver.py`) |
| [[constitution#q-multiple-roots\|Q7]] Несколько корней | решён кодом | см. FR-1.5 |
| [[constitution#q-terminal-status\|Q14]] Терминальный статус без фразы | решён [[adr-status-basis]] | `status_basis` и предупреждение |
| [[constitution#q-review-first-cost\|Q15]] Цена «предпросмотр → применение» | решён [[adr-save-plan]] | `--save-plan` + `plan apply --plan-file` |
| [[constitution#q-persona-problem\|Q8]], [[constitution#q-obsidian-compat\|Q9]], [[constitution#q-adding-knowledge\|Q10]], [[constitution#q-search-views\|Q11]], [[constitution#q-go-no-go\|Q12]], [[constitution#q-main-goal\|Q13]] | открыт | продуктовые вопросы: персона, объём Obsidian, способ добавления знаний, поисковый движок, пороги go/no-go, главная цель |

Вопрос [[constitution#q-obsidian-compat|Q9]] частично закрыт: вики-ссылки на `record_id` проверяются (`markdown.record_not_found`).

## Глоссарий конституции

| Термин §15 | Страница глоссария |
|---|---|
| DATA_ROOT | [DATA_ROOT](../../core/glossary/data-root.md) |
| Dataset | [dataset_id](../../core/glossary/dataset-id.md) |
| Format | [Формат](../../core/glossary/format.md) |
| Doc type | [doc_type](../../core/glossary/doc-type.md) |
| Dir type | [dir_type](../../core/glossary/dir-type.md) |
| Entity type | [entity_type](../../core/glossary/entity-type.md) |
| Relation type | [relation_type](../../core/glossary/relation-type.md) |
| Record | [Запись](../../core/glossary/record.md) |
| ObjectRef | [Ссылка на объект](../../core/glossary/object-ref.md) |
| Diagnostic | [Диагностика](../../core/glossary/diagnostic.md) |
| WritePlan | [WritePlan](../../core/glossary/write-plan.md) |
| Generation | [Поколение индекса](../../core/glossary/generation.md) |
| Bounded projection | [Ограниченная проекция](../../core/glossary/bounded-projection.md) |
| Trusted workflow | [Доверенный процесс](../../core/glossary/trusted-workflow.md) |
| OKF | страницы нет: в коде формата нет, это будущий профиль совместимости |

## Замечания к тексту конституции

Решение за владельцем; текст конституции не правился.

1. Идентификаторы FR-5.3 и FR-5.4 встречаются дважды: в §6.4 (кэш, outline) и в §6.5 (валидация, issue). Предложение: перенумеровать пункты §6.5 в FR-5.10 и FR-5.11.
2. [[constitution#q-min-python|Q1]] и NFR-6 советуют Python `>=3.12`, а пакет требует `>=3.11`.
3. FR-3.8 и [[constitution#q-dataset-metadata-location|Q2]] называют конфиг папки `.todoc.json`; рабочее имя — `.config.json`.
4. FR-4.4 запрещает угадывать диалект CSV, а адаптер его угадывает. Выбор: диагностика при угадывании или правка пункта.
5. NFR-5 требует CI; [[adr-no-ci]] его отменил.
6. §0 (аудит `plan.md`) — история; при следующей редакции его можно вынести в архив.
