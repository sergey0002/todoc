---
id: doc:projects/todoc/user/howto/work-queue.md
title: "Вести очередь работ"
doc_type: howto
lang: ru
created: 2026-12-07
updated: 2026-12-07
diataxis: howto
audience: ["user", "agent"]
tags: ["howto", "docs", "user-docs", "queues"]
---

# Вести очередь работ

## Задача

Разбить большую работу на этапы с зависимостями и вести её с возобновлением: какой
этап готов к старту, кто его взял, чем подтверждено завершение.

## Рецепт

1. Опишите очередь запросом: `request_id` (идемпотентность), `actor`,
   `expected_revision` и `payload` с деревом этапов. Зависимость `requires` не даст
   начать `ship` раньше `build`:

```bash doctest
todoc init --root kb --apply --output json > /dev/null
cat > create.json <<'JSON'
{"request_id": "r1", "actor": {"kind": "agent", "id": "worker-1"}, "expected_revision": 0,
 "payload": {"record_id": "work_queue:release", "title": "Выпуск", "goal": "Собрать и выпустить",
  "tree": {"nodes": [
    {"id": "build", "type": "action", "prompt": "Собрать пакет", "entry": "normal", "props": {"required": true, "acceptance": "Есть артефакт"}},
    {"id": "ship", "type": "action", "prompt": "Опубликовать", "props": {"required": true, "acceptance": "Есть ссылка"}}],
   "edges": [{"id": "build-ship", "from": "build", "to": "ship", "kind": "requires"}]}}}
JSON
todoc queues create --root kb --input-file create.json --save-plan create-plan.json --output json
todoc plan apply --root kb --plan-file create-plan.json --output json
# expect: "queue_id": "work_queue:release"
# expect: "applied": true
```

2. Спросите, что готово к старту:

```bash doctest
todoc queues next --root kb --id work_queue:release --output json
# expect: "id": "build"
```

3. Возьмите этап в работу. Каждое изменение — запрос с ожидаемой ревизией очереди и
   ожидаемым статусом этапа:

```bash doctest
cat > start.json <<'JSON'
{"request_id": "r2", "actor": {"kind": "agent", "id": "worker-1"}, "expected_revision": 1,
 "payload": {"status": "in_progress", "expected_status": "pending"}}
JSON
todoc queues steps status --root kb --queue work_queue:release --id build --set in_progress --input-file start.json --save-plan start-plan.json --output json
todoc plan apply --root kb --plan-file start-plan.json --output json
todoc queues steps list --root kb --queue work_queue:release --output json
# expect: "attempt_id"
# expect: "effective_status": "in_progress"
```

4. Завершение (`--set done`) требует `attempt_id` из `queues steps read` и
   `result` с `summary` и `evidence_refs` — ссылками на доказательства. Сводка и
   условия закрытия — `queues read` / `queues status`.

## Проверка

```bash doctest
todoc queues validate --root kb --id work_queue:release --output json
todoc queues history --root kb --id work_queue:release --output json
# expect: "ok": true
```

## Подводные камни

- `queue.request_invalid` — запрос не прошёл схему (частое: неверный
  `expected_status`, допустимы `pending|in_progress|waiting|blocked|done|failed|cancelled`).
- Устаревшая `expected_revision` — отказ: перечитайте очередь и повторите с новой ревизией.
- Очередь — запись под охраной: правьте её только командами `queues`, не руками
  (`sync` откажет).
- Составить очередь вместе с человеком помогает скил `queue-builder`.
