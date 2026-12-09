---
id: doc:projects/core/harness/skills/process/task-context/SKILL.md
title: "Скил: контекст задачи (контекст-менеджер)"
doc_type: agent_skill
lang: ru
created: 2026-12-08
updated: 2026-12-08
name: "task-context"
description: "Use when you are the context-manager writing or refreshing context.md of a plan folder (node context of agent_flow:team-task, «собери контекст задачи», stale anchors on context.md): fills the seven-section task_context blank, anchors facts to research sections with derived_from #section:, keeps the text within 8000 characters, reconciles and re-anchors with todoc stale when sources moved. Not for writing the plan, tasks or research itself."
tags: ["skill", "agent-skill", "team-task"]
---

# Скил: контекст задачи (контекст-менеджер)

Контекст задачи — один документ `task_context` (`context.md`) в папке плана: всё, что исполнителю нужно знать о задаче, сжато и со ссылками на источники. Его читают все роли, поэтому он короче 8000 символов текста и не устаревает молча.

## When to Use

- Использовать для: узла `context` флоу `agent_flow:team-task`; «собери контекст задачи»; `todoc stale` показывает дрейф якорей `context.md`.
- Не использовать для: плана и задач (`planner`), исследований (`researcher`).

## Procedure

1. Прочитай исследования из `research/` папки плана (`todoc docs read --root KB --id <исследование>`) и постановку из поручения.
2. Создай контекст по бланку: `todoc docs new --root KB --doc-type task_context --path <папка плана>/context.md --title "<Задача>: контекст" --attributes-file <f>` с `{"plan": "<id плана>"}`; preview → `--apply --if-hash <plan_hash>`. Контекст в папке один (`planning.context_duplicate`).
3. Заполни семь разделов бланка: «Цель», «Ограничения», «Принятые решения», «Факты и ссылки», «Термины», «Чего не делать», «Открытые вопросы». Факт — одна строка со ссылкой на раздел источника; пересказ исследования целиком не нужен.
4. Якоря: в `derived_from` — разделы исследований и спеки, на которые опирается контекст, вида `<путь>#section:<заголовок>@sha256:<хэш>`. `sync` хэш не дописывает, а якорь без хэша не проверяют ни `todoc stale`, ни `--reanchor` — возьми готовый якорь: `todoc stale --root KB --anchor "<путь>#section:<заголовок>"` → `data.result.anchors[].anchor`.
5. Длина: текст не длиннее 8000 символов (`planning.context_too_long`). Не влезает — сожми факты до ссылок, детали остаются в источниках.
6. Дрейф: `todoc stale --root KB --path <папка плана>/context.md` показал изменённый источник — сверь затронутые разделы, поправь текст, затем `todoc stale --root KB --reanchor <путь> --preview` → `--apply --if-hash <expected_hash>`.

## Pitfalls

- Не оставлять якорь без `@sha256:`: дрейф такого источника `stale` не покажет.
- Не переякоривать без сверки: `--reanchor` прячет дрейф, а не исправляет текст.
- Не дублировать план: шаги и файлы задач живут в плане и записях `tasks/`, в контексте — только почему и в каких рамках.
- Не задавать вопросов человеку: неясное — в «Открытые вопросы» и строкой «нужно решение: …» оркестратору.

## Example

```json
{"plan": "doc:projects/todoc/plan/<slug>/<slug>.md",
 "derived_from": ["projects/todoc/plan/<slug>/research/<файл>.md#section:Выводы"]}
```

Строка раздела «Факты и ссылки»: `- Кэш индекса пересобирается при sync — research/<файл>.md, «Выводы».`

## Verification

- `todoc validate --root KB --all` — нет `planning.context_duplicate` и `planning.context_too_long` с путём папки плана.
- `todoc stale --root KB --path <папка плана>/context.md` — пусто.
