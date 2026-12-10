---
id: doc:projects/todoc/audits/docs-migration-audit.md
title: "Аудит переноса docs/ в демо: 64 документа"
doc_type: audit_report
status: active
lang: ru
created: 2026-12-06
updated: 2026-12-09
tags: [audits, audit-report, docs-migration]
---

# Аудит переноса `docs/` в демо: 64 документа

Сверка каждого исходного документа из снимка `docs/` (коммит `1a2d5bc`, восстановлен рядом с
демо) с его двойником в `demo/projects/`. Проверено три вещи: не потерян ли текст, верно ли
извлечены сущности и процессы в записи и спеки, и покрыты ли темы пользовательской и
разработческой документацией.

## Охват и метод

- **Пары.** 64 исходника. Двойник находится по `repo_source` в шапке. У 62 документов он есть.
  `state/02-cli-architecture.md` переехал под старым именем `docs/state/02-architecture.md`
  (git видит копию с похожестью 97 %). `state/cli.md` заменён генерируемым `references/cli/`.
- **Текст.** Перед сравнением снята шапка, а адреса ссылок приведены к виду `](…)`. Затем
  посчитаны исходные строки, которых нет в двойнике, и выполнен пословный `git diff --word-diff`.
  Его прочитаны все пары, где есть пропавшие строки или изменился объём.
- **Сущности.** Сверены с записями: глоссарий ↔ `term` + `core/glossary/`, коды из
  `state/06` ↔ `diagnostic`, профили конкурентов ↔ `competitor`, требования конституции ↔
  `requirement`/`specs/`, числа ↔ `metric`, руководства ↔ `guide`, процессы ↔ `agent_flow`.
- **Покрытие.** Темы `state/*` сопоставлены со спеками (`specs/*/spec.md`, раздел
  «Источники»), с `user/{tutorials,howto,explanation,troubleshooting}`, с `references/` и с
  `architecture/`.
- **Код.** Смысловое изменение `state/19` сверено с `src/todoc/cli.py`
  (`interop export --help`, ветка `--write`).

## Вердикт

Текст переехал **без потерь**: 43 документа перенесены дословно, 13 обновлены под текущий код,
5 дополнены (волны 17–18, проекты), 2 переложены в новый вид без потери фактов. Исключение —
полный справочник CLI. При замене `state/cli.md` генерируемыми страницами пропали значения
выбора, диапазоны и умолчания части опций, а также описание общих опций (Н1).

Извлечение сущностей **неполное**, хотя сами исходные тексты сохранены целиком. 21 из 35
терминов глоссария не стали страницами глоссария (Н2). Требования конституции не
прослеживаются в записи `requirement` (Н3). Часть профилей конкурентов не стала записями
(Н4). Записи `metric` устарели (Н5). У части перенесённых документов нет записи `document`
или `guide` (Н6).

## Пофайловый вердикт

