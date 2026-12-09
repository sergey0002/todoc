---
id: "doc:projects/core/harness/skills/process/todoc-capture/SKILL.md"
title: "Скил: захват идеи, TODO или заметки"
doc_type: agent_skill
lang: ru
created: 2026-11-26
updated: 2026-12-06
tags: [skill, agent-skill, capture, ideas]
name: todoc-capture
description: "Use when the user says «save this idea / put it as a todo / take a note» in chat. Routes the request to idea (docs new --doc-type idea), task (records create --entity-type task, minimal title+source:user), or note; checks duplicates via docs search first; always ends with validate --all = 0."
---
# Скил: захват идеи, TODO или заметки

## When to Use

- Пользователь просит сохранить идею («придумал…», «идея:») — маршрутизация в идею.
- Поставить TODO («сделать…», «не забыть…») — в задачу.
- Записать заметку («запиши…», «заметка:») — в note.
- Не использовать для: смены статуса существующего (это `todoc-transitions`) и планирования (это `todoc-plan`).

## Procedure

2. Проверка дублей: `todoc docs search --root KB --query "<тема>" --doc-type idea` — топ-3 выдачи; совпадение есть → уточнить у пользователя: новая запись или дополнить существующую (прямая правка + `todoc sync --apply --root KB <путь>`).
3. Создание идеи: `todoc docs new --apply --root KB --doc-type idea --title "<Название>" --path ideas/<slug>.md` → напрямую заполнить Суть/Проблема/Предложение по шаблону, вписать `status: captured` в front matter (не трогая `created`/`updated`) и выполнить `todoc sync --apply --root KB ideas/<slug>.md`.
4. Создание TODO: минимальный payload — `title` + `source: user` + `status: open`, без выдуманных полей; `todoc records create --root KB --entity-type task --input-file draft.json --preview` → `--apply`.
5. Финал: `todoc validate --root KB --all` — 0 диагностик; ответить пользователю id созданного (doc:… / task:…).

## Pitfalls

- Не выдумывать поля записей — только required схемы и известные поля типа.
- Заголовок дела — глагол («Проверить кеш индекса»), не «Кеш индекса».
- Дубли не плодить: поиск перед созданием обязателен.

## Verification

- `todoc validate --root KB --all` — 0 диагностик.
- `todoc docs search --root KB --query "<тема>"` находит созданное; id назван в ответе пользователю.
