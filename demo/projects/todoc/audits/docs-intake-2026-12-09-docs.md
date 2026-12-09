---
id: doc:projects/todoc/audits/docs-intake-2026-12-09-docs.md
title: "Журнал разбора: снимок docs/ (64 документа)"
doc_type: audit_report
lang: ru
created: 2026-12-09
updated: 2026-12-09
tags: [audits, audit-report, docs-intake]
---

# Журнал разбора: снимок `docs/` (64 документа)

Прогон флоу `agent_flow:docs-intake` по снимку `docs/` (коммит `1a2d5bc`, лежит в репозитории
вне базы). Каждый документ проходит `agent_flow:doc-intake-one`: утверждения, проверка по коду,
раскладка по типам, закрытие. Дословные копии в демо удаляются на шаге `close`, если всё из них
легло на место; документ, который сам является целевым (например, `state_doc` в `state/`),
остаётся и правится по находкам. Предыдущая сверка текста — [аудит переноса](docs-migration-audit.md).

## Охват и метод

- **Источники.** 64 файла снимка `docs/` (хэш — `sha256` файла снимка, первые 12 знаков).
- **Доказательства.** `code:<модуль>::<символ>` (символ есть в `facts.public_symbols` записи
  модуля), `test:<набор>::<тест>`, `cli:<команда> → <код> «<выдержка>»`.
- **Запись.** Новые записи — `todoc records create` (предпросмотр → `--apply --if-hash`),
  новые документы — `todoc docs new`, правка файлов — затем `todoc sync --apply`.
- **Перепроверка.** Исполнитель и проверяющий в пилоте — один агент в разных проходах; это
  ограничение отмечено в вердикте каждого источника.
## Источники

