---
id: doc:projects/todoc/code/application/planning.md
title: "Модуль todoc.application.planning"
doc_type: module_doc
lang: ru
created: 2026-12-08
updated: 2026-12-08
diataxis: explanation
audience: ["developer", "agent"]
tags: ["code", "module-doc", "application"]
derived_from: ["projects/todoc/records/code_modules/application-planning.json#/facts@sha256:16352ce44d5e407edbf51275920e177d9b5f6cf872f3dad9de6e1387d8a45a0c"]
---

# Модуль `todoc.application.planning`

## Ответственность

Проверки папки плана (волна 18, AD-26): в папке плана один контекст задачи, ссылки задач плана находятся, задача лежит в `tasks/` папки своего плана. Ловит формальные пропуски до того, как план прочтёт умная модель.

Файл `src/todoc/application/planning.py` (строк кода: 168), слой `application`.

## Устройство

Публичные символы (первая строка докстроки):

- `plan_folder_of` — Nearest ancestor folder of ``path`` whose dir_type is ``plan_folder`` (archived folders included).
- `role_names` — Stems of ``agent_role`` documents visible to ``project``: ``projects/core/harness/agents`` plus the project's own.
- `planning_diagnostics` — ``planning.*`` findings of plan folders, task contexts and v2 tasks (AD-26).

Константы: `CONTEXT_MAX_CHARS` = 8000 — предел текста контекста без шапки; `CODES` — четыре кода модуля; `NON_BLOCKING` — три ошибки, которые `placement.NON_BLOCKING_CODES` не считает блокирующими для писателей.

Вызывается из `DatasetContext.scan_and_validate` после записей и связей; длину текста контекста (`body_chars`) считает валидатор только для вида `task_context` — кэш разбора текста не хранит.

Импортирует модули todoc: [`todoc.application.validator`](../../code/application/validator.md).

## Инварианты

- Проверяются только записи `task` с полем `plan`: снимки трекера и старые задачи без `plan` не трогаются.
- Одна диагностика на поле задачи (`location.field`, `location.value`); `plan_section` сверяется с заголовками главного файла плана после снятия `#` и пробелов.
- Роль видна проекту, если её документ `agent_role` лежит в `projects/core/harness/agents/` или в `harness/agents/` самого проекта; роль чужого проекта не видна.
- Ошибки `planning.*` видят `validate` и гейт, но писатели (`docs move`, `folderize`, `migrate`) по ним не отказывают (AD-24, AD-26).

## Подводные камни

- Контексты вне папки плана не группируются: два `task_context` в `notes/` — не `planning.context_duplicate` (там сработает проверка размещения).
- Если план ещё файл, `planning.task_misplaced` называет будущую папку `<имя плана>/tasks` и советует сначала `todoc folderize`.
- Перенос JSON-записи командой — волна 16; пока исправление — `mv … && todoc sync --apply` (`autofixable: false`).

Коды отказа, которые испускает модуль (причина и исправление — в записях диагностик):

[`planning.context_duplicate`](../../records/diagnostics/planning-context-duplicate.json), [`planning.context_too_long`](../../records/diagnostics/planning-context-too-long.json), [`planning.task_misplaced`](../../records/diagnostics/planning-task-misplaced.json), [`planning.task_ref_unresolved`](../../records/diagnostics/planning-task-ref-unresolved.json).

## Связи

- Запись: [`code_module:todoc-application-planning`](../../records/code_modules/application-planning.json) — факты генератора (`facts`), от них зависит этот текст через `derived_from`.
- Возможность: [`capability:todoc-validation`](../../records/capabilities/todoc-validation.json), спека — [validation](../../specs/validation/spec.md).
- Используется в: [`todoc.application.placement`](../../code/application/placement.md), [`todoc.service`](../../code/root/service.md).
- Тесты: `tests/unit/test_planning.py`, `tests/cli/test_cli_planning.py`, `tests/unit/test_guidance_planning_codes.py`.
- Архитектура: [arc42](../../architecture/arc42.md), [слои и адаптеры](../../architecture/system-architecture.md), решения AD-24 и AD-26 в [каркасе архитектуры](../../architecture/architecture-spine.md).
