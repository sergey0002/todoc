---
id: doc:projects/todoc/bugs/bug-queue-finish-rechecks-consumed-input-refs.md
title: "очередь не закрыть, если done-этап по замыслу удалил свой входной файл (input_refs перепроверяются при финише)"
doc_type: bug_report
lang: ru
created: 2026-12-09
updated: 2026-12-09
legacy_id: "BUG-137"
severity: "minor"
agent_impact: ["workaround"]
component: "queues"
found: "2026-12-09"
status: "open"
tags: ["bugs", "bug-report", "queues", "work-queue", "docs-intake"]
---

# очередь не закрыть, если done-этап по замыслу удалил свой входной файл (input_refs перепроверяются при финише)

| Поле | Значение |
|---|---|
| Bug ID | bug-queue-finish-rechecks-consumed-input-refs |
| Компонент | queues (`src/todoc/application/queue_model.py`, `_queue_status`) |
| Обнаружено | 2026-12-09 — закрытие очереди `work_queue:todoc-docs-intake` после приёма `docs/` |
| Окружение | todoc 0.1.0, Python 3.11.2, Linux (песочница Arena) |

## Сводка

Этап очереди приёма получает на вход дословную копию (`input_refs: [{kind: file, path: …}]`) и по
своему же промпту удаляет её, если документ не целевой. Пока этап открыт, это ловится
(`queue.reference_missing` — урок записан в журнале: сначала закрыть этап, потом удалять копию).
Но и после `done` `_queue_status` снова проверяет `input_refs` каждого обязательного этапа и кладёт
отсутствующие в `finish_blockers`. Очередь, где этапы честно «съели» свой вход, не закрывается.

## Шаги воспроизведения

1. Очередь с этапом `X`, `input_refs: [{kind: file, path: projects/todoc/archive/…/copy.md}]`.
2. Довести `X` до `done` (`queues steps status --set done`), затем удалить `copy.md` и `sync`.
3. `TODOC_PROJECT=todoc todoc --root demo queues status --id work_queue:…` →
   `can_finish: false`, `finish_blockers: [{node_id: X, code: queue.reference_missing, …}]`.

## Ожидаемое поведение

Для этапа в `done` вход уже потреблён: проверять стоит только `evidence_refs` результата (или
сверять вход по снимку на момент `done`), а не текущее наличие входного файла. Альтернатива —
операция `queues edit`, которая разрешает переписать входы завершённого этапа с причиной.

## Фактическое поведение

25 из 62 этапов очереди приёма давали `queue.reference_missing` по удалённым копиям
(`archive/refactoring-cli/` 20, `archive/audits/` 2, `archive/plan/` 3). `edit_pending_node` к done-этапам
неприменим, другого пути нет.

## Доказательства

```
"can_finish": false,
"finish_blockers": [{"node_id": "cliaudit", "code": "queue.reference_missing",
  "ref": {"kind": "file", "path": "projects/todoc/archive/audits/cliaudit.md"}}, … 25 шт.]
```

Код: `refs = list(node.get('input_refs', []))` и `finish_blockers.extend(ref_errors …)` в
`_queue_status` — без учёта статуса этапа.

## Воздействие

Обход только ручной: временно вернуть удалённые файлы из истории git, закрыть очередь с
human confirmation, удалить файлы снова. Так и закрыта `work_queue:todoc-docs-intake`
(2026-12-09, подтверждение владельца в чате). Агент без доступа к истории git застрял бы.

## Предложение по исправлению

В `_queue_status` для `status == 'done'` проверять только `evidence_refs` последней попытки;
`input_refs` — только для незавершённых этапов. Тест: done-этап с удалённым входом не блокирует
финиш, открытый — блокирует.

## Заметки

- Связано с уроком журнала приёма «этап не закрыть после удаления копии» — это та же проверка,
  но на этапе финиша очереди.
