---
id: doc:projects/todoc/code/output/saved-plan.md
title: "Модуль todoc.output.saved_plan"
doc_type: module_doc
lang: ru
created: 2026-12-07
updated: 2026-12-08
diataxis: explanation
audience: ["developer", "agent"]
tags: ["code", "module-doc", "output"]
derived_from: ["projects/todoc/records/code_modules/output-saved-plan.json#/facts@sha256:ea0511869b9ea7583b60e3880ab6de85bf9b81927f0fa3231fc365a055c57f3b"]
---

# Модуль `todoc.output.saved_plan`

## Ответственность

Сохранённые предпросмотры: `--save-plan FILE` и последующий `todoc plan apply --plan-file FILE`.

Файл `src/todoc/output/saved_plan.py` (строк кода: 133), слой `output`.

## Устройство

Публичные символы (первая строка докстроки):

- `strip_argv` — The command line to replay: drop ``--preview`` and ``--save-plan [=]FILE``.
- `request_save` — Arm the hook for this invocation; the first emitted envelope is saved.
- `reset`
- `on_emit` — Save the preview carried by ``envelope`` when ``--save-plan`` armed this call.
- `replay_argv` — Validated command line (with ``--apply --if-hash``) and working directory of a saved plan.

Модулей todoc не импортирует.

## Инварианты

- Сохраняются командная строка без `--preview/--save-plan`, cwd, хэш и предпросмотр.
- Повтор идёт с `--apply --if-hash`: изменённый источник даёт конфликт CAS.

## Подводные камни

- Команда без CAS-хэша в ответе не сохраняется — `plan.not_saved`.

Коды отказа, которые испускает модуль (причина и исправление — в записях диагностик):

[`plan.not_saved`](../../records/diagnostics/plan-not-saved.json).

## Связи

- Запись: [`code_module:todoc-output-saved-plan`](../../records/code_modules/output-saved-plan.json) — факты генератора (`facts`), от них зависит этот текст через `derived_from`.
- Используется в: [`todoc.cli`](../../code/root/cli.md), [`todoc.output.capabilities`](../../code/output/capabilities.md), [`todoc.output.envelope`](../../code/output/envelope.md).
- Тесты: `tests/cli/test_saved_plan.py`.
- Архитектура: [arc42](../../architecture/arc42.md), [слои и адаптеры](../../architecture/system-architecture.md).
