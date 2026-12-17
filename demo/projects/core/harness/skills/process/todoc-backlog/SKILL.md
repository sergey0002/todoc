---
id: "doc:projects/core/harness/skills/process/todoc-backlog/SKILL.md"
title: "Скил: обзор бэклога репортов и идей"
doc_type: agent_skill
lang: ru
created: 2026-11-28
updated: 2026-12-17
tags: [skill, agent-skill, backlog, reports]
name: todoc-backlog
description: "Use when asked «what is still open / what is not fixed / what to do next» over bug reports, ideas, or plans; plans/ideas overview, portfolio, plan report. Builds the list in one docs list call with --status/--fields or one plan report/plan portfolio call; separates md documents from records/documents JSON mirrors and reports counts with the source of each number. Never uses records list for doc_type and never greps front matter or parses plan checkboxes by script."
---

# Скил: обзор бэклога репортов и идей

## When to Use

- «Какие багфиксы не закрыты», «что открыто», «что чинить следующим»,
  «какие идеи не реализованы» — обзор по типу и статусу.
- Отчёт по планам и идеям — «что по планам», прогресс и следующий шаг.
- Не использовать для: одной записи (`docs read`), планирования
  (`todoc-plan`), смены статуса (`todoc-transitions`).

## Procedure

0. Отчёт по планам и идеям («что по планам») — **одна команда**:

   ```bash
   todoc plan report --root demo --all-projects --output markdown
   ```

   Для машиночитаемого ответа — `--output json`; на выбранном проекте — `--project <slug>`
   или `TODOC_PROJECT` (без `--all-projects` окно по умолчанию — `core`). Вывод уже содержит
   группы по проектам, `title`, `status`, `phase`, `updated`, `steps_done/steps_total/progress_percent`
   и `next_step`; по умолчанию без `done|dropped`, закрытые — `--phase 'done|dropped'`.
   **Не** читай тела планов циклами `grep/sed/awk` и не считай чекбоксы Python-скриптом.
   `plan portfolio` остаётся для покрытия (`coverage`), волновых карточек и коллизий файлов.

1. Один обзор метаданных, без чтения тел:

   ```bash
   todoc docs list --root demo --doc-type bug_report --status open \
     --fields id,path,title,status --limit 1000
   ```

   Для нескольких типов: `--doc-type 'bug_report|idea'`; для нескольких статусов:
   `--status 'open|triaged|in_progress'`; по типу папки: `--dir-type 'plan|state'`.
   По умолчанию активен `--scope active` (объекты в папках `archive` исключены);
   для просмотра отработанных артефактов передай `--scope archive` или `--scope all`.
   Проверь `data.meta.complete`, `truncated`, `next_cursor` и дочитай страницы, если нужно.
   Закрытые баг-репорты (`fixed | wontfix | duplicate`) лежат в `bugs/archive/` и в обзор
   открытых не попадают; репорт с пробой `fixed`, но статусом `open`, закрой сразу:
   `tools/bug_acceptance.py --root demo --close-fixed --apply` (после предпросмотра без `--apply`).

   Обзор планов и идей («что не реализовано») — одна команда вместо перебора типов:

   ```bash
   todoc plan portfolio --root demo
   todoc docs list --root demo --doc-type 'plan|idea|after_plan' --status-not 'done|superseded|rejected' --fields id,doc_type,status
   ```

   `plan portfolio` даёт сравнимую фазу (`open|deferred|done|dropped|unknown`) для
   типов с разными статусами и раздел `coverage`: идеи без плана, `planned` без
   открытого плана, двойные назначения, битые `covers`. Расхождения не исправляй
   сам — переходы делает `todoc-transitions`.
2. Разделяй источники. `docs list` без `--origin` включает JSON-зеркала
   `records/documents/`: `--origin document` оставляет только md,
   `--status-missing` возвращает ровно зеркала. В ответе подписывай, что считал.
3. Неизвестный статус/тип не считай пустым ответом: сверь имя с
   `todoc types list --root demo` и `docs list --doc-type <t> --filter-fields`.
4. Сгруппируй результат по `severity`/`agent_impact`, если пользователь просит
   приоритет: `--attr-severity major`, `--attr-agent_impact friction`.
5. Тела читай только для отобранных пунктов: `docs read --id … --section
   "Сводка" --budget 1500`.
6. Не меняй статусы в рамках обзора. Закрытие — только по явной фразе
   пользователя, через `todoc-transitions`.

## Pitfalls

- `records list --entity-type bug_report` даёт `query.namespace_mismatch`
  ([[bug-records-list-wrong-namespace]] исправлен), а не пустой `ok`: для документов используй `docs list`.
- `docs search` отдаёт `status`/`doc_type`, но для обзора по статусу используй
  `docs list` (пагинация и `--origin`).
- Не считай технический `status: ok` из `docs tree` жизненным статусом
  документа.
- Не агрегируй статусы shell-циклом через обёртку Windows→WSL: argv молча
  теряется ([[bug-no-runtime-contract-for-windows-wsl-harness]]). Один `docs list` дешевле и безопаснее.
- Один и тот же вопрос не перепроверяй повторным обходом: для read-only
  достаточно `complete`/`truncated`/`next_cursor`.
- `progress_percent: null` у идеи или плана без чекбоксов — не баг: смотри
  `next_step`/`docs read` выбранного плана.
- Без `--all-projects` в демо окно по умолчанию — `core`, поэтому для отчёта по
  всем проектам флаг обязателен.

## Verification

- Число открытых в ответе совпадает с `data.meta.total` вызова `docs list`
  с тем же фильтром; источник каждого числа назван.
- Для каждого упомянутого пункта есть `path`/`id`, открываемый `docs read`.
- `todoc plan report --root demo --all-projects --output markdown` даёт отчёт по
  проектам одной командой (группы, прогресс, `next_step`).