| Источник | Хэш | Копия в демо до разбора | Статус |
|---|---|---|---|
| `docs/cliaudit.md` | `c0315653e4bb` | `todoc/archive/audits/cliaudit.md` | pending |
| `docs/guides/cli-for-agents.md` | `672c68029750` | `core/guides/cli-for-agents.md` | pending |
| `docs/guides/markdown-knowledge-for-agents.md` | `e49be191122e` | `core/guides/markdown-knowledge-base.md` | pending |
| `docs/guides/mcp-for-agents.md` | `75025d142905` | `core/guides/mcp-for-agents.md` | pending |
| `docs/guides/python-api-for-agents.md` | `79ae908ba8d2` | `core/guides/python-api-for-agents.md` | pending |
| `docs/installation.md` | `3b6d7546dccc` | `todoc/user/tutorials/installation.md` | pending |
| `docs/plan/competitive-analysis.md` | `72901672d125` | `todoc/.research/competitive-analysis.md` | pending |
| `docs/plan/constitution.md` | `9b524423312d` | `todoc/constitution/constitution.md` | done |
| `docs/plan/engineering-draft.md` | `d0f7aa685ddd` | `todoc/.research/engineering-plan.md` | pending |
| `docs/plan/history-and-changes.md` | `623378ffe9e9` | `todoc/archive/plan/history-and-changes.md` | pending |
| `docs/plan/implementation-plan.md` | `b32bc5b81f7a` | `todoc/archive/plan/implementation-plan.md` | pending |
| `docs/plan/mcp-adapter.after.md` | `04ca7b940117` | `todoc/plan/after/mcp-adapter.after.md` | pending |
| `docs/plan/memory-llm-wiki.after.md` | `078a056a3238` | `todoc/plan/after/memory-llm-wiki.after.md` | pending |
| `docs/plan/plugins-formats-import.after.md` | `b16ceabf4f2b` | `todoc/plan/after/plugins-formats-import.after.md` | pending |
| `docs/plan/search-embeddings-vector.after.md` | `39f73acd3736` | `todoc/plan/after/search-embeddings-vector.after.md` | pending |
| `docs/plan/sync-collab-export.after.md` | `8657d3c7dc5e` | `todoc/plan/after/sync-collab-export.after.md` | pending |
| `docs/plan/todoc-master-refactoring-plan.md` | `d29e358d243f` | `todoc/archive/plan/todoc-master-refactoring-plan.md` | pending |
| `docs/plan/web-ui.after.md` | `76c7dc4e2114` | `todoc/plan/after/web-ui.after.md` | pending |
| `docs/refactoring-cli/01-baseline-verification.md` | `890b3ba1311f` | `todoc/archive/refactoring-cli/01-baseline-verification.md` | pending |
| `docs/refactoring-cli/02-utf8-transport-launcher.md` | `fe6683b3b034` | `todoc/archive/refactoring-cli/02-utf8-transport-launcher.md` | pending |
| `docs/refactoring-cli/03-unified-path-policy.md` | `a178abd674ab` | `todoc/archive/refactoring-cli/03-unified-path-policy.md` | pending |
| `docs/refactoring-cli/04-contract-tests-golden.md` | `6f9e194c507a` | `todoc/archive/refactoring-cli/04-contract-tests-golden.md` | pending |
| `docs/refactoring-cli/05-capability-registry.md` | `143c5f03833e` | `todoc/archive/refactoring-cli/05-capability-registry.md` | pending |
| `docs/refactoring-cli/06-storage-seams.md` | `d1ae9049685b` | `todoc/archive/refactoring-cli/06-storage-seams.md` | pending |
| `docs/refactoring-cli/07-unified-output-and-exit-codes.md` | `f377d3cc390c` | `todoc/archive/refactoring-cli/07-unified-output-and-exit-codes.md` | pending |
| `docs/refactoring-cli/08-guidance-i18n-catalog.md` | `ea555acbdc1a` | `todoc/archive/refactoring-cli/08-guidance-i18n-catalog.md` | pending |
| `docs/refactoring-cli/09-logic-out-of-cli-admin.md` | `aac434e157fe` | `todoc/archive/refactoring-cli/09-logic-out-of-cli-admin.md` | pending |
| `docs/refactoring-cli/10-logic-out-of-cli-read.md` | `5e7de9a7455c` | `todoc/archive/refactoring-cli/10-logic-out-of-cli-read.md` | pending |
| `docs/refactoring-cli/11-logic-out-of-cli-write.md` | `d17af19cb305` | `todoc/archive/refactoring-cli/11-logic-out-of-cli-write.md` | pending |
| `docs/refactoring-cli/12-logic-out-of-cli-history.md` | `bab8ef4fdd27` | `todoc/archive/refactoring-cli/12-logic-out-of-cli-history.md` | pending |
| `docs/refactoring-cli/13-filters-search-ranking-modules.md` | `bcc901ec8764` | `todoc/archive/refactoring-cli/13-filters-search-ranking-modules.md` | pending |
| `docs/refactoring-cli/14-module-config-system.md` | `677a7c2ccabf` | `todoc/archive/refactoring-cli/14-module-config-system.md` | pending |
| `docs/refactoring-cli/15-final-gates-documentation.md` | `7fb6d448b631` | `todoc/archive/refactoring-cli/15-final-gates-documentation.md` | pending |
| `docs/refactoring-cli/16-cruft-and-removal.md` | `671358fff203` | `todoc/archive/refactoring-cli/16-cruft-and-removal.md` | pending |
| `docs/refactoring-cli/17-python-agent-api-ptc.md` | `4740c988dce3` | `todoc/archive/refactoring-cli/17-python-agent-api-ptc.md` | pending |
| `docs/refactoring-cli/README.md` | `93e58e5b76c7` | `todoc/archive/refactoring-cli/README.md` | pending |
| `docs/refactoring-cli/baseline-results.md` | `29fc093fae5c` | `todoc/archive/refactoring-cli/baseline-results.md` | pending |
| `docs/refactoring-cli/final-report.md` | `d815bef3f90a` | `todoc/archive/refactoring-cli/final-report.md` | pending |
| `docs/research/cli-architecture-refactoring.md` | `7fcbffc747a7` | `todoc/.research/cli-architecture-refactoring.md` | pending |
| `docs/research/knowledge-base-comparative-audit.md` | `979709926bdc` | `todoc/.research/comparative-audit.md` | pending |
| `docs/research/mcp-cli-agents.md` | `a72ad14148d3` | `todoc/.research/mcp-cli-agents-research.md` | pending |
| `docs/research/programmatic-tool-calling-and-python-api.md` | `4abcc8159391` | `todoc/.research/programmatic-tool-calling-and-python-api.md` | pending |
| `docs/state/01-overview.md` | `d23857084a0e` | `todoc/state/01-overview.md` | pending |
| `docs/state/02-cli-architecture.md` | `0922decd24d8` | `todoc/state/02-cli-architecture.md` | pending |
| `docs/state/03-cli-reference.md` | `b61ea126449c` | `todoc/state/03-cli-reference.md` | pending |
| `docs/state/04-config-and-types.md` | `20b6c2061669` | `todoc/state/04-config-and-types.md` | pending |
| `docs/state/05-formats.md` | `7528c9098fb6` | `todoc/state/05-formats.md` | pending |
| `docs/state/06-validation-and-diagnostics.md` | `87fae6570edc` | `todoc/state/06-validation-and-diagnostics.md` | done |
| `docs/state/07-search-and-read.md` | `b26916ddef95` | `todoc/state/07-search-and-read.md` | pending |
| `docs/state/08-records-and-relations.md` | `92fec592b1a1` | `todoc/state/08-records-and-relations.md` | pending |
| `docs/state/09-storage-and-index.md` | `8db051d391ef` | `todoc/state/09-storage-and-index.md` | pending |
| `docs/state/10-testing-and-quality.md` | `e054a2e26de2` | `todoc/state/10-testing-and-quality.md` | pending |
| `docs/state/11-known-issues.md` | `63c9567796e6` | `todoc/state/11-known-issues.md` | pending |
| `docs/state/12-agent-operations.md` | `0c83903e162b` | `todoc/state/12-agent-operations.md` | pending |
| `docs/state/13-demo-dataset.md` | `ce68b633843c` | `todoc/state/13-demo-dataset.md` | pending |
| `docs/state/14-glossary.md` | `b4e6c2fee60b` | `todoc/state/14-glossary.md` | done |
| `docs/state/15-benchmark.md` | `6299323fbd8f` | `todoc/audits/benchmark.md` | pending |
| `docs/state/16-leftovers-report.md` | `5ac256ad7276` | `todoc/state/16-leftovers-report.md` | pending |
| `docs/state/17-skills-and-vault.md` | `1301cb6450e3` | `todoc/state/17-skills-and-vault.md` | pending |
| `docs/state/18-agent-state-and-context.md` | `84e1e6671389` | `todoc/state/18-agent-state-and-context.md` | pending |
| `docs/state/19-interop-exports.md` | `2b93ae869ec0` | `todoc/state/19-interop-exports.md` | pending |
| `docs/state/README.md` | `77bd125938d4` | `todoc/state/README.md` | pending |
| `docs/state/audit-implementation-2026-11-24.md` | `9ec81bd7464a` | `todoc/archive/audits/audit-implementation-2026-11-24.md` | pending |
| `docs/state/cli.md` | `807ddd697ad0` | генерируемый справочник | pending |

