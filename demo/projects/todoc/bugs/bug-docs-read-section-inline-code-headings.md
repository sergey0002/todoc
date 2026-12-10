---
id: "doc:projects/todoc/bugs/bug-docs-read-section-inline-code-headings.md"
title: "docs read --section не находит заголовки с инлайн-кодом по их буквальному тексту"
doc_type: bug_report
lang: ru
created: 2026-12-06
updated: 2026-12-09
status: open
severity: minor
agent_impact: friction
tags: [bugs, bug-report, docs-read, sections, markdown]
legacy_id: "BUG-111"
---

# docs read --section не находит заголовки с инлайн-кодом по их буквальному тексту

| Поле | Значение |
|---|---|
| Bug ID | bug-docs-read-section-inline-code-headings |
| Компонент | cli |
| Обнаружено | 2026-12-06 — полный аудит CLI, проверка атрибутов `docs read` |
| Окружение | todoc 0.1.0, Python 3.11.2, Linux (песочница Arena) |

## Сводка

Заголовок секции, содержащий инлайн-код (бэктики), нельзя прочитать через
`docs read --section`, передав его текст как он напечатан в файле: матчер
сравнивает с «чистым» текстом заголовка (бэктики сняты парсером), а диагностика
`docs.section_not_found` повторяет введённую строку без подсказки.

## Шаги воспроизведения

1. `todoc docs read --root demo --id doc:home --section "Раскладка датасета: плоская и \`projects/<slug>\`"` → exit 3, `docs.section_not_found`.
2. `todoc docs read --root demo --id doc:home --section "Раскладка датасета: плоская и projects/<slug>"` (то же без бэктиков) → exit 0, секция прочитана.

## Ожидаемое поведение

Заголовок в файле — `## Раскладка датасета: плоская и \`projects/<slug>\``
(demo/HOME.md:18); AGENTS.md обещает: «--section принимает точный текст
заголовка без '#'». Ожидается, что буквальный текст заголовка матчится, либо
диагностика/guidance подсказывает форму («передавайте текст заголовка без
разметки инлайн-кода»).

## Фактическое поведение

Точное совпадение по байтам не находится; работает только вариант со снятыми
бэктиками. Агент узнаёт это перебором (3 вызова на установку причины в этом
аудите).

## Доказательства

```
$ tools/todoc docs read --root demo --id doc:home --section 'Раскладка датасета: плоская и `projects/<slug>`' 2>&1 | python3 -c "import json,sys; d=json.load(sys.stdin); print(d['diagnostics'][0]['code'])"
docs.section_not_found
$ tools/todoc docs read --root demo --id doc:home --section 'Раскладка датасета: плоская и projects/<slug>' >/dev/null; echo exit=$?
0
```

Код: `src/todoc/application/documents.py:269-275` — матч
`h.title == wanted or h.anchor == wanted`; `h.title` приходит из парсера
markdown уже без бэктиков инлайн-кода.

## Воздействие

Агент: любая секция с инлайн-кодом в заголовке (в demo таких много — например,
HOME.md «Раскладка датасета: плоская и `projects/<slug>`») требует отдельного
эксперимента или чтения файла напрямую. Цена эпизода: +2-3 вызова либо прямое
чтение файла вне CLI (что против цели «система дешевле прямого доступа»).

## Предложение по исправлению

Один из вариантов: (а) нормализовать `wanted` так же, как парсер нормализует
заголовки (снимать бэктики/инлайн-разметку перед сравнением); (б) при промахе
сравнивать также с сырым текстом строки заголовка; (в) в guidance для
`docs.section_not_found` добавить подсказку про инлайн-код. Контрактный тест
на заголовок с бэктиками.

## Заметки

Та же логика сравнения используется в `blame --section`
(`application/history.py:334`, `_section_bounds`) и `docs edit`
(`application/write.py:499`, `edit.section_not_found`) — фикс стоит делать в
общем месте. Замечено вместе с [[bug-blame-silent-empty-for-missing-path]] (молчаливый промах секции в blame);
попутное наблюдение: грамматика `--pointer` (JSON-pointer со слэшем) в
docs/state/07-search-and-read.md не документирована.
