---
id: doc:projects/todoc/user/howto/queue-incidents.md
title: "Сбой этапа, пауза и правка очереди"
doc_type: howto
lang: ru
created: 2026-12-07
updated: 2026-12-07
diataxis: howto
audience: ["user", "agent"]
tags: ["howto", "docs", "user-docs", "queues", "incidents"]
---

# Сбой этапа, пауза и правка очереди

## Задача

Довести очередь работ до конца, когда что-то пошло не так: этап упал, человек решает,
повторить его или остановить, очередь ставится на паузу посреди попытки, а план надо
поправить на ходу.

## Рецепт

Начало — как в рецепте [«Вести очередь работ»](work-queue.md): очередь
`work_queue:release` из этапов `build → ship`. Каждое изменение очереди — запрос с
`request_id`, `actor` и `expected_revision`; ниже его собирает маленький помощник
`req.py`, который читает текущую ревизию и последнюю попытку этапа.

1. Очередь и помощник:

```bash doctest
todoc init --root kb --apply --output json >/dev/null
cat > create.json <<'JSON'
{"request_id": "c1", "actor": {"kind": "agent", "id": "worker-1"}, "expected_revision": 0,
 "payload": {"record_id": "work_queue:release", "title": "Выпуск", "goal": "Собрать и выпустить",
  "tree": {"nodes": [
    {"id": "build", "type": "action", "prompt": "Собрать пакет", "entry": "normal", "props": {"required": true, "acceptance": "Есть артефакт"}},
    {"id": "ship", "type": "action", "prompt": "Опубликовать", "props": {"required": true, "acceptance": "Есть ссылка"}}],
   "edges": [{"id": "build-ship", "from": "build", "to": "ship", "kind": "requires"}]}}}
JSON
todoc queues create --root kb --input-file create.json --save-plan plan.json --output json >/dev/null
todoc plan apply --root kb --plan-file plan.json --output json >/dev/null
cat > req.py <<'PY'
"""req.py ACTOR PAYLOAD — запрос к очереди с текущей ревизией; @ATT/@INC — последняя попытка/инцидент build, @NOW — текущее время UTC."""
import datetime, json, subprocess, sys, uuid
def read(*args):
    out = subprocess.run(["todoc", *args, "--root", "kb", "--output", "json"], capture_output=True, text=True).stdout
    return json.loads(out)["data"]["result"]
revision = read("queues", "read", "--id", "work_queue:release")["queue"]["revision"]
step = read("queues", "steps", "read", "--queue", "work_queue:release", "--id", "build")["step"]
payload = sys.argv[2].replace("@ATT", (step.get("last_attempt") or {}).get("attempt_id", ""))
payload = payload.replace("@INC", step["incidents"][-1]["incident_id"] if step["incidents"] else "")
payload = payload.replace("@NOW", datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"))
actor = {"kind": "human", "id": "sergey"} if sys.argv[1] == "human" else {"kind": "agent", "id": "worker-1"}
print(json.dumps({"request_id": uuid.uuid4().hex, "actor": actor, "expected_revision": revision,
                  "payload": json.loads(payload)}, ensure_ascii=False))
PY
todoc queues list --root kb --output json
# expect: "record_id": "work_queue:release"
# expect: "revision": 1
```

2. Агент берёт этап и сообщает о сбое. Ошибка описывается структурно: источник, код,
   сообщение и `effect_state` — успел ли внешний эффект произойти. Сбой открывает
   инцидент; без правила в политике `on_error` он ждёт решения человека:

```bash doctest
python3 req.py agent '{"expected_status": "pending"}' > r.json
todoc queues steps status --root kb --queue work_queue:release --id build --set in_progress --input-file r.json --save-plan plan.json --output json >/dev/null
todoc plan apply --root kb --plan-file plan.json --output json >/dev/null
python3 req.py agent '{"expected_status": "in_progress", "attempt_id": "@ATT", "error": {"source": "cli", "code": "build.error", "message": "Тесты упали", "effect_state": "not_applied"}}' > r.json
todoc queues steps status --root kb --queue work_queue:release --id build --set failed --input-file r.json --save-plan plan.json --output json >/dev/null
todoc plan apply --root kb --plan-file plan.json --output json
# expect: "incident_status": "awaiting_user"
```

3. Человек повторяет этап: `steps retry` — короткая форма решения `retry` по последнему
   инциденту. Агенту такое решение недоступно (`queue.human_required`):

```bash doctest
python3 req.py human '{"expected_status": "failed", "reason": "Починили тест"}' > r.json
todoc queues steps retry --root kb --queue work_queue:release --id build --input-file r.json --save-plan plan.json --output json >/dev/null
todoc plan apply --root kb --plan-file plan.json --output json
# expect: "incident_status": "resolved"
# expect: "status": "pending"
```

