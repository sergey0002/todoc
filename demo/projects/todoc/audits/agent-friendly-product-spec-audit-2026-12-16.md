---
id: doc:projects/todoc/audits/agent-friendly-product-spec-audit-2026-12-16.md
title: "Аудит плана agent-friendly-product-spec: сверка с кодом и активными планами (2026-12-16)"
doc_type: audit_report
lang: ru
created: 2026-12-16
updated: 2026-12-17
tags: [audit, plan, code-map, roadmap, planning]
related: ["[[agent-friendly-product-spec]]", "[[roadmap-agent-code-orientation]]", "[[code-documentation-sdd]]", "[[plan-audit-implementation]]", "[[plan-report-command]]", "[[subagent-team-task]]", "[[toggleable-rules-implementation]]"]
---

# Аудит плана agent-friendly-product-spec: сверка с кодом и активными планами (2026-12-16)

- Тип: `audit_report`
- Создан: 2026-12-16
- Идентификатор: `doc:projects/todoc/audits/agent-friendly-product-spec-audit-2026-12-16.md`

## Охват и метод

- План: [agent-friendly-product-spec](../plan/agent-friendly-product-spec.md), редакция 5 (утверждён
  2026-12-07); дорожная карта [roadmap-agent-code-orientation](../plan/roadmap-agent-code-orientation.md).
- Связанные активные планы: [code-documentation-sdd](../archive/plan/code-documentation-sdd.md),
  [plan-audit-implementation](../archive/plan/plan-audit-implementation.md),
  [plan-report-command](../archive/plan/plan-report-command.md),
  [subagent-team-task](../plan/subagent-team-task.md),
  [toggleable-rules-implementation](../archive/plan/toggleable-rules-implementation.md),
  [web-panel-php-js-over-cli](../plan/web-panel-php-js-over-cli.md),
  [test-coverage-comprehensive](../plan/test-coverage-comprehensive.md).
- Код и демо: `src/todoc/`, `tools/`, `.kilo/agents/`, `demo/.todoc/`, `demo/projects/`; сверка
  рабочего дерева на 2026-12-16 (в дереве 92 изменённых/новых файла, включая ещё не закоммиченную
  реализацию `plan report` из `plan-report-command`).
- Команды: `tools/todoc validate --root demo --all` → 0 диагностик; `tools/linkcheck.py` → 0 битых из
  4212 ссылок; `tools/todoc plan portfolio --root demo`, `tools/todoc plan report --root demo
  --all-projects --output markdown`, `tools/todoc docs list`, `tools/todoc context --help`,
  `tools/todoc status --help`, `tools/todoc plan --help`, `tools/gen_kilo_agents.py --check` → exit 0
  (предупреждения о незаданных классах моделей); подсчёт записей и пустых ручных полей по
  `demo/projects/*/records/`, сверка `git show HEAD:src/todoc/cli.py` и `git status`.

## Вердикт

План остаётся утверждённым и в основном ещё не реализованным: 20/106 чекбоксов (после правки —
20/107), следующий шаг по чекбоксам — задача 2 «Факты v2 в генераторе». Код соответствует дорожной
карте: волны 1–2 `done`, волна 18 `active` (детальный план `subagent-team-task` — 27/32: задачи 1–8
реализованы, остались пилот и закрытие), волна 19 `active` (`context --for`, `contexts`,
`context-pack`, проверки `context.*` есть; нет только замера в Kilo по критерию 16), волны 3–17
`planned` и их целевых артефактов в коде нет. Главные расхождения были в документах: устаревшие
цифры и объём после выполнения `code-documentation-sdd`, конфликт задачи 13 с уже реализованным
`context --for`, отмеченная задача 18 при неподтверждённом критерии 16, отставшая файловая карта и
незафиксированные пересечения с активными планами. Всё перечисленное ниже исправлено в документах;
функциональных противоречий в реализованном коде не найдено.

## Находки

