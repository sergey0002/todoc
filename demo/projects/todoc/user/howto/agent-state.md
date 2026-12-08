---
id: doc:projects/todoc/user/howto/agent-state.md
title: "Стейт сессии агента"
doc_type: howto
lang: ru
created: 2026-12-07
updated: 2026-12-07
diataxis: howto
audience: ["user", "agent"]
tags: ["howto", "docs", "user-docs", "state", "session"]
---

# Стейт сессии агента

## Задача

Запомнить между вызовами CLI небольшие настройки сессии — окно проектов, уровень журнала,
режим подсказок скилов, курсор флоу — не трогая датасет и не передавая флаги каждый раз.

## Рецепт

Стейт — файл пользователя `$XDG_STATE_HOME/todoc/state-<dataset_id>.json` (по умолчанию
`~/.local/state/todoc/`), отдельный для каждого датасета. Ключи — из белого списка:

| Ключ | Что хранит | Кто пишет |
|---|---|---|
| `context.current_project`, `context.projects` | фокус и окно проектов | `project use/focus/add/remove` |
| `log.level` | уровень операционного журнала (`off`…`all`) | `state set` |
| `agent.guidance_mode` | режим `skills read` по умолчанию (`auto`, `compact`, `guided`) | `state set` |
| `flow.active` | курсор флоу | `flows step --save-cursor` |

1. Посмотрите, что сейчас установлено (`--prefix` сужает список):

```bash doctest
todoc state list --root demo --output json
# expect: "ok": true
```

2. Установите значение. Как любая запись, `state set` сначала показывает план
   (`previous` → `value`), `--apply` пишет:

```bash doctest
todoc state set log.level error --root demo --output json
todoc state set log.level error --root demo --apply --output json
todoc state get log.level --root demo --output json
# expect: "previous": null
# expect: "value": "error"
```

3. Удалите значение — команда вернёт поведение по умолчанию:

```bash doctest
todoc state unset log.level --root demo --apply --output json
todoc state get log.level --root demo --output json
# expect: "value": null
```

## Проверка

`state list` показывает только установленные ключи; `state get` неустановленного ключа
отвечает `"value": null`.

## Подводные камни

- `state.unknown_key` — ключа нет в белом списке; произвольные заметки агента храните в
  документах датасета, не в стейте.
- Значения проверяются: недопустимый `log.level` или `agent.guidance_mode` отвергается
  до записи.
- Стейт локален: в CI и у другого пользователя его нет, поэтому скрипты передают
  `--project`/`--log-level` явно.
- Флаг вызова важнее переменной окружения, переменная — важнее стейта
  (`project show` → `scope_source`).
