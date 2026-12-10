---
id: doc:projects/core/harness/skills/process/context/context-gather/SKILL.md
title: "Скил: собрать контекст-пакет (сбор)"
doc_type: agent_skill
lang: ru
created: 2026-12-09
updated: 2026-12-09
name: "context-gather"
description: "Use when you are asked to «собери контекст» for a plan, task, bug, project, change or queue stage, or you are on node gather of agent_flow:context-pack: before writing anything, when you must pick the subject id, the purpose and the budget, and find out whether a context package for that subject already exists. Not for filling the package (context-write) or checking it (context-verify)."
tags: ["skill", "agent-skill", "context-pack"]
---

# Скил: собрать контекст-пакет (сбор)

Контекст-пакет — документ `task_context`: дешёвая модель собирает, дорогая читает целиком и не ищет сама. Сбор — механический: связи объекта уже есть в индексе, их раскладывает `todoc context --for`. Задача этого шага — выбрать объект, назначение и бюджет и не создать второй пакет там, где он уже есть.

## When to Use

- Использовать для: «собери контекст к …»; узла `gather` флоу `agent_flow:context-pack`; узла `context` флоу `agent_flow:team-task`.
- Не использовать для: заполнения разделов (`process/context/context-write`), проверки (`process/context/context-verify`).

## Procedure

1. Найди id объекта. Документ — `todoc docs search --root KB --project <P> --query "<слова>"` → `data.result.items[].document_id`; запись — `todoc records list --root KB --project <P> --entity-type task`. Проект — id его `HOME.md`.
2. Выбери назначение `--purpose`: `task` (исполнение), `review` (ревью), `research` (исследование), `onboarding` (новичок в проекте), `handoff` (передача работы). Получателя задаёт `--recipient <роль>`; без него — `agent` задачи или роль по назначению.
3. Проверь, нет ли пакета: `todoc docs list --root KB --project <P> --doc-type task_context --attribute subject <id>`. Есть с тем же `purpose` — дальше обновление (`context-write`, ветка «доработать»), второй не создавай.
4. Собери черновик: `todoc context --root KB --project <P> --for <id> --purpose <назначение> [--budget N]`. Прочитай `data.result`: `path` — куда ляжет, `sections` — что нашлось, `omitted` — сколько строк не вошло.
5. `omitted > 0`: реши, что важнее — короткий пакет или полнота. Подними `--budget` не больше чем вдвое; остальное останется в «Не включено» со ссылкой на команду.
6. Сдай оркестратору (или следующему узлу): id объекта, назначение, бюджет, `path` и «новый» или «обновить <id пакета>».

## Pitfalls

- Не собирать руками то, что даёт `context --for`: ручной сбор пропускает связи и не ставит якоря.
- Не брать бюджет «с запасом»: длинный пакет умная модель читает дороже, а его смысл — экономия.
- Пакет к плану один и лежит в `context.md` папки плана (`planning.context_duplicate`); если он есть, `--write` откажет `docs.target_exists`.
- Не задавать вопросов человеку: неясный объект — строкой «нужно решение: …» оркестратору.

## Example

```bash
todoc docs list --root KB --project todoc --doc-type task_context --attribute subject task:todoc-wikilink-record-twin-01-markdown-over-twin
todoc context --root KB --project todoc --for task:todoc-wikilink-record-twin-01-markdown-over-twin --purpose task
```

## Verification

- `data.result.subject.id` совпадает с выбранным объектом, `data.result.path` — ожидаемое место.
- Поиск по `subject` выполнен до записи, его итог назван в сдаче.