## Вердикт

Прогон идёт; закрытые источники и итог по каждому:

| Источник | Утверждений | Легло | Отброшено | Исправлено в базе | Копия |
|---|---|---|---|---|---|
| `state/14-glossary.md` | 53 | 51 (38 новых `term` + страниц, 13 — в существующие записи) | 2 (JSON Patch не используется; «u-graph» — не термин) | 5 (специфичность, вики-ссылка, производный документ, хранилище скилов, терминальный статус) + страницы `generation`, `envelope`, `diagnostic` | удалена, ссылки ведут на [глоссарий ядра](../../core/glossary/glossary.md) |
| `state/06-validation-and-diagnostics.md` | 14 | 12 (остаются в `state/06`, 1 — в справочник диагностик) | 2 (расплывчатое; `data.meta.complete` — не про валидацию) | `state/06`: таблица кодов → ссылка на справочник, уточнены `fix` и неблокирующие коды | документ целевой, остаётся |
| `plan/constitution.md` | 93 пункта (77 P/FR/NFR, 16 Q) + 15 терминов | 77 пунктов — в [прослеживание](../constitution/traceability.md) со ссылкой на возможность или ADR; Q14, Q15 — в ADR-0015, ADR-0016; 14 терминов — в глоссарий (5 новых `term` + страниц) | 1 (OKF — в коде нет) | 6 замечаний к тексту — владельцу; в конституцию добавлена ссылка на прослеживание | документ целевой, остаётся |

Ограничение пилота: перепроверку делал тот же агент вторым проходом, а не свежий контекст.

## Находки

### `docs/state/14-glossary.md` → дословная копия `todoc/state/14-glossary.md`

Вид документа — глоссарий: все строки — понятия, дорога — флоу `glossary-term`. Определения
сверены с кодом; три опровергнутых или неполных определения исправлены в записях, ещё две
устаревшие страницы ядра (`generation`, `envelope`) поправлены по ходу.

