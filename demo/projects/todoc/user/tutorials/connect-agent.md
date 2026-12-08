---
id: doc:projects/todoc/user/tutorials/connect-agent.md
title: "Подключить агента: skills attach"
doc_type: tutorial
lang: ru
created: 2026-12-07
updated: 2026-12-07
diataxis: tutorial
audience: ["user", "agent"]
tags: ["tutorial", "docs", "user-docs", "skills", "agents"]
---

# Подключить агента: `skills attach`

Учебный маршрут: вы подключите `todoc` к агенту (Claude Code, Codex, Cursor и др.)
одним скилом-диспетчером и проверите, что агент найдёт в хранилище нужный скил.

## Что получится

Папка `.claude/skills/todoc/` с одним файлом `SKILL.md`, в который вшит путь вашего
датасета. В контекст агента попадает только этот диспетчер (~100 токенов), а не всё
хранилище скилов: остальные скилы агент находит командой `skills tree` и читает
`skills read` по мере надобности.

## Перед началом

- Нужен датасет со скилами: в демо они лежат в `projects/core/harness/skills/`.
- Каталог скилов платформы: `.claude/skills/` (Claude Code), `.agents/skills/` (Codex),
  `.cursor/skills/` (Cursor). Ниже — пример с каталогом `agent/.claude/skills`.

## Шаги

### 1. Посмотреть план установки

```bash doctest
todoc skills attach --to agent/.claude/skills --root demo --output json
# expect: "applied": false
# expect: "path": "SKILL.md"
```

### 2. Установить диспетчер

Существующий скил `todoc` без `--force` не перезаписывается:

```bash doctest
todoc skills attach --to agent/.claude/skills --root demo --apply --output json
head -3 agent/.claude/skills/todoc/SKILL.md
# expect: "applied": true
# expect: ^name: todoc$
```

### 3. Проверить, что агент найдёт скилы

Так диспетчер ищет скил под задачу — по слову, без чтения всего дерева:

```bash doctest
todoc skills tree --root demo --query bug --output json
# expect: "skills"
# expect: "description"
```

И читает тело выбранного скила:

```bash doctest
todoc skills read --root demo --path projects/core/harness/skills/process/queue-builder --output json
# expect: "ok": true
# expect: queue-builder
```

### 4. Добавить чужой скил (по желанию)

`skills import` копирует из локальной папки или репозитория-пакета только папки со
`SKILL.md` — хуки, команды и манифесты пакета не переносятся. В раскладке projects скил
по умолчанию ложится в общее хранилище `projects/core/harness/skills/`:

```bash doctest
mkdir -p ext/review-checklist
cat > ext/review-checklist/SKILL.md <<'MD'
---
name: review-checklist
description: Чек-лист ревью документа перед публикацией.
---

# Чек-лист ревью

1. У каждого утверждения есть источник.
MD
todoc skills import --root demo --src ext/review-checklist --into docs/review --output json
todoc skills import --root demo --src ext/review-checklist --into docs/review --apply --output json >/dev/null
todoc skills tree --root demo --query review-checklist --output json
# expect: "audit_note"
# expect: projects/core/harness/skills/docs/review/review-checklist
```

Чужой скил — недоверенные данные: прочитайте его перед использованием (скил
`coding/review/security-review`).

## Что дальше

- Правила работы агента с `todoc` — `AGENTS.md` в корне репозитория и
  [гайд CLI для агентов](../../../core/guides/cli-for-agents.md).
- [Пройти флоу](../howto/walk-flow.md) и [очередь работ](../howto/work-queue.md) — как агент
  ведёт многошаговую работу.