| Исходник (`docs/…`) | Двойник (`demo/projects/…`) | Символов | Вердикт | Что изменилось |
|---|---|---|---|---|
| `cliaudit.md` | `todoc/archive/audits/cliaudit.md` | 22922 → 22923 | дословно | изменились только адреса ссылок и шапка |
| `guides/cli-for-agents.md` | `core/guides/cli-for-agents.md` | 60164 → 60164 | дословно | изменились только адреса ссылок и шапка |
| `guides/markdown-knowledge-for-agents.md` | `core/guides/markdown-knowledge-base.md` | 121177 → 121177 | дословно | изменились только адреса ссылок и шапка |
| `guides/mcp-for-agents.md` | `core/guides/mcp-for-agents.md` | 58282 → 58282 | дословно | изменились только адреса ссылок и шапка |
| `guides/python-api-for-agents.md` | `core/guides/python-api-for-agents.md` | 87896 → 89656 | обновлён | обновлён: пути после переезда в `core`; уточнено, что `check_drift()` охватывает только витрины `flow_doc` |
| `installation.md` | `todoc/user/tutorials/installation.md` | 6805 → 7214 | переложен | переложен по Diátaxis (tutorial: «Что получится / Перед началом / Шаги / Что дальше»), содержание сохранено |
| `plan/competitive-analysis.md` | `todoc/.research/competitive-analysis.md` | 74599 → 74625 | дословно | изменились только адреса ссылок и шапка |
| `plan/constitution.md` | `todoc/constitution/constitution.md` | 90053 → 90774 | обновлён | обновлены ссылки и дерево репозитория (`docs/` — только карта); добавлены [[constitution#q-terminal-status\|Q14]]/[[constitution#q-review-first-cost\|Q15]] (`status_basis`, `--save-plan`/`plan apply`) |
| `plan/engineering-draft.md` | `todoc/.research/engineering-plan.md` | 156792 → 156714 | дословно | изменились только адреса ссылок и шапка |
| `plan/history-and-changes.md` | `todoc/archive/plan/history-and-changes.md` | 59765 → 59953 | дословно | изменились только адреса ссылок и шапка |
| `plan/implementation-plan.md` | `todoc/archive/plan/implementation-plan.md` | 103714 → 103874 | обновлён | один путь: `notes/token-economy.md` → `references/token-economy.md` |
| `plan/mcp-adapter.after.md` | `todoc/plan/after/mcp-adapter.after.md` | 84169 → 84235 | дословно | изменились только адреса ссылок и шапка |
| `plan/memory-llm-wiki.after.md` | `todoc/plan/after/memory-llm-wiki.after.md` | 11352 → 11406 | дословно | изменились только адреса ссылок и шапка |
| `plan/plugins-formats-import.after.md` | `todoc/plan/after/plugins-formats-import.after.md` | 9424 → 9478 | дословно | изменились только адреса ссылок и шапка |
| `plan/search-embeddings-vector.after.md` | `todoc/plan/after/search-embeddings-vector.after.md` | 8799 → 8853 | дословно | изменились только адреса ссылок и шапка |
| `plan/sync-collab-export.after.md` | `todoc/plan/after/sync-collab-export.after.md` | 7748 → 7802 | дословно | изменились только адреса ссылок и шапка |
| `plan/todoc-master-refactoring-plan.md` | `todoc/archive/plan/todoc-master-refactoring-plan.md` | 42071 → 42065 | дословно | изменились только адреса ссылок и шапка |
| `plan/web-ui.after.md` | `todoc/plan/after/web-ui.after.md` | 7821 → 7875 | дословно | изменились только адреса ссылок и шапка |
| `refactoring-cli/01-baseline-verification.md` | `todoc/archive/refactoring-cli/01-baseline-verification.md` | 3003 → 3004 | дословно | изменились только адреса ссылок и шапка |
| `refactoring-cli/02-utf8-transport-launcher.md` | `todoc/archive/refactoring-cli/02-utf8-transport-launcher.md` | 3027 → 3028 | дословно | изменились только адреса ссылок и шапка |
| `refactoring-cli/03-unified-path-policy.md` | `todoc/archive/refactoring-cli/03-unified-path-policy.md` | 3148 → 3149 | дословно | изменились только адреса ссылок и шапка |
| `refactoring-cli/04-contract-tests-golden.md` | `todoc/archive/refactoring-cli/04-contract-tests-golden.md` | 2967 → 2968 | дословно | изменились только адреса ссылок и шапка |
| `refactoring-cli/05-capability-registry.md` | `todoc/archive/refactoring-cli/05-capability-registry.md` | 5096 → 5097 | дословно | изменились только адреса ссылок и шапка |
| `refactoring-cli/06-storage-seams.md` | `todoc/archive/refactoring-cli/06-storage-seams.md` | 3154 → 3155 | дословно | изменились только адреса ссылок и шапка |
| `refactoring-cli/07-unified-output-and-exit-codes.md` | `todoc/archive/refactoring-cli/07-unified-output-and-exit-codes.md` | 2668 → 2669 | дословно | изменились только адреса ссылок и шапка |
| `refactoring-cli/08-guidance-i18n-catalog.md` | `todoc/archive/refactoring-cli/08-guidance-i18n-catalog.md` | 2916 → 2917 | дословно | изменились только адреса ссылок и шапка |
| `refactoring-cli/09-logic-out-of-cli-admin.md` | `todoc/archive/refactoring-cli/09-logic-out-of-cli-admin.md` | 3234 → 3235 | дословно | изменились только адреса ссылок и шапка |
| `refactoring-cli/10-logic-out-of-cli-read.md` | `todoc/archive/refactoring-cli/10-logic-out-of-cli-read.md` | 2914 → 2915 | дословно | изменились только адреса ссылок и шапка |
| `refactoring-cli/11-logic-out-of-cli-write.md` | `todoc/archive/refactoring-cli/11-logic-out-of-cli-write.md` | 2832 → 2833 | дословно | изменились только адреса ссылок и шапка |
| `refactoring-cli/12-logic-out-of-cli-history.md` | `todoc/archive/refactoring-cli/12-logic-out-of-cli-history.md` | 3008 → 3009 | дословно | изменились только адреса ссылок и шапка |
| `refactoring-cli/13-filters-search-ranking-modules.md` | `todoc/archive/refactoring-cli/13-filters-search-ranking-modules.md` | 3538 → 3539 | дословно | изменились только адреса ссылок и шапка |
| `refactoring-cli/14-module-config-system.md` | `todoc/archive/refactoring-cli/14-module-config-system.md` | 3614 → 3615 | дословно | изменились только адреса ссылок и шапка |
| `refactoring-cli/15-final-gates-documentation.md` | `todoc/archive/refactoring-cli/15-final-gates-documentation.md` | 3721 → 3722 | дословно | изменились только адреса ссылок и шапка |
| `refactoring-cli/16-cruft-and-removal.md` | `todoc/archive/refactoring-cli/16-cruft-and-removal.md` | 19388 → 19389 | дословно | изменились только адреса ссылок и шапка |
| `refactoring-cli/17-python-agent-api-ptc.md` | `todoc/archive/refactoring-cli/17-python-agent-api-ptc.md` | 10371 → 10385 | дословно | изменились только адреса ссылок и шапка |
| `refactoring-cli/README.md` | `todoc/archive/refactoring-cli/README.md` | 30756 → 30757 | дословно | изменились только адреса ссылок и шапка |
| `refactoring-cli/baseline-results.md` | `todoc/archive/refactoring-cli/baseline-results.md` | 2447 → 2448 | дословно | изменились только адреса ссылок и шапка |
| `refactoring-cli/final-report.md` | `todoc/archive/refactoring-cli/final-report.md` | 6888 → 6889 | дословно | изменились только адреса ссылок и шапка |
| `research/cli-architecture-refactoring.md` | `todoc/.research/cli-architecture-refactoring.md` | 78627 → 78644 | дословно | изменились только адреса ссылок и шапка |
| `research/knowledge-base-comparative-audit.md` | `todoc/.research/comparative-audit.md` | 21160 → 21151 | дословно | изменились только адреса ссылок и шапка |
| `research/mcp-cli-agents.md` | `todoc/.research/mcp-cli-agents-research.md` | 55411 → 55411 | дословно | изменились только адреса ссылок и шапка |
| `research/programmatic-tool-calling-and-python-api.md` | `todoc/.research/programmatic-tool-calling-and-python-api.md` | 51487 → 52377 | обновлён | один путь: `notes/token-economy.md` → `references/token-economy.md` |
| `state/01-overview.md` | `todoc/state/01-overview.md` | 1581 → 1661 | обновлён | счётчик «99 команд» заменён ссылками на счётчики HOME и `references/cli/` |
| `state/02-cli-architecture.md` | `todoc/state/02-cli-architecture.md` | 10388 → 10389 | дословно | изменились только адреса ссылок и шапка |
| `state/03-cli-reference.md` | `todoc/state/03-cli-reference.md` | 24038 → 24214 | обновлён | счётчик «99 команд» заменён ссылками на счётчики HOME и `references/cli/` |
| `state/04-config-and-types.md` | `todoc/state/04-config-and-types.md` | 7296 → 10581 | дополнен | дополнен: `allowed_doc_types`, `RESERVED_DIR_TYPES`, папка плана `main_doc_type`, виды `task_context`/`agent_role` (волна 18) |
| `state/05-formats.md` | `todoc/state/05-formats.md` | 1512 → 1513 | дословно | изменились только адреса ссылок и шапка |
| `state/06-validation-and-diagnostics.md` | `todoc/state/06-validation-and-diagnostics.md` | 3793 → 5406 | дополнен | дополнен: `folder.doc_type_not_allowed`, `planning.*`, `agent_flow.*`, `NON_BLOCKING_CODES` |
| `state/07-search-and-read.md` | `todoc/state/07-search-and-read.md` | 12485 → 12564 | обновлён | id примеров стали `doc:projects/todoc/archive/plan/…`, добавлен `--project todoc` |
| `state/08-records-and-relations.md` | `todoc/state/08-records-and-relations.md` | 7396 → 8151 | дополнен | дополнен разделом «Задача плана (`task` 0.2)» |
| `state/09-storage-and-index.md` | `todoc/state/09-storage-and-index.md` | 14465 → 14571 | обновлён | ссылки ведут на страницы CLI по группам |
| `state/10-testing-and-quality.md` | `todoc/state/10-testing-and-quality.md` | 3659 → 4116 | обновлён | `render_cli_reference`/`refresh_demo_state` заменены на `gen_code_docs.py all --check` и `counters --check` |
| `state/11-known-issues.md` | `todoc/state/11-known-issues.md` | 16468 → 16286 | дословно | изменились только адреса ссылок и шапка |
| `state/12-agent-operations.md` | `todoc/state/12-agent-operations.md` | 2383 → 4639 | дополнен | дополнен: проекты и окно, «Задача командой», баг-репорты и `--close-fixed` |
| `state/13-demo-dataset.md` | `todoc/state/13-demo-dataset.md` | 1903 → 3824 | обновлён | переписан под 5 проектов: 1949 документов, 1347 записей, 33/43/33/21 типов; ссылки на «Экспорты» сняты вместе с экспортами |
| `state/14-glossary.md` | `todoc/state/14-glossary.md` | 5852 → 5878 | дословно | изменились только адреса ссылок и шапка |
| `state/15-benchmark.md` | `todoc/audits/benchmark.md` | 1122 → 1920 | переложен | переложен в `audit_report` (Охват/Вердикт/Находки/Действия); K19, K22 0,89/0,86/0,96, K27, 3654 Б/1077 токенов, 29,9/30 на месте |
| `state/16-leftovers-report.md` | `todoc/state/16-leftovers-report.md` | 1328 → 1323 | дословно | изменились только адреса ссылок и шапка |
| `state/17-skills-and-vault.md` | `todoc/state/17-skills-and-vault.md` | 8197 → 9437 | дополнен | дополнен: флоу `team-task` и роли, `tools/gen_kilo_agents.py` |
| `state/18-agent-state-and-context.md` | `todoc/state/18-agent-state-and-context.md` | 2185 → 2250 | обновлён | ссылки ведут на страницы CLI по группам |
| `state/19-interop-exports.md` | `todoc/state/19-interop-exports.md` | 3514 → 3629 | обновлён | смысловое обновление: тип `export`, `demo/exports/`, `derived_from` выгрузок сняты; запись только вне базы (`interop.write_inside_dataset`), `--apply --if-hash`, `write.hash_mismatch`, `anchors` в ответе — сверено с `src/todoc/cli.py` |
| `state/README.md` | `todoc/state/README.md` | 4596 → 5236 | обновлён | обновлены ссылки, шаги `bug_acceptance --close-fixed` и `gen_code_docs` |
| `state/audit-implementation-2026-11-24.md` | `todoc/archive/audits/audit-implementation-2026-11-24.md` | 25497 → 25507 | дословно | изменились только адреса ссылок и шапка |
| `state/cli.md` | `todoc/references/cli/*.md` (19 страниц, генерируются) | 3783 строки `--help` → таблицы | **заменён, частичная потеря** | см. находку Н1 |

Отдельно: `archive/plan/audit-implementation.md` (`repo_source: docs/plan/audit-implementation.md`)
в снимке отсутствует — к `1a2d5bc` он уже лежал в демо как `demo/plan/audit-implementation.md`.
С той версией текст совпадает дословно.

## Находки

| Утверждение | Вердикт | Доказательство | Действие |
|---|---|---|---|
| Н1. Справочник CLI `references/cli/*.md` содержит всё, что было в `state/cli.md` | **опровергнуто частично** | Все 108 конечных команд и их собственные опции на месте; добавлены назначение, эффект, область и форматы. Но генератор (`tools/gen_code_docs.py`, `collect_commands`) не сохраняет значения `choice` (`--kind [dmn\|asl\|rasa]` стал `choice`; в исходнике 157 таких опций), диапазоны (`INTEGER RANGE 1<=x<=1000`, 46 опций) и часть умолчаний (`--budget` 8000 стал «—»). Общие опции (`--root`, `--output`, `--project`, `--projects`, `--all-projects`, `--no-core`, `--log-*`, `--session-id`, `--no-input`) на страницах не описаны: есть только отсылка к `facts.common_options` записей | Сохранять `choices`, `min`/`max` и `show_default` в `facts.parameters`; выводить их в колонке «Тип»; добавить раздел «Общие опции» в `references/cli/README.md` |
| Н2. Термины глоссария извлечены в сущности | частично | `state/14-glossary.md` перенесён дословно (35 терминов), но записей `term` и страниц `core/glossary/` только 10. Без страницы остались `dataset_id`, маска glob v1, специфичность, `rule_source`, кэш парсинга, `atomic_write`, `document_id`, `record_id`, wikilink, front matter, якорь, JSON Pointer, QuerySpec, бюджет, `relevance_method`, hard-excludes, containment, AFTER-план, курсор, порт хранения, фильтр метаданных | Дополнить глоссарий ядра, хотя бы терминами, на которые ссылаются спеки и пользовательские страницы |
| Н3. Требования конституции (FR/NFR) прослеживаются в `requirement` | опровергнуто | В конституции 85 идентификаторов (P, FR, NFR); в `specs/` и в 71 записи `requirement` встречаются 2. Спеки написаны по `state/*` (поле «Источники»), а нумерация `req-NNN` своя | Добавить в записи `requirement` ссылку на пункт конституции (`source_anchor`) или таблицу соответствия FR → capability |
| Н4. Профили конкурентов извлечены в `competitor` | частично | 30 записей против профилей §4 `competitive-analysis`. Нет Dataview/Tasks, Cognee/Supermemory/mcp-memory-service, NotebookLM, Notion, Anytype/AFFiNE/AppFlowy. Сам анализ лежит в `.research/` дословно | Решить, нужны ли записи для этих профилей |
| Н5. Записи `metric` отражают текущее состояние | опровергнуто | `metric:commands` = 26, `tests-passed` = 419, `doc-types` = 19, `demo-documents` = 91. В `state/13` и HOME — 108 команд, 43 вида документов, 1949 документов. Записи созданы до переноса (`adea4ea`), перенос их не трогал | Пересчитать или пометить как историческую выборку бенчмарка |
| Н6. У каждого перенесённого документа есть запись-двойник | частично | 32 из 63 двойников без записи `document`/`guide`: 24 в `archive/`, 2 в `.research/`, а также `state/16`–`19`, `core/guides/python-api-for-agents.md` (руководств 4, записей `guide` 3) и `user/tutorials/installation.md` | Как минимум добавить `guide:guide-python-api` |
| Н7. Смысловое изменение `state/19` совпадает с кодом | доказано | `todoc interop export --help`: без `--write` артефакт в ответе; запись только вне базы (`interop.write_inside_dataset`, `EXIT_USAGE`), `--preview` → `--apply --if-hash`, `write.hash_mismatch`; результат `{kind, record_id, id, artifact, anchors}`; `demo/exports/` и тип `export` отсутствуют | нет |
| Н8. Коды диагностики из `state/06` есть в записях `diagnostic` | доказано | Все 35 кодов из старой и новой версий `state/06` найдены среди 395 записей; три «непопадания» — имена полей (`props.agent`, `location.field`, `data.meta.complete`) | нет |
| Н9. Процессы из документов оформлены флоу | доказано для действующих | 10 записей `agent_flow`: `team-task`, `task-exec`, `dev-lifecycle`, `doc-sync`, `plan-audit` и др. Процессы из `refactoring-cli/*` и `implementation-plan` завершены и лежат в `archive/` как история; флоу для них не нужны | нет |
| Н10. Темы `state/*` покрыты пользовательской и разработческой документацией | доказано с оговорками | 14 спек ссылаются на `state/03`–`09`, `12`, `17`–`19`. У пользователя есть how-to, tutorial или explanation по каждой рабочей теме (запись, поиск, записи, типы, валидация, история, окно, интероп, состояние, скилы). Спек нет для `state/01`, `02`, `10`, `11`, `13`, `14`, `16` — это обзор, архитектура (её покрывает `architecture/`), качество и справки; отдельной спеки им не нужно | нет |

## Действия

1. Н1 — доработать генератор справочника CLI (выборы, диапазоны, умолчания, общие опции) и
   перегенерировать `references/cli/`.
2. Н2, Н6 — дополнить глоссарий ядра и добавить запись `guide:guide-python-api`.
3. Н3 — связать `requirement` с пунктами конституции.
4. Н4, Н5 — решение владельца: расширять ли записи конкурентов и пересчитывать ли метрики.

Снимок `docs/` остаётся в репозитории как эталон для повторной сверки
([карта docs](https://github.com/sergey0002/todoc/blob/master/docs/README.md)).