| № | Утверждение | Якорь | Вид | Вердикт | Доказательство | Проверил | Куда легло |
|---|---|---|---|---|---|---|---|
| C-001 | DATA_ROOT — корень переносимой папки данных; индекс и кэш пересобираются из файлов | `#section:14. Глоссарий` | понятие | доказано | code:todoc-adapters-filesystem-scanner::scan_dataset | агент, 2-й проход | дубль: `term:data-root` |
| C-002 | Skill — каталог SKILL.md + references/ + assets/, хранится в vault | `#section:14. Глоссарий` | понятие | доказано | code:todoc-application-skills::scan_skills | агент, 2-й проход | `term:todoc-skill` |
| C-003 | dataset_id из dataset.json, генерируется при init | `#section:14. Глоссарий` | понятие | доказано | code:todoc-config::init_dataset | агент, 2-й проход | `term:todoc-dataset-id` |
| C-004 | dir_type присваивается правилами или зарезервированным именем | `#section:14. Глоссарий` | понятие | доказано | code:todoc-typing-system-resolver::resolve_type | агент, 2-й проход | дубль: `term:dir-type` |
| C-005 | doc_type: front matter важнее маски папки | `#section:14. Глоссарий` | понятие | доказано | code:todoc-typing-system-resolver::resolve_type | агент, 2-й проход | дубль: `term:doc-type` |
| C-006 | entity_type — тип JSON-записи с полями, шаблоном пути и проекциями | `#section:14. Глоссарий` | понятие | доказано | code:todoc-typing-system-descriptors::TypeRegistry | агент, 2-й проход | дубль: `term:entity-type` |
| C-007 | relation_type — тип направленного ребра | `#section:14. Глоссарий` | понятие | доказано | code:todoc-typing-system-descriptors::TypeRegistry | агент, 2-й проход | дубль: `term:relation-type` |
| C-008 | Маска glob v1: * и ? не пересекают /, **/ — ноль и более сегментов, ведущий / — якорь | `#section:14. Глоссарий` | понятие | доказано | code:todoc-typing-system-resolver::glob_match | агент, 2-й проход | `term:todoc-glob-mask` (добавлено: маска внутри проекта) |
| C-009 | Специфичность: литеральные сегменты; basename 100, front matter 200 | `#section:14. Глоссарий` | понятие | частично | code:todoc-typing-system-resolver::literal_segments — есть ещё `main_doc_type` = 150 | агент, 2-й проход | `term:todoc-specificity` с уровнем 150 |
| C-010 | rule_source: rule:<id>, reserved, default, ambiguous | `#section:14. Глоссарий` | понятие | доказано | code:todoc-typing-system-resolver::resolve_type | агент, 2-й проход | `term:todoc-rule-source` |
| C-011 | Конверт {schema_version, ok, data, diagnostics, next_actions, guidance} | `#section:14. Глоссарий` | понятие | доказано | cli:status → 0 «guidance» | агент, 2-й проход | дубль: `term:envelope`; на его странице не было `guidance` — добавлено |
| C-012 | Диагностика {code, severity, path, location, evidence, suggested_fixes} | `#section:14. Глоссарий` | понятие | доказано | code:todoc-domain-models::Diagnostic | агент, 2-й проход | дубль: `term:diagnostic` |
| C-013 | location — {line, column, end_column, is_wikilink} или {pointer} | `#section:14. Глоссарий` | понятие | доказано | code:todoc-adapters-formats-markdown::Link | агент, 2-й проход | поле понятия «Диагностика»: страница `term:diagnostic` дополнена |
| C-014 | evidence — фрагмент источника | `#section:14. Глоссарий` | понятие | доказано | code:todoc-domain-models::Diagnostic | агент, 2-й проход | поле понятия «Диагностика»: страница дополнена |
| C-015 | suggested_fix — {kind, replacement, basis, autofixable, requires_review} | `#section:14. Глоссарий` | понятие | доказано | code:todoc-domain-models::SuggestedFix | агент, 2-й проход | поле понятия «Диагностика»: страница дополнена |
| C-016 | Поколение индекса — снимок коллекций folders/documents/records/relations/diagnostics/mentions | `#section:14. Глоссарий` | понятие | доказано | code:todoc-application-registry::RegistryStore | агент, 2-й проход | дубль: `term:generation`; его страница описывала `generations/<id>/` — исправлено на `current/` |
| C-017 | CURRENT.json — указатель на текущее поколение и config_digest | `#section:14. Глоссарий` | понятие | доказано | code:todoc-application-registry::RegistryStore | агент, 2-й проход | поле понятия «Поколение индекса» |
| C-018 | Кэш парсинга .todoc/cache/parse/<key>.json с проверкой хэша и версии парсера | `#section:14. Глоссарий` | понятие | доказано | code:todoc-application-registry::parse_cache_path | агент, 2-й проход | `term:todoc-parse-cache` |
| C-019 | WritePlan — цель, содержимое, хэши, проверки | `#section:14. Глоссарий` | понятие | доказано | code:todoc-domain-models::WritePlan | агент, 2-й проход | дубль: `term:write-plan` |
| C-020 | atomic_write — временный файл, fsync, replace или hard link | `#section:14. Глоссарий` | понятие | доказано | code:todoc-adapters-filesystem-scanner::atomic_write | агент, 2-й проход | `term:todoc-atomic-write` |
| C-021 | document_id — id из метаданных либо doc:<path> | `#section:14. Глоссарий` | понятие | доказано | code:todoc-application-write::create_document_plan | агент, 2-й проход | `term:todoc-document-id` |
| C-022 | record_id, например decision:no-lsp | `#section:14. Глоссарий` | понятие | доказано | code:todoc-application-write::create_record_plan | агент, 2-й проход | `term:todoc-record-id` |
| C-023 | Wikilink `[[Страница]]` резолвится по имени файла | `#section:14. Глоссарий` | понятие | частично | code:todoc-application-related-search::resolve_wikilink — ещё и по record_id, в окне проектов | агент, 2-й проход | `term:todoc-wikilink` |
| C-024 | Front matter — YAML-lite: key: value, булевы, инлайновые списки | `#section:14. Глоссарий` | понятие | доказано | code:todoc-adapters-formats-markdown::parse_markdown | агент, 2-й проход | `term:todoc-front-matter` |
| C-025 | Якорь — slug заголовка с суффиксами дублей setup-1 | `#section:14. Глоссарий` | понятие | доказано | code:todoc-adapters-formats-markdown::section_bounds | агент, 2-й проход | `term:todoc-anchor` |
| C-026 | JSON Pointer RFC 6901 | `#section:14. Глоссарий` | понятие | доказано | code:todoc-adapters-formats-jsonfmt::resolve_pointer | агент, 2-й проход | `term:todoc-json-pointer` |
| C-027 | QuerySpec {entity_type, filters, limit} | `#section:14. Глоссарий` | понятие | доказано | code:todoc-application-query::query_records | агент, 2-й проход | `term:todoc-query-spec` |
| C-028 | Бюджет — предел символов Unicode полезного текста | `#section:14. Глоссарий` | понятие | доказано | code:todoc-application-read::fit_search_items | агент, 2-й проход | `term:todoc-budget` |
| C-029 | relevance_method — метод ранжирования | `#section:14. Глоссарий` | понятие | доказано | code:todoc-application-search::search_documents («lexical») | агент, 2-й проход | `term:todoc-relevance-method` |
| C-030 | Hard-excludes: .todoc, .git, __pycache__, node_modules, .obsidian, .venv, venv, tmp_kb_skills_audit | `#section:14. Глоссарий` | понятие | доказано | code:todoc-adapters-filesystem-scanner::scan_dataset (`HARD_EXCLUDE_DIRS`) | агент, 2-й проход | `term:todoc-hard-excludes` |
| C-031 | Containment — проверка области операции относительно DATA_ROOT | `#section:14. Глоссарий` | понятие | доказано | code:todoc-application-policy::assert_within_root | агент, 2-й проход | `term:todoc-containment` |
| C-032 | AFTER-план — *.after.md | `#section:14. Глоссарий` | понятие | доказано | cli:explain-path plan/after/mcp-adapter.after.md → 0 «after_plan» | агент, 2-й проход | `term:todoc-after-plan` |
| C-033 | Курсор привязан к запросу и снимку источников | `#section:14. Глоссарий` | понятие | доказано | code:todoc-application-paging::next_page_cursor | агент, 2-й проход | `term:todoc-cursor` |
| C-034 | Порт хранения — контракт с подставляемым адаптером | `#section:14. Глоссарий` | понятие | доказано | code:todoc-ports-history::HistoryBackend | агент, 2-й проход | `term:todoc-storage-port` |
| C-035 | Фильтр метаданных вычисляется до пагинации | `#section:14. Глоссарий` | понятие | доказано | code:todoc-application-filters::matches_conditions | агент, 2-й проход | `term:todoc-metadata-filter` |
| C-036 | MVP — валидатор, записи, поиск, чтение | `#section:Сокращения` | понятие | — | понятие | агент, 2-й проход | `term:todoc-mvp` |
| C-037 | MOC — страница-оглавление | `#section:Сокращения` | понятие | — | понятие | агент, 2-й проход | `term:todoc-moc` |
| C-038 | ADR — запись архитектурного решения | `#section:Сокращения` | понятие | — | понятие | агент, 2-й проход | `term:todoc-adr` |
| C-039 | RFC 6901 / 6902 — JSON Pointer / JSON Patch | `#section:Сокращения` | понятие | частично | JSON Patch в коде не используется (поиск «6902», «json_patch» в src — 0) | агент, 2-й проход | 6901 — синоним в `term:todoc-json-pointer`; 6902 — отброшено: не используется |
| C-040 | P0/P1/P2 — приоритеты дефектов | `#section:Сокращения` | понятие | — | понятие | агент, 2-й проход | `term:todoc-bug-priority` |
| C-041 | allowed_statuses — закрытый набор статусов doc_type | `#section:Сокращения` | понятие | доказано | code:todoc-typing-system-descriptors::status_phase | агент, 2-й проход | `term:todoc-allowed-statuses` |
| C-042 | status_phases — open/deferred/done/dropped, иначе unknown | `#section:Сокращения` | понятие | доказано | code:todoc-typing-system-descriptors::status_phase | агент, 2-й проход | `term:todoc-status-phases` |
| C-043 | derived-артефакт — файл с derived_from (flow render --write, interop export) | `#section:Сокращения` | понятие | опровергнуто частично | `interop export` больше не пишет в базу: `cli:interop export --help → 0 «выгрузки в базе не хранятся»` | агент, 2-й проход | `term:todoc-derived-artifact` без interop export (описательное — исправлено) |
| C-044 | re-anchor — перепривязка якоря derived_from (BUG-011) | `#section:Сокращения` | понятие | доказано | code:todoc-application-staleness::plan_reanchor | агент, 2-й проход | `term:todoc-re-anchor`; ссылка на BUG-011 — история, отброшена |
| C-045 | friction — класс влияния бага (agent_impact) | `#section:Сокращения` | понятие | доказано | бланк `bug_report` (`template.md`, `agent_impact`) | агент, 2-й проход | `term:todoc-agent-impact` |
| C-046 | DESIGN-Q — дизайн-вопрос, не дефект | `#section:Сокращения` | понятие | — | понятие | агент, 2-й проход | `term:todoc-design-q` |
| C-047 | vault — хранилище skills/; секции — префиксы путей; мьют — !-префикс | `#section:Сокращения` | понятие | частично | code:todoc-application-skills::build_skills_tree — хранилище теперь `harness/skills/`, разделы — подпапки с `.config.json`; `!` подтверждён (`skill_manager/scan.py`) | агент, 2-й проход | `term:todoc-vault` |
| C-048 | диспетчер-скил — пакет todoc/, ставится skills attach | `#section:Сокращения` | понятие | доказано | code:todoc-application-skills::plan_attach | агент, 2-й проход | `term:todoc-entry-skill` |
| C-049 | state.json — стейт агента в .todoc/, v1 — context.current_project | `#section:Сокращения` | понятие | доказано | code:todoc-application-state::load_state; `CURRENT_KEY` в project_scope | агент, 2-й проход | `term:todoc-agent-state` |
| C-050 | u-graph — граф связей записи с undo (records undo-relation) | `#section:Сокращения` | понятие | частично | code:todoc-application-write::plan_undo_relation есть; название «u-graph» в коде и CLI не встречается | агент, 2-й проход | отброшено как термин: команда `records undo-relation` описана в справочнике CLI |
| C-051 | ASL / DMN 1.3 / Rasa NLU — форматы интероп-экспортов | `#section:Сокращения` | понятие | доказано | code:todoc-application-interop::flow_to_asl, rule_to_dmn, terms_to_rasa | агент, 2-й проход | `term:todoc-interop-formats` |
| C-052 | CAS — сравнение хэша перед записью (expected_hash) | `#section:Сокращения` | понятие | доказано | code:todoc-domain-models::WritePlan | агент, 2-й проход | `term:todoc-cas` |
| C-053 | терминальный статус — done только по явной фразе пользователя | `#section:Сокращения` | понятие | частично | code:todoc-typing-system-descriptors::terminal_statuses; исключение — `bug_acceptance --close-fixed` | агент, 2-й проход | `term:todoc-terminal-status` с исключением |

