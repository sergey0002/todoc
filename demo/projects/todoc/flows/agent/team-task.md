---
id: doc:projects/todoc/flows/agent/team-task.md
title: "Задача командой"
doc_type: agentflow_doc
lang: ru
created: 2026-12-08
updated: 2026-12-09
derived_from: ["projects/todoc/records/agent_flows/team-task.json#/states@sha256:247fd167d8564d6f8600fb03bfbe10255a8346a2153bc537dbf94729fe4bb740", "projects/todoc/records/agent_flows/team-task.json#/outcomes@sha256:bdf7e45312c7c051e669916690962abcf76c836b049e038ab1b9594407477e0e", "projects/todoc/records/agent_flows/team-task.json#/tree@sha256:9f1d5bfac8fa20aa8bca2b0f17f0dd64a367e780bc262226b28b3118f0aefde2"]
---

<!-- СГЕНЕРИРОВАНО: `todoc docs flow render --root . --id agent_flow:team-task --write projects/todoc/flows/agent/team-task.md`. НЕ ПРАВИТЬ РУКАМИ — правки затрёт следующий рендер; дрейф после правки записи ловит `todoc stale`. -->

# Задача командой

**Запись:** `agent_flow:team-task` · **Актор:** agent

## Жизненный цикл

```mermaid
stateDiagram-v2
[*] --> исследование
исследование --> контекст
контекст --> план
план --> аудит
аудит --> исполнение
исполнение --> проверка
проверка --> приёмка
приёмка --> [*]
```

Исходы: `задача принята`, `остановлено`

## Шаги

| Шаг | Тип | Режим | Что делать | Скил | Проверка / вложенный флоу |
|-----|-----|-------|------------|------|---------------------------|
| `research` | subflow | auto | Исследование задачи: что уже есть в базе и коде, какие варианты и ограничения. Итог — исследования в research/ папки плана; путь каждого сдай оркестратору. | — | `agent_flow:deep-research` |
| `context` | subflow | auto | Контекст-пакет задачи context.md в папке плана — флоу context-pack: черновик todoc context --root KB --for <id плана> --write (--preview, затем --apply --if-hash), разделы дописаны ссылками с якорями, проверка без context.* и planning.* с путём папки плана. Id пакета сдай оркестратору. | — | `agent_flow:context-pack` |
| `plan` | action | auto | Напиши план <slug>.md в папке плана по контексту: цель, границы, задачи с файлами, шагами, проверкой и ожидаемым результатом. Контекст не пересказывай — ссылайся на его id. | `process/bmad/bmad-wave-plan` | — |
| `split` | action | auto | Разложи план на записи task v2 в tasks/ папки плана (tasks/NN-slug.json): ссылки на план, контекст, раздел плана (task_ref) и роль исполнителя; шаги {text, verify, expected}. todoc validate --root KB --all — без диагностик planning.* с путём папки плана. | `process/todoc-plan` | — |
| `audit` | action | auto | Проверь каждую задачу: соответствие разделу плана, самодостаточность (файлы, шаги с проверкой и ожидаемым), сначала машинные planning.* (todoc validate --root KB --all). Вердикт PASS / CONCERNS / FAIL — в audit_report папки audits/. | `process/task-audit` | — |
| `q-audit` | question | ask-user | Вердикт аудита плана и задач. Что делаем дальше? | — | — |
| `implement` | subflow | auto | Исполнение задач по одной: очередь из записей tasks/, каждая задача — флоу task-exec. | — | `agent_flow:task-exec` |
| `review` | action | auto | Ревью изменений задачи против плана и контекста: соответствие задаче, качество, тесты; замечания с путём и строкой. Замечания по существу — возврат coder повтором этапа очереди. | `coding/review/code-review` | — |
| `test` | action | auto | Прогони гейты проекта из AGENTS.md и прочитай вывод: тесты с покрытием, todoc validate --root KB --all, ссылки, todoc stale --root KB. Итог — команды и их вывод в summary, в evidence_refs — проверенные план и запись задачи; красное — возврат coder. | `process/superpowers/verification-before-completion` | — |
| `accept` | action | auto | Приёмка: сверь итоги этапов очереди с планом по доказательствам (evidence_refs), покажи человеку итог с путями и выводом проверок. Статус done ставит только человек. | `process/team-task` | — |
| `done` | terminal | auto | Задача пройдена командой и принята. | — | `todoc validate --root KB --all` |
| `stopped` | terminal | auto | Задача остановлена решением человека на аудите. | — | — |