| Утверждение | Вердикт | Доказательство (код / тест / проба CLI) | Действие |
|---|---|---|---|
| В плане 93 модуля, 108 команд, 160 наборов тестов, 387 кодов, 14 draft-спек и 71 proposed-требование; у пакетов ручные поля пусты | опровергнуто: цифры устарели | подсчёт `demo/projects/*/records/`: 99 модулей / 111 команд / 194 набора тестов / 413 кодов / 26 `active` спек и 128 `active` требований; у 99/30/21 модулей и 111/23/13 команд заполнены `responsibility` и `purpose`, у 413/66/32 кодов — `cause`/`fix`; `state/counters.generated.md` | обновлены снимок, §4.11, §4.13/4.14, задачи 5–8, 16, 17 и риск объёма |
| План поглощает открытые пункты `code-documentation-sdd`: очередь и ревью 14 спек, `coverage` = 0, пробу на PR | опровергнуто: они уже выполнены в самом `code-documentation-sdd` | `plan/code-documentation-sdd.md`: 81/81 чекбоксов, журнал `:899-940` и далее: 26 спек и 126 требований `active`, очередь ревью закрыта, `coverage` = 0 по трём проектам, проба на PR #218; статус `active` — до фразы владельца | шапка плана и §4 дорожной карты уточняют, что пункты выполнены; закрытие — по фразе владельца |
| Задача 13 (волна 15) требует `context --plan/--task/--requirement/--path/--wave`, хотя задача 18 уже сделала `context --for <id>` | опровергнуто: два конкурирующих контракта CLI | `src/todoc/cli.py:105` импортирует `todoc.application.context_pack`; `tools/todoc context --help` показывает `--for`, `--purpose`, `--budget`, `--write`, но не `--plan/--task/--wave`; `application/context_pack.py` | таблица У2, §4.17.1, Q22 и задача 13 согласованы: `--for <id>` — основной вызов, волна 15 расширяет выдачу и при необходимости добавляет `--wave` |
| Задача 18 отмечена `[x]`, хотя критерий 16 не подтверждён | опровергнуто: замер в Kilo не сделан | `plan/agent-friendly-product-spec.md` §8: «Отклонение от критерия 16: расход токенов и дочитывания … не измерены»; `audits/context-pack-pilot.md`: «Осталось владельцу: прогон в Kilo»; `roadmap-agent-code-orientation.md`: волна 19 `active` | в задаче 18 добавлен незакрытый шаг «Замер в Kilo»; волна 19 остаётся `active` |
| Файловая карта §4.12 полна и называет `application/context.py` для `context --for` | опровергнуто: карта отстала от волн 18–19 | фактически есть `application/planning.py`, `folderize.py`, `agent_flows.py`, `context_pack.py`, `tools/gen_kilo_agents.py`, `.kilo/agents/*.md`, `projects/core/harness/agents/*.md`, типы `plan_folder`/`agents`/`contexts`/`task_context`/`agent_role`/`note`/`audit_report`/`explanation`, схема `task` v2 с `plan/context/plan_section/agent/files/steps` | §4.12 дополнена фактическими файлами и сверкой; `context.py` уточнён на `context_pack.py`; тип `audit` исправлен на `audits` |
| Активные планы не пересекаются с родительским планом | опровергнуто: пересечения есть, часть работ ещё в рабочем дереве | `plan portfolio`: коллизии `portfolio.py` (`plan-audit-implementation` ↔ `plan-report-command`) и `cli.py`; `plan-report-command.md`: 12/15, следующий шаг — коммит; `git show HEAD:src/todoc/cli.py` не содержит `plan report`; `plan-audit-implementation.md`: 0/38, в `todoc plan --help` нет `audit`; `toggleable-rules-implementation.md`: 9/23, задача 5 нужна до волны 4 | зафиксировано в §4.12 и журнале плана; порядок и зависимости отражены в отчёте |
| В глоссарии 10 существующих терминов и таблица на 27 терминов в `state/14-glossary.md`; 10 страниц `core/glossary/*.md` | опровергнуто: данные изменились | в `demo/projects/todoc/records/terms/` 53 записи старой формы (`term:<slug>` без префикса), в `demo/projects/core/glossary/` 53 страницы терминов + `glossary.md`; `state/14-glossary.md` отсутствует | §4.15 и задача 8 переписаны под 53 записи/страницы и отсутствие таблицы |
| Волны 3–17 ещё не реализованы: факты v2, `layers.json`, глоссарий, `system_process`, `requirement v2`, маркеры `req`, `clarify.open`, `planning.state_not_updated` | доказано: это ожидаемое состояние `planned` | `demo/projects/*/records/system_processes` — 0; `state/architecture/layers.json` — 0 файлов; 128 требований без `rev`; нет `imported_by`/`glossary.misplaced_term`/`clarify.open`/`artifact.requires_missing`; `plan audit` отсутствует; `validate` = 0 | действий не требуется; соответствует дорожной карте |
| Задача 17 в родительском плане вся без отметок, хотя волна 18 реализует задачи 1–8 детального плана | доказано частично: закрытие ждёт пилот и задачу 10 `subagent-team-task` | `subagent-team-task.md`: 27/32, задачи 1–8 [4/4], [2/2], [4/4], [3/3], [3/3], [2/2], [2/2], [3/3]; `.kilo/agents/` содержит 8 ролей; `gen_kilo_agents.py --check` → exit 0 | под задачей 17 добавлена ссылка на детальный план и статус 27/32; чекбоксы не отмечались до закрытия волны |
| `test-coverage-comprehensive.md` можно переводить в записи задачи 14 как активный план | не проверено / есть дефект данных: `status: null` | `todoc plan portfolio` → `portfolio.unmapped_status`: 1 план без статуса (фаза `unknown`); `plan-report-command` показывает 0/46 | не менялось в этом аудите (вне скоупа плана); владельцу — задать статус перед задачей 14 |

## Действия

- Исправлен [agent-friendly-product-spec.md](../plan/agent-friendly-product-spec.md): шапка о
  `code-documentation-sdd`, снимок и числа 2026-12-16, §4.11/4.13/4.14, §4.15, таблица У2/§4.17.1/Q22,
  §4.12 (файловая карта, `audits`, сверка с активными планами), задачи 5, 6, 8, 13, 16, 17 (ссылка на
  детальный план), 18 (добавлен незакрытый шаг замера в Kilo), риск объёма и новый журнал §8 от
  2026-12-16.
- Исправлена [roadmap-agent-code-orientation.md](../plan/roadmap-agent-code-orientation.md): уточнение
  о выполненном `code-documentation-sdd` в §4 и запись аудита в §5 (волна 19 остаётся `active` до
  замера в Kilo).
- Заведён этот отчёт аудита.
- Осталось владельцу / следующим шагам: прогон в Kilo для критерия 16 (вместе с пилотом задачи 9
  волны 18); закоммитить незавершённую реализацию `plan report` (`plan-report-command`, 12/15) и
  учитывать пересечения `portfolio.py`/`cli.py`; реализация `plan-audit-implementation` (0/38) и
  задачи 5 `toggleable-rules-implementation` (до волны 4); задать статус
  `test-coverage-comprehensive.md` перед переводом его задач в записи.
