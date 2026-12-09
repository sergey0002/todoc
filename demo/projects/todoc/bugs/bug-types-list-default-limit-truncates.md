---
id: "doc:projects/todoc/bugs/bug-types-list-default-limit-truncates.md"
title: "types list без --limit усекает выдачу до 100 — продолжение только через next_cursor в meta"
doc_type: bug_report
lang: ru
created: 2026-12-07
updated: 2026-12-09
status: open
severity: docs
agent_impact: friction
tokens_extra_est: 500
tags: [bugs, bug-report, types, pagination, limits]
legacy_id: "BUG-123"
---

# types list без --limit усекает выдачу до 100 — продолжение только через next_cursor в meta

| Поле | Значение |
|---|---|
| Bug ID | bug-types-list-default-limit-truncates |
| Компонент | docs |
| Обнаружено | 2026-12-07 — полный аудит CLI, свип `types list` |
| Окружение | todoc 0.1.0, Python 3.11.2, Linux (песочница Arena) |

## Сводка

`types list` без `--limit` отдаёт первые 100 типов из 105: meta честно
показывает `total: 105, returned: 100, truncated: true, next_cursor: …`, но
дефолтный потолок нигде не задокументирован, а беглый вызов «посмотреть
типы датасета» молча теряет хвост (здесь — 5 типов). Категория: неочевидный
дефолт; пагинация при этом честная (курсор и флаг `--limit` до 1000 есть).

## Шаги воспроизведения

1. `todoc types list --root demo` (без `--limit`)
   → exit 0, items = 100,
   meta `{total: 105, returned: 100, truncated: true, next_cursor: "6d64917e…:100"}`.
2. Продолжение: `todoc types list --root demo --cursor "<next_cursor>"`
   → хвост (5 типов).

## Ожидаемое поведение

Дефолтный лимит и способ продолжения задокументированы в `docs/state/cli.md`
(types list) и в help-эпитете команды (например: «capped at 100 by default,
paginate with --cursor»). Идеально — дефолт `total`-кап не прятал бы типы
при количестве около сотни (поднять дефолт до 1000 или убрать кап для types).

Источник: help `types list`: `--limit INTEGER RANGE [1<=x<=1000]`, `--cursor`
— существуют, но дефолт 100 не упомянут.

## Фактическое поведение

- Дефолт 100 без упоминания в пользовательской документации.
- При беглом просмотре агент может заключить, что типов ровно 100.

## Доказательства

```
$ todoc types list --root demo
exit=0 | items: 100 | meta: {total: 105, returned: 100, truncated: true,
next_cursor: "6d64917e209d…:100"}
```

## Воздействие

- Недостающие 5 типов (в demo — часть entity/relation типов) не видны в
  первом вызове; обнаружение требует чтения meta или второго вызова.
  Перерасход ~500 токенов на эпизод; риск пропуска типа при построении
  справочника.
- severity docs: механика честная, документации нет; `agent_impact: friction`.

## Предложение по исправлению

1. Указать дефолт и курсор в справочнике и help-тексте.
2. Опционально: поднять дефолт для types list до 1000 (типов в датасете
   обычно меньше).

## Заметки

- Аналогичные дефолтные капы проверены у docs list/search (там дефолтные
  лимиты виднее в справочнике); types list — единственный, где кап совпал
  с реальным размером demo-каталога и дал потерю.
- Проверка после фикса: справочник/help упоминают дефолт 100 и --cursor.
