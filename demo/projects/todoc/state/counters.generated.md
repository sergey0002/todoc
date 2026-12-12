---
id: doc:todoc-counters
title: "Счётчики демо и репозитория"
doc_type: state_doc
lang: ru
created: 2026-12-09
updated: 2026-12-12
generated: true
status: active
audience: [user, agent, developer]
tags: [state, generated, counters]
---

# Счётчики демо и репозитория

## Назначение

Живые числа демо-датасета и репозитория в одном месте. README и HOME ссылаются сюда, а не
держат числа в своём тексте.

## Реализованное поведение

| Срез | Документов | Записей |
|---|---|---|
| проект `core` | 153 | 4 |
| проект `todoc` | 1793 | 1266 |
| проект `skill-manager` | 148 | 140 |
| проект `session-mining` | 93 | 85 |
| проект `shop-demo` | 18 | 14 |
| **весь `demo/`** (`todoc status`) | **2205** | **1509** |

| Показатель | Значение |
|---|---|
| Исключено `.todocignore` | 74 |
| Типы | 34 `dir_type`, 43 `doc_type`, 34 `entity_type`, 21 `relation_type` |
| Баг-репорты: активные `projects/*/bugs/bug-*.md` / закрытые в `bugs/archive/` | 31 / 110 |
| Команды CLI (листовые / верхнего уровня) | 110 / 38 |
| Тесты (`pytest --collect-only`) | 3517 |

## Контракты и инварианты

- Файл целиком пишет `tools/gen_code_docs.py counters`; руками не править.
- В `.gitattributes` — `-merge`: при слиянии остаётся копия ветки, `tools/after_merge.sh`
  пересчитывает числа по слитому дереву.
