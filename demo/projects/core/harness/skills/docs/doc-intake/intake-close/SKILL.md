---
id: doc:skill-intake-close
title: "Скил: связать созданное и закрыть источник"
doc_type: agent_skill
lang: ru
name: intake-close
description: "Узлы link и close флоу doc-intake-one: вывести якоря derived_from из доказательств, проставить связи, закрыть источник в журнале (done), удалить копию источника из базы, если всё разложено, и синхронизировать. Use when an ingested document has been routed and its source must be closed."
created: 2026-12-09
updated: 2026-12-09
tags: [skill, agent-skill, docs-intake, close]
---

# Скил: связать и закрыть источник

## When to Use

- Узел `link`: после `route` и вложенных флоу.
- Узел `close`: после `qcheck`.

## Procedure

1. **link.** Доказательство `code:<модуль>::…` → якорь `derived_from` на
   `projects/<P>/records/code_modules/<модуль>.json#/facts` (хэш — `todoc stale --anchor`);
   `cli:` → на запись команды. Созданное из источника в базе получает `derived_from` на источник;
   источник вне базы — строку «Источник: <путь>@<коммит>» в тексте.
2. **close.** В разделе «Источники» журнала статус `done`. Источник в `inbox/` — в архив.
   Источник — дословная копия внешнего документа, и каждое его утверждение легло в своё место —
   удали копию (`git rm`), входящие ссылки переведи на созданное; оригинал остаётся вне базы
   (снимок, git). Источник, который сам является целевым документом (например, `state_doc` в
   `state/`), остаётся и считается проверенным.
3. `todoc sync --apply` по всем затронутым путям, затем `tools/linkcheck.py`.

## Pitfalls

- Не удаляй источник, пока в «Находках» есть строки без «куда легло».
- Удаление ломает входящие ссылки: найди их до удаления (`todoc relations search --from <путь>`,
  `grep -rn <имя файла>`).

## Verification

- `todoc validate --all` без ошибок, linkcheck — 0 битых ссылок.
