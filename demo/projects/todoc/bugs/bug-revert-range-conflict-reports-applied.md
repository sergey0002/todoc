---
id: "doc:projects/todoc/bugs/bug-revert-range-conflict-reports-applied.md"
title: "revert старой ревизии отчитывается ok:true и applied:true при range_conflict — откат перешагивает более новые правки с одним warning"
doc_type: bug_report
lang: ru
created: 2026-12-07
updated: 2026-12-09
status: open
severity: minor
agent_impact: friction
tokens_extra_est: 1000
tags: [bugs, bug-report, revert, conflicts, history]
legacy_id: "BUG-122"
---

# revert старой ревизии отчитывается ok:true и applied:true при range_conflict — откат перешагивает более новые правки с одним warning

| Поле | Значение |
|---|---|
| Bug ID | bug-revert-range-conflict-reports-applied |
| Компонент | cli |
| Обнаружено | 2026-12-07 — полный аудит CLI, проверка `revert` на копии датасета |
| Окружение | todoc 0.1.0, Python 3.11.2, Linux (песочница Arena) |

## Сводка

`revert --root R --path P <старая-rev> --apply` при наличии более новых правок
того же файла отчитывается `ok: true` (exit 0) и `applied: true`, отдавая
только warning `history.range_conflict` и поле `range_conflict: true` в result.
Файл при этом откатывается к before-состоянию указанной ревизии — все более
новые правки (их дельты) оказываются отменены как побочный эффект. Категория:
неочевидное поведение «conflict surfaced, not decided» — конфликт surfaced,
но CLI всё равно решает применять.

## Шаги воспроизведения

1. Внести две применённые правки одного файла (например, двумя
   `tags set --apply --if-hash <tok>` — события doc.edit с before).
2. `todoc log --root R --path P --limit 6` — минимум 2 doc.edit ревизии
   (обратный порядок журнала: новые сверху).
3. Откатить самую старую: `todoc revert --root R --path P <старая-rev> --apply`
   → exit 0, `ok: true`, result
   `{applied: true, new_hash: <before-состояние старой ревизии>,
   range_conflict: true}`, диагностика `history.range_conflict` (warning).
4. Файл теперь в состоянии ДО самой старой ревизии — более новые правки
   отменены молча (в составе отката).

## Ожидаемое поведение

Хотя бы одно из: (а) документированная семантика «откат ревизии возвращает
файл к её before-состоянию, отменяя все последующие правки; конфликт диапазона
— предупреждение, применение продолжается» в справочнике и help; (б) при
range_conflict требовать явного `--force`/подтверждения; (в) отличать
exit-код/ok при конфликтном диапазоне.

Источник: `src/todoc/application/history.py:462` —
`"range_conflict": bool(at_rev) and current != at_rev`;
докстринг `revert_warnings`: «a range conflict is surfaced, not decided» —
но решение (применять) принято CLI молча.

## Фактическое поведение

- ok:true, applied:true при range_conflict:true; warning-диагностика легко
  пропускается при конвейерном разборе конвертов (ok-фильтрация).
- Содержательный сдвиг файла на несколько ревизий назад без явного действия
  агента.

## Доказательства

```
log HOME.md: [c5a466fc82f6, 9c817ff4991d, 34aadf3a18c0, 8c83647c92a7]  (новые сверху)
$ todoc revert --root R --path HOME.md 8c83647c92a7 --apply
exit=0 | ok=true | diagnostics=[history.range_conflict (warning)]
result: {"applied": true, "new_hash": "sha256:e9ce47e4…" (= before 8c83647c92a7),
         "range_conflict": true}
# HOME.md откатился к состоянию до ВСЕХ четырёх правок
```

Для сравнения: revert без последующих правок → `range_conflict: false`,
чистый откат одной ревизии.

## Воздействие

- Агент, откатывающий «одну плохую правку», молча теряет все последующие
  (зачастую хорошие) правки; восстановление — серия revert в обратную сторону
  или ручная правка. Перерасход ~1k токенов на эпизод осознания + откат.
- severity minor: данные не теряются безвозвратно (все ревизии в журнале,
  откат последующих возможен), но ok:true при конфликте — ловушка;
  `agent_impact: friction`.

## Предложение по исправлению

1. Документировать семантику в `docs/state/cli.md` (revert): «откат ревизии
   возвращает before-состояние; более новые правки отменяются; конфликт
   диапазона — warning».
2. Опционально: при range_conflict без `--force` — превью-стоп (exit 5 с
   планом), применение только с явным `--force`.

## Заметки

- Связан с [[bug-change-revert-empty-change-revision-unknown]], [[bug-sync-outside-git-empty-before-revert-impossible]] (семейство `revert`: revision_unknown на валидных
  ревизиях) — после их фикса пересмотреть поведение range_conflict.
- Проверка после фикса: семантика задокументирована; (при варианте б)
  конфликтный revert без --force не мутирует.
