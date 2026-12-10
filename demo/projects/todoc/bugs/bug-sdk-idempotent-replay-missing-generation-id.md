---
id: "doc:projects/todoc/bugs/bug-sdk-idempotent-replay-missing-generation-id.md"
title: "повтор SDK-плана с тем же idempotency-key возвращает реконструированный prior-итог без generation_id и corpus_digest"
doc_type: bug_report
lang: ru
created: 2026-12-07
updated: 2026-12-09
status: open
severity: docs
agent_impact: friction
tokens_extra_est: 600
tags: [bugs, bug-report, sdk, idempotency, history]
legacy_id: "BUG-120"
---

# повтор SDK-плана с тем же idempotency-key возвращает реконструированный prior-итог без generation_id и corpus_digest

| Поле | Значение |
|---|---|
| Bug ID | bug-sdk-idempotent-replay-missing-generation-id |
| Компонент | cli |
| Обнаружено | 2026-12-07 — полный аудит CLI, replay SDK batch plan |
| Окружение | todoc 0.1.0, Python 3.11.2, Linux (песочница Arena) |

## Сводка

Повторный `plan apply --plan-file <batch> --idempotency-key K` после успешного
применения дедуплицируется (мутации нет), но форма ответа отличается от первого
применения: `generation_id` и `corpus_digest` равны `null`, а `applied` — это
**число**, восстановленное из basis журнала (в первом ответе — тоже число,
но рядом живые generation-поля). Агент, сверяющий два конверта, видит
расхождение и не может понять, применился ли план. Категория: неочевидное
поведение; help-формулировка («same key re-applies idempotently») честна.

## Шаги воспроизведения

1. `todoc plan apply --root R --plan-file batch.json --idempotency-key sdk-key-1`
   → `{plan_digest: "sha256:a3f821b3…", applied: 1, skipped: [], generation_id:
   "905fe11e17cb", corpus_digest: "sha256:772c63b4…"}`.
2. Повтор той же команды →
   `{plan_digest: "sha256:a3f821b3…", applied: 1, skipped: [], generation_id:
   null, corpus_digest: null}` — exit 0.
3. На диске файл создан **один** раз; в журнале одно событие `batch_plan`
   (change_id sdk-key-1) — дедуп работает.

## Ожидаемое поведение

Задокументированная форма replay-ответа: «при повторе ключа возвращается итог
первого применения, восстановленный из журнала; generation_id/corpus_digest
неизвестны (null)». Опционально: сохранять generation_id/corpus_digest в basis
события `batch_plan` и отдавать их в replay — тогда оба конверта совпадают.

Источник: `src/todoc/sdk/session.py:472-484` — replay собирает ответ из
`prior.get("applied")`/`prior.get("skipped")` события с `kind: batch_plan`;
generation-поля не сохраняются (`record_event` пишет payload без них).

## Фактическое поведение

- Дедуп честный: файлы не трогаются, prior-итог возвращается.
- Форма ответа несовместима с первым ответом (null вместо идентификаторов).

## Доказательства

```
# первый apply
{"plan_digest": "sha256:a3f821b3…", "applied": 1, "skipped": [],
 "generation_id": "905fe11e17cb", "corpus_digest": "sha256:772c63b4…"}
# replay тем же ключом
{"plan_digest": "sha256:a3f821b3…", "applied": 1, "skipped": [],
 "generation_id": null, "corpus_digest": null}
# журнал: одно событие batch_plan; на диске один файл
```

Код: `sdk/session.py:472-484` (replay), `:525-533` (payload первого применения
без generation-полей).

## Воздействие

- Сверка «применился ли план» по конвертам вводит в заблуждение: null-поля
  выглядят как неполное применение. Разбор занял один дополнительный прогон +
  чтение кода (~600 токенов).
- severity docs: поведение корректное, документации нет; `agent_impact: friction`.

## Предложение по исправлению

1. В `docs/state/cli.md` (plan apply, SDK-планы): описать replay-ответ и его
   отличия (generation_id/corpus_digest = null).
2. Опционально: включить generation_id/corpus_digest первого применения в basis
   события `batch_plan` и возвращать их в replay — конверты станут идентичными.
3. Тест: replay-конверт документированной формы.

## Заметки

- Дедуп-механика сама по себе работает корректно (кандидат «replay не
  дедуплицирует» проверен и снят: applied в replay — это счётчик prior-путей,
  не повторная мутация).
- Проверка после фикса: два конверта либо идентичны, либо различие описано в
  справке.
