---
id: doc:projects/core/harness/skills/process/context/context-write/SKILL.md
title: "Скил: записать контекст-пакет (контекст-менеджер)"
doc_type: agent_skill
lang: ru
created: 2026-12-09
updated: 2026-12-09
name: "context-write"
description: "Use when you are the context-manager writing, finishing or refreshing a task_context package (nodes write and refresh of agent_flow:context-pack, context.md of a plan folder, «<!-- ЗАПОЛНИ» left in a package, context.placeholder, context.too_long, context.anchor_unhashed or stale anchors on a package). Not for choosing the subject (context-gather), checking the result (context-verify) or writing the plan, tasks or research."
tags: ["skill", "agent-skill", "context-pack", "team-task"]
---

# Скил: записать контекст-пакет (контекст-менеджер)

Пакет `task_context` v2 — одиннадцать разделов бланка: всё, что получателю нужно знать, сжато и со ссылками на источники. Его читают целиком, поэтому он в пределах `budget` (по умолчанию 8000 символов текста) и не устаревает молча: каждый источник — якорь с хэшем в `derived_from`.

## When to Use

- Использовать для: узлов `write` и `refresh` флоу `agent_flow:context-pack`; `context.md` папки плана в `agent_flow:team-task`; диагностик `context.placeholder`, `context.too_long`, `context.anchor_unhashed`; `todoc stale` показал дрейф якорей пакета.
- Не использовать для: выбора объекта (`process/context/context-gather`), проверки (`process/context/context-verify`), плана и задач (`planner`), исследований (`researcher`).

## Procedure

1. Новый пакет: `todoc context --root KB --project <P> --for <id> --purpose <p> --write --preview` → `todoc context … --write --apply --if-hash <plan_hash>` (хэш — `data.result.plan_hash`). Шапка (`subject`, `purpose`, `prepared_by`, `prepared_for`, `budget`, `as_of`, `derived_from`) заполнена командой.
2. Допиши разделы с подсказкой `<!-- ЗАПОЛНИ … -->`: прочитай источник по разделу (`todoc docs read --root KB --id <doc> --section "<заголовок>"`), впиши факт одной строкой со ссылкой, удали подсказку. Нечего сказать — напиши «нет» и удали подсказку.
3. Строка — ссылка, не пересказ: `- <факт> — <путь>, «<раздел>».` Цитата постановки — один абзац. Шаги и файлы задачи живут в плане и `tasks/`; в пакете — почему, в каких рамках и где смотреть.
4. Новый источник — новый якорь с хэшем: `todoc stale --root KB --anchor "<путь>#section:<заголовок>"` → `data.result.anchors[].anchor` в `derived_from`.
5. Длина: текст не длиннее `budget` (`context.too_long`). Не влезает — сожми факты до ссылок или перенеси менее важное в «Не включено».
6. Правка существующего пакета: `todoc docs edit --root KB --project <P> --id <id пакета> --patch-file <патч> --preview` → `--apply --if-hash <hash>` (или правка файла и `todoc sync --root KB --apply`).
7. Дрейф: `todoc stale --root KB --path <пакет>` показал изменённый источник — сверь затронутые строки, поправь текст, затем `todoc stale --root KB --project <P> --reanchor <путь> --preview` → `--apply --if-hash <expected_hash>`.

## Pitfalls

- Не оставлять `<!-- ЗАПОЛНИ`: `context.placeholder` — ошибка, пакет с подсказкой не готов.
- Не оставлять якорь без `@sha256:`: дрейф такого источника `stale` не покажет (`context.anchor_unhashed`).
- Не переякоривать без сверки: `--reanchor` прячет дрейф, а не исправляет текст.
- Не менять `subject` руками на то, чего нет в базе (`context.subject_unresolved`).
- Не задавать вопросов человеку: неясное — в «Открытые вопросы» и строкой «нужно решение: …» оркестратору.

## Example

Строка раздела «Факты и ссылки»: `- Кэш индекса пересобирается при sync — research/<файл>.md, «Выводы».`

```json
{"subject": ["task:todoc-wikilink-record-twin-01-markdown-over-twin"], "purpose": "task", "budget": 8000,
 "derived_from": ["projects/todoc/plan/<slug>/research/<файл>.md#section:Выводы@sha256:<хэш>"]}
```

## Verification

- `todoc validate --root KB --all` — нет `context.*` и `planning.context_duplicate` с путём пакета.
- `todoc stale --root KB --path <пакет>` — пусто.
- Дальше — `process/context/context-verify`.