## Таблица решений

| # | Развилка | Вариант (when) | Переход | Режим | Подсказка |
|---|----------|----------------|---------|-------|-----------|
| 1 | Вердикт аудита плана и задач. Что делаем дальше? | исполнять [Рекомендуется] | `implement` | ask-user | вердикт PASS или CONCERNS приняты |
| 2 | Вердикт аудита плана и задач. Что делаем дальше? | переразбить задачи | `split` | ask-user | FAIL: план верен, задачи несамодостаточны |
| 3 | Вердикт аудита плана и задач. Что делаем дальше? | переписать план | `plan` | ask-user | FAIL: план не покрывает задачу |
| 4 | Вердикт аудита плана и задач. Что делаем дальше? | остановить | `stopped` | ask-user | задача больше не нужна |

## Диаграмма исходов

```mermaid
flowchart TD
    research[["Исследование задачи: что уже есть в базе и коде, какие варианты и ограничения. Итог — исследования в research/ папки плана; путь каждого сдай оркестратору."]]
    context[["Контекст-пакет задачи context.md в папке плана — флоу context-pack: черновик todoc context --root KB --for #lt;id плана#gt; --write (--preview, затем --apply --if-hash), разделы дописаны ссылками с якорями, проверка без context.* и planning.* с путём папки плана. Id пакета сдай оркестратору."]]
    plan["Напиши план #lt;slug#gt;.md в папке плана по контексту: цель, границы, задачи с файлами, шагами, проверкой и ожидаемым результатом. Контекст не пересказывай — ссылайся на его id."]
    split["Разложи план на записи task v2 в tasks/ папки плана (tasks/NN-slug.json): ссылки на план, контекст, раздел плана (task_ref) и роль исполнителя; шаги {text, verify, expected}. todoc validate --root KB --all — без диагностик planning.* с путём папки плана."]
    audit["Проверь каждую задачу: соответствие разделу плана, самодостаточность (файлы, шаги с проверкой и ожидаемым), сначала машинные planning.* (todoc validate --root KB --all). Вердикт PASS / CONCERNS / FAIL — в audit_report папки audits/."]
    q-audit{{"Вердикт аудита плана и задач. Что делаем дальше?"}}
    implement[["Исполнение задач по одной: очередь из записей tasks/, каждая задача — флоу task-exec."]]
    review["Ревью изменений задачи против плана и контекста: соответствие задаче, качество, тесты; замечания с путём и строкой. Замечания по существу — возврат coder повтором этапа очереди."]
    test["Прогони гейты проекта из AGENTS.md и прочитай вывод: тесты с покрытием, todoc validate --root KB --all, ссылки, todoc stale --root KB. Итог — команды и их вывод в summary, в evidence_refs — проверенные план и запись задачи; красное — возврат coder."]
    accept["Приёмка: сверь итоги этапов очереди с планом по доказательствам (evidence_refs), покажи человеку итог с путями и выводом проверок. Статус done ставит только человек."]
    done(["Задача пройдена командой и принята."])
    stopped(["Задача остановлена решением человека на аудите."])
    accept --> done
    audit --> q-audit
    context --> plan
    implement --> review
    plan --> split
    q-audit -->|"исполнять"| implement
    q-audit -->|"переразбить задачи"| split
    q-audit -->|"переписать план"| plan
    q-audit -->|"остановить"| stopped
    research --> context
    review --> test
    split --> audit
    test --> accept
```

## Lineage

Вложенные флоу:
- `agent_flow:deep-research`
- `agent_flow:context-pack`
- `agent_flow:task-exec`
