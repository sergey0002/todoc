---
id: doc:projects/todoc/audits/process-registry-audit.md
title: "Аудит процессов всех видов: полнота и корректность по плану реестра процессов"
doc_type: audit_report
tags: [audit, audit-report, processes, agent-flow, business-process, bug-acceptance, guidance]
lang: ru
created: 2026-12-12
updated: 2026-12-12

# Аудит процессов всех видов: полнота и корректность по плану реестра процессов

## Охват и метод

- Коммит `bc33157` (master после PR #226), демо в раскладке projects. Метод — §4.4–4.5 плана [[process-registry-and-audit]]: полнота по чек-листу вида процесса, корректность — прогоном на копии (`XDG_STATE_HOME` отдельный, живая история не тронута). Решения Р2–Р5 приняты владельцем 2026-12-12: охват — все процессы.
- **Агентные процессы (14 флоу:** 10 `agent_flow` проекта `todoc` и 4 в хранилище `core`). Механическая сверка: обход каждого флоу через `todoc flows step` (BFS по `options` от входа), `skills read` скила каждого узла, сверка команд `todoc …` из промптов узлов с деревом Click, бюджет своих скилов. Скрипт аудита лежит вне репозитория (`.cache/procaudit.py`), повтор — около 76 с.
- **Процессы движка (software):** коды из поля `emitted_in` записей `diagnostic_code` — против каталога подсказок и спецификации своей способности (`implements` у `code_module`); промпты типов (`.todoc/*/*/prompts/*.md`) и `state/` — против дерева команд.
- **Процессы репозитория:** `tools/bug_acceptance.py --gate`, рецидивы, правило 3 `AGENTS.md`; упоминания `tools/*` в документах.
- **Бизнес-процесс:** shop-demo `flow:order-placement` с правилами и событиями — по чек-листу бизнес-вида и прогоном `docs flow render`.
- Вне охвата: семантика шагов сторонних скилов (`bmad`, `superpowers`) — сверены только ссылки и бюджет.

## Вердикт

Структура агентных флоу исправна: 14 из 14 проходятся `flows step` без ошибок, недостижимых узлов и битых ссылок на скилы нет. Полнота — нет: у 12 из 14 флоу нет связей с кодом и спеками, у 9 терминалов нет проверки результата, 13 action-узлов без скила (против Р3), шаги получают обрезанные скилы. Корректность ломается на стыках: промпты типов учат несуществующей опции (`relations graph --id`, 57 файлов), у 164 испускаемых кодов нет своей подсказки, в 367 из 442 пар «код отказа — способность» код не упомянут в спеке способности, флоу исполнения не знают шага баг-репорта, гейт bug_acceptance не ловит рецидив (настоящий рецидив `docs/state/` прошёл незамеченным), эталон бизнес-процесса не завершается при сбое шлюза.

## Находки

| № | Утверждение | Вердикт | Доказательство (код / тест / проба CLI) | Действие |
|---|---|---|---|---|
| P1 | Промпты типов и документы процессов учат реальным командам | опровергнуто | `code:src/todoc/typing_system/prompts.py` → `relations graph --id` (у команды обязателен `--from`), 57 промптов; `change/prompts/create.md` — `change show --id` (id позиционный); `state/17` — `skills install` (такой команды нет) | [[bug-process-docs-teach-nonexistent-argv]] |
| P2 | У каждого кода ситуации есть подсказка (правило 7, P15) | опровергнуто | 164 из 376 кодов с `emitted_in` вне `guidance/ru.json`; `cli:docs flow render --write <ручной файл> → docs.flow_render_not_derived «Проверьте синтаксис в справке команды.»` | [[bug-guidance-missing-for-emitted-codes]] |
| P3 | Флоу исполнения ведут дефект через баг-репорт (правило 2, «сначала репорты») | опровергнуто | `cli:flows step --id agent_flow:task-exec --at fix` → «почини» без репорта; `team-task`, `dev-lifecycle` — шага нет | [[bug-agent-flows-skip-bug-report-step]] |
| P4 | Шаг флоу получает скил целиком | опровергнуто | `cli:skills read --path <скил шага>` → `truncated: true` у 10 скилов шагов (5 своих: `context-write`, `todoc-docs`, `todoc-plan`, `code-docs-maintainer`, `team-task`); `flow-runner` не учит дочитывать | [[bug-flow-step-skills-exceed-read-budget]] |
| P5 | Рецидив закрытого бага останавливает работу (правило 3) | опровергнуто | `bug_acceptance --gate` → `WARNING recurrence?` без падения; `docs/state/` (22 файла) расходится с демо («99 листовых команд» против 110 записей `cli_command`); проба blame читает локальную историю | [[bug-acceptance-recurrence-not-gated]]; [[bug-refresh-demo-state-broken]] возвращён из архива |
| P6 | Правило 3 и гейт bug_acceptance совпадают | опровергнуто | гейт требует запись пробы у каждого открытого репорта, правило — только у репорта с фиксом; 5 репортов держат гейт красным | [[bug-acceptance-gate-red-reports-without-probe]] |
| P7 | Пути отказа процессов движка описаны в спеках | опровергнуто | в 367 из 442 пар «код — способность» (код испускает модуль с `implements` на способность) код не упомянут в её `spec.md` (`records-relations` 42/43, `validation` 55/60, `write-sync` 42/46); причина и исправление есть только в записях `diagnostic_code` | подтверждает A6; волна 5 плана (процессы движка: `failure_paths` из `diagnostic_code`) |
| P8 | Каждый агентный процесс связан с кодом и спеками | опровергнуто | связей нет у 12 из 14 флоу (по одной у `doc-intake-one`, `docs-intake`) | подтверждает A4; волна 3 |
| P9 | Каждый терминал флоу проверяет результат | опровергнуто | без `check`: `doc-intake-one` (already, parked), `brainstorm` (later, handed), `deep-research` (stopped), `idea-prep` (later), `karpathy-wiki` (parked), `plan-audit` (rebuild), `task-exec` (back-to-plan), `team-task` (stopped), `triz` (stopped) | волна 3; в чек-лист `process-audit` (задача 5) |
| P10 | У каждого action-узла есть скил (Р3) | опровергнуто | без скила: `brainstorm` 1/10, `deep-research` 2/9, `dev-lifecycle` 2/19, `karpathy-wiki` 2/9, `plan-audit` 1/7, `task-exec` 1/11, `triz` 4/9 | волна 3 |
| P11 | Процессы `tools/` описаны | частично | все 9 инструментов упомянуты в документах (`bug_acceptance` — 102 файла, `merge_record`, `migrate_numbered_ids` — по 2), но последовательности и путей отказа нет ни у одного | подтверждает A9; волна 5 |
| B1 | Витрина бизнес-флоу собирается движком | опровергнуто | `cli:docs flow render --id flow:order-placement --write projects/shop-demo/flows/order-placement.md → docs.flow_render_not_derived`; файл ручной, комментарий «CLI-генерация — в перспективе» | [[bug-shop-demo-flow-view-hand-written]] |
| B2 | Бизнес-флоу завершается при любом исходе | опровергнуто | `code:records/flows/order-placement.json` — цикл `q-gateway → out-retry → q-gateway` без лимита; `states` без отказа | [[bug-order-placement-retry-loop-no-exit]] |
| S1 | Агентные флоу структурно исправны | доказано | 14/14: замечания графа `[]`, ошибок `flows step` 0, недостижимых узлов 0, битых ссылок на скил 0 | нет |
| S2 | Правила и события бизнес-флоу связаны с ним | доказано | 3 правила `rule:*-v1` (active, с примерами) и 2 события — `belongs_to flow:order-placement` | нет |

Находки A1–A9 плана (§4.2) подтверждены: A1 (P3, P5, P6), A4 (P8), A5 (P1 — тест argv охватывает только `core`), A6 (P7), A7 (P4), A9 (P11); A2, A3, A8 — без изменений (процессы аудита, PR-гейта и односкиловые не описаны флоу).

## Действия

- Заведено 8 баг-репортов, у каждого проба в `tools/bug_acceptance.py` (сейчас `open`): [[bug-process-docs-teach-nonexistent-argv]], [[bug-guidance-missing-for-emitted-codes]], [[bug-agent-flows-skip-bug-report-step]], [[bug-flow-step-skills-exceed-read-budget]], [[bug-acceptance-recurrence-not-gated]], [[bug-acceptance-gate-red-reports-without-probe]], [[bug-shop-demo-flow-view-hand-written]], [[bug-order-placement-retry-loop-no-exit]].
- Рецидив: [[bug-refresh-demo-state-broken]] возвращён из архива (`docs/state/` снова в репозитории).
- Исправления — по команде владельца (правило «сначала баг-репорты»). P7–P11 закрываются волнами плана [[process-registry-and-audit]]: чек-листы находок войдут в скил `process-audit` (задача 5).
