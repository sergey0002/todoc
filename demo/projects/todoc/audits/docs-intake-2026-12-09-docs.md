---
id: doc:projects/todoc/audits/docs-intake-2026-12-09-docs.md
title: "Журнал разбора: снимок docs/ (64 документа)"
doc_type: audit_report
lang: ru
created: 2026-12-09
updated: 2026-12-17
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
| `docs/cliaudit.md` | `c0315653e4bb` | `todoc/archive/audits/cliaudit.md` (удалена) | done |
| `docs/guides/cli-for-agents.md` | `672c68029750` | `core/guides/cli-for-agents.md` | done |
| `docs/guides/markdown-knowledge-for-agents.md` | `e49be191122e` | `core/guides/markdown-knowledge-base.md` | done |
| `docs/guides/mcp-for-agents.md` | `75025d142905` | `core/guides/mcp-for-agents.md` | done |
| `docs/guides/python-api-for-agents.md` | `79ae908ba8d2` | `core/guides/python-api-for-agents.md` | done |
| `docs/installation.md` | `3b6d7546dccc` | `todoc/user/tutorials/installation.md` | done |
| `docs/plan/competitive-analysis.md` | `72901672d125` | `todoc/.research/competitive-analysis.md` | done |
| `docs/plan/constitution.md` | `9b524423312d` | `todoc/constitution/constitution.md` | done |
| `docs/plan/engineering-draft.md` | `d0f7aa685ddd` | `todoc/.research/engineering-plan.md` | done |
| `docs/plan/history-and-changes.md` | `623378ffe9e9` | `todoc/archive/plan/history-and-changes.md` (удалена) | done |
| `docs/plan/implementation-plan.md` | `b32bc5b81f7a` | `todoc/archive/plan/implementation-plan.md` (удалена) | done |
| `docs/plan/mcp-adapter.after.md` | `04ca7b940117` | `todoc/plan/after/mcp-adapter.after.md` | done |
| `docs/plan/memory-llm-wiki.after.md` | `078a056a3238` | `todoc/plan/after/memory-llm-wiki.after.md` | done |
| `docs/plan/plugins-formats-import.after.md` | `b16ceabf4f2b` | `todoc/plan/after/plugins-formats-import.after.md` | done |
| `docs/plan/search-embeddings-vector.after.md` | `39f73acd3736` | `todoc/plan/after/search-embeddings-vector.after.md` | done |
| `docs/plan/sync-collab-export.after.md` | `8657d3c7dc5e` | `todoc/plan/after/sync-collab-export.after.md` | done |
| `docs/plan/todoc-master-refactoring-plan.md` | `d29e358d243f` | `todoc/archive/plan/todoc-master-refactoring-plan.md` (удалена) | done |
| `docs/plan/web-ui.after.md` | `76c7dc4e2114` | `todoc/plan/after/web-ui.after.md` | done |
| `docs/refactoring-cli/01-baseline-verification.md` | `890b3ba1311f` | `todoc/archive/refactoring-cli/01-baseline-verification.md` (удалена) | done |
| `docs/refactoring-cli/02-utf8-transport-launcher.md` | `fe6683b3b034` | `todoc/archive/refactoring-cli/02-utf8-transport-launcher.md` (удалена) | done |
| `docs/refactoring-cli/03-unified-path-policy.md` | `a178abd674ab` | `todoc/archive/refactoring-cli/03-unified-path-policy.md` (удалена) | done |
| `docs/refactoring-cli/04-contract-tests-golden.md` | `6f9e194c507a` | `todoc/archive/refactoring-cli/04-contract-tests-golden.md` (удалена) | done |
| `docs/refactoring-cli/05-capability-registry.md` | `143c5f03833e` | `todoc/archive/refactoring-cli/05-capability-registry.md` (удалена) | done |
| `docs/refactoring-cli/06-storage-seams.md` | `d1ae9049685b` | `todoc/archive/refactoring-cli/06-storage-seams.md` (удалена) | done |
| `docs/refactoring-cli/07-unified-output-and-exit-codes.md` | `f377d3cc390c` | `todoc/archive/refactoring-cli/07-unified-output-and-exit-codes.md` (удалена) | done |
| `docs/refactoring-cli/08-guidance-i18n-catalog.md` | `ea555acbdc1a` | `todoc/archive/refactoring-cli/08-guidance-i18n-catalog.md` (удалена) | done |
| `docs/refactoring-cli/09-logic-out-of-cli-admin.md` | `aac434e157fe` | `todoc/archive/refactoring-cli/09-logic-out-of-cli-admin.md` (удалена) | done |
| `docs/refactoring-cli/10-logic-out-of-cli-read.md` | `5e7de9a7455c` | `todoc/archive/refactoring-cli/10-logic-out-of-cli-read.md` (удалена) | done |
| `docs/refactoring-cli/11-logic-out-of-cli-write.md` | `d17af19cb305` | `todoc/archive/refactoring-cli/11-logic-out-of-cli-write.md` (удалена) | done |
| `docs/refactoring-cli/12-logic-out-of-cli-history.md` | `bab8ef4fdd27` | `todoc/archive/refactoring-cli/12-logic-out-of-cli-history.md` (удалена) | done |
| `docs/refactoring-cli/13-filters-search-ranking-modules.md` | `bcc901ec8764` | `todoc/archive/refactoring-cli/13-filters-search-ranking-modules.md` (удалена) | done |
| `docs/refactoring-cli/14-module-config-system.md` | `677a7c2ccabf` | `todoc/archive/refactoring-cli/14-module-config-system.md` (удалена) | done |
| `docs/refactoring-cli/15-final-gates-documentation.md` | `7fb6d448b631` | `todoc/archive/refactoring-cli/15-final-gates-documentation.md` (удалена) | done |
| `docs/refactoring-cli/16-cruft-and-removal.md` | `671358fff203` | `todoc/archive/refactoring-cli/16-cruft-and-removal.md` (удалена) | done |
| `docs/refactoring-cli/17-python-agent-api-ptc.md` | `4740c988dce3` | `todoc/archive/refactoring-cli/17-python-agent-api-ptc.md` (удалена) | done |
| `docs/refactoring-cli/README.md` | `93e58e5b76c7` | `todoc/archive/refactoring-cli/README.md` (удалена) | done |
| `docs/refactoring-cli/baseline-results.md` | `29fc093fae5c` | `todoc/archive/refactoring-cli/baseline-results.md` (удалена) | done |
| `docs/refactoring-cli/final-report.md` | `d815bef3f90a` | `todoc/archive/refactoring-cli/final-report.md` (удалена) | done |
| `docs/research/cli-architecture-refactoring.md` | `7fcbffc747a7` | `todoc/.research/cli-architecture-refactoring.md` | done |
| `docs/research/knowledge-base-comparative-audit.md` | `979709926bdc` | `todoc/.research/comparative-audit.md` | done |
| `docs/research/mcp-cli-agents.md` | `a72ad14148d3` | `todoc/.research/mcp-cli-agents-research.md` | done |
| `docs/research/programmatic-tool-calling-and-python-api.md` | `4abcc8159391` | `todoc/.research/programmatic-tool-calling-and-python-api.md` | done |
| `docs/state/01-overview.md` | `d23857084a0e` | `todoc/state/01-overview.md` | done |
| `docs/state/02-cli-architecture.md` | `0922decd24d8` | `todoc/state/02-cli-architecture.md` | done |
| `docs/state/03-cli-reference.md` | `b61ea126449c` | `todoc/state/03-cli-reference.md` | done |
| `docs/state/04-config-and-types.md` | `20b6c2061669` | `todoc/state/04-config-and-types.md` | done |
| `docs/state/05-formats.md` | `7528c9098fb6` | `todoc/state/05-formats.md` | done |
| `docs/state/06-validation-and-diagnostics.md` | `87fae6570edc` | `todoc/state/06-validation-and-diagnostics.md` | done |
| `docs/state/07-search-and-read.md` | `b26916ddef95` | `todoc/state/07-search-and-read.md` | done |
| `docs/state/08-records-and-relations.md` | `92fec592b1a1` | `todoc/state/08-records-and-relations.md` | done |
| `docs/state/09-storage-and-index.md` | `8db051d391ef` | `todoc/state/09-storage-and-index.md` | done |
| `docs/state/10-testing-and-quality.md` | `e054a2e26de2` | `todoc/state/10-testing-and-quality.md` | done |
| `docs/state/11-known-issues.md` | `63c9567796e6` | `todoc/state/11-known-issues.md` | done |
| `docs/state/12-agent-operations.md` | `0c83903e162b` | `todoc/state/12-agent-operations.md` | done |
| `docs/state/13-demo-dataset.md` | `ce68b633843c` | `todoc/state/13-demo-dataset.md` | done |
| `docs/state/14-glossary.md` | `b4e6c2fee60b` | `todoc/state/14-glossary.md` | done |
| `docs/state/15-benchmark.md` | `6299323fbd8f` | `todoc/audits/benchmark.md` | done |
| `docs/state/16-leftovers-report.md` | `5ac256ad7276` | `todoc/state/16-leftovers-report.md` | done |
| `docs/state/17-skills-and-vault.md` | `1301cb6450e3` | `todoc/state/17-skills-and-vault.md` | done |
| `docs/state/18-agent-state-and-context.md` | `84e1e6671389` | `todoc/state/18-agent-state-and-context.md` | done |
| `docs/state/19-interop-exports.md` | `2b93ae869ec0` | `todoc/state/19-interop-exports.md` | done |
| `docs/state/README.md` | `77bd125938d4` | `todoc/state/README.md` | done |
| `docs/state/audit-implementation-2026-11-24.md` | `9ec81bd7464a` | `todoc/archive/audits/audit-implementation-2026-11-24.md` (удалена) | done |
| `docs/state/cli.md` | `807ddd697ad0` | генерируемый справочник | done |

