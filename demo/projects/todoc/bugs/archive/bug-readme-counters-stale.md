---
id: doc:bug-readme-counters-stale
title: "Счётчики демо в README разошлись с фактом"
doc_type: bug_report
lang: ru
legacy_id: BUG-003
status: fixed
severity: major
agent_impact: friction
tokens_extra_est: 2000
component: docs
found: 2026-11-25
created: 2026-11-26
updated: 2026-12-09
tags: [bugs, bug-report, разошлись, счётчики]
---

# Счётчики демо в README разошлись с фактом

| Поле | Значение |
|---|---|
| Bug ID | bug-readme-counters-stale |
| Компонент | docs (demo/README.md, README.md, docs/state/13) |
| Обнаружено | 2026-11-25 — сверка при составлении плана `doc:plan-softdoc-profile` |
| Окружение | todoc 0.1.0 (4b6ae47) |

## Сводка

`demo/README.md` заявляет «15 dir_types, 21 doc_types, 13 entity_types,
9 relation_types», фактический вывод `todoc types list --root demo` —
**17** dir_types (после PR #38 добавлены `tasks`, `projects`, `harness`).
Агент, сверяющий систему по README, получает ложные ожидания.

## Шаги воспроизведения

1. `grep -i "dir_types" demo/README.md` → «15 dir_types, 21 doc_types, …»
2. `todoc types list --root demo` → dir_types: 17.

## Ожидаемое поведение

Счётчики в README совпадают с фактическим выводом команд; при изменении
типовой системы в том же PR обновляются все места со счётчиками
(demo/README.md, README.md, docs/state/01, docs/state/13).

## Фактическое поведение

- demo/README.md: 15 dir_types — фактических 17 (drift после PR #38).
- Корневой README: «Команд CLI | 26», docs/state/01: «46 листовых
  (25 верхнеуровневых)» — 26 не сверяется с 25/46 без уточнения, какую метрику
  считает (требует пересчёта при следующей правке; не заявляется как ошибка).

## Доказательства

```
$ todoc types list --root demo   (2026-11-25)
dir_types: architecture, attachments, competitors, constitution, glossary,
guides, harness, idea, inbox, notes, plan, projects, records, references,
research, skill, tasks   ← 17
```

```
$ grep -o "15 dir_types[^|]*" demo/README.md
15 dir_types, 21 doc_types, 13 entity_types, 9 relation_types
```

## Воздействие

- Агент верит README → при `types list` видит «лишние» типы или ищет
  несуществующие; первые минуты сессии уходят на сверку.
- Тот же класс дефекта, что P1-2 (рост индекса без чистки): счётчики —
  ручные производные, деградируют без принуждения.
- Обходимо (источник истины — `types list`), но README — первая точка входа.
Цена для агента за эпизод: пересчёт `types list` + сверка пяти файлов и grep-вызовы — несколько тысяч токенов сверки, которых не было бы при верном README.

## Предложение по исправлению

1. Пересчитать все счётчики от фактического `types list` и обновить пять
   файлов (demo/README.md, README.md, docs/state/01, docs/state/13, HOME.md
   при наличии) — внесено в план `doc:plan-softdoc-profile`, задача 7 (D7:
   «счётчики — от факта»).
2. Системно: рассматривать счётчики в README как производные; при изменении
   `.todoc/` в PR — чек-лист «обнови счётчики» в шаблоне PR.

## Заметки

- После исполнения плана softdoc (волны 1–2) счётчики изменятся ещё раз —
  сверять в задаче 7/10 плана.
- Уточнение 2026-11-25 (после мержа PR #39 в master): часть счётчиков чинилась
  в `docs/state/13-demo-dataset.md` (dir_types 15 → 17), но строка 38
  `demo/README.md` осталась «15 dir_types, 21 doc_types, 13 entity_types,
  9 relation_types»; фактические значения после добавления dir_type `bugs` —
  18 dir_types / 22 doc_types / 13 / 9. Расхождение актуально, статус не
  меняется.
- Уточнение 2026-11-25 (после мержа PR #55, исполнение плана folder-config):
  расхождение воспроизвёлcя на других строках — README держал «258 документов,
  159 записей, 0 диагностик», «988 тестов», «Покрытие 100% — 4570/1676» и
  «159 записей, 138 отношений» при фактических (движок, `docs tree` +
  `demo/records`): 376 документов, 170 записей, 148 отношений, 1060 тестов,
  глобальное покрытие 99% (5101 инструкций / 1876 веток; на модулях
  folder-config — 100%). Счётчики приведены к факту в том же коммите, что и
  [[bug-linkcheck-command-missing]], [[bug-skills-tree-section-count-own-only]], [[bug-suggest-score-normalized-to-max]], [[bug-config-location-unicode-escape]] (4 новых репорта, 4 record-файла). Дефект системный: счётчики
  в README обновляются вручную и каждый цикл контента отстают — статус не
  меняется.

## Исправление (2026-11-25)

Исправлено закрывающим коммитом PR #57 (вместе с секциями «Исправление» всех репортов): все счётчики приведены к
измеренному факту — README (1084 теста; 99% покрытие — 5186 инструкций /
1920 веток; 376 документов, 170 записей, 152 отношений; 18 dir_types /
23 doc_types / 13 entity_types / 9 relation_types), demo/README (types list
строка) и references/state/13-demo-dataset.md (таблица типов + состав
документов 188 md / 1 csv / 187 json / 15 opaque). Приёмка из задачи D7 плана
softdoc (пересчёт от `types list` и `docs tree`) выполнена; предложение 2
- 2026-11-26 — повторные эпизоды: наполнение плана «Интероп-экспорты» (422→423)
  и [[bug-derived-from-drift-reanchoring]] (424→425) — каждый раз синхронно правились 5 файлов (README,
  state/01+13 × 2 зеркала, HOME) assert-скриптом; предложение 2 («счётчики —
  производные, единый расчёт») остаётся открытым.
(чек-лист в шаблоне PR) остаётся процессным — см. план doc-tags/lifecycle.
