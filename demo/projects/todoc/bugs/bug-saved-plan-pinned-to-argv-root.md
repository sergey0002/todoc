---
id: "doc:projects/todoc/bugs/bug-saved-plan-pinned-to-argv-root.md"
title: "сохранённый план прибит к root из argv — при replay на другом корне того же датасета --root молча игнорируется"
doc_type: bug_report
lang: ru
created: 2026-12-07
updated: 2026-12-09
status: open
severity: minor
agent_impact: friction
tokens_extra_est: 1200
tags: [bugs, bug-report, plan, replay, paths]
legacy_id: "BUG-117"
---

# сохранённый план прибит к root из argv — при replay на другом корне того же датасета --root молча игнорируется

| Поле | Значение |
|---|---|
| Bug ID | bug-saved-plan-pinned-to-argv-root |
| Компонент | cli |
| Обнаружено | 2026-12-07 — полный аудит CLI, перенос saved plan на копию датасета |
| Окружение | todoc 0.1.0, Python 3.11.2, Linux (песочница Arena) |

## Сводка

Сохранённое превью (`--save-plan`) хранит командную строку с абсолютным
`--root`. При `plan apply --root <другая-копия> --plan-file …` для того же
`dataset_id` CLI проверяет только совпадение dataset_id и реплеит argv «как
есть» — `--root` вызывающей команды **молча игнорируется**, план исполняется
против корня из argv. Категория: неочевидное поведение, потенциально опасное
(правка уходит не туда, куда указал агент).

## Шаги воспроизведения

1. На копии A: `todoc tags set --root A --id doc:home --tags "проба" --mode add --save-plan plan.json` — в argv сохраняется `--root A`.
2. Скопировать датасет: `cp -r A B` (тот же `dataset_id`).
3. `todoc plan apply --root B --plan-file plan.json`
   → реплей выполняется **против A** (root из argv), не против B.
4. Проверка направленности: если состояние A уже изменено первым применением,
   CAS возвращает `write.hash_mismatch` («The tags preview is stale.») —
   ошибку о состоянии A. Будь реплей направлен на B, CAS прошёл бы
   (B хранит состояние, соответствующее плану).

## Ожидаемое поведение

- Либо `--root` вызывающей команды перекрывает root плана,
  либо реплей при `roots ≠ argv root` завершается честной диагностикой
  (например `plan.root_mismatch`), а не молча исполняет против argv-корня.
- Источник: `src/todoc/cli.py::_replay_saved_plan` — проверяется только
  `dataset_id` (`plan.dataset_mismatch`), затем `replay_argv(data)` запускает
  сохранённый argvverbatim.

## Фактическое поведение

- Тот же dataset_id → реплей против argv-корня, `--root` игнорируется молча.
- Чужой dataset_id → честный отказ `plan.dataset_mismatch`.
- Несуществующий argv-корень → `config.missing_dataset` (сообщение называет
  путь из argv, а не переданный `--root` — что и выдало несоответствие).

## Доказательства

```
plan.json: {"argv": ["tags", "set", "--root", "/tmp/…/poly", …], "dataset_id": "dataset-80c70868"}
$ todoc plan apply --root /tmp/…/poly2 --plan-file plan.json
exit=0, ok=false, diagnostic: write.hash_mismatch «The tags preview is stale.»
# poly2 — копия ДО применения; его doc:home соответствует plan.expected_hash.
# Отказ по состоянию poly ⇒ реплей шёл против poly (argv root).
```

Ранний прогон (пересборка песочницы): план с argv `--root /tmp/…/demo-copy`
при `--root <валидная-копия>` → `config.missing_dataset: No dataset at
/tmp/…/demo-copy` — путь взят из argv.

## Воздействие

- Агент, работающий с копиями датасетов (полигоны, тесты), молча мутирует
  исходный корень вместо указанного. CAS может спасти (стало здесь), но при
  совпадении состояния правка попадает в неожиданное место без предупреждения.
- Обход: правка plan.json вручную (root в argv) — 1 редактирование + повтор;
  перерасход ~1.2k токенов на эпизод.
- severity minor: данные не теряются (CAS + журнал), но направление записи
  нарушено; `agent_impact: friction`.

## Предложение по исправлению

1. В `_replay_saved_plan`: при переданных `roots`, отличных от root в argv,
   возвращать `plan.root_mismatch` (или подставлять `--root` из вызова).
2. Тест: save-plan на A → apply с `--root B` → честный отказ либо правка в B.
3. Документировать в `docs/state/cli.md`: «saved plan привязан к root из argv».

## Заметки

- Связан с [[bug-plan-apply-saved-preview-no-apply-flag]] (saved preview применяется немедленно) — вместе они делают
  перенос плана на копию дважды неочевидным.
- Проверка после фикса: apply с чужим `--root` не мутирует исходный корень.