### `docs/state/06-validation-and-diagnostics.md` → `todoc/state/06-validation-and-diagnostics.md`

Вид — `state_doc` (сквозное: валидация). Документ — сам целевой: остаётся в `state/` и правится по
находкам. Таблица кодов — справочник, генерируется из кода, поэтому снята.

| № | Утверждение | Якорь | Вид | Вердикт | Доказательство | Проверил | Куда легло |
|---|---|---|---|---|---|---|---|
| C-054 | `check-config` проверяет загрузку конфигурации, правил и типов | `#section:06. Валидация и диагностики` | как-работает | доказано | cli:check-config → 0 «ok» | агент, 2-й проход | остаётся в `state/06` |
| C-055 | `check` и `validate --all` применяют правила, проверяют структуры, схемы, ссылки, записи и отношения | `#section:06. Валидация и диагностики` | как-работает | доказано | code:todoc-application-validator::validate_dataset | агент, 2-й проход | остаётся |
| C-056 | Хранилища скилов проверяет skill-manager; `validate --lint` добавляет `skills.lint_*` | `#section:06. Валидация и диагностики` | как-работает | доказано | code:todoc-application-validator::skills_lint_diagnostics; `cli:validate --help → 0 «skills.lint_*»` | агент, 2-й проход | остаётся |
| C-057 | `types metadata` показывает нарушения профиля документов | `#section:06. Валидация и диагностики` | как-работает | доказано | cli:types metadata → 0 «items» | агент, 2-й проход | остаётся |
| C-058 | `doctor --scope environment` пробует entrypoint, python, venv, encoding, data_root без `--root` | `#section:06. Валидация и диагностики` | как-работает | доказано | cli:doctor --scope environment → 0 «entrypoint» | агент, 2-й проход | остаётся |
| C-059 | `doctor --fix` готовит план ремонта индекса, `--apply` выполняет | `#section:06. Валидация и диагностики` | как-работает | доказано | cli:doctor --help → 0 «Preview rebuilding a missing, stale, or corrupt index» | агент, 2-й проход | остаётся |
| C-060 | Диагностика: code, severity, path, message; валидатор добавляет dataset_id, id, location, evidence, suggested_fixes | `#section:06. Валидация и диагностики` | как-работает | доказано | code:todoc-domain-models::Diagnostic; code:todoc-application-validator::stable_id | агент, 2-й проход | остаётся; поля — также `term:diagnostic` |
| C-061 | Коллекции могут выдавать более компактные сообщения | `#section:06. Валидация и диагностики` | как-работает | нет доказательств | неясно, о каких коллекциях речь; формы сообщения у индекса и валидатора одинаковые | агент, 2-й проход | отброшено: расплывчато, проверить нельзя |
| C-062 | `data.meta.complete` указывает, завершён ли обход | `#section:06. Валидация и диагностики` | как-работает | частично | у `validate` поля нет (`data.meta` = command, scope); есть у списков: `cli:docs list → 0 «complete»` | агент, 2-й проход | убрано из `state/06`: то же сказано в `state/07` для выборок |
| C-063 | Таблица 20 кодов с причинами (config.*, markdown.*, folder.*, planning.*, agent_flow.*, write.*, index.*, history.*) | `#section:06. Валидация и диагностики` | справочник | доказано | все коды есть среди записей `diagnostic` (сверка аудита переноса, Н8) | агент, 2-й проход | не переносится: таблица в `state/06` заменена ссылкой на [справочник диагностик](../references/diagnostics.md) |
| C-064 | `markdown.front_matter.duplicate_key`: действует последнее значение (BUG-084) | `#section:06. Валидация и диагностики` | как-работает | доказано | code:todoc-adapters-formats-markdown::parse_markdown («last wins») | агент, 2-й проход | справочник диагностик (подсказка кода); BUG-084 — история |
| C-065 | Неблокирующие коды `NON_BLOCKING_CODES` и отказ писателей только по `blocking_errors` | `#section:06. Валидация и диагностики` | как-работает | доказано | code:todoc-application-placement::blocking_errors | агент, 2-й проход | остаётся; дополнено из строки таблицы (`suggested_fixes` с `docs move`) |
| C-066 | `guidance`: каталог ru.json, `compact` в обычном ответе, `on_error` с подсказками по кодам; неизвестный код — общая подсказка | `#section:06. Валидация и диагностики` | как-работает | доказано | code:todoc-output-guidance::guidance_for (`catalog.get(code, catalog["usage.error"])`) | агент, 2-й проход | остаётся |
| C-067 | `fix --diagnostic` использует предложенный фикс; повтор доказательства в строке делает фикс неоднозначным | `#section:06. Валидация и диагностики` | как-работает | доказано | cli:fix --preview → «fix.cannot_apply» (Link evidence is missing or ambiguous), когда в строке два одинаковых `[b](sub/b.md)`; с одним — `plan_hash`, затем `--apply --if-hash` → ok (проба на временной базе); код: `lines[line-1].count(evidence) != 1` в `src/todoc/cli.py` | агент, 2-й проход | остаётся; формулировка уточнена кодом отказа |

