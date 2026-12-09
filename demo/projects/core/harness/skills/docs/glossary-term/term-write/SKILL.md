---
id: doc:skill-term-write
title: "Скил: записать термин в глоссарий"
doc_type: agent_skill
lang: ru
name: term-write
description: "Шаги флоу glossary-term: найти дубль термина, сверить определение с кодом, создать запись term и страницу glossary_entry, связать с местами использования. Use when a concept met in a document, process or code has no glossary entry yet."
created: 2026-12-09
updated: 2026-12-09
tags: [skill, agent-skill, glossary, term]
---

# Скил: записать термин в глоссарий

## When to Use

- Узлы флоу `agent_flow:glossary-term`.
- В разборе документа осталось понятие `[[term:…]]` без записи.

## Procedure

1. **Дубль.** `todoc docs search --query "<термин>" --doc-type glossary_entry` и
   `todoc records list --entity-type term --fields record_id,title,aliases --limit 1000`. Есть запись — добавь синоним
   в `aliases` и закончи.
2. **Уровень.** Понятие самой программы todoc (типы, конверт, индекс, команды) — глоссарий ядра:
   страница в `projects/core/glossary/`, запись в `projects/todoc/records/terms/`. Понятие
   предметной области проекта — `projects/<P>/glossary/` и `projects/<P>/records/terms/`.
3. **Определение по коду.** Одно-два предложения: что это и чем отличается от соседнего понятия.
   Где в коде — символ из фактов модуля (`code:<модуль>::<символ>`). Устаревшее определение
   источника не копируй.
4. **Запись.** `todoc types prompt term --op create`; поля `record_id` (`term:<slug>`; в проекте
   `records create` добавит префикс проекта — `term:<проект>-<slug>`, ссылайтесь на итоговый id), `title`,
   `term_type` (`concept`), `definition`, `aliases`, `source_path` (страница), `source_anchor`
   (`связи`). Создай: `todoc records create --entity-type term --input-file <json>` (предпросмотр,
   затем `--apply --if-hash`).
5. **Страница.** `glossary_entry`: заголовок — термин, строка «Запись термина:» с вики-ссылкой `term:<slug>` в двойных квадратных скобках,
   определение, где в коде, строка «Другие названия:» с `aliases` (поиск видит текст страницы, а не
   поля записи), раздел `## Связи` (документы, где понятие объяснено подробно).
   Затем `todoc sync --apply <путь>`.

## Pitfalls

- Одно понятие — одна запись: синонимы и написания — в `aliases`, не новой записью.
- Не пиши в определении оценок («удобный», «быстрый»).

## Verification

- `todoc docs search --query "<термин>" --doc-type glossary_entry` находит страницу; `validate --all` чист.
