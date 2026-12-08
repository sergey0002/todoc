---
id: doc:projects/todoc/user/howto/trace-journal.md
title: "Журнал вызовов: trace"
doc_type: howto
lang: ru
created: 2026-12-07
updated: 2026-12-07
diataxis: howto
audience: ["user", "agent"]
tags: ["howto", "docs", "user-docs", "trace", "logging"]
---

# Журнал вызовов: trace

## Задача

Разобрать, что агент делал с базой: какие команды вызывал, какие из них упали, где
ответы обрезались по бюджету, — и почистить журнал, когда он больше не нужен.

## Рецепт

Каждый вызов CLI пишет строку в операционный журнал пользователя (JSONL в
`$XDG_STATE_HOME/todoc/`, не в датасете). Уровень задаёт `--log-level`
(`off|error|warning|notice|all`), свой файл — `--log-file`, сессию — `--session-id` или
`TODOC_SESSION_ID`.

1. Сделайте пару вызовов в одной сессии, один — с ошибкой:

```bash doctest
export TODOC_SESSION_ID=howto-trace
todoc status --root demo --output json >/dev/null
todoc docs read --root demo --id doc:no-such-doc --output json >/dev/null || true
todoc trace tail --root demo --limit 2 --output json
# expect: "command"
# expect: "exit_code"
```

2. Сводка: число вызовов, ошибки по кодам, обрезанные ответы:

```bash doctest
todoc trace stats --root demo --output json
# expect: "calls_total"
```

3. Очистка — с предпросмотром, как любая запись:

```bash doctest
todoc trace clear --root demo --output json
# expect: "ok": true
```

## Проверка

`trace tail` показывает последние вызовы сверху; у упавшего вызова ненулевой
`exit_code`.

## Подводные камни

- Журнал пишется на машине пользователя: у другого агента или в CI он свой.
- `--log-level off` отключает запись — для замеров стоимости не используйте его.
- Журнал не история датасета: изменения файлов смотрите в `todoc log`.
