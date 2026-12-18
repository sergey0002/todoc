---
name: todoc
description: Use this skill when an agent must find, validate, or read documents/records from a portable typed knowledge folder (DATA_ROOT) via the todoc CLI. Covers check/validate, bounded search/read, typed records query/aggregate, and review-first capture.
---

# todoc — portable typed knowledge substrate

## Choose the data root

1. Use an explicit `--root <DATA_ROOT>` (repeatable). `TODOC_ROOT` still works but is deprecated (`todoc doctor` warns). Never guess the root from CWD.
2. If the folder has no `.todoc/dataset.json`, run `todoc init --apply --root <PATH>` first (creates control files only, never scans/moves user data).
3. Read only the bounded projection/fragment you selected. Respect `truncated`/cursor; never treat top-N as a full result.

## Validate before trusting

1. Run `todoc --root <PATH> check` for a short health summary, `validate --all` for details.
2. Treat `issues_found` as data, not as a crash. Read stable diagnostic codes + exact locations.
3. Run `todoc doctor` for read-only environment diagnostics; `status` is the quick snapshot. Operational CLI calls (level `notice` by default, outside `DATA_ROOT` in `$XDG_STATE_HOME/todoc/logs/`) can be inspected via `todoc trace tail --root <PATH> --level warning` and `todoc trace stats --root <PATH>` (pass `--session-id` or `TODOC_SESSION_ID` to correlate an agent session; `--log-level all` or `state set log.level all --apply` for full read tracing).

## Search and read (bounded)

For an inventory by document type or lifecycle status, start with metadata:
`todoc docs list --root <PATH> --doc-type idea --fields id,path,title,status --limit 100`.
Read `data.result.items` and check `data.meta.complete` and `next_cursor`.
Use one successful probe before repeating a command across many inputs.

1. Search: `todoc --root <PATH> docs search --query "..." --limit 10 --output json` (defaults to `--scope active`, hiding `dir_type: archive`; pass `--scope archive|all` or `--dir-type 'state|archive'` when needed).
2. Read: `todoc --root <PATH> docs read --id <document_id> --section "..." --output json` (or `--pointer`/`--columns`; direct `--id` reads always work regardless of archive scope).
3. Use `docs tree` for the compact outline and `todoc ignore check <path>` to inspect `.todocignore` rules. Follow `next_actions` only as hints; verify them against the user goal.

## When to use the Python Agent API (`todoc.sdk`) instead of the CLI

Pick the Python Agent API (`open_session()`) for: cross-resolver lookups (`ds.resolve(ref)`), multi-step queries (3+ steps), graph/relations work, custom computation, and record batches (`batch_plan()` → `apply_plan()`). Use the plain CLI for single commands, gates, destructive operations (`revert`, `changes`, `history gc/adopt`, `init`, `tag`, `skills`), and for editing prose `.md` files (`Write`/`Edit` + `todoc sync`). SDK sessions are read-only by default; writes need `mode="readwrite"` and plan-first `apply_plan`.

## Skills routing

Before any non-trivial task run `todoc skills tree --root <PATH>`; pick a skill by its description (section = domain), read its body with `todoc skills read --root <PATH> --path <path from the tree>`, and follow that SKILL.md (references/ and scripts/ as needed). If nothing matches, work without a skill; never modify third-party skills. The skills vault itself is never mounted into platform skill directories — only the `todoc` dispatcher skill is (`todoc skills attach --apply --to <platform skills dir> --root <PATH>`).

Software-process records — business `flow`, `rule`, `domain_event` and their showcases — are captured with the vault skills of `docs/software/` (`doc-flow-capture`, `doc-rule-capture`, `doc-event-capture`); inside a project the engine prefixes new record ids with the project slug, so take the final id from the preview `record_id`.

Work queues (`work_queue` records) change only through `todoc queues` (generic `records`/`docs edit` routes answer `queue.semantic_write_required`). To build or adapt a queue, read the vault skill `process/queue-builder` (`todoc skills read --root <PATH> --path process/queue-builder/SKILL.md`).

## Agent Flows routing

