---
id: doc:skill-intake-read
title: "Скил: прочитать источник и записать его в журнал разбора"
doc_type: agent_skill
lang: ru
name: intake-read
description: "Первый шаг флоу doc-intake-one: прочитать источник целиком и записать его строку в раздел «Источники» журнала разбора (путь, хэш или коммит, дата, статус in_progress). Use when a doc-intake-one step points here or a project document starts being ingested into todoc."
created: 2026-12-09
updated: 2026-12-12
tags: [skill, agent-skill, docs-intake, journal]
---

# Скил: прочитать источник и записать его в журнал

## When to Use

- Узел `read` флоу `agent_flow:doc-intake-one`.
- Шаг очереди приёма `docs-intake` указывает на новый источник.

## Procedure

1. Найди журнал прогона: `todoc docs search --doc-type audit_report --query docs-intake`. Нет журнала
   (одиночный запуск) — создай его: `todoc docs new --doc-type audit_report --path
   audits/docs-intake-<дата>-<источник>.md --title "Журнал разбора: <источник>"` (предпросмотр,
   затем `--apply --if-hash`). Разделы журнала: `## Охват и метод`, `## Источники`, `## Вердикт`,
   `## Находки`, `## Проверка вопросом`, `## Действия`.
2. Прочитай источник целиком. В базе — `todoc docs read --id <id>` частями (`--section`,
   `--line-range`). Вне базы — файл репозитория.
3. Запиши строку источника в раздел «Источники»: путь | хэш содержимого (`sha256sum`) или коммит
   (вне базы) | статус `in_progress` | прошлый журнал (если был).
4. Правку журнала зарегистрируй: `todoc sync --apply <путь журнала>`.

## Example

```bash
todoc docs search --root KB --doc-type audit_report --query docs-intake   # журнал прогона
```

## Pitfalls

- Источник на этом шаге не правят и не переносят: он меняется только на шаге `close`.
- Хэш снимай с файла, а не с ответа `docs read`: ответ обрезается бюджетом.

## Verification

- В разделе «Источники» есть строка с хэшем и статусом `in_progress`.
