---
id: doc:projects/core/harness/skills/process/context/context-verify/SKILL.md
title: "Скил: проверить контекст-пакет"
doc_type: agent_skill
lang: ru
created: 2026-12-09
updated: 2026-12-09
name: "context-verify"
description: "Use when a task_context package is written or refreshed and must be checked before a smart model reads it (node verify of agent_flow:context-pack, «проверь контекст», handing a package to another role, a context.* diagnostic on a package, or the question «какой контекст прикреплён к задаче и не устарел ли он?»). Not for writing or fixing the package (context-write)."
tags: ["skill", "agent-skill", "context-pack"]
---

# Скил: проверить контекст-пакет

Пакет экономит умной модели поиск, только если ему можно верить: всё в нём находится, ничего не устарело, факты совпадают с источниками. Машинные проверки ловят формальное, выборочная сверка — смысловое. Итог — вердикт PASS или FAIL со списком дефектов.

## When to Use

- Использовать для: узла `verify` флоу `agent_flow:context-pack`; «проверь контекст»; перед передачей пакета другой роли; вопроса «какой контекст прикреплён к задаче и не устарел ли он?».
- Не использовать для: правки пакета — дефекты чинит `process/context/context-write`.

## Procedure

1. Найди пакет объекта: `todoc docs list --root KB --project <P> --doc-type task_context --attribute subject <id>`. Ни одного — FAIL «пакета нет»; несколько с одним `purpose` — FAIL «дубль».
2. Машинные проверки: `todoc validate --root KB --all` — ни одной `context.*` и `planning.context_duplicate` с путём пакета; `todoc stale --root KB --path <пакет>` — пусто.
3. Шапка: `subject` — нужный объект, `purpose` и `prepared_for.role` соответствуют поручению, `as_of` есть.
4. Выборочная сверка: возьми три строки из «Постановка», «Принятые решения» и «Факты и ссылки», открой источник по ссылке (`todoc docs read --root KB --id <doc> --section "<раздел>"`) и сравни. Расхождение или ссылка в никуда — дефект.
5. Полнота: «Цель и критерий готовности» и «Как проверить» не пусты — без них получатель не знает, когда закончил.
6. Вердикт: PASS — путь пакета и вывод проверок; FAIL — список «раздел — дефект — что сделать». Сдай оркестратору или узлу `refresh`.

## Pitfalls

- Не ставить PASS по одной машинной проверке: `validate` не знает, правдив ли факт.
- Не чинить самому на этом шаге: проверяющий, который правит, перестаёт проверять.
- «Устарел» — это `stale` по якорям, а не дата: старый пакет с совпадающими хэшами годен.
- Не задавать вопросов человеку: спорное — строкой «нужно решение: …» оркестратору.

## Example

```text
FAIL docs:projects/todoc/contexts/todoc-wikilink-record-twin-01-markdown-over-twin-task.md
- Как проверить — пусто — добавить команду теста из tasks/01-….json, steps[].verify.
- Факты и ссылки — «research/…md, Выводы» говорит обратное — исправить строку и переякорить.
```

## Verification

- В вердикте есть путь пакета, вывод `validate` и `stale`, три сверенные строки с источниками.