## Вердикт

**Итог (2026-12-09).** Разобраны все 64 источника снимка; 168 утверждений (C-001…C-168) с
вердиктом и доказательством. Что легло в базу: 38 новых терминов, [[adr-thin-cli-transport]], [[adr-deprecated-synonyms]], [[adr-python-sdk-plane]], 77 пунктов
конституции в прослеживании, 17 `state_doc` поправлены по коду, туториал установки сверен на
чистом venv, after-планы и исследования помечены сверкой. Остатки: идеи `validate-report-grouping`,
`python-sdk-gaps`; заметки `deprecation-window-open`, `clean-code-checklist-drift`,
`require-change-multi-file-premise`; баги [[bug-gen-code-docs-misses-wrapped-codes]] (открыт), [[bug-prompts-teach-deprecated-options]] (исправлен, в архиве),
[[bug-benchmark-ignores-projects-layout]] (открыт); генератор справочника CLI теперь пишет значения выбора и границы диапазонов.
Удалены дословные копии, которые не были целевыми: `archive/refactoring-cli/` (20),
`archive/audits/` (2), `archive/plan/` (3 + устаревший снимок `audit-implementation.md`);
ссылки на них переведены на снимок `docs/` в GitHub или на ADR. Остались целевыми (тип и место
законны, текст правился по находкам или проверен): `state/` (18), `audits/benchmark.md`,
`.research/` (6), `plan/after/` (6), `user/tutorials/installation.md`, `core/guides/` (4).

Итог по каждому источнику:

