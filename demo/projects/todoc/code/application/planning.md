---
id: doc:projects/todoc/code/application/planning.md
title: "Модуль todoc.application.planning"
doc_type: module_doc
lang: ru
created: 2026-12-08
updated: 2026-12-09
diataxis: explanation
audience: ["developer", "agent"]
tags: ["code", "module-doc", "application"]
derived_from: ["projects/todoc/records/code_modules/application-planning.json#/facts@sha256:e43030ad1ee3e95a22498e6002486570c8520d99feded47e1d3c80b9c35682ef"]
---

# Модуль `todoc.application.planning`

## Ответственность

Проверки папки плана (волна 18, AD-26): в папке плана один контекст задачи, ссылки задач плана находятся, задача лежит в `tasks/` папки своего плана. Проверки контекст-пакетов где угодно (волна 19, AD-27): `subject` и `plan` находятся, подсказки бланка убраны, текст в пределах `budget`, якоря `derived_from` с хэшем. Ловит формальные пропуски до того, как пакет или план прочтёт умная модель.

Файл `src/todoc/application/planning.py` (строк кода: 250), слой `application`.

## Устройство

Публичные символы (первая строка докстроки):

- `plan_folder_of` — Nearest ancestor folder of ``path`` whose dir_type is ``plan_folder`` (archived folders included).
- `role_names` — Stems of ``agent_role`` documents visible to ``project``: ``projects/core/harness/agents`` plus the project's own.
- `planning_diagnostics` — ``planning.*`` and ``context.*`` findings of plan folders, context packages and v2 tasks (AD-26, AD-27).

Константы: `CONTEXT_MAX_CHARS` = 8000 — бюджет текста пакета без шапки, когда поля `budget` нет; `CODES` — семь кодов модуля; `SYNONYMS` — прежний код → новый (`planning.context_too_long` → `context.too_long`); `NON_BLOCKING` — пять ошибок, которые `placement.NON_BLOCKING_CODES` не считает блокирующими для писателей.

Вызывается из `DatasetContext.scan_and_validate` после записей и связей; длину текста (`body_chars`) и строки подсказок бланка (`placeholder_lines`, маркер `PLACEHOLDER_MARK` валидатора) считает валидатор только для вида `task_context` — кэш разбора текста не хранит.

Импортирует модули todoc: [`todoc.application.validator`](../../code/application/validator.md).

## Инварианты

- Проверяются только записи `task` с полем `plan`: снимки трекера и старые задачи без `plan` не трогаются.
- Одна диагностика на поле задачи (`location.field`, `location.value`); `plan_section` сверяется с заголовками главного файла плана после снятия `#` и пробелов.
- Роль видна проекту, если её документ `agent_role` лежит в `projects/core/harness/agents/` или в `harness/agents/` самого проекта; роль чужого проекта не видна.
- `subject` — список или одна строка; `id#фрагмент` находит запись по id, документ — по id и заголовку; значения не-строки пропускаются.
- Ошибки `planning.*` и `context.*` видят `validate` и гейт, но писатели (`docs move`, `folderize`, `migrate`) по ним не отказывают (AD-24, AD-26).

- Номер волны — атрибут `wave` плана, имя файла — слаг: два плана одной дорожной карты (`roadmap`) с одним `wave` дают предупреждение `planning.wave_duplicate` у каждого; план без `roadmap` в серию волн не входит ([[slug-ids-instead-of-numbers]], задача 9).

## Подводные камни

- Контексты вне папки плана не группируются: два `task_context` в `notes/` — не `planning.context_duplicate` (там сработает проверка размещения).
- Если план ещё файл, `planning.task_misplaced` называет будущую папку `<имя плана>/tasks` и советует сначала `todoc folderize`.
- Перенос JSON-записи командой — волна 16; пока исправление — `mv … && todoc sync --apply` (`autofixable: false`).

Коды отказа, которые испускает модуль (причина и исправление — в записях диагностик):

[`context.anchor_unhashed`](../../records/diagnostics/context-anchor-unhashed.json), [`context.placeholder`](../../records/diagnostics/context-placeholder.json), [`context.subject_unresolved`](../../records/diagnostics/context-subject-unresolved.json), [`context.too_long`](../../records/diagnostics/context-too-long.json), [`planning.context_duplicate`](../../records/diagnostics/planning-context-duplicate.json), [`planning.context_too_long`](../../records/diagnostics/planning-context-too-long.json) (синоним), [`planning.task_misplaced`](../../records/diagnostics/planning-task-misplaced.json), [`planning.task_ref_unresolved`](../../records/diagnostics/planning-task-ref-unresolved.json).

## Связи

- Запись: [`code_module:todoc-application-planning`](../../records/code_modules/application-planning.json) — факты генератора (`facts`), от них зависит этот текст через `derived_from`.
- Возможность: [`capability:todoc-validation`](../../records/capabilities/todoc-validation.json), спека — [validation](../../specs/validation/spec.md).
- Используется в: [`todoc.application.placement`](../../code/application/placement.md), [`todoc.service`](../../code/root/service.md).
- Тесты: `tests/unit/test_planning.py`, `tests/cli/test_cli_planning.py`, `tests/unit/test_guidance_planning_codes.py`.
- Архитектура: [arc42](../../architecture/arc42.md), [слои и адаптеры](../../architecture/system-architecture.md), решения AD-24, AD-26 и AD-27 в [каркасе архитектуры](../../architecture/architecture-spine.md).