### `docs/plan/constitution.md` → `todoc/constitution/constitution.md`

Вид — `constitution`. Документ целевой: нормативный, остаётся на месте. Приём закрывает находку Н3
[аудита переноса](docs-migration-audit.md): из 85 идентификаторов прослеживались 2.

Что сделано:

- 77 пунктов P, FR, NFR сверены с кодом пробами CLI и чтением кода; итог — новый документ
  [прослеживание конституции](../constitution/traceability.md) (тип `inventory`): есть 53,
  частично 11, иначе 6, нет 7 (все 7 — SHOULD/MAY или этапы после MVP);
- пробы на временных базах: два `--root` у `check`/`validate`/`scan`/`status` дают
  `result.datasets[]` по `dataset_id`, у `docs search` — отказ `docs.multiple_roots` (FR-1.5);
- решения Q14 и Q15 жили только в таблице конституции и в баг-репортах DESIGN-Q01/Q02 —
  оформлены [ADR-0015](../adr/0015-status-basis.md) и [ADR-0016](../adr/0016-save-plan.md);
- глоссарий §15: 9 терминов уже были страницами, 5 добавлены (`format`, `record`, `object-ref`,
  `bounded-projection`, `trusted-workflow`), OKF отброшен — в коде его нет;
- ссылки на ADR добавлены в `HOME.md` и `arc42.md`.