4. Полная форма — `steps decide` с `incident_id` и решением `route` (в шаг-обработчик
   с `entry: on_error`), `retry` или `stop`:

```bash doctest
python3 req.py agent '{"expected_status": "pending"}' > r.json
todoc queues steps status --root kb --queue work_queue:release --id build --set in_progress --input-file r.json --save-plan plan.json --output json >/dev/null
todoc plan apply --root kb --plan-file plan.json --output json >/dev/null
python3 req.py agent '{"expected_status": "in_progress", "attempt_id": "@ATT", "error": {"source": "cli", "code": "build.error", "message": "Снова упало", "effect_state": "not_applied"}}' > r.json
todoc queues steps status --root kb --queue work_queue:release --id build --set failed --input-file r.json --save-plan plan.json --output json >/dev/null
todoc plan apply --root kb --plan-file plan.json --output json >/dev/null
python3 req.py human '{"incident_id": "@INC", "decision": "retry", "reason": "Повторить после фикса окружения"}' > r.json
todoc queues steps decide --root kb --queue work_queue:release --id build --input-file r.json --save-plan plan.json --output json >/dev/null
todoc plan apply --root kb --plan-file plan.json --output json
# expect: "operation": "step.decide"
# expect: "incident_status": "resolved"
```

5. Пауза посреди попытки и отчёт о факте: очередь ставится на паузу, а результат уже
   начатой попытки досылается `steps report` (`attempt_id`, `observed_at`, `result` или
   `error`). Доказательство — локальный файл или запись:

```bash doctest
python3 req.py agent '{"expected_status": "pending"}' > r.json
todoc queues steps status --root kb --queue work_queue:release --id build --set in_progress --input-file r.json --save-plan plan.json --output json >/dev/null
todoc plan apply --root kb --plan-file plan.json --output json >/dev/null
python3 req.py agent '{"status": "paused", "expected_status": "in_progress", "reason": {"code": "night", "message": "Пауза на ночь"}}' > r.json
todoc queues status --root kb --id work_queue:release --set paused --input-file r.json --save-plan plan.json --output json >/dev/null
todoc plan apply --root kb --plan-file plan.json --output json >/dev/null
mkdir -p kb/dist && echo pkg > kb/dist/build.txt
python3 req.py agent '{"attempt_id": "@ATT", "observed_at": "@NOW", "result": {"summary": "Пакет собран", "evidence_refs": [{"kind": "file", "path": "dist/build.txt"}]}}' > r.json
todoc queues steps report --root kb --queue work_queue:release --id build --input-file r.json --save-plan plan.json --output json >/dev/null
todoc plan apply --root kb --plan-file plan.json --output json
# expect: "operation": "step.report"
# expect: "status": "done"
```

6. Правка плана — `queues edit` со структурными операциями (`add_node`,
   `edit_pending_node`, `add_edge`, `remove_edge`, `set_policy`, `set_bindings`); все
   операции запроса — одна ревизия. Меняются только ещё не начатые этапы:

```bash doctest
python3 req.py agent '{"reason": "Уточнили критерий", "ops": [{"op": "edit_pending_node", "id": "ship", "set": {"props": {"acceptance": "Есть ссылка на релиз"}}}]}' > r.json
todoc queues edit --root kb --id work_queue:release --input-file r.json --save-plan plan.json --output json >/dev/null
todoc plan apply --root kb --plan-file plan.json --output json
todoc queues steps read --root kb --queue work_queue:release --id ship --output json
# expect: "operation": "edit"
# expect: Есть ссылка на релиз
```

## Проверка

`queues read --id work_queue:release` — `open_incidents` пуст, у `build` статус `done`;
`queues history` показывает каждый запрос с квитанцией.

## Подводные камни

- `queue.human_required` — решения по инцидентам `awaiting_user` и авторизация повтора
  принимает только `actor.kind: human`.
- `queue.effect_unknown` — при `effect_state: applied|unknown` повтор требует
  `effect_resolution` с доказательствами: иначе эффект (письмо, платёж) случится дважды.
- `queue.evidence_missing` — завершение действия без `evidence_refs` на локальный файл
  или запись.
- `queue.replan_required` — повтор этапа, результатом которого уже воспользовались
  следующие: добавьте новые этапы с `repeat_of`.
- Сохранённый план (`--save-plan`) устаревает при любом изменении очереди — сделайте
  предпросмотр заново.
- Пакет типа `work_queue` в датасет без него ставит `todoc queues types install`
  (предпросмотр → `--apply`; изменённый пакет не перезаписывается).
