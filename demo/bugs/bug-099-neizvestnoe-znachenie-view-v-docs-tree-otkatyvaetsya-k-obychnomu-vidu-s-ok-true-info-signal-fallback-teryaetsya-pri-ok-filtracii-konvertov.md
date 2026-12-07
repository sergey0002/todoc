---
id: doc:bugs/bug-099-neizvestnoe-znachenie-view-v-docs-tree-otkatyvaetsya-k-obychnomu-vidu-s-ok-true-info-signal-fallback-teryaetsya-pri-ok-filtracii-konvertov.md
title: "BUG-099: неизвестное значение --view в docs tree откатывается к обычному виду с ok:true — info-сигнал fallback теряется при ok-фильтрации конвертов"
doc_type: bug_report
lang: ru
created: 2026-12-07
updated: 2026-12-07
status: open
severity: docs
agent_impact: friction
tokens_extra_est: 700
---

# BUG-099: неизвестное значение --view в docs tree откатывается к обычному виду с ok:true — info-сигнал fallback теряется при ok-фильтрации конвертов

| Поле | Значение |
|---|---|
| Bug ID | BUG-099 |
| Компонент | cli |
| Обнаружено | 2026-12-07 — полный аудит CLI, свип атрибутов `docs tree` |
| Окружение | todoc 0.1.0, Python 3.11.2, Linux (песочница Arena) |

## Сводка

`docs tree --view <неизвестное>` выполняется с `ok: true` (exit 0) в обычном
виде, сигнализируя fallback только info-диагностикой `view.fallback` в
конверте. Семантика «fallback с диагностикой» — принятый дизайн (фикс
BUG-038 закрыл records read --view именно так, тест
`tests/cli/test_unified_failures.py`), и здесь она воспроизводится
консистентно. Проблема в уровне сигнала: при конвейерной обработке конвертов
с фильтром по `ok`/exit-коду info-диагностика теряется, и опечатка в
`--view` незаметна — агент получает другой срез данных, не зная об этом.
Категория: неочевидное поведение / уровень сигнала.

## Шаги воспроизведения

1. `todoc docs tree --root demo --view bogus-view --limit 2`
   → exit 0, `ok: true`,
   `diagnostics: [{"code": "view.fallback", "severity": "info"}]`,
   `meta.requested_view: "bogus-view"`, `meta.actual_view: "tree"`.
2. Конвейер, отбрасывающий конверты с `ok: false`, пропускает сигнал —
   выборка выглядит «нормальной».

## Ожидаемое поведение

Варианты (по возрастанию жёсткости): (а) задокументировать семантику
fallback в `docs/state/cli.md` и явно предупредить об info-уровне сигнала;
(б) поднять уровень диагностики до warning при полном отсутствии совпадения
имени вида; (в) отвергать неизвестное имя usage-ошибкой (жёстче прецедента
BUG-038).

Источник: BUG-038 (fixed 2026-11-28, коммит `7d32813`) — принятая семантика
«view.fallback с фактическим видом» для records read; здесь тот же паттерн.

## Фактическое поведение

- ok:true + info + выполнение в fallback-виде; `meta.requested_view` хранит
  бракованное значение (различимо только при внимательном разборе meta).

## Доказательства

```
$ todoc docs tree --root demo --view bogus-view --limit 2
exit=0 | ok=true | diagnostics=[view.fallback (info)]
meta: requested_view="bogus-view" actual_view="tree"
```

## Воздействие

- Один контрольный прогон для обнаружения; перерасход ~700 токенов. Риск:
  молчаливое изменение объёма выборки при опечатке; info-диагностика не
  поднимает exit-код и теряется в ok-фильтрации.
- severity docs: семантика осознанная и консистентная (BUG-038), проблема в
  заметности сигнала; `agent_impact: friction`.

## Предложение по исправлению

1. Минимально: описать семантику `--view` fallback в справочнике (все
   команды с `--view`), с пометкой «сигнал — info-диагностика view.fallback».
2. Поднять severity до warning для случая «имени вида не существует»
   (сейчас info даже при полном несовпадении).

## Заметки

- BUG-038: records read --view — fixed через fallback+диагностику; аддендум
  2026-12-07 в BUG-038 ссылается сюда.
- Смежные: BUG-055 (тихий пустой результат неизвестных фильтров docs search,
  major, open), BUG-086 (ok:true при неполном вызове команды).
- Проверка после фикса: справочник описывает fallback; уровень сигнала
  выбран и задокументирован.
