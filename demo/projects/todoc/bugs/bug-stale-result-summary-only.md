---
id: "doc:projects/todoc/bugs/bug-stale-result-summary-only.md"
title: "stale в result отдаёт только сводку {path: null, stale: N} — детали дрейфа живут в diagnostics конверта"
doc_type: bug_report
lang: ru
created: 2026-12-07
updated: 2026-12-09
status: open
severity: docs
agent_impact: friction
tokens_extra_est: 1000
tags: [bugs, bug-report, stale, output, staleness]
legacy_id: "BUG-124"
---

# stale в result отдаёт только сводку {path: null, stale: N} — детали дрейфа живут в diagnostics конверта

| Поле | Значение |
|---|---|
| Bug ID | bug-stale-result-summary-only |
| Компонент | cli |
| Обнаружено | 2026-12-07 — полный аудит CLI, дрейф-цикл stale (правка зависимости + sync) |
| Окружение | todoc 0.1.0, Python 3.11.2, Linux (песочница Arena) |

## Сводка

`stale --root R` при наличии дрейфа возвращает `data.result`
`{"path": null, "stale": 1}` — `path` равен null даже при ровно одном
затронутом документе. Какой именно документ устарел, что именно изменилось и
какой хэш ожидался — только в конвертном `diagnostics[]`
(`staleness.dependency_changed`, `path`, `evidence` с ожидаемым/фактическим
хэшем). Агент, читающий result, не получает главного — адресата дрейфа.
Категория: неочевидная форма конверта (сводка в result, содержимое — в
диагностике).

## Шаги воспроизведения

1. Править зависимость записи редактором: `records/terms/data-root.json`,
   поле definition; затем `todoc sync --root R records/terms/data-root.json --apply`.
2. `todoc stale --root R`
   → exit 0, result `{"path": null, "stale": 1}`;
   `diagnostics[0]`: `{code: "staleness.dependency_changed", severity: "warning",
   path: "exports/rasa-glossary.md", evidence: "records/terms/data-root.json#/definition@sha256:4431876e…"}`.

2026-12-08: выгрузки удалены волной 1 плана `agent-friendly-product-spec` (`exports/rasa-glossary.md`
больше нет). Воспроизведение на сгенерированном описании модуля (тоже `derived_from`), проверено
на копии демо: правка `facts` в `records/code_modules/application-interop.json` + `sync --apply` →
`todoc stale --project todoc` → result `{"path": null, "stale": 1}`, `diagnostics[0]`:
`{code: "staleness.dependency_changed", severity: "warning", path:
"projects/todoc/code/application/interop.md", evidence:
"projects/todoc/records/code_modules/application-interop.json#/facts@sha256:6dd1bdd5…"}` — та же асимметрия.

## Ожидаемое поведение

result со сводкой должен содержать список путей (`{"stale": 1, "paths":
["exports/rasa-glossary.md"]}`) — как другие сводки CLI; либо асимметрия
задокументирована в глоссарии [envelope](../../core/glossary/envelope.md) и
справочнике stale: «детали дрейфа — в diagnostics[] конверта».

## Фактическое поведение

- `result.path: null` при любом числе дрейфов; без чтения diagnostics агент
  не знает, что чинить (ack/reanchor требуют пути).
- Поля diagnostics при этом полноценны: путь, код, evidence с хэшами.

## Доказательства

```
$ todoc stale --root R
exit=0
data.result: {"path": null, "stale": 1}
diagnostics[0]: {"code": "staleness.dependency_changed", "severity": "warning",
                 "path": "exports/rasa-glossary.md",
                 "evidence": "records/terms/data-root.json#/definition@sha256:4431876e…"}
```

## Воздействие

- Обязательный разбор конвертных diagnostics на каждом дрейф-цикле
  (ack/reanchor без пути не построить); перерасход ~1k токенов на цикл.
  Первая реакция «result пустой → дрейфа нет» — ложный вывод при беглом
  парсинге.
- severity docs: данные не искажаются, форма неочевидна; `agent_impact: friction`.

## Предложение по исправлению

1. Добавить в result агрегированные пути (`paths: [...]`) рядом со счётчиком.
2. Минимальный вариант: задокументировать форму в справочнике stale и
   глоссарии envelope (детали — в diagnostics[]).

## Заметки

- Сводно о формах конверта: validate ([[bug-validate-diagnostics-in-envelope-only]]) кладёт содержательные
  диагностики в конверт; stale — детали дрейфа в конверт при result-сводке;
  SDK idempotency-replay ([[bug-sdk-idempotent-replay-missing-generation-id]]) возвращает реконструированный итог.
  Полезно единое место «формы конвертов» в документации.
- Проверка после фикса: result содержит пути (или документация описывает
  форму).
