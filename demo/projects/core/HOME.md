---
title: "core"
---

# core

Разделяемый проект демо-датасета: то, что видно **всем** проектам на чтение. Запись в `core`
— только с явным `--project core` (или `--projects 'core|<slug>'` при переносе).

- [Скил `todoc`](harness/skill/SKILL.md) — точка входа агента; справочники рядом:
  [workflow](harness/skill/references/workflow.md),
  [data roots и конфиг](harness/skill/references/data-roots-and-config.md).
- `harness/skills/` — vault скилов демо (`todoc skills tree --root demo`).
- `glossary/` — термины (`doc_type: term`), общие для всех проектов.
- `guides/` — руководства по работе с датасетом.

Проекты датасета: [todoc](../todoc/HOME.md), [skill-manager](../skill-manager/HOME.md),
[session-mining](../session-mining/HOME.md), [shop-demo](../shop-demo/HOME.md).