Multi-step agent processes (TRIZ, idea preparation, research…) live as `agent_flow` records and are walked one step at a time, not loaded whole. List enabled flows with `todoc flows tree --root <PATH> [--for-type <type>] [--query "..."]`; a read whose `guidance` has `flows.available` names flows bound to that type. Walk with `todoc flows step --root <PATH> --id agent_flow:<slug> --save-cursor`, then `--at <option.to>`; `todoc flows step --root <PATH> --save-cursor` without `--id` resumes the saved cursor (`flow.active`). Follow the vault skill `process/flow-runner` (`todoc skills read --root <PATH> --path process/flow-runner/SKILL.md`): `auto` steps silently, `ask-user` forks as a quiz from `quiz.options`, subflows return via `return_to`, terminal `check` never skipped. To create or change a flow, follow `process/agent-flow-author` (graph limits are checked already in the `records create` preview).

## Records: query and aggregate

1. List/query: `todoc --root <PATH> records list --entity-type <entity_type> --output json`.
2. Aggregate: `todoc --root <PATH> records aggregate --metric <field> --group-by <field> --output json`. Report units/formula/provenance; abstain on unknown metric/unit.
3. Relations: `todoc --root <PATH> relations graph --from <record_id> --depth 2 --output json`.

## Capture (review-first)

1. Clarify only missing required fields/units/targets. Never invent them.
2. Create new items via CLI templates: `todoc --root <PATH> docs new --apply --doc-type <type> --title "..." --path <dir>/<slug>.md` or `todoc --root <PATH> records create --entity-type <type> --input-file <draft.json> --preview` → `--apply` (create-only: an existing `record_id` or path is refused with `record.duplicate_id`, exit 5).
3. **Edit existing `.md`, `.json`, and `.csv` files directly** with your native editor tool (never hand-edit `created`/`updated` or generated views with `"generated": true`), then **immediately run `todoc sync --apply --root <PATH> <file_path>`** (optionally `--if-hash <hash>`) to bump `updated`, record history ranges, refresh the index, and validate (`ok: true`, `diagnostics: []`).

## References

- [Workflow](references/workflow.md)
- [Data roots and config](references/data-roots-and-config.md)
- [Types and validation](references/types-and-validation.md)
- [Formats CSV/JSON/Markdown](references/formats-csv-json-markdown.md)
- [Entities, relations and queries](references/entities-relations-and-queries.md)
- [Safe read/write](references/safe-read-write.md)
- [Type system (generated)](references/type-system.generated.md)
- [Ingest/query/write/lint](references/ingest-query-lint.md)
- [Page templates](references/page-templates.md)

## Merging with master (Слияние с master)

Generated files are never merged by hand. Once per clone register the record merge driver:
`tools/after_merge.sh --install`. Then:

```bash
git fetch origin master
git show origin/master:demo/projects/todoc/attachments/id-migration.csv > /tmp/id-map.csv
python3 tools/migrate_numbered_ids.py --catch-up --mapping /tmp/id-map.csv --apply   # only while branches forked before the slug migration live
git merge origin/master
tools/after_merge.sh
```

Resolve conflicts of hand-written files first; generated views (`-merge` in `.gitattributes`) keep the
branch copy without markers and `tools/after_merge.sh` rebuilds records, views, counters and Kilo agents,
syncs, runs the `--check` gates and stages the result. Ids of bugs and ADRs are file names
(`bug-<slug>`, `adr-<slug>`): parallel branches no longer collide on numbers.

## Safe document moves

Use `todoc docs move --root <PATH> --from <old.md> --to <new.md>` instead of a manual rename. Inspect preview and apply with `--apply --if-hash <plan_hash>`; a modified corpus needs a fresh preview. `--keep-id` preserves identity; `--pin-type` fixes the inferred type. Move already finalizes its files: do not run a second sync. To undo, preview `todoc revert --root <PATH> --change <change_id>`, then apply with its own hash. Never repeat an apply blindly after exit 6: `committed=true` means sources were saved; rebuild the index. v1 rejects affected unsupported link forms, existing validation errors, active deltas and SKILL.md moves. Multi-file rollback is not crash-atomic.
