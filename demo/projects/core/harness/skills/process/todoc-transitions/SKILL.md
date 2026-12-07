---
id: "doc:projects/core/harness/skills/process/todoc-transitions/SKILL.md"
title: "Скил: переходы статуса"
doc_type: agent_skill
lang: ru
created: 2026-11-26
updated: 2026-12-07
tags: [skill, agent-skill, status, transitions]
name: todoc-transitions
description: "Use when any entity changes state — idea realized without a plan, guide outdated, decision cancelled, version replaced. Runs the consistency check first (edge exists, status stale), changes status via docs status / records status, keeps edge+status in one commit, never sets done/rejected/superseded without an explicit user phrase."
---
# Скил: переходы статуса с проверкой консистентности

## When to Use

- Любая смена состояния сущности: идея реализована без плана, справочник устарел, решение отменено, версия заменена.
- Не использовать для: создания нового (`todoc-capture`) и рабочей сессии по плану (`todoc-execute`).

## Procedure

1. Консистентность ДО: `todoc relations graph --root KB --from <id> --depth 1` — ребро есть, статус старый → довести переход; статус поменяли, ребра нет → добавить. Пары «ребро+статус» — одним коммитом.
2. Смена статуса: md → `todoc docs status --root KB --id doc:<id> --set <value>`; JSON → `todoc records status --root KB --id <record_id> --set <value>`; набор — из allowed_statuses/enum типа, чужой статус не выдумывать.
3. Замена версии: новый документ + ребро `supersedes` на старого → старому `--set superseded`.
4. Кристаллизация в `state/` (`idea → plan → state`): перед переводом плана в `done` убедиться, что фактическое поведение `AS-IS` отражено в `state/<slug>.md` (`doc_type: state_doc`) и синхронизировано через `todoc sync --apply`.
5. Терминальные статусы (`done`/`rejected`/`superseded`) и перенос отработанных планов/задач в `archive/` (`dir_type: archive`, скрыт из дефолтного `--scope active`) — только после явной фразы пользователя; фразу передать в `--basis "<фраза>"` (поле `status_basis`; при прямой правке front matter — строка `status_basis:` рядом со `status:`). Без основания `validate` предупреждает `status.basis_missing`. Один документ переносит `docs move --from … --to projects/<slug>/archive/<папка>/…` (предпросмотр → `--apply --if-hash`); пакет уже терминальных планов/идей/задач — `tools/archive_terminal.py --root KB` (предпросмотр) → `--apply --basis "<фраза>"` (цели `archive/plan|ideas|tasks/`, ссылки, path-id, `sync`), после — `stale --reanchor` зависимых. Справочники без статуса не трогать; сомнение → спросить пользователя.
6. **Исключение — баг-репорты (`bug_report`).** Исправленный репорт закрывается автоматически, без фразы пользователя: проба в `tools/bug_acceptance.py` дала `fixed` → `tools/bug_acceptance.py --root KB --close-fixed` (предпросмотр) → `--close-fixed --apply` (статус `fixed`, строка-основание с доказательством пробы, перенос в `bugs/archive/`, переписывание ссылок, `sync`). Любой закрытый репорт (`fixed | wontfix | duplicate`) живёт в `bugs/archive/`; рецидив — вернуть в `bugs/` со `status: open`.

## Pitfalls

- Статус и ребро меняются одним коммитом — расхождение «статус новый, связь старая» недопустимо.
- Не ставить `done`/`rejected`/`superseded` без явной фразы пользователя и не сочинять `--basis`: основание — дословная фраза или ссылка на решение.
- Баг-репорт с пробой `fixed`, оставленный в `open`, — ошибка процесса: закрыть через `--close-fixed --apply`, не ждать подтверждения.

## Verification

- `todoc relations graph --root KB --from <id> --depth 1` — ребро соответствует статусу; `validate --all` — 0 диагностик.