Расхождения текста с кодом (в конституции не правились, решение владельца):

| # | Пункт | Текст | Код |
|---|---|---|---|
| Р1 | §6.4 и §6.5 | FR-5.3, FR-5.4 встречаются дважды | — (дубль идентификаторов) |
| Р2 | Q1, NFR-6 | Python `>=3.12` | `requires-python = ">=3.11"` |
| Р3 | FR-3.8, Q2 | конфиг папки `.todoc.json` | `.config.json`, прежнее имя принимается |
| Р4 | FR-4.4 | диалект CSV не угадывается | `_detect_dialect` угадывает без диагностики |
| Р5 | NFR-5 | CI | ADR-0006: гейты локально |
| Р6 | FR-3.6 | `ui`, `agent_instructions` | `prompts/` на каждую CRUD-операцию; `ui` нет |

Ещё три пункта сделаны иначе, но это развитие, а не ошибка: FR-1.6 (вместо режимов вложенности —
проекты), FR-3.5 (список зарезервированных имён шире), FR-12.2 (экспорт — ASL, DMN, Rasa).
Записи `requirement` по-прежнему ссылаются на спеки, а не на пункты конституции; связь теперь
идёт через возможность в прослеживании.

## Проверка вопросом

### `state/14-glossary.md`

| Вопрос | Ответ через CLI | Вызов | Верно |
|---|---|---|---|
| Какой вес у правила по front matter и по главному файлу папки? | 200 и 150 | `docs search --query "специфичность правила" --doc-type glossary_entry` → `specificity.md` | да |
| Какие значения у `rule_source`? | `rule:<id>`, `reserved`, `default`, `ambiguous` | `docs search --query rule_source --doc-type glossary_entry` | да |
| К чему привязан курсор страницы? | к запросу и снимку источников | `docs search --query "курсор страницы" --doc-type glossary_entry` | да |
| Какие папки обход пропускает всегда? | `.todoc`, `.git`, `__pycache__`, `node_modules`, `.obsidian`, `.venv`, `venv`, `tmp_kb_skills_audit` | `docs search --query "жёсткие исключения" --doc-type glossary_entry` | да |
| Что делает `--if-hash`? | применяет запись только при совпавшем хэше, иначе `write.hash_mismatch` | `docs search --query "проверка хэша перед записью" --doc-type glossary_entry` → `cas.md` | да |
| Как отключить скил в хранилище? | префикс `!` в имени папки | `docs search --query "хранилище скилов" --doc-type glossary_entry` → `vault.md` | да |
| Кто ставит терминальный статус? | только по явной фразе пользователя; баг — пробой `--close-fixed` | `docs search --query "терминальный статус" --doc-type glossary_entry` | да |
| Где лежит текущее поколение индекса? | `.todoc/index/current/`, указатель `CURRENT.json` | `docs search --query "поколение индекса" --doc-type glossary_entry` | да |

