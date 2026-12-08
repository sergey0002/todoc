---
id: doc:projects/todoc/user/troubleshooting/queue-errors.md
title: "Очередь работ не даёт сделать переход"
doc_type: troubleshooting
lang: ru
created: 2026-12-07
updated: 2026-12-07
diataxis: howto
audience: ["user", "agent"]
tags: ["troubleshooting", "docs", "user-docs", "queues"]
---

# Очередь работ не даёт сделать переход

## Симптом

`todoc queues …` отказывает при старте или завершении этапа, при закрытии очереди или при
повторе: «нужен человек», «нет доказательства», «зависимости не завершены», «очередь
изменилась».

## Коды диагностик

| Код | Что означает |
|---|---|
| `queue.not_found` | очереди, этапа, попытки или инцидента с таким id нет (exit 3) |
| `queue.type_missing` | тип `work_queue` не установлен в корне |
| `queue.plan_stale` | очередь или её входы изменились после предпросмотра (exit 5) |
| `queue.human_required` | решение принимает человек (вопрос, `awaiting_user`, `stopped`) |
| `queue.confirmation_required` | закрытие очереди без подтверждения человека (exit 4) |
| `queue.evidence_missing` | нет summary или локального evidence (пустой `evidence_refs`) |
| `queue.dependency_incomplete`, `queue.required_incomplete` | зависимости или обязательные этапы не завершены |
| `queue.branch_unresolved`, `queue.step_inactive` | ветвь развилки не выбрана; этап в невыбранной ветви |
| `queue.step_not_pending`, `queue.transition_invalid` | переход не предусмотрен для текущего состояния |
| `queue.effect_unknown` | внешний эффект прошлой попытки не выяснен перед повтором |
| `queue.incident_unresolved`, `queue.incident_invalid` | висит неразрешённый инцидент |
| `queue.request_conflict` | тот же `request_id` с другим запросом |
| `queue.semantic_write_required` | очередь правили общими командами (exit 4) |
| `queue.index_failed` | переход записан (`committed=true`), индекс — нет (exit 6) |

## Причины

Очередь — запись `work_queue` с собственными инвариантами: граф этапов без циклов,
попытки с доказательствами, инциденты и решения людей. Любой переход идёт только через
`todoc queues` с предпросмотром и CAS по ревизии; общие `records edit`, `docs edit`,
`revert`, `fix` и `change apply` очередь не меняют. Решения, оставленные человеку, агент
принять не может — это защита, а не ошибка исполнения.

Воспроизведение: несуществующая очередь.

```bash doctest
todoc queues read --root demo --id work_queue:nope --output json
# expect-exit: 3
# expect: "code": "queue.not_found"
```

## Решение

1. Сначала прочитайте очередь: `todoc queues read --id <id>` (статус, прогресс,
   `finish_blockers`) и `todoc queues next --id <id>` (готовые этапы).
2. `queue.plan_stale`: удалите сохранённый план, повторите предпросмотр и примените новый
   хэш — не редактируйте файл очереди руками.
3. `queue.human_required`, `queue.confirmation_required`: передайте вопрос человеку и
   запишите его ответ с `actor` и `reason`.
4. `queue.evidence_missing`: приложите локальный файл или запись в `evidence_refs` и
   summary.
5. `queue.effect_unknown`: перед повтором укажите `effect_resolution` — был ли внешний
   эффект применён.
6. `queue.index_failed`: не повторяйте переход — выполните `todoc index rebuild --apply`;
   тот же запрос вернёт replay.

См. также: [очередь работ](../howto/work-queue.md),
[сбой этапа очереди](../howto/queue-incidents.md).
