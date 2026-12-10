---
id: doc:projects/todoc/specs/move-folderize/spec.md
title: "Спека: перенос документов и folderize"
doc_type: spec_doc
lang: ru
created: 2026-12-07
updated: 2026-12-10
status: active
status_basis: "владелец: «переводи все» (ревью 14 спек, PR #219)"
audience: [agent, developer]
diataxis: reference
tags: ["specs", "spec-doc", "capability", "move-folderize"]
---

# Спека: перенос документов и folderize

**Capability:** `capability:todoc-move-folderize` · **Изменение:** — (спека текущего поведения)
**Источники:** [03. Контракт CLI](../../state/03-cli-reference.md#перенос-и-обратный-перенос-документа).

## Пользовательские истории

- **P1.** Как агент, я переношу документ, и все ссылки на него остаются рабочими.
- **P2.** Как агент, я превращаю документ в папку-домен, чтобы складывать рядом его планы.

## Требования

### Requirement: req-001 — перенос с пересчётом ссылок

`docs move` SHALL возвращать предпросмотр с `plan_hash`, пересчитывать ссылки, `covers`, `source_path`, `derived_from` и wikilinks по всему DATA_ROOT и применять только с `--apply --if-hash` (`--if-plan-hash` — устаревший синоним с `DeprecationWarning`).

- **Проверка:** `test_plan_readonly_and_identity`, `test_bad_paths`, `test_bad_targets` и ещё 14 (`tests/unit/test_move.py`, `tests/unit/test_move_rewrite.py`).

### Requirement: req-002 — защиты переноса

Перенос SHALL отклонять неподтверждённые span, ссылки внутри `SKILL.md` и change-дельт и цели под `.todocignore`.

- **Проверка:** `test_source_rejections_and_byte_cas`, `test_pin_type_and_metadata_recovery`, `test_apply_all_plan_guards` и ещё 5 (`tests/unit/test_move_guards.py`).

### Requirement: req-003 — обратный перенос

`revert --change move:ID` SHALL готовить отдельный план и блокироваться, если затронутые файлы менялись после переноса.

- **Проверка:** `test_move_revert_exact_bytes_and_no_overwrite`, `test_revert_event_history_guards`, `test_revert_requires_hash_and_content_before_creation` и ещё 3 (`tests/unit/test_history_move.py`, `tests/cli/test_cli_docs_move.py`).

### Requirement: req-004 — folderize

`folderize` SHALL переносить сущность в `<имя>/<имя>.<ext>` и создавать `.config.json` в том же наборе изменений, закрепляя тип (`type_pinned`) или отказывая `folderize.type_changed`.

- **Проверка:** `test_markdown_idea_becomes_a_folder`, `test_config_is_not_a_document_of_the_virtual_state`, `test_inferred_type_is_pinned` и ещё 27 (`tests/unit/test_folderize.py`, `tests/cli/test_folderize_cli.py`).

## Сценарии

#### Scenario: перенос со ссылками

- **WHEN** `docs move --from a.md --to notes/a.md --apply --if-hash H`
- **THEN** документы, ссылавшиеся на `a.md`, ссылаются на `notes/a.md`; `docs links` не находит битых.

## Критерии успеха

- Каждое требование req-001…req-004 — запись `requirement` с ребром `verifies` от `test_suite`; `gen_code_docs.py coverage` не показывает требований без проверки.

## Открытые вопросы

- Перенос медленный и не пакетный — [bug-docs-move-slow-no-batch](../../bugs/bug-docs-move-slow-no-batch.md).