Результат: 8 из 8.

### `state/06-validation-and-diagnostics.md`

| Вопрос | Ответ через CLI | Вызов | Верно |
|---|---|---|---|
| Какие коды не блокируют писателей? | `folder.doc_type_not_allowed`, `planning.context_duplicate`, `planning.task_ref_unresolved`, `planning.task_misplaced` | `docs read --id doc:projects/todoc/state/06-validation-and-diagnostics.md` | да |
| Что делать с `markdown.front_matter.duplicate_key`? | оставить одну строку ключа и `sync` | `docs search --query duplicate_key` → справочник диагностик | да |
| Что проверяет `doctor --scope environment`? | entrypoint, python, venv, encoding, data_root | `docs read … --section "06. Валидация и диагностики"` | да |
| Когда `fix` отказывает? | доказательство повторено в строке — `fix.cannot_apply` | `docs search --query fix.cannot_apply` | да |
| Где полный список кодов? | `references/diagnostics.md`, записи `diagnostic` | `docs search --query "справочник диагностик"` | да |

Результат: 5 из 5.

### `plan/constitution.md`

| Вопрос | Ответ через CLI | Вызов | Верно |
|---|---|---|---|
| Что такое ObjectRef? | ссылка `{kind, id}` в поле `relations` | `docs search --query ObjectRef --doc-type glossary_entry` → `object-ref.md` | да, после правки: сначала 0 найдено — псевдонимы были только в записи; на страницы добавлена строка «Другие названия» |
| Почему закрытие без фразы не блокируется? | вариант «предупреждение», G1 | `docs search --query "основание терминального статуса" --doc-type adr` → ADR-0015 | да |
| Как не вводить команду дважды при записи? | `--save-plan` + `plan apply --plan-file` | `docs search --query "сохранённый предпросмотр" --doc-type adr` → ADR-0016 | да |
| Где реализован FR-5.8? | `docs read` с `--section`…`--budget` | `docs search --query FR-5.8 --doc-type inventory` → прослеживание | да; без `--doc-type` — 961 совпадение, номер режется на токены |
| Какой минимальный Python? | `>=3.11`, конституция советует 3.12 | `docs search --query "минимальный Python" --doc-type inventory` | да |
| Что ядро делает с `trusted_workflows`? | ключ пишется `init`, движок не читает | `docs search --query trusted_workflows --doc-type glossary_entry` | да |

Результат: 6 из 6 (один — после исправления страниц).

## Действия

1. Остальные 61 источник — очередь `work_queue:todoc-docs-intake` (по флоу `doc-intake-one`).
2. Владельцу — расхождения Р1–Р6 конституции.
3. Страница [глоссарий ядра](../../core/glossary/glossary.md) пока собрана скриптом из записей;
   генератор `gen_code_docs.py glossary` — задача волны 6.
