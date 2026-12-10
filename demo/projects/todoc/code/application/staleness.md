---
id: doc:projects/todoc/code/application/staleness.md
title: "Модуль todoc.application.staleness"
doc_type: module_doc
lang: ru
created: 2026-12-07
updated: 2026-12-10
diataxis: explanation
audience: ["developer", "agent"]
tags: ["code", "module-doc", "application"]
derived_from: ["projects/todoc/records/code_modules/application-staleness.json#/facts@sha256:466a304b422a973774dc063e958f378bb46d67646e744c9a25c6c8830c6daf3f"]
---

# Модуль `todoc.application.staleness`

## Ответственность

Устаревание: зависимости `derived_from` на фрагменты, проверка, подтверждение (`ack`) и переякорение.

Файл `src/todoc/application/staleness.py` (строк кода: 445), слой `application`.

## Устройство

Публичные символы (первая строка докстроки):

- `fragment_hash` — Hash of the fragment a dependency points at.
- `fragment_hash_text` — Same fragment semantics without filesystem access (virtual moves).
- `parse_anchor` — Parse the compact anchor form used in markdown front matter.
- `format_anchor`
- `dependencies_of` — Normalise ``derived_from`` from either a record (objects) or front matter (strings).
- `check_owner` — Compare every dependency of one owner against the live corpus.
- `collect_owners` — Owners that declare dependencies: markdown front matter and JSON records.
- `check_all` — Every staleness diagnostic in the dataset, or for one owner path.
- `current_hashes` — Hashes of the owner's dependencies as they are right now — what an ack records.
- `plan_ack` — Return the new text of a markdown document with an acknowledgement recorded.
- `anchors_for` — Anchor ``path[#fragment]@sha256:…`` of the fragment as it is now ([[bug-derived-from-drift-reanchoring]], D9).
- `plan_reanchor` — Rewrite drifted, resolvable anchors of a markdown owner to their current hashes.
- `drifted_dependents` — Owner paths whose anchors on ``changed_path`` drift now (D10), sorted.
- `code_drift` — ``stale --git-range``: documents that name files changed in the range but were not touched.

Импортирует модули todoc: [`todoc.adapters.formats.jsonfmt`](../../code/adapters/formats-jsonfmt.md), [`todoc.adapters.formats.markdown`](../../code/adapters/formats-markdown.md), [`todoc.application.policy`](../../code/application/policy.md), [`todoc.application.write`](../../code/application/write.md), [`todoc.domain.models`](../../code/domain/models.md), [`todoc.errors`](../../code/root/errors.md).

## Инварианты

- Зависимость — фрагмент файла (JSON Pointer или раздел), а не файл целиком.
- Подтверждение хранится рядом с источником, а не в `.todoc/` (P1).

## Подводные камни

- Нерезолвящийся якорь — `staleness.anchor_unresolved` (exit 3).
- Переякорение неоднозначного раздела — `staleness.reanchor_ambiguous`.

Коды отказа, которые испускает модуль (причина и исправление — в записях диагностик):

[`staleness.anchor_unresolved`](../../records/diagnostics/staleness-anchor-unresolved.json), [`staleness.code_changed`](../../records/diagnostics/staleness-code-changed.json), [`staleness.dependency_outside_root`](../../records/diagnostics/staleness-dependency-outside-root.json), [`staleness.reanchor_ambiguous`](../../records/diagnostics/staleness-reanchor-ambiguous.json), [`staleness.reanchor_unsupported`](../../records/diagnostics/staleness-reanchor-unsupported.json).

## Связи

- Запись: [`code_module:todoc-application-staleness`](../../records/code_modules/application-staleness.json) — факты генератора (`facts`), от них зависит этот текст через `derived_from`.
- Возможность: [`capability:todoc-staleness`](../../records/capabilities/todoc-staleness.json), спека — [staleness](../../specs/staleness/spec.md).
- Используется в: [`todoc.application.interop`](../../code/application/interop.md), [`todoc.application.migrate`](../../code/application/migrate.md), [`todoc.application.move`](../../code/application/move.md), [`todoc.application.move_rewrite`](../../code/application/move-rewrite.md), [`todoc.application.plan_bind`](../../code/application/plan-bind.md), [`todoc.cli`](../../code/root/cli.md), [`todoc.sdk.session`](../../code/sdk/session.md).
- Тесты: `tests/cli/test_cli_project.py`, `tests/cli/test_cli_stale.py`, `tests/unit/test_folderize.py`, `tests/unit/test_interop.py`, `tests/unit/test_migrate.py`, `tests/unit/test_move_rewrite.py`, `tests/unit/test_reanchor.py`, `tests/unit/test_staleness.py`, `tests/unit/test_wave_cli_helpers.py`.
- Архитектура: [arc42](../../architecture/arc42.md), [слои и адаптеры](../../architecture/system-architecture.md).