| Источник | Утверждений | Легло | Отброшено | Исправлено в базе | Копия |
|---|---|---|---|---|---|
| `state/14-glossary.md` | 53 | 51 (38 новых `term` + страниц, 13 — в существующие записи) | 2 (JSON Patch не используется; «u-graph» — не термин) | 5 (специфичность, вики-ссылка, производный документ, хранилище скилов, терминальный статус) + страницы `generation`, `envelope`, `diagnostic` | удалена, ссылки ведут на [глоссарий ядра](../../core/glossary/glossary.md) |
| `state/06-validation-and-diagnostics.md` | 14 | 12 (остаются в `state/06`, 1 — в справочник диагностик) | 2 (расплывчатое; `data.meta.complete` — не про валидацию) | `state/06`: таблица кодов → ссылка на справочник, уточнены `fix` и неблокирующие коды | документ целевой, остаётся |
| `plan/constitution.md` | 93 пункта (77 P/FR/NFR, 16 Q) + 15 терминов | 77 пунктов — в [прослеживание](../constitution/traceability.md) со ссылкой на возможность или ADR; [[constitution#q-terminal-status\|Q14]], [[constitution#q-review-first-cost\|Q15]] — в [[adr-status-basis]], [[adr-save-plan]]; 14 терминов — в глоссарий (5 новых `term` + страниц) | 1 (OKF — в коде нет) | 6 замечаний к тексту — владельцу; в конституцию добавлена ссылка на прослеживание | документ целевой, остаётся |
| `state/01-overview.md` | 6 | 6 (остаются в `state/01`) | 0 | `state/01`: `TODOC_ROOT` помечен устаревшим | остаётся (целевой `state_doc`) |
| `state/02-cli-architecture.md` | 11 | 9 (остаются в `state/02`, решение — [[adr-thin-cli-transport]]) | 0 | `state/02`: 7 слоёв вместо 6, таблица модулей дополнена 18 модулями и `saved_plan.py`, конверт с `guidance`, `ServiceBundle` в `composition.py`, `needs_snapshot()` и `IndexStatus`/`SnapshotQuery`/`IndexStore`, сняты числа строк и модулей, 8 опечаток | остаётся |
| `state/03-cli-reference.md` | 9 | 9 | 0 | `state/03`: `--doc-type` вместо устаревшего `--type`, единый `--if-hash` (исключение `trace clear` — [[bug-cas-token-differs-docs-status-tags-set]]), ссылка на [[bug-gen-code-docs-misses-wrapped-codes]] | остаётся |
| `state/04-config-and-types.md` | 8 | 8 | 0 | `state/04`: фазы и `status_basis` ещё у `roadmap`, `note`; вид папки `contexts` | остаётся |
| `state/05-formats.md` | 6 | 6 | 0 | — | остаётся |
| `state/07-search-and-read.md` | 5 | 5 | 0 | `--doc-type`; теги для поиска | остаётся |
| `state/08-records-and-relations.md` | 3 | 3 | 0 | `--entity-type` | остаётся |
| `state/09-storage-and-index.md` | 7 | 6 + 1 → [[bug-gen-code-docs-misses-wrapped-codes]] | 0 | `state/09`: единый `--if-hash`; теги | остаётся |
| `state/10-testing-and-quality.md` | 5 | 3 | 2 (срезы 1699/2369/2713 тестов — история; числа — генератор) | `state/10`: числа заменены ссылкой на счётчики HOME | остаётся |
| `state/11-known-issues.md` | 104 строки реестра | 104 — в баг-репортах (`docs list`) | таблица снята: 18 строк «поле отсутствует», 43 репорта не внесены | `state/11`: реестр заменён командами `docs list`; фильтр `triaged` опровергнут | остаётся |
| `state/12-agent-operations.md` | 6 | 6 | 0 | `--doc-type` | остаётся |
| `state/13-demo-dataset.md` | 6 | 4 | 2 (счётчики на 2026-12-08 — генератор) | `state/13`: «`work_queue` в демо не установлен» опровергнуто | остаётся |
| `state/16-leftovers-report.md` | 5 | 5 | 0 | профили подсказок → идея; строка SDK → [[adr-python-sdk-plane]] | остаётся |
| `state/17-skills-and-vault.md` | 5 | 5 | 0 | теги | остаётся |
| `state/18-agent-state-and-context.md` | 6 | 6 | 0 | `state/18`: `context --for`, `--if-hash` у `state set`, `trace clear` — [[bug-cas-token-differs-docs-status-tags-set]] | остаётся |
| `state/19-interop-exports.md` | 6 | 6 | 0 | — | остаётся |
| `state/README.md` | 4 | 4 | 0 | ссылки на удалённые копии переведены при закрытии | остаётся |
| `refactoring-cli/` — 19 файлов (README, этапы 01–17, `baseline-results`, `final-report`) | 23 | 17 (реализация — в `state/02`, `state/10`, записях `code_module`; решения — [[adr-thin-cli-transport]], [[adr-deprecated-synonyms]], [[adr-python-sdk-plane]]; правила скриптов SDK — `references/agent-contract`) | 3 (числа строк и тестов, базовая проверка — история) | 2 заметки (окно устаревания, чек-лист чистого кода); остаток SDK против гайда — при разборе `guides/python-api-for-agents.md` | удалена (`archive/refactoring-cli/`, ссылки — на снимок `docs/` в GitHub) |
| `cliaudit.md` | 25 (21 проблема + 4 открытых вопроса) | 21 (закрыты этапами рефакторинга — C-101…C-110; идеи `sqlite-storage-drivers`, `bitemporal-clocks`; открытые баги Windows) | 2 (№20 «бенчмарк в CI» — отклонено [adr-no-ci](../adr/adr-no-ci.md); №21 stdin `-` — без потребности) | — | удалена (`archive/audits/cliaudit.md`) |
| `state/audit-implementation-2026-11-24.md` | 14 открытых и частичных находок P1 | 12 (закрыты кодом позже или описаны в `state/*`; P1-11 → идея `validate-report-grouping`) | 2 (P1-15 «CI закрыт» опровергнуто — решение [[adr-no-ci]]; P1-16 Obsidian-профиль — вне MVP) | идея [validate-report-grouping](../ideas/validate-report-grouping.md) | удалена (`archive/audits/audit-implementation-2026-11-24.md`) |
| `state/15-benchmark.md` | 5 | 5 (срез выпуска, 2026-11-29) | 0 | `audits/benchmark.md`: повтор 18,6 из 30 → [bug-benchmark-ignores-projects-layout](../bugs/bug-benchmark-ignores-projects-layout.md); расхождение 29,9 / 29,5 не разрешено | остаётся (целевой `audit_report`) |
| `guides/cli-for-agents.md` | 26 постулатов + чек-лист | 0 утверждений о `todoc` (документ о проектировании любых CLI) | 0 | — | остаётся (целевой `guide` проекта `core`: внешнее знание со списком источников, место — целиком) |
| `guides/markdown-knowledge-for-agents.md` | разделы I–XIII | 0 утверждений о `todoc` | 0 | — | остаётся (целевой `guide` `core/guides/markdown-knowledge-base.md`) |
| `guides/mcp-for-agents.md` | постулаты M1–M26 | 0 утверждений о `todoc` | 0 | — | остаётся (целевой `guide`) |
| `guides/python-api-for-agents.md` | 26 постулатов, контракт `.pyi`, K31–K40, чек-лист | частично: сессия, режимы, план создания, CAS, блокировка, `plan apply` | шапка «спецификация реализована» опровергнута | шапка гайда исправлена; разница — идея [python-sdk-gaps](../ideas/python-sdk-gaps.md) | остаётся (целевой `guide`, шапка помечает цель и факт) |
| `installation.md` | 14 | 9 (команды выполнены на чистом venv) | 5 (`init` и `index rebuild` без `--apply` — только план; `TODOC_ROOT` устарел; `setuptools>=68`; числа тестов и 79 файлов) | `user/tutorials/installation.md` исправлен | остаётся (целевой `tutorial`) |
| `plan/competitive-analysis.md` | 68 строк C01–C68 + профили | внешнее знание; статусы C61–C68 совпадают с кодом | 0 | — | остаётся (`.research/competitive-analysis.md`) |
| `plan/engineering-draft.md` | исследование до реализации | внешнее знание | статус «исходников нет» — срез 2026-11-24 | пометка «Срез» | остаётся (`.research/engineering-plan.md`) |
| `plan/history-and-changes.md` | 5 фаз, 5 вопросов, §17–§20 | 5 фаз реализованы; решения — [adr-append-only-history](../adr/adr-append-only-history.md) | §17.4: основание отказа от флага устарело | заметка [require-change-multi-file-premise](../notes/require-change-multi-file-premise.md) | удалена (`archive/plan/history-and-changes.md`, ссылки — на снимок `docs/`) |
| `plan/implementation-plan.md` | этапы 0–7.5, F1–F12, R1–R32 | этапы 0–6 реализованы (`state/*`, [[adr-files-are-truth]], [[adr-cli-first]], [[adr-review-first-cas]], [[adr-append-only-history]], [[adr-offline-deterministic-core]], [[adr-no-ci]], [[adr-guidance-p15]], [[adr-no-lsp]], [[adr-record-schemas]], [[adr-strict-json]], [[adr-token-links]], [[adr-mvp-scope]]) | этап 7.5 «CI появился» опровергнуто — [adr-no-ci](../adr/adr-no-ci.md); счётчики 46/988 — история | остаток 7.5 (OKF, SARIF, fetch) и этап 7 (Obsidian, capture) уже в `plan/after/` | удалена (`archive/plan/implementation-plan.md`) |
| `plan/todoc-master-refactoring-plan.md` | этапы Э0–Э12, реестр решений | Э2–Э3, Э5, Э6, Э8, Э9, Э11 исполнены; Э7, Э10 — идеи; Э12 — `plan/after/` | статус «реализация не начата» — срез | — | удалена (`archive/plan/todoc-master-refactoring-plan.md`) |
| `plan/*.after.md` (6) | 6 планов `deferred` | «не реализовано» подтверждено по коду | 0 | у каждого «Сверка 2026-12-09»: что из плана уже закрыто ядром | остаются (целевой `after_plan`, действующий план) |
| `research/*` (4) | исследования | внешнее знание | у `cli-architecture-refactoring` статус «предложение» — исполнено | пометка «Срез» со ссылками на [[adr-thin-cli-transport]], [[adr-deprecated-synonyms]], [[adr-python-sdk-plane]] | остаются (`.research/`, место — целиком) |
| `state/cli.md` | справочник 108 команд | справочник не переносится — генерируется | находка Н1: в `references/cli/` терялись значения выбора и границы диапазонов (умолчания сохранялись) | генератор: `tools/gen_code_docs.py` пишет `choices`/`range` в `cli_command` и показывает их в столбце «Тип» | копии нет |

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
| C-044 | re-anchor — перепривязка якоря derived_from ([[bug-derived-from-drift-reanchoring]]) | `#section:Сокращения` | понятие | доказано | code:todoc-application-staleness::plan_reanchor | агент, 2-й проход | `term:todoc-re-anchor`; ссылка на [[bug-derived-from-drift-reanchoring]] — история, отброшена |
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
| C-064 | `markdown.front_matter.duplicate_key`: действует последнее значение ([[bug-duplicate-front-matter-key-silent]]) | `#section:06. Валидация и диагностики` | как-работает | доказано | code:todoc-adapters-formats-markdown::parse_markdown («last wins») | агент, 2-й проход | справочник диагностик (подсказка кода); [[bug-duplicate-front-matter-key-silent]] — история |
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
- решения [[constitution#q-terminal-status|Q14]] и [[constitution#q-review-first-cost|Q15]] жили только в таблице конституции и в баг-репортах [[design-q-terminal-status-guard]], [[design-q-review-first-cost]] —
  оформлены [adr-status-basis](../adr/adr-status-basis.md) и [adr-save-plan](../adr/adr-save-plan.md);
- глоссарий §15: 9 терминов уже были страницами, 5 добавлены (`format`, `record`, `object-ref`,
  `bounded-projection`, `trusted-workflow`), OKF отброшен — в коде его нет;
- ссылки на ADR добавлены в `HOME.md` и `arc42.md`.

Расхождения текста с кодом (в конституции не правились, решение владельца):

| # | Пункт | Текст | Код |
|---|---|---|---|
| Р1 | §6.4 и §6.5 | FR-5.3, FR-5.4 встречаются дважды | — (дубль идентификаторов) |
| Р2 | [[constitution#q-min-python\|Q1]], NFR-6 | Python `>=3.12` | `requires-python = ">=3.11"` |
| Р3 | FR-3.8, [[constitution#q-dataset-metadata-location\|Q2]] | конфиг папки `.todoc.json` | `.config.json`, прежнее имя принимается |
| Р4 | FR-4.4 | диалект CSV не угадывается | `_detect_dialect` угадывает без диагностики |
| Р5 | NFR-5 | CI | [[adr-no-ci]]: гейты локально |
| Р6 | FR-3.6 | `ui`, `agent_instructions` | `prompts/` на каждую CRUD-операцию; `ui` нет |

Ещё три пункта сделаны иначе, но это развитие, а не ошибка: FR-1.6 (вместо режимов вложенности —
проекты), FR-3.5 (список зарезервированных имён шире), FR-12.2 (экспорт — ASL, DMN, Rasa).
Записи `requirement` по-прежнему ссылаются на спеки, а не на пункты конституции; связь теперь
идёт через возможность в прослеживании.

### Пакет `docs/state/` → целевые `state_doc` в `todoc/state/`

Вид — `state_doc`: каждый документ сам целевой, остаётся в `state/` и правится по находкам.
Кроме ручной проверки утверждений, обратные кавычки документов прошли механическую сверку
(команда и её опции — против записей `cli_command`, символ — против `facts.public_symbols`
записей `code_module` и исходников, путь — против дерева, код диагностики — против записей
`diagnostic_code`). Остаток сверки после правок — ложные срабатывания (динамический
`--attr-NAME`, виды событий `queue.*`, ключ `history.mode`, пути внутри хранилища скилов
`.skill-manager/*`) и 11 кодов без записи — [[bug-gen-code-docs-misses-wrapped-codes]].

| № | Утверждение | Якорь | Вид | Вердикт | Доказательство | Проверил | Куда легло |
|---|---|---|---|---|---|---|---|
| C-068 | 01: датасет задаётся `--root` или `TODOC_ROOT` | `state/01#section:01. Обзор todoc` | как-работает | частично | code:todoc-service::todoc_root_is_used — `TODOC_ROOT` устарел, `doctor` предупреждает | агент, 2-й проход | `state/01` исправлен; решение — [[adr-deprecated-synonyms]] |
| C-069 | 01: команды обзора, чтения, записей, истории, trace, skills из таблицы существуют | `state/01#section:01. Обзор todoc` | как-работает | доказано | записи `cli_command` | агент, 2-й проход | остаётся |
| C-070 | 01: прочие расширения — карточки `opaque` | `state/01` | как-работает | доказано | code:todoc-adapters-filesystem-scanner::scan_dataset | агент, 2-й проход | остаётся |
| C-071 | 02: «6 слоёв», `cli.py` ~5.5k строк, 31 модуль `application/` | `state/02#section:Слои, модули и ответственность` | счётчик | опровергнуто | таблицы самого документа — 7 слоёв; `wc -l src/todoc/cli.py` → 6923; `ls src/todoc/application/*.py` → 51 модуль без `__init__` | агент, 2-й проход | числа сняты (записи `code_module`); 18 модулей добавлены в таблицу |
| C-072 | 02: конверт `{schema_version, ok, data, diagnostics, next_actions}` | `state/02#section:Слой 2 — Вывод (output)` | как-работает | частично | code:todoc-output-envelope::Envelope — есть ещё `guidance` | агент, 2-й проход | `state/02` исправлен |
| C-073 | 02: `ServiceBundle` в `service.py` | `state/02#section:Слой 3 — Композиция` | как-работает | опровергнуто | `src/todoc/composition.py:48` `class ServiceBundle`; в `service.py` — `DatasetContext`, `HistoryRecorder` | агент, 2-й проход | `state/02` исправлен |
| C-074 | 02: поиск через порт `Retriever`/`LexicalRetriever`, ранжирование — реестр | `state/02#section:Путь чтения` | как-работает | доказано | code:todoc-application-read::LexicalRetriever; code:todoc-application-ranker::RankerRegistry | агент, 2-й проход | остаётся |
| C-075 | 02: фильтры — flat `conditions` или дерево `expression` AND/OR/NOT | `state/02#section:Путь чтения` | как-работает | доказано | `src/todoc/application/filters.py` (AST `And`/`Or`/`Not`) | агент, 2-й проход | остаётся |
| C-076 | 02: порт истории — `name`, `available()`, `head()`, `read_at()`; контракты хранилища — `IndexRead`, `IndexWrite`, `ParseCache`, `HistoryStore` | `state/02#section:Слой 5 — Порты (ports)` | как-работает | частично | `src/todoc/ports/history.py:32` `needs_snapshot`; `application/storage.py` — ещё `IndexStatus`, `SnapshotQuery`, `IndexStore` | агент, 2-й проход | `state/02` дополнен |
| C-077 | 02: правила размещения нового кода | `state/02#section:Правила размещения нового кода (для модернизации)` | решение | действует | раскладка `src/todoc/` | агент, 2-й проход | [adr-thin-cli-transport](../adr/adr-thin-cli-transport.md); правила остаются в `state/02` |
| C-078 | 03, 07, 08, 11, 12: примеры `docs list --type …`, `records aggregate --type` | `state/03#section:Фильтры и выбор ответа` | как-работает | частично | cli:docs list --type adr → 0 + `DeprecationWarning: The option 'types_deprecated' is deprecated` | агент, 2-й проход | `--doc-type` / `--entity-type`; та же ошибка в бланках — [bug-prompts-teach-deprecated-options](../bugs/archive/bug-prompts-teach-deprecated-options.md) |
| C-079 | 03, 09, 18: `--if-plan-hash` для плана, `--if-hash` для исходника | `state/03`, `state/09#section:Хеши` | как-работает | опровергнуто | cli:state set --help → «--if-hash … Canonical», «--if-plan-hash … (DEPRECATED)»; у `trace clear` только `--if-plan-hash` ([[bug-cas-token-differs-docs-status-tags-set]]) | агент, 2-й проход | `state/03`, `state/09`, `state/18`; решение — [adr-deprecated-synonyms](../adr/adr-deprecated-synonyms.md) |
| C-080 | 03: проверка графа флоу — предупреждения `quiz_options`, `skill_missing` | `state/03#section:Агентные флоу (todoc flows)` | как-работает | доказано | `src/todoc/application/agent_flows.py` (`_finding(...)`) | агент, 2-й проход | остаётся; 2 кода без записи — [bug-gen-code-docs-misses-wrapped-codes](../bugs/archive/bug-gen-code-docs-misses-wrapped-codes.md) |
| C-081 | 04: `RESERVED_DIR_TYPES` и списки `allowed_doc_types` | `state/04#section:Размещение документов по видам папок` | как-работает | частично | `src/todoc/config.py:80,123` — ещё вид `contexts` → `task_context` | агент, 2-й проход | `state/04`: строка `contexts` |
| C-082 | 04: фазы и `status_basis` — у типов планов и идей | `state/04` | как-работает | частично | `demo/.todoc/doc_types/{idea,plan,after_plan,roadmap,note}/type.json` — `status_phases`, `status_basis: true` | агент, 2-й проход | `state/04` дополнен |
| C-083 | 05: Markdown — markdown-it-py; JSON — дубли ключей, NaN/Infinity, глубина; CSV — `csv.Sniffer` | `state/05#section:05. Форматы источников` | как-работает | доказано | `src/todoc/adapters/formats/{markdown,jsonfmt,csvfmt}.py` | агент, 2-й проход | остаётся |
| C-084 | 07: `plan portfolio` и `tags list` — ключи ответа | `state/07` | как-работает | доказано | cli:plan portfolio → 0; cli:tags list → 0 | агент, 2-й проход | остаётся |
| C-085 | 08: `records query --as-of`, `relations search` | `state/08` | как-работает | доказано | cli:records query --help → «--as-of»; cli:relations search --help → 0 | агент, 2-й проход | остаётся |
| C-086 | 09: переход очереди — событие `queue.<operation>` общего журнала | `state/09#section:События очередей` | как-работает | доказано | `src/todoc/application/queues.py` (`'queue.' + operation`) | агент, 2-й проход | остаётся |
| C-087 | 09: коды `staleness.dependency_changed`/`dependency_missing` | `state/09#section:Устаревание зависимостей` | как-работает | доказано | `src/todoc/application/staleness.py`; записей `diagnostic_code` нет | агент, 2-й проход | остаётся; справочник — [bug-gen-code-docs-misses-wrapped-codes](../bugs/archive/bug-gen-code-docs-misses-wrapped-codes.md) |
| C-088 | 10: 2713 тестов, 14505 stmts / 5446 branches; срезы 1699, 2369 | `state/10#section:10. Тестирование и приёмка` | замер | устарело | счётчики HOME: 3406 тестов | агент, 2-й проход | числа сняты, ссылка на счётчики |
| C-089 | 10: проверки перед коммитом — coverage 100 %, validate, `gen_code_docs --check`, linkcheck | `state/10#section:Проверки перед коммитом` | правило | доказано | гейт волны 19 (`2f2ae5a`) | агент, 2-й проход | остаётся |
| C-090 | 11: реестр 104 строк со статусами | `state/11#section:11. Реестр известных дефектов` | справочник | опровергнуто | 18 строк «поле отсутствует»; 43 репорта ([[bug-migrate-flat-term-schema-glossary-path]], [[bug-project-init-flat-layout-hides-corpus]], [[bug-sync-preview-default-agents-md]], [[bug-template-h1-placeholder]], [[bug-skills-tree-project-layers-depth]], [[bug-pytest-addopts-q-hides-summary]], [[bug-demo-skill-copy-drift]], [[bug-move-rewrites-source-provenance]], [[bug-move-preview-ignores-write-scope]], [[bug-move-rejects-dot-directories]], [[bug-docs-move-slow-no-batch]], [[bug-scope-flags-inconsistent]], [[bug-docs-new-integer-attribute-rejected]], [[bug-record-mirrors-in-projects-counted-as-documents]], [[bug-next-actions-drop-project-scope]], [[bug-docs-tree-depth-counts-from-dataset-root]], [[bug-records-create-skips-relation-targets]], [[bug-docs-new-omits-initial-status]], [[bug-show-diff-wrong-version-for-sync-revisions]], [[bug-interop-export-write-ignores-project-exports]], [[bug-skills-import-default-vault-ignores-projects]], [[bug-if-hash-token-differs-per-command]], [[bug-incomplete-command-call-returns-descriptor]], [[bug-blame-silent-empty-for-missing-path]], [[bug-change-open-preview-id-unresolvable]], [[bug-docs-read-section-inline-code-headings]], [[bug-cas-token-differs-docs-status-tags-set]], [[bug-change-open-archive-schema-violating-files]], [[bug-change-revert-empty-change-revision-unknown]], [[bug-sync-outside-git-empty-before-revert-impossible]], [[bug-plan-apply-saved-preview-no-apply-flag]], [[bug-saved-plan-pinned-to-argv-root]], [[bug-validate-diagnostics-in-envelope-only]], [[bug-records-query-as-of-truth-time-only]], [[bug-sdk-idempotent-replay-missing-generation-id]], [[bug-docs-tree-view-fallback-info-only]], [[bug-revert-range-conflict-reports-applied]], [[bug-types-list-default-limit-truncates]], [[bug-stale-result-summary-only]], [[bug-parallel-branches-collide-bug-numbers]], [[bug-docs-move-wikilink-ambiguous-record-twin]], [[bug-docs-tree-error-result-shape-items-empty]], [[bug-skills-tree-counts-not-filtered]], [[bug-docs-tree-dir-type-unknown-intermediate-folders]], [[bug-fields-vocabulary-list-vs-read]], [[bug-docs-move-refuses-dot-folder]], [[bug-link-line-drift-after-multiline-code-span]]) не внесены | агент, 2-й проход | таблица снята — реестр это `docs list --doc-type bug_report` (маршрут «справочник не переносится») |
| C-091 | 11: фильтр `--status 'open|triaged|in_progress'` | `state/11` | как-работает | опровергнуто | cli:docs list --doc-type bug_report --status 'open|triaged|in_progress' → `docs.unknown_status` «triaged» | агент, 2-й проход | `state/11`: `--status open` и объяснение кода |
| C-092 | 12: очереди — `queues next`, `meta.empty_reason` | `state/12` | правило | доказано | `src/todoc/application/queue_reads.py` | агент, 2-й проход | остаётся |
| C-093 | 13: «`work_queue` в демо намеренно не установлен» | `state/13#section:13. Демо-датасет` | как-работает | опровергнуто | `demo/.todoc/entity_types/work_queue/`; `projects/todoc/queues/todoc-docs-intake.json` | агент, 2-й проход | `state/13` исправлен |
| C-094 | 13: 1949 документов, 1347 записей, 33/43/33/21 типов | `state/13` | счётчик | устарело | счётчики HOME: 2076 / 1405 | агент, 2-й проход | числа сняты, ссылка на счётчики |
| C-095 | 16: остаток «подсказки — переключение профилей и языки»; SDK — «документация гайд-калаба» | `state/16` | план | частично | идея `cli-guidance-profiles-en` (captured); гайд SDK описывает больше, чем реализовано | агент, 2-й проход | `state/16`: ссылки на идею и [[adr-python-sdk-plane]] |
| C-096 | 17: `gen_kilo_agents.py --check`, профиль и `lock.json` хранилища скилов | `state/17` | как-работает | доказано | `tools/gen_kilo_agents.py`; записи `code_module` пакета `skill-manager` (`profile`, `lock`, `evals`) | агент, 2-й проход | остаётся |
| C-097 | 18: ключи стейта v1 и путь `$XDG_STATE_HOME/todoc/state-<id>.json` | `state/18` | как-работает | доказано | `src/todoc/application/state.py` (`ALLOWED_KEYS_V1`) | агент, 2-й проход | остаётся |
| C-098 | 18: `context` — только `--change`/`--tag`, бюджет 8000 | `state/18` | как-работает | частично | cli:context --help → ещё `--for`, `--purpose`, `--recipient`, `--write` (волна 19) | агент, 2-й проход | `state/18`: абзац о `context --for` |
| C-099 | 19: ASL, DMN, Rasa; запись внутрь базы — `interop.write_inside_dataset` | `state/19` | как-работает | доказано | записи `diagnostic_code` `interop-write-inside-dataset`, `cli_command` `interop-export` | агент, 2-й проход | остаётся |
| C-100 | README: разделы, источники, как обновлять | `state/README` | обзор | доказано | linkcheck → 0 битых | агент, 2-й проход | остаётся; ссылки на удалённые копии переведены при закрытии |

### `docs/refactoring-cli/` → adr-thin-cli-transport, adr-deprecated-synonyms, adr-python-sdk-plane, `state/02`, `state/10`, заметки

План из 17 этапов, у каждого «Состояние: реализовано» (у этапа 9 — «частица», остаток перенесён
на 10–12). Утверждения о реализации сверены с кодом; решения выделены в ADR; исполнительские
чек-листы и числа — отчёт исполнения, не переносятся.

| № | Утверждение | Якорь | Вид | Вердикт | Доказательство | Проверил | Куда легло |
|---|---|---|---|---|---|---|---|
| C-101 | 02: UTF-8-транспорт и лаунчер — stdout/stderr в UTF-8 при любой локали | `02-utf8-transport-launcher#section:Состояние` | как-работает | доказано по коду | `src/todoc/cli.py:6874` `_configure_utf8_stdio`; [[bug-unicode-encode-error-windows-stdout]] (Windows, `UnicodeEncodeError`) при этом `open` — закрытие требует прогона на Windows | агент, 2-й проход | `state/02` (слой 1); [[bug-unicode-encode-error-windows-stdout]] остаётся открытым |
| C-102 | 03: единая политика путей — `application/policy.py` | `03-unified-path-policy` | как-работает | доказано | `src/todoc/application/policy.py`; запись `code_module` `application-policy` | агент, 2-й проход | `state/02` |
| C-103 | 04: контрактные и golden-тесты | `04-contract-tests-golden` | как-работает | доказано | `tests/cli/test_cli_contract.py`, `tests/cli/test_unified_{docs,e2e,failures,lists,relations}.py`, `tests/cli/golden/*.json` | агент, 2-й проход | `state/10` |
| C-104 | 05: реестр возможностей — метаданные команды (effect, scope, formats, guidance) и launch-ключи | `05-capability-registry#section:Состояние` | как-работает | доказано | `src/todoc/output/capabilities.py` (docstring: «single source of truth for command metadata») | агент, 2-й проход | `state/02`; справочник — `references/cli` (генерируется) |
| C-105 | 06: порты хранения и истории, composition root, fake-адаптеры | `06-storage-seams` | как-работает | доказано | code:todoc-ports-history::HistoryBackend; `application/storage.py`; `src/todoc/composition.py:48` `ServiceBundle`; `src/todoc/testing/fakes.py` | агент, 2-й проход | `state/02` |
| C-106 | 07: один конструктор конверта и коды выхода 0–6 | `07-unified-output-and-exit-codes` | как-работает | доказано | code:todoc-output-envelope::Envelope; `src/todoc/errors.py` `EXIT_SUCCESS…EXIT_INCOMPLETE` = 0…6 | агент, 2-й проход | `state/02`; [adr-thin-cli-transport](../adr/adr-thin-cli-transport.md) |
| C-107 | 08: каталог подсказок `data/guidance/ru.json`, `guidance_for()` | `08-guidance-i18n-catalog` | как-работает | доказано | `src/todoc/output/guidance.py:15` `def guidance_for`; каталог только `ru.json` | агент, 2-й проход | `state/02`; другие языки — идея `cli-guidance-profiles-en` |
| C-108 | 09–12: логика администрирования, чтения, записи и истории вынесена из `cli.py` в `application/` | `09…12-logic-out-of-cli-*` | как-работает | доказано | `application/{project_admin,read,documents,write,write_guard,history,changes}.py` | агент, 2-й проход | `state/02`, [adr-thin-cli-transport](../adr/adr-thin-cli-transport.md) |
| C-109 | 13: фильтры, поиск и ранжирование — модули с реестром | `13-filters-search-ranking-modules` | как-работает | доказано | code:todoc-application-ranker::RankerRegistry; `application/filters.py`, `application/search.py` | агент, 2-й проход | `state/02`, `state/07` |
| C-110 | 14: общий контейнер конфигурации и реестр модулей | `14-module-config-system` | как-работает | доказано | `src/todoc/application/modules.py:31` `class ModuleRegistry` | агент, 2-й проход | `state/02`, `state/04` |
| C-111 | 15: финальные гейты — тесты, покрытие 100 %, validate, linkcheck, бенчмарк | `15-final-gates-documentation` | правило | доказано (гейты); бенчмарк — нет | гейт волны 19 (`2f2ae5a`); бенчмарк — 18,6 из 30 на нынешнем демо | агент, 2-й проход | `state/10`; [bug-benchmark-ignores-projects-layout](../bugs/bug-benchmark-ignores-projects-layout.md) |
| C-112 | 16: устаревшие формы — канон + синоним с предупреждением; `docs mv` удалён; `TODOC_ROOT` — предупреждение в `doctor` | `16-cruft-and-removal#section:Состояние` | решение | доказано | cli:docs move --help → «--if-plan-hash … (DEPRECATED)»; cli:docs mv --help → 2; code:todoc-service::todoc_root_is_used | агент, 2-й проход | [adr-deprecated-synonyms](../adr/adr-deprecated-synonyms.md) |
| C-113 | 16 §7: чек-лист «чистый код» выполнен | `16-cruft-and-removal#section:7` | правило | опровергнуто | 9 мест в `src/todoc` | агент, 2-й проход | [заметка](../notes/clean-code-checklist-drift.md) |
| C-114 | 16 §8: длина окна миграции синонимов | `16-cruft-and-removal#section:8. Вопросы` | вопрос | открыт | в коде и ADR срока нет | агент, 2-й проход | [заметка](../notes/deprecation-window-open.md) |
| C-115 | README: у устаревшего элемента метаданные `deprecated, since, removal` в реестре возможностей | `README#section:Политика удаления legacy-остатков` | правило | опровергнуто | в `output/capabilities.py` нет полей `since`, `removal` | агент, 2-й проход | [заметка](../notes/deprecation-window-open.md) |
| C-116 | README: алиасы `--depth/--max-depth`, `--preview/--dry-run`, `--tag/--history-tag` — контракт | `README#section:Что останется после рефакторинга` | как-работает | доказано | `src/todoc/cli.py` `@click.option("--max-depth", "--depth", …)`, без предупреждения | агент, 2-й проход | [adr-deprecated-synonyms](../adr/adr-deprecated-synonyms.md) |
| C-117 | README: три плоскости — файлы + `sync`, CLI, `todoc.sdk` поверх одного слоя приложения | `README#section:Что останется после рефакторинга` | решение | доказано | `src/todoc/sdk/session.py` зовёт `application/*` | агент, 2-й проход | [adr-python-sdk-plane](../adr/adr-python-sdk-plane.md); выбор плоскости — `core/harness/skill/SKILL.md` |
| C-118 | 17: SDK — `open_session`, `readonly`, план с CAS и `idempotency_key`, `.todoc/write.lock`, `plan apply --plan-file` | `17-python-agent-api-ptc` | как-работает | доказано | `src/todoc/sdk/session.py:451` `apply_plan`; cli:plan apply --help → 0 | агент, 2-й проход | [adr-python-sdk-plane](../adr/adr-python-sdk-plane.md), `references/agent-contract` §«Скрипты на Python SDK» |
| C-119 | 17: SDK дешевле CLI-цепочки на 93,8 % токенов | `17-python-agent-api-ptc` | замер | частично | повтор: `bench/bench_cli_vs_sdk.py --repeats 1` → 88,7 % токенов, −90,1 % времени, гейт ≥ 70 % | агент, 2-й проход | [adr-python-sdk-plane](../adr/adr-python-sdk-plane.md) (оба замера) |
| C-120 | final-report: `cli.py` 4014 строк, 2189 тестов, 69 листовых команд | `final-report` | счётчик | устарело | `wc -l src/todoc/cli.py` → 6923; HOME: 3406 тестов, 108 листовых команд | агент, 2-й проход | отброшено — история |
| C-121 | final-report: UTF-8 stdio, лаунчеры, fakes, предупреждение `TODOC_ROOT` в `doctor` | `final-report` | как-работает | доказано | C-101, C-105, C-112 | агент, 2-й проход | `state/02`, [[adr-deprecated-synonyms]] |
| C-122 | baseline-results: стартовые числа рефакторинга | `baseline-results` | замер | история | срез 2026-11-28 | агент, 2-й проход | отброшено — история; ссылки `state/10`, HOME, исследования PTC переведены на снимок в GitHub |
| C-123 | 01: базовая проверка до рефакторинга | `01-baseline-verification` | отчёт | история | — | агент, 2-й проход | отброшено — история |

### `docs/cliaudit.md` → этапы рефакторинга, adr-no-ci

Аудит 2026-11-28 (1935 тестов, `cli.py` 4237 строк) — 21 проблема P0–P3 и план из шести этапов.
Его «Примечание о реализации» само сопоставляет проблемы с этапами `refactoring-cli`; проверка —
по строкам C-101…C-119.

| № | Утверждение | Якорь | Вид | Вердикт | Доказательство | Проверил | Куда легло |
|---|---|---|---|---|---|---|---|
| C-124 | P0–P2 (№1–18): UTF-8, политика путей, порты, конверт, вынос логики, реестры | `cliaudit#section:5. Проблемы и рекомендации` | план | реализовано | C-101…C-110 | агент, 2-й проход | `state/02`; план исполнен |
| C-125 | P3 №19: повторный разбор в поиске; SQLite — после замеров | `cliaudit#section:P3 — Производительность и масштаб` | план | частично | кэш разбора `.todoc/cache/parse/` есть; K27 2026-12-09: `docs search` 3,7 с на 2076 документах | агент, 2-й проход | идея [sqlite-storage-drivers](../ideas/sqlite-storage-drivers.md); замер — [[bug-benchmark-ignores-projects-layout]] |
| C-126 | P3 №20: бенчмарк в CI | `cliaudit#section:P3 — Производительность и масштаб` | план | отклонено | [adr-no-ci](../adr/adr-no-ci.md) «гейты локально, без CI» | агент, 2-й проход | отброшено — противоречит [[adr-no-ci]] |
| C-127 | P3 №21: stdin `-` для патчей и записей | `cliaudit#section:P3 — Производительность и масштаб` | план | не реализовано | cli:records create --help → `--input-file TEXT [required]`, без `-` | агент, 2-й проход | отброшено — сам аудит: «только при подтверждённой потребности» |
| C-128 | §7: Windows — поддерживаемая платформа? | `cliaudit#section:7. Что нужно для принятия решения` | вопрос | открыт | [[bug-no-runtime-contract-for-windows-wsl-harness]], [[bug-unicode-encode-error-windows-stdout]], [[bug-windows-path-separator-test-failure]], [[bug-cli-returns-windows-paths-with-backslash]], [[bug-history-revert-line-endings-windows]], [[bug-history-tests-windows-chmod-line-endings]] (Windows/WSL) — `open` | агент, 2-й проход | открытые баг-репорты (`docs list --doc-type bug_report --status open --tag windows`) |
| C-129 | §7: гибрид human-форматов, владелец би-темпоральности | `cliaudit#section:7. Что нужно для принятия решения` | вопрос | частично | `--output [json\|table\|markdown]` у команд; идея [bitemporal-clocks](../ideas/bitemporal-clocks.md) | агент, 2-й проход | идея `bitemporal-clocks` |

### `docs/state/audit-implementation-2026-11-24.md` → код, adr-no-ci, идея

Аудит реализации MVP: таблица находок P0–P2 со статусами на 2026-11-24. Перепроверены
открытые и частичные P1.

| № | Утверждение | Якорь | Вид | Вердикт | Доказательство | Проверил | Куда легло |
|---|---|---|---|---|---|---|---|
| C-130 | P1-15 «закрыто: `.github/workflows/tests.yml` + MIT» | `audit-implementation#section:P1-15` | как-работает | частично | `LICENSE` есть; `.github/` нет | агент, 2-й проход | решение — [adr-no-ci](../adr/adr-no-ci.md) |
| C-131 | P1-11: `validate` без группировки и `total/shown/truncated` | `audit-implementation#section:P1-11` | как-работает | доказано (открыто) | cli:validate → `data.result.datasets[]` с `documents`, `diagnostic_count` | агент, 2-й проход | идея [validate-report-grouping](../ideas/validate-report-grouping.md) |
| C-132 | P1-12: `records aggregate` — одно поле `--group-by` | `audit-implementation#section:P1-12` | как-работает | доказано | cli:records aggregate --help → `--metric TEXT [required]`, `--group-by TEXT` | агент, 2-й проход | `state/08` (как есть) |
| C-133 | P1-14: порты E1–E10 — в `ports/` только `history.py` | `audit-implementation#section:P1-14` | как-работает | частично | `ports/history.py`; порты индекса — `application/storage.py` (`IndexStore`) | агент, 2-й проход | `state/02` |
| C-134 | P1-16: Obsidian-профиль скила | `audit-implementation#section:P1-16` | план | открыто | `.obsidian` только в исключениях сканера (`adapters/filesystem/scanner.py:17`) | агент, 2-й проход | отброшено — вне MVP ([adr-mvp-scope](../adr/adr-mvp-scope.md)) |
| C-135 | P1-18: блокировка датасета | `audit-implementation#section:P1-18` | как-работает | частично | `.todoc/write.lock` в `sdk/session.py` и `adapters/history/store.py` | агент, 2-й проход | `state/09` |
| C-136 | P1-4, P1-5, P1-10 — папочный конфиг, front matter важнее маски, `--fields` | `audit-implementation` | как-работает | закрыто позже | `application/folder_config.py` (`.config.json`); K9 `pass` в отчёте 2026-11-29; cli:docs list --help → `--fields` | агент, 2-й проход | `state/04`, `state/07` |

### `docs/state/15-benchmark.md` → `audits/benchmark.md` (целевой)

| № | Утверждение | Якорь | Вид | Вердикт | Доказательство | Проверил | Куда легло |
|---|---|---|---|---|---|---|---|
| C-137 | Итог 29,9 из 30, все K1–K30 `pass` | `audits/benchmark#section:Вердикт` | замер | не перепроверено | `bench/results/benchmark.md` (2026-11-29) — 29,9; повтор 2026-12-09 — 18,6 из 30 из-за обвязки | агент, 2-й проход | `audits/benchmark.md` дополнен; [bug-benchmark-ignores-projects-layout](../bugs/bug-benchmark-ignores-projects-layout.md) |
| C-138 | `metric:bench-score` 0,983 «29.5 из 30» | запись `metric:bench-score` | замер | расходится | отчёт — 29,9; источник 29,5 не найден | агент, 2-й проход | открыто — [[bug-benchmark-ignores-projects-layout]] |

### `docs/guides/` → `core/guides/` (целевые `guide`)

| № | Утверждение | Якорь | Вид | Вердикт | Доказательство | Проверил | Куда легло |
|---|---|---|---|---|---|---|---|
| C-139 | cli-for-agents, markdown-knowledge, mcp-for-agents: постулаты проектирования CLI, корпуса Markdown и MCP для агентов со списком стандартов и источников | `core/guides/*` | внешнее | на месте | `grep -c todoc` по трём гайдам → 0: утверждений о продукте нет | агент, 2-й проход | остаются целиком (`guide` проекта `core`) |
| C-140 | python-api: «спецификация реализована в этапе 17: пространства имён docs/records/relations/staleness/types» | `core/guides/python-api-for-agents#section:Python API для агентной работы в todoc` | как-работает | опровергнуто | `src/todoc/sdk/session.py:213–433` — плоские методы `docs_list`…`types_list` | агент, 2-й проход | шапка гайда исправлена |
| C-141 | python-api: `open_session`, `readonly`/`readwrite`, `apply_plan` с CAS, `idempotency_key`, `.todoc/write.lock`, `plan apply --plan-file` | там же | как-работает | доказано | `session.py:451` `apply_plan`, `:91` `require_write`; cli:plan apply --help → 0 | агент, 2-й проход | [adr-python-sdk-plane](../adr/adr-python-sdk-plane.md) |
| C-142 | python-api: `open_workspace`, `actual_anchor`, контекстный менеджер, `validate`/`links`, K31–K40, модули `snapshot`/`resolver`/`batch`/`sandbox` | `#section:II. Архитектурная организация`, `#section:IV. Оценка качества` | план | не реализовано | `grep` по `src/todoc/sdk` и `bench/run_benchmark.py` → пусто; `ls src/todoc/sdk` → `session.py`, `types.py` | агент, 2-й проход | идея [python-sdk-gaps](../ideas/python-sdk-gaps.md) |
| C-143 | python-api: −93,8 % токенов CLI против SDK | шапка | замер | частично | повтор 2026-12-09 — −88,7 % (C-119) | агент, 2-й проход | шапка гайда, [[adr-python-sdk-plane]] |

### `docs/installation.md` → `user/tutorials/installation.md` (целевой `tutorial`)

Все команды прогнаны 2026-12-09 на чистом venv `/tmp/insttest` (pip install из клона).

| № | Утверждение | Якорь | Вид | Вердикт | Доказательство | Проверил | Куда легло |
|---|---|---|---|---|---|---|---|
| C-144 | `pip install ./packages/skill-manager .`, `todoc --version`, `python3 -m todoc --version` → `todoc, version 0.1.0` | `installation#section:Проверка установки` | инструкция | доказано | вывод совпал | агент, 2-й проход | остаётся |
| C-145 | `todoc init --root ./knowledge` создаёт `.todoc/` | `#section:Первый датасет` | инструкция | опровергнуто | без `--apply` → `"applied": false`, `.todoc/` не создан; с `--apply` → создан | агент, 2-й проход | туториал: `--apply` и пояснение |
| C-146 | `init` создаёт 79 файлов: 6 типов папок, 4 типа документов, 7 записей, 4 отношения | там же | счётчик | устарело | `find knowledge/.todoc -type f` → 136; типов 17/8/10/5 | агент, 2-й проход | таблица заменена составом и командой `types list` |
| C-147 | `todoc index rebuild` публикует индекс | `#section:Первый датасет` | инструкция | опровергнуто | без `--apply` → `applied: false`, `doctor` → `index: fail … missing`; с `--apply` → `valid` | агент, 2-й проход | туториал: `--apply` |
| C-148 | `check-config`, `status`, `validate --all` на новом датасете | там же | инструкция | доказано | все `ok`, 0 диагностик | агент, 2-й проход | остаётся |
| C-149 | `TODOC_ROOT` — равнозначный способ задать DATA_ROOT | `#section:Как задавать DATA_ROOT` | как-работает | частично | работает; `doctor` → `todoc_root: warn … (deprecated)` | агент, 2-й проход | туториал; [adr-deprecated-synonyms](../adr/adr-deprecated-synonyms.md) |
| C-150 | без корня — `usage.missing_root` (exit 2); без `dataset.json` — `config.missing_dataset` | там же | как-работает | доказано | exit 2; `config.missing_dataset`, exit 3 | агент, 2-й проход | туториал: добавлен exit 3 |
| C-151 | сборка требует `setuptools>=68` | `#section:Перед началом` | как-работает | опровергнуто | `pyproject.toml` `[build-system] requires = ["setuptools>=77"]` | агент, 2-й проход | туториал исправлен |
| C-152 | `pytest` → 437 passed; `TOTAL 4570, 0, 1676, 0, 100%` | `#section:Проверка после установки` | замер | устарело | счётчики HOME: 3406 тестов | агент, 2-й проход | числа сняты, ссылка на HOME |

### `docs/plan/` → ADR, заметка, `plan/after/`, `.research/`

| № | Утверждение | Якорь | Вид | Вердикт | Доказательство | Проверил | Куда легло |
|---|---|---|---|---|---|---|---|
| C-153 | history-and-changes: фазы 0–4 реализованы — снимок индекса вместо поколений, журнал и откат, изменения и дельты, би-темпоральность, устаревание | `history-and-changes#section:9. Фазы и критерии приёмки` | как-работает | доказано | `application/registry.py:212` удаляет `generations/`; `adapters/history/`; `application/changes.py`; `application/query.py:45` `valid_from`; `application/staleness.py` | агент, 2-й проход | `state/08`, `state/09`; решение — [adr-append-only-history](../adr/adr-append-only-history.md) |
| C-154 | history-and-changes: два бэкенда `embedded`/`git`, автоопределение, правило gap-filling | `#section:18. Два режима хранения` | решение | доказано | `adapters/history/backends.py:104` `detect_backend`, `:45` gap-filling | агент, 2-й проход | [adr-append-only-history](../adr/adr-append-only-history.md) (вариант 3) |
| C-155 | history-and-changes: дельты — `doc_type: delta` по glob `**/changes/*/deltas/*.md`; `change.apply_order_ambiguous` | `#section:19`, `#section:17.5` | как-работает | доказано | `src/todoc/config.py:133`; `application/changes.py:471` | агент, 2-й проход | `state/08` |
| C-156 | history-and-changes §17.4: флаг `require_change_for_multi_file` не нужен — многофайловой записи вне `change` нет | `#section:17.4 Церемония должна быть необязательной` | решение | основание устарело | cli:docs move --help → «automatic link rewrites»; флага в `src` нет | агент, 2-й проход | заметка [require-change-multi-file-premise](../notes/require-change-multi-file-premise.md) |
| C-157 | implementation-plan: этапы 0–6 MVP реализованы | `implementation-plan#section:Статус реализации на 2026-11-25` | как-работает | доказано | `state/01`–`state/09`; [[adr-files-are-truth]], [[adr-cli-first]], [[adr-review-first-cas]], [[adr-append-only-history]], [[adr-offline-deterministic-core]], [[adr-no-ci]], [[adr-guidance-p15]], [[adr-no-lsp]], [[adr-record-schemas]], [[adr-strict-json]], [[adr-token-links]], [[adr-mvp-scope]] | агент, 2-й проход | история; устройство — `state/` |
| C-158 | implementation-plan: этап 7.5 — «CI + LICENSE + SPDX появились» | там же | как-работает | частично | `LICENSE` есть; `.github/` нет | агент, 2-й проход | решение — [adr-no-ci](../adr/adr-no-ci.md) |
| C-159 | implementation-plan: этап 7.5 — OKF-профиль, `validate --strict`, SARIF, fetch ссылок; этап 7 — Obsidian-профиль и capture | `#section:Этап 7.5`, `#section:Этап 7` | план | не реализовано | cli:validate --help → нет `--strict`; `grep -ri "okf\|sarif" src` → только комментарий `validator.py:104` | агент, 2-й проход | уже в `plan/after/sync-collab-export`, `plugins-formats-import`, `mcp-adapter` (`grep -il okf\|sarif\|obsidian`) |
| C-160 | master-refactoring-plan: Э0–Э12 «реализация не начата» | `todoc-master-refactoring-plan#section:17. Журнал состояния` | план | исполнено позже | Э3 — `application/` + этапы `refactoring-cli` (C-101…C-118); Э6 — `todoc ignore check`; Э8 — `tags list`; Э9 — `docs move`, `folderize`; Э11 — `todoc trace` | агент, 2-й проход | история; Э7 → идея `bitemporal-clocks`, Э10 → идея `sqlite-storage-drivers`, Э12 → `plan/after/` |
| C-161 | competitive-analysis: C61–C68 (журнал, изменения, дельты, якоря, `--as-of`, два бэкенда) | `.research/competitive-analysis#section:6. Мастер-список возможностей` | внешнее | совпадает с кодом | C-153…C-155 | агент, 2-й проход | остаётся (`competitive_analysis`) |
| C-162 | after-планы: MCP, память/LLM Wiki, плагины и импорт, векторный поиск, синхронизация, веб — `FUTURE`, не реализовано | `plan/after/*#section:…` | план | доказано | `grep -ril mcp src/todoc` → только строки документации; эмбеддингов, entry points нет | агент, 2-й проход | остаются (`after_plan`, `deferred`) с «Сверкой 2026-12-09» |
| C-163 | memory-llm-wiki шаг 5: bundle-транзакции для многофайловых записей | `plan/after/memory-llm-wiki#section:Шаг 5` | план | частично | `change apply`; `plan apply --plan-file` с CAS по путям | агент, 2-й проход | «Сверка» в after-плане |
| C-164 | sync-collab-export: экспорт и бэкап | `plan/after/sync-collab-export` | план | частично | cli:history export --help → 0; cli:interop export --help → 0 | агент, 2-й проход | «Сверка» в after-плане |

### `docs/research/` → `.research/` (целиком)

| № | Утверждение | Якорь | Вид | Вердикт | Доказательство | Проверил | Куда легло |
|---|---|---|---|---|---|---|---|
| C-165 | cli-architecture-refactoring: «предложение, не утверждённый план» | `.research/cli-architecture-refactoring#section:Статус` | внешнее | исполнено | [[adr-thin-cli-transport]], [[adr-deprecated-synonyms]], [[adr-python-sdk-plane]]; `state/02` | агент, 2-й проход | пометка «Срез» |
| C-166 | mcp-cli-agents, comparative-audit, programmatic-tool-calling: исследования рынка и PTC | `.research/*` | внешнее | на месте | источники внешние, по коду не проверяются; замер PTC повторён (C-119) | агент, 2-й проход | остаются целиком |

### `docs/state/cli.md` → генератор `references/cli/`

| № | Утверждение | Якорь | Вид | Вердикт | Доказательство | Проверил | Куда легло |
|---|---|---|---|---|---|---|---|
| C-167 | справочник из дерева Click: 108 листовых команд, опции с типами, выбором и умолчаниями | `state/cli#section:Полный справочник CLI` | справочник | не переносится | генерирует `tools/gen_code_docs.py` → `references/cli/*.md`, записи `cli_command` | агент, 2-й проход | — |
| C-168 | Н1: генерируемый справочник теряет выбор и умолчания | очередь, узел `state-cli` | справочник | частично | умолчания были (`--limit` 50, `--view` flat); выбор и границы терялись: `--scope` — «choice» без `active\|archive\|all`, `--limit` — без `1–1000` | агент, 2-й проход | исправлен генератор: `_type_facts`, `_type_label` (`tools/gen_code_docs.py`), тест `test_choice_values_and_range_bounds_reach_the_reference`; `references/cli/` перегенерирован |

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
| Почему закрытие без фразы не блокируется? | вариант «предупреждение», G1 | `docs search --query "основание терминального статуса" --doc-type adr` → [[adr-status-basis]] | да |
| Как не вводить команду дважды при записи? | `--save-plan` + `plan apply --plan-file` | `docs search --query "сохранённый предпросмотр" --doc-type adr` → [[adr-save-plan]] | да |
| Где реализован FR-5.8? | `docs read` с `--section`…`--budget` | `docs search --query FR-5.8 --doc-type inventory` → прослеживание | да; без `--doc-type` — 961 совпадение, номер режется на токены |
| Какой минимальный Python? | `>=3.11`, конституция советует 3.12 | `docs search --query "минимальный Python" --doc-type inventory` | да |
| Что ядро делает с `trusted_workflows`? | ключ пишется `init`, движок не читает | `docs search --query trusted_workflows --doc-type glossary_entry` | да |

Результат: 6 из 6 (один — после исправления страниц).

### Пакет `docs/state/` (17 документов)

Ответ засчитывается, если один из трёх первых результатов `docs search --project todoc`
содержит ответ (проверка сценарием по путям выдачи). Переформулировка допускалась — записана
итоговая.

| Вопрос | Вызов `--query` | Найдено | Верно |
|---|---|---|---|
| Чем задаётся датасет без `--root`? | `TODOC_ROOT` | `records/config_options/env-todoc-root.json` | да |
| Какие команды разбирают журнал вызовов? | `операционный журнал вызовов trace` | `user/howto/trace-journal.md` | да |
| Где composition root? | `composition root` | `code/root/composition.md` | да |
| Куда класть новый use-case? | `новая команда use-case слой архитектура` | `state/02-cli-architecture.md` | да |
| Какой порт у поиска? | `LexicalRetriever` | `code/application/read.md` | да |
| Как применить сохранённый предпросмотр? | `сохранённый предпросмотр save-plan` | `adr/adr-save-plan.md` | да |
| Чем заменить `--if-plan-hash`? | `if-plan-hash` | `bugs/bug-112-…`, `bugs/bug-135-…` | да |
| Какие виды разрешены в папке `state`? | `allowed_doc_types state` | `plan/agent-friendly-product-spec.md` | да |
| Как записать основание терминального статуса? | `основание терминального статуса` | `adr/adr-status-basis.md` | да |
| Как экранируется `/` в JSON Pointer? | `JSON Pointer экранирование` | `records/terms/todoc-json-pointer.json` | да |
| Какие ключи отдаёт `plan portfolio`? | `обзор планов portfolio фаза` | `code/application/portfolio.md` | да |
| Где журнал истории? | `журнал истории` | `adr/adr-append-only-history.md` | да |
| Каким событием пишется переход очереди? | `события-очередей` (тег) | `state/09-storage-and-index.md` | да (со 2-й; «события очередей журнал» — мимо) |
| Какие проверки перед коммитом? | `гейт перед коммитом coverage` | `state/10`, `user/howto/contributing.md` | да |
| Как получить список открытых багов? | `реестр известных дефектов` | `state/11-known-issues.md` | да |
| Как установить `work_queue` в датасет? | `queues types install` | `records/cli_commands/queues-types-install.json` | да |
| Где профиль хранилища скилов? | `vault profile` (`--project skill-manager`) | `records/code_modules/profile.json` | да |
| Какие ключи разрешены в стейте? | `ключи стейта` | `state/18-agent-state-and-context.md` | да |
| Как собрать контекст-пакет к задаче? | `контекст-пакет` | `audits/context-pack-pilot.md`, `state/18` | да |
| Куда можно писать выгрузку interop? | `interop export write` | `records/cli_commands/interop-export.json` | да |

Результат: 20 из 20 (один — со второй формулировки). Промахи первых формулировок закрыты
тегами `state/02`, `07`, `09`, `10`, `11`, `17`, `18` (точное совпадение тега весит ×8).
Наблюдение: подстрочное совпадение термина («порт» ⊂ «репорт») поднимает баг-репорты над
точным ответом — особенность `LexicalRanker`.

### `refactoring-cli/`, `cliaudit.md`, аудит реализации, `state/15`

| Вопрос | Вызов `--query` | Найдено | Верно |
|---|---|---|---|
| Почему в `cli.py` нет логики? | `тонкий транспорт CLI` | `adr/adr-thin-cli-transport.md` | да |
| Что будет с устаревшей опцией? | `устаревший синоним опции` | `adr/adr-deprecated-synonyms.md` | да |
| Когда брать Python SDK, а не CLI? | `Python SDK плоскость` | `adr/adr-python-sdk-plane.md` | да |
| Когда удалят синонимы? | `окно устаревания синонимов` | `notes/deprecation-window-open.md` | да |
| Выполнен ли чек-лист чистого кода? | `чистый код чек-лист` | `notes/clean-code-checklist-drift.md` | да |
| Группирует ли `validate` диагностики? | `группировка выдачи validate` | `ideas/validate-report-grouping.md` | да |
| Почему бенчмарк дал 18,6? | `бенчмарк проект` | `bugs/bug-136-…` | да |
| Работает ли UTF-8 вывод на Windows? | `UTF-8 stdout Windows` | `bugs/bug-030-…` (open) | да |
| Гоняется ли бенчмарк в CI? | `бенчмарк в CI` | `adr/adr-no-ci.md` | да (после тегов `ci`, `бенчмарк` у [[adr-no-ci]]; до — мимо) |

Результат: 9 из 9 (один — после добавления тегов).

### `guides/`, `installation.md`, `plan/`, `research/`, `state/cli.md`

| Вопрос | Вызов `--query` | Найдено | Верно |
|---|---|---|---|
| Как установить todoc и создать первый датасет? | `установка первый датасет` | `user/tutorials/installation.md` | да |
| Что из гайда Python API не реализовано? | `python sdk пробелы гайд` | `ideas/python-sdk-gaps.md` | да |
| Нужен ли change для многофайловой записи? | `многофайловая запись change` | `notes/require-change-multi-file-premise.md` | да |
| Какие значения у `docs list --scope`? | `docs list scope` | `records/cli_commands/docs-list.json` (поле `choices`) | да |
| Есть ли MCP-сервер? | `MCP адаптер` | `plan/after/mcp-adapter.after.md` | да |
| Какие бэкенды истории бывают? | `бэкенд истории git embedded` | `adr/adr-append-only-history.md` (3-й) | да |

Результат: 6 из 6.

## Действия

1. Владельцу — решения: окно миграции синонимов (заметка `deprecation-window-open`); флаг
   `require_change_for_multi_file` (заметка `require-change-multi-file-premise`); расхождения Р1–Р6
   конституции и её примеры с устаревшим `--type` (нормативный текст агент не правит).
2. [bug-benchmark-ignores-projects-layout](../bugs/bug-benchmark-ignores-projects-layout.md): поправить обвязку бенчмарка,
   перепрогнать, обновить `metric:bench-score` и `audits/benchmark.md`.
3. [bug-gen-code-docs-misses-wrapped-codes](../bugs/archive/bug-gen-code-docs-misses-wrapped-codes.md): научить `gen_code_docs.py`
   кодам из `_finding(...)`, условных выражений и констант модуля.
4. Идеи `validate-report-grouping` и `python-sdk-gaps` — в планирование волн по приоритету владельца.
5. Страница [глоссарий ядра](../../core/glossary/glossary.md) пока собрана скриптом из записей;
   генератор `gen_code_docs.py glossary` — задача волны 6.
6. Сделано после закрытия источников: [[bug-prompts-teach-deprecated-options]] дочищен (корневые `SKILL.md`, `README.md`, пакетный
   бланк очереди, проба и тест на устаревшие опции) и закрыт; инвентарь
   [docs-inventory.csv](../attachments/docs-inventory.csv) сверен — 20 путей переведены на нынешнее
   место, 3 строки удалённых копий (`audit-implementation`, `implementation-plan`, `14-glossary`) сняты;
   баги ветки перенумерованы BUG-128…132 → BUG-132…136 (master параллельно занял 128…131, см. BUG-125);
   пришедшая из master страница `state/index.md` (вне снимка приёма) получила ссылки на нынешние места.
7. Очередь `work_queue:todoc-docs-intake` закрыта (`done`, 62/62, ревизия 126) с подтверждением
   владельца. Финиш блокировали 25 done-этапов, чьи входные копии удалены по замыслу, —
   [bug-queue-finish-rechecks-consumed-input-refs](../bugs/bug-queue-finish-rechecks-consumed-input-refs.md); обход: копии временно
   возвращены из истории git на время закрытия и удалены снова.
