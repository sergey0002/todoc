---
id: "doc:projects/core/harness/skills/docs/software/doc-release-notes/SKILL.md"
title: "Сборка release_note"
name: doc-release-notes
description: >
  Use when a version is released or about to be: assembles a release_note showcase only from existing data (release record, task snapshots, affected flow/rule records, incidents and their fixes) and links them with affects/fixes edges. Not for the git merge order of a release (process/release-flow).
doc_type: agent_skill
lang: ru
created: 2026-11-26
updated: 2026-12-12
tags: [skill, documentation, agent]
---

# Сборка release_note

## When to Use

- Релиз выпущен (или готовится) и нужна сводка для KB.

## Procedure

1. Эталон: `todoc types prompt release_note --op create --root KB`.
2. Данные: `records read --id release:<semver>` (version/date/summary; нет записи —
   создать по `todoc types prompt release --op create`), task_snapshot'и релиза,
   затронутые `flow:`/`rule:` (рёбра affects), `incident:` + fixes.
3. Черновик: `docs new --root KB --doc-type release_note --title "Релиз <semver>" --path reports/release-<semver>.md`
   (fm `doc_type: release_note` ставится docs new автоматически); 4 секции заполняются
   проекцией записей, ничего руками не сочиняется.
4. Рёбра: затронутые флоу/правила — `affects` от release; фиксы — `fixes` от release на incident.
5. Проверка: `validate --all` — 0 диагностик; linkcheck — 0 битых.

## Example

```bash
todoc records read --root KB --id release:1.4.0 --output json
todoc docs new --root KB --doc-type release_note --title "Релиз 1.4.0" --path reports/release-1.4.0.md
todoc validate --root KB --all
```

## Pitfalls

- Нет release-записи и данных релиза — не выдумывай сводку, спроси.
