---
id: doc:skill-incident-postmortem
title: "Скил: разбор инцидента"
doc_type: agent_skill
lang: ru
updated: 2026-12-12
name: incident-postmortem
description: "Use when an incident is contained and needs a blameless review: records the incident (symptom, root cause, lesson) and writes a postmortem with timeline, causes, actions and preventive changes, each with an owner and a check. Not for single defect reports (bug_report)."
created: 2026-11-26
tags: [skill, agent-skill, инцидента, разбор]
---

# Скил: разбор инцидента

## When to Use

- Инцидент локализован и погашен — фиксируй разбор, пока свежи факты.

## Procedure

1. Собери таймлайн из артефактов (журнал, коммиты, выводы CLI) — время (UTC), событие, источник. Факты, не интерпретации.
2. Причины: минимум одна корневая + сработавшие защиты/несработавшие. Технику «5 почему» — до корневой, не до виноватого.
3. Действия: что сделали (с командами), что помогло, что нет.
4. Превентивы: каждый — конкретное изменение (правило в AGENTS.md, тест, код валидатора) с владельцем и сроком; «будем внимательнее» — не превентив.
5. Запись инцидента: `todoc types prompt incident --root KB --kind entity_type --op create` — обязательны `title` (3–300),
   `symptom`, `root_cause`, `lesson`, `origin`; `todoc records create --root KB --entity-type incident --input-file draft.json --preview`
   → `--apply --if-hash <plan_hash>` (итоговый id с префиксом проекта — поле `record_id` превью).
6. Постмортем: `todoc types prompt postmortem --root KB --op create`, затем
   `todoc docs new --root KB --doc-type postmortem --title "<Название>" --path <папка по промпту>/<имя>.md`;
   ссылка на запись инцидента. Фикс в релизе — ребро `fixes` от `release:*` на инцидент (скил `docs/software/doc-release-notes`).
   Репорты дефектов — отдельно как bug_report.

## Example

```json
{"schema_version": 1, "record_id": "incident:refund-double-charge", "entity_type": "incident",
 "title": "Двойное списание при возврате", "symptom": "Покупатель видит два списания после возврата",
 "root_cause": "Повтор вебхука шлюза без ключа идемпотентности", "lesson": "Вебхуки обрабатываются по ключу идемпотентности",
 "origin": {"task": null, "project": null, "external_id": null}, "relations": []}
```

## Pitfalls

- Виноватых не ищем — ищем дефекты системы; формулировки «человеческая ошибка» запрещены как корневая причина.
- Не редактируй таймлайн задним числом; уточнения — новой записью с датой.

## Verification

- Каждый факт таймлайна воспроизводим (команда/лог); каждый превентив имеет владельца и проверяемый критерий.