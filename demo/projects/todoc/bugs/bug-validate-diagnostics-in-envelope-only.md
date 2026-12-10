---
id: "doc:projects/todoc/bugs/bug-validate-diagnostics-in-envelope-only.md"
title: "validate кладёт диагностики в конверт, а result содержит только сводку — асимметрия с остальным CLI"
doc_type: bug_report
lang: ru
created: 2026-12-07
updated: 2026-12-09
status: open
severity: minor
agent_impact: friction
tokens_extra_est: 1500
tags: [bugs, bug-report, validate, envelope, output]
legacy_id: "BUG-118"
---

# validate кладёт диагностики в конверт, а result содержит только сводку — асимметрия с остальным CLI

| Поле | Значение |
|---|---|
| Bug ID | bug-validate-diagnostics-in-envelope-only |
| Компонент | cli |
| Обнаружено | 2026-12-07 — полный аудит CLI, разбор конверта `validate --all` |
| Окружение | todoc 0.1.0, Python 3.11.2, Linux (песочница Arena) |

## Сводка

У большинства команд CLI элементы выборки лежат в `data.result.items`, а
`diagnostics` конверта — только для ошибок самого вызова. `validate` ломает
паттерн: сам результат проверки (диагностики датасета) живёт в **конвертном**
`diagnostics[]`, а `data.result` содержит только сводку по датасетам
(`diagnostic_count`, без items). Агент, парсящий ответ по общему паттерну,
дважды «не находит» диагностики.

## Шаги воспроизведения

1. Создать файл, нарушающий схему (минимальный markdown с `doc_type: note`
   без `id/lang/created/updated`).
2. `todoc validate --root R --all`
   → exit 3, `ok: false`;
   `data.result` = `{"datasets": [{"dataset_id": …, "root": …, "documents": N,
   "diagnostic_count": 4}]}` — items в result **нет**;
   `diagnostics` (уровень конверта) — 4 элемента `document.schema_violation`.

## Ожидаемое поведение

Единый шейп: выборка — в `data.result.items` (как у `scan`, `docs list`,
`records query`, `stale` и др.), конвертные `diagnostics` — для ошибок вызова.
Либо асимметрия явно задокументирована в глоссарии «Конверт ответа»
(`demo/glossary/envelope.md`) и справочнике `docs/state/cli.md` в разделе
validate.

Источник: глоссарий [envelope](../../core/glossary/envelope.md) описывает конверт
 generically; исключения для validate не упомянуты.

## Фактическое поведение

- `data.result.items` отсутствует/пуст, все содержательные диагностики —
  в конвертном `diagnostics[]` (в том числе warning-уровня при ok:true).
- Парсер «по общему паттерну» видит пустой результат при валидных данных.

## Доказательства

```
$ todoc validate --root R --all
exit=3, ok=false
data.result keys: ['datasets']
data.result.datasets[0] keys: ['dataset_id','diagnostic_count','documents','root']
конверт diagnostics: 4 × document.schema_violation
data.result.items: отсутствует
```

Код: `src/todoc/cli.py:693-710` — `_emit_result({"datasets": reports}, output,
collected, has_error)`: `collected` (диагностики) уходит в конверт, в result —
только сводка.

## Воздействие

- За сессию аудита дважды затратный разбор: сначала «validate вернул пусто»
  (пока не заметил `diagnostics` конверта), затем перепроверка через
  `scan_and_validate` напрямую. Перерасход ~1.5k токенов на эпизод; у агента
  без прямого доступа к коду — риск ложного вывода «датасет чист» при
  чтении только `data`.
- severity minor: данные не искажаются, но контракт ответа противоречит
  остальному CLI; `agent_impact: friction`.

## Предложение по исправлению

1. Привести validate к общему шейпу: диагностики — в `data.result.items`,
   сводка остаётся рядом (обратная совместимость: дублировать, не переносить).
2. Минимальный вариант: задокументировать исключение в глоссарии envelope и
   справочнике validate.
3. Тест: конверт validate содержит items при ошибках схемы (или глоссарий
   описывает исключение).

## Заметки

- Смежное неочевидное поведение конверта: `stale` тоже прячет детали в
  конвертных `diagnostics[]` при result-сводке ([[bug-stale-result-summary-only]]); у validate же
  семантика ещё иная — его диагностики являются содержательным результатом,
  а не побочным каналом.
- Проверка после фикса: парсинг «items в result» возвращает диагностики.
