---
id: doc:projects/todoc/user/howto/walk-flow.md
title: "Пройти флоу"
doc_type: howto
lang: ru
created: 2026-12-07
updated: 2026-12-09
diataxis: howto
audience: ["user", "agent"]
tags: ["howto", "docs", "user-docs", "flows"]
---

# Пройти флоу

## Задача

Провести многошаговую работу по готовому агентному флоу (`agent_flow`): получить
текущий шаг, его скил и проверку, варианты перехода и готовый вопрос пользователю.

## Рецепт

1. Найдите флоу под задачу — оглавление с описанием «когда применять»:

```bash doctest
todoc flows tree --root demo --project todoc --output json
# expect: "agent_flow:brainstorm"
```

2. Получите стартовый шаг. Ответ содержит узел (`prompt`, `mode`, `skill`, `check`) и
   варианты (`options`) с рекомендованным:

```bash doctest
todoc flows step --root demo --project todoc --id agent_flow:brainstorm --output json
# expect: "node"
# expect: "recommended": true
```

3. Перейдите к выбранному узлу — `--at <node_id>`:

```bash doctest
todoc flows step --root demo --project todoc --id agent_flow:brainstorm --at diverge --output json
# expect: "id": "diverge"
```

4. Нужна картина целиком — пройдите дерево решений или отрисуйте витрину:

```bash doctest
todoc docs flow walk --root demo --id agent_flow:brainstorm --output json
# expect: "ok": true
```

5. Витрина флоу для человека — markdown из записи: машина состояний, шаги, таблица
   решений, диаграмма Mermaid, происхождение, термины. `--section` отдаёт одну секцию,
   `--write` сохраняет витрину документом с `derived_from` (предпросмотр → `--apply`):

```bash doctest
todoc docs flow render --root demo --id agent_flow:brainstorm --section mermaid --output json
todoc docs flow render --root demo --id flow:order-placement --section table --output json
# expect: flowchart TD
# expect: Таблица решений
```

Свой флоу на основе бизнес-флоу или чужого агентного — `todoc flows clone --from … --to agent_flow:<slug>`.
В датасет без типа `agent_flow` пакет типа ставит `todoc flows types install` (предпросмотр
покажет `already_installed`, если тип уже есть; изменённый пакет не перезаписывается):

```bash doctest
todoc flows types install --root demo --output json
# expect: "already_installed": true
```

## Проверка

Каждый ответ `flows step` указывает следующий шаг; терминальные варианты помечены
`"terminal": true`.

## Подводные камни

- `flows.disabled` — флоу выключен (`enabled: false`) и не проходится.
- Флоу — запись в проекте: `flows tree`/`flows step` без `--project` флоу проекта не видят.
  `docs flow walk` флага `--project` не принимает и ищет по всему датасету ([[bug-scope-flags-inconsistent]]).
