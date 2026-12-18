---
id: doc:projects/todoc/code/application/plan-audit.md
title: "Модуль todoc.application.plan_audit"
doc_type: module_doc
lang: ru
created: 2026-12-16
updated: 2026-12-17
diataxis: explanation
audience: ["developer", "agent"]
tags: ["code", "module-doc", "application"]
derived_from: ["projects/todoc/records/code_modules/application-plan-audit.json#/facts@sha256:48dbd75656a0ce0989526eb467395c97b5bc5516ed5aafd1cfa83842fc9486cb"]
---

# Модуль `todoc.application.plan_audit`

## Ответственность

Read-only аудит плана (`todoc plan audit`): связанные планы/идеи/задачи и бизнес-узлы по фазам и ролям, участки контрактных секций, коллизии файлов с открытыми и реализованными планами, история `supersedes`, битые ссылки и stale-якоря.

Файл `src/todoc/application/plan_audit.py` (строк кода: 158), слой `application`.

## Устройство

Публичный символ:

- `build_plan_audit` — собирает ответ аудита из снимка индекса, текстов и stale-диагностик; неизвестный id → `plan.audit_unknown`, не-план → `plan.audit_not_plan`.

Модуль импортирует [`todoc.application.related_search`](../../code/application/related-search.md), [`todoc.application.portfolio`](../../code/application/portfolio.md), [`todoc.errors`](../../code/root/errors.md), [`todoc.typing_system.descriptors`](../../code/typing-system/descriptors.md).

## Инварианты

- Чистые функции: граф строится из снимка индекса, тексты и `stale` передаёт CLI; файлы и индекс не меняются.
- Роли связей выводятся из направленного ребра (`derived_from` → `source`/`dependent`, `covers` → `covered_idea`, `implements` → `implementer`/`implemented`, `related` → `sibling`).
- Фаза записи — из `RECORD_PHASES`, а не из `status_phases` документа; неизвестный статус → `unknown`.
- Ссылка на устаревшую версию — предупреждение `plan.audit_superseded_dependency`, не ошибка.

## Подводные камни

- Зеркало `records/documents/*.json` сливается с md по `source_path`; нерезолвимые `derived_from` попадают в `unresolved`.
- `business.history` содержит только рёбра `supersedes` с концом в окрестности плана; нумерованные заголовки контрактных секций сопоставляются после снятия номера.

Коды отказа, которые испускает модуль (причина и исправление — в записях диагностик):

[`plan.audit_not_plan`](../../records/diagnostics/plan-audit-not-plan.json), [`plan.audit_superseded_dependency`](../../records/diagnostics/plan-audit-superseded-dependency.json), [`plan.audit_unknown`](../../records/diagnostics/plan-audit-unknown.json), [`plan.audit_unresolved`](../../records/diagnostics/plan-audit-unresolved.json).

## Связи

- Запись: [`code_module:todoc-application-plan-audit`](../../records/code_modules/application-plan-audit.json) — факты генератора (`facts`), от них зависит этот текст через `derived_from`.
- Возможность: [`capability:todoc-search-read`](../../records/capabilities/todoc-search-read.json), спека — [search-read](../../specs/search-read/spec.md).
- Используется в: [`todoc.cli`](../../code/root/cli.md).
- Тесты: `tests/unit/test_plan_audit.py`.
- Архитектура: [arc42](../../architecture/arc42.md), [слои и адаптеры](../../architecture/system-architecture.md).
