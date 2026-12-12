---
id: doc:core-home
title: "core"
doc_type: moc
lang: ru
created: 2026-12-06
updated: 2026-12-12
tags: [moc, core, общий-проект]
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

## Каталог скилов

Vault `harness/skills/` разбит на разделы (`todoc skills tree --root demo`); `!` в имени папки — мьют.

- `skills/docs/software/` — скилы профиля документирования софта (в хранилище, видны `todoc skills tree`): [doc-flow-capture](harness/skills/docs/software/doc-flow-capture/SKILL.md), [doc-rule-capture](harness/skills/docs/software/doc-rule-capture/SKILL.md), [doc-event-capture](harness/skills/docs/software/doc-event-capture/SKILL.md), [doc-spec-write](harness/skills/docs/software/doc-spec-write/SKILL.md), [doc-release-notes](harness/skills/docs/software/doc-release-notes/SKILL.md), [doc-task-report](harness/skills/docs/software/doc-task-report/SKILL.md).
- `skills/coding/env/`: [package-install](harness/skills/coding/env/package-install/SKILL.md).
- `skills/coding/git/`: [!legacy-deploy (мьют)](harness/skills/coding/git/!legacy-deploy/SKILL.md), [commit-message](harness/skills/coding/git/commit-message/SKILL.md), [release](harness/skills/coding/git/release/SKILL.md).
- `skills/coding/review/`: [adr](harness/skills/coding/review/adr/SKILL.md), [code-review](harness/skills/coding/review/code-review/SKILL.md), [security-review](harness/skills/coding/review/security-review/SKILL.md).
- `skills/docs/`: [jira-fetch](harness/skills/docs/jira-fetch/SKILL.md), [todoc-docs](harness/skills/docs/todoc-docs/SKILL.md).
- `skills/process/bmad/`: [bmad-adversarial-review](harness/skills/process/bmad/bmad-adversarial-review/SKILL.md), [bmad-architecture-spine](harness/skills/process/bmad/bmad-architecture-spine/SKILL.md), [bmad-forge-idea](harness/skills/process/bmad/bmad-forge-idea/SKILL.md), [bmad-slice-roadmap](harness/skills/process/bmad/bmad-slice-roadmap/SKILL.md), [bmad-wave-plan](harness/skills/process/bmad/bmad-wave-plan/SKILL.md), [bmad-wave-retro](harness/skills/process/bmad/bmad-wave-retro/SKILL.md).
- `skills/process/`: [agent-flow-author](harness/skills/process/agent-flow-author/SKILL.md), [flow-runner](harness/skills/process/flow-runner/SKILL.md), [incident-postmortem](harness/skills/process/incident-postmortem/SKILL.md), [queue-builder](harness/skills/process/queue-builder/SKILL.md), [release-flow](harness/skills/process/release-flow/SKILL.md), [todoc-backlog](harness/skills/process/todoc-backlog/SKILL.md), [todoc-capture](harness/skills/process/todoc-capture/SKILL.md), [todoc-execute](harness/skills/process/todoc-execute/SKILL.md), [todoc-plan](harness/skills/process/todoc-plan/SKILL.md), [todoc-transitions](harness/skills/process/todoc-transitions/SKILL.md).
- `skills/process/superpowers/`: [brainstorming](harness/skills/process/superpowers/brainstorming/SKILL.md), [diagnosing-superpowers](harness/skills/process/superpowers/diagnosing-superpowers/SKILL.md), [dispatching-parallel-agents](harness/skills/process/superpowers/dispatching-parallel-agents/SKILL.md), [executing-plans](harness/skills/process/superpowers/executing-plans/SKILL.md), [finishing-a-development-branch](harness/skills/process/superpowers/finishing-a-development-branch/SKILL.md), [receiving-code-review](harness/skills/process/superpowers/receiving-code-review/SKILL.md), [requesting-code-review](harness/skills/process/superpowers/requesting-code-review/SKILL.md), [subagent-driven-development](harness/skills/process/superpowers/subagent-driven-development/SKILL.md), [systematic-debugging](harness/skills/process/superpowers/systematic-debugging/SKILL.md), [test-driven-development](harness/skills/process/superpowers/test-driven-development/SKILL.md), [using-git-worktrees](harness/skills/process/superpowers/using-git-worktrees/SKILL.md), [using-superpowers](harness/skills/process/superpowers/using-superpowers/SKILL.md), [verification-before-completion](harness/skills/process/superpowers/verification-before-completion/SKILL.md), [writing-plans](harness/skills/process/superpowers/writing-plans/SKILL.md), [writing-skills](harness/skills/process/superpowers/writing-skills/SKILL.md).

Проекты датасета: [todoc](../todoc/HOME.md), [skill-manager](../skill-manager/HOME.md),
[session-mining](../session-mining/HOME.md), [shop-demo](../shop-demo/HOME.md).
