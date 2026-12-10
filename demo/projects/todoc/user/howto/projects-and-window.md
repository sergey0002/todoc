---
id: doc:projects/todoc/user/howto/projects-and-window.md
title: "Проекты и окно чтения"
doc_type: howto
lang: ru
created: 2026-12-07
updated: 2026-12-09
diataxis: howto
audience: ["user", "agent"]
tags: ["howto", "docs", "user-docs", "projects", "scope"]
---

# Проекты и окно чтения

## Задача

Работать с несколькими проектами одного датасета (`projects/<slug>/`): видеть их список,
выбирать фокус — проект, куда по умолчанию пишут команды, — и окно чтения — проекты,
которые видят поиск и списки. Общий проект `core` в окне всегда, если его не выключить.

## Рецепт

1. Посмотрите проекты датасета и текущее окно:

```bash doctest
todoc project list --root demo --output json
todoc project show --root demo --output json
# expect: "project": "todoc"
# expect: "layout": "projects"
```

2. Одна команда — один проект: флаг `--project` задаёт фокус только этого вызова и
   важнее переменной `TODOC_PROJECT` и сохранённого стейта:

```bash doctest
todoc docs list --root demo --project skill-manager --doc-type plan --limit 2 --output json
# expect: "ok": true
```

3. Закрепите окно на сессию. `project use` заменяет окно целиком: первый проект — фокус,
   остальные — активные; без `--apply` команда только показывает план:

```bash doctest
todoc project use todoc skill-manager --root demo --output json
todoc project use todoc skill-manager --root demo --apply --output json
# expect: "active_projects"
# expect: "skill-manager"
```

4. Точечные правки окна — `project focus` (сменить фокус), `project add` и
   `project remove` (добавить или убрать активный проект):

```bash doctest
todoc project focus skill-manager --root demo --apply --output json
todoc project remove skill-manager --root demo --apply --output json
todoc project add session-mining --root demo --apply --output json
todoc project show --root demo --output json
# expect: "scope_source": "state"
# expect: "session-mining"
```

5. Новый проект — каркас с паспортом и `HOME.md`:

```bash doctest
todoc project init demo-notes --root demo --apply --output json
# expect: "ok": true
```

## Проверка

`project show` возвращает `focus_project`, `active_projects` и `scope_source` — откуда
взято окно: `flag`, `env` или `state`.

## Подводные камни

- Окно хранится в стейте пользователя (`$XDG_STATE_HOME/todoc`), а не в датасете: у
  другого пользователя и в CI оно своё.
- `--all-projects` открывает весь датасет только на чтение; записи требуют фокуса.
- Синхронизация файлов `core` требует `--project core`.
- Часть команд флага `--project` не принимает (`tags list`, `log`, `interop export`,
  `docs flow walk` и др.) и работает по всему датасету ([[bug-scope-flags-inconsistent]]).
- Плоский датасет переводится в раскладку проектов одной командой
  `todoc project migrate-flat --into <slug>` (сначала предпросмотр).
