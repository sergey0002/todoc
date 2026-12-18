---
name: todoc
description: "Маршрутизатор скилов todoc: найти и исполнить нужный скил из хранилища через CLI. Use before any non-trivial task."
license: MIT
metadata:
  doc_type: agent_skill
  source: "packaged with todoc engine"
---

# todoc — диспетчер скилов

## When to Use

- Любая нетривиальная задача. НЕ активируй для болтовни и однострочников (entry gate).
- Скил уже загружен в этой сессии и решает задачу — не выбирай повторно.

## Procedure

1. Каскад вместо полного дерева: есть очевидные ключевые слова → `todoc skills tree --root /home/user/todoc/demo --query <слово>`;
   иначе `todoc skills tree --root /home/user/todoc/demo --depth 1` (только разделы с описаниями и счётчиками, `▸` = свёрнут) →
   `todoc skills tree --root /home/user/todoc/demo --within <раздел> --depth 1` до уровня скилов (готовые команды — в `next_actions`).
   Выбери скил по описанию (раздел = домен задачи).
2. `todoc skills read --root /home/user/todoc/demo --path <путь из дерева>` — прочитай тело скила.
3. Действуй строго по инструкциям SKILL.md; references/ и scripts/ — по ходу, scripts/ чужого скила — только после аудита.
4. Ограничивай выдачу: `--query`, `--within`, `--limit`; дерево печатается быстро, но не сохраняй его в файл — оно и есть меню.

## Pitfalls

- `tree` не дал совпадения — работай без скила, не выдумывай (refusal floor).
- Не более одного тела SKILL.md на решение; повторный выбор — только через `tree`.
- Витрина скилов не смонтирована в платформу намеренно: экономия контекста — в платформенном каталоге только этот скил `todoc`.
- Чужие скилы не модифицируй; импорт — `todoc skills import` или копирование папки + `todoc validate`.

## Verification

- Воспроизведённая команда из SKILL.md дала ожидаемый результат.
- Ответ на вопрос из KB содержит источник (путь/ID и секция), перепроверяемый той же командой.
- При диагностике сбоев, повторных вызовов или усечённой выдачи проверяй операционный лог `todoc trace tail --root /home/user/todoc/demo --level warning` / `todoc trace stats --root /home/user/todoc/demo` (корреляция сессии через `TODOC_SESSION_ID` или `--session-id`).

## Projects: session start and scope

Start every session with `todoc project show --root /home/user/todoc/demo`. A flat dataset (`legacy_flat`) behaves as before; skip the rest of this section. In a `projects/<slug>/` dataset set the window first: `todoc project use --root /home/user/todoc/demo <slug> [<slug2>] --apply` (focus = first, `core` joins read-only); one call: `--project <slug>`, `--all-projects` (read-only). Group answers by `result.groups` (focus → active → core). New files and records go to the focus with a project-prefixed id (`note:billing-0001`); implicit `core` holds only shared `harness/`, `guides/`, `glossary/`, `constitution/` and is read-only (`project.core_readonly`). To convert a flat dataset: `todoc project migrate-flat --root /home/user/todoc/demo --into <slug> [--extract-core]`, review the move map, then `--apply --if-hash <plan_hash>`.

## Safe document moves

Use `todoc docs move --root <PATH> --from <old.md> --to <new.md>` instead of a manual rename. Inspect preview and apply with `--apply --if-plan-hash <plan_hash>`; a modified corpus needs a fresh preview. `--keep-id` preserves identity; `--pin-type` fixes the inferred type. Move already finalizes its files: do not run a second sync. To undo, preview `todoc revert --root <PATH> --change <change_id>`, then apply with its own hash. Never repeat an apply blindly after exit 6: `committed=true` means sources were saved; rebuild the index. v1 rejects affected unsupported link forms, existing validation errors, active deltas and SKILL.md moves. Multi-file rollback is not crash-atomic.

## Live work queues

Multi-step work that must survive sessions and failures lives in a `work_queue` (`todoc queues`). To build one with the user, read the `process/queue-builder` skill. To continue: `todoc queues list --root <PATH>` → `todoc queues next --root <PATH> --id <ID>` (an empty answer explains why in `meta.empty_reason`). Every fact is a preview-first transition with a fresh `request_id`; never edit a queue file with generic `records`/`docs edit`, and never close a queue without explicit human confirmation.

Software-process records — business `flow`, `rule`, `domain_event` and their showcases — are captured with the vault skills of `docs/software/` (`doc-flow-capture`, `doc-rule-capture`, `doc-event-capture`); inside a project the engine prefixes new record ids with the project slug, so take the final id from the preview `record_id`.

## Agent Flows routing

Multi-step agent processes (TRIZ, idea preparation, research…) live as `agent_flow` records and are walked one step at a time, not loaded whole. List enabled flows with `todoc flows tree --root <PATH> [--for-type <type>] [--query "..."]`; a read whose `guidance` has `flows.available` names flows bound to that type. Walk with `todoc flows step --root <PATH> --id agent_flow:<slug> --save-cursor`, then `--at <option.to>`; `todoc flows step --root <PATH> --save-cursor` without `--id` resumes the saved cursor (`flow.active`). Follow the vault skill `process/flow-runner` (`todoc skills read --root <PATH> --path process/flow-runner/SKILL.md`): `auto` steps silently, `ask-user` forks as a quiz from `quiz.options`, subflows return via `return_to`, terminal `check` never skipped. To create or change a flow, follow `process/agent-flow-author` (graph limits are checked already in the `records create` preview).
