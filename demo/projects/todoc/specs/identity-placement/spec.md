---
id: doc:projects/todoc/specs/identity-placement/spec.md
title: "Спека: идентичность документов, размещение и дубли"
doc_type: spec_doc
lang: ru
created: 2026-12-10
updated: 2026-12-10
status: active
status_basis: "владелец: «1 да» — ревью 3 черновиков (PR #221)"
audience: [agent, developer]
diataxis: reference
tags: ["specs", "spec-doc", "capability", "identity-placement"]
---

# Спека: идентичность документов, размещение и дубли

**Capability:** `capability:todoc-identity-placement` · **Изменение:** — (спека текущего поведения)
**Источники:** [план слаговых идентификаторов](../../archive/plan/slug-ids-instead-of-numbers.md), [план проверки размещения](../../archive/plan/folder-placement-check.md), модули [`identity`](../../code/application/identity.md), [`placement`](../../code/application/placement.md), [`dedupe`](../../code/application/dedupe.md).

## Пользовательские истории

- **P1.** Как агент, я создаю репорт или ADR с именем-слагом и получаю отказ до записи, если имя занято или плохо сформировано.
- **P1.** Как владелец, я вижу в `validate` документы не в своей папке, но перенос и запись это не блокирует.
- **P2.** Как агент, я нахожу дубли среди репортов и склеиваю пару одной командой.

## Требования

### Requirement: req-001 — идентификатор — основа имени файла

Для типа с объявлением `identity` в `type.json` (`prefix`, `scope: project|dataset`, `legacy_field`, `duplicate_status`, `enforce`) идентификатор SHALL быть основой имени файла `<префикс><слаг>` (слаг — `[a-z0-9]+(-[a-z0-9]+)*`, до 60 знаков), не меняющейся при переносе в архив; `validate` сообщает `identity.duplicate` (одинаковый идентификатор в области уникальности), `identity.prefix_missing`, `identity.slug_invalid`; при `enforce: false` эти находки — warning; форму самого объявления проверяет `check-config`.

- **Проверка:** `test_bad_slug_forms_refused`, `test_good_slug_and_length_limit`, `test_scope_dataset_and_project` и ещё 9 (`tests/unit/test_identity.py`, `tests/cli/test_cli_identity.py`, `tests/cli/test_cli_two_branches_ids.py`).

### Requirement: req-002 — `docs new --slug` для типов с идентичностью

`docs new` для типа с `identity` SHALL требовать `--slug` (`identity.slug_required`), отклонять плохую форму (`identity.slug_invalid`) и занятый в области уникальности идентификатор (`identity.taken`) до записи, а явный `--path` проверять по тем же правилам; `--slug` с префиксом типа и без него дают одно имя; для типов без `identity` `--slug` только называет файл.

- **Проверка:** `test_docs_new_requires_slug_for_identity_type`, `test_docs_new_slug_names_file_and_refuses_taken_id`, `test_docs_new_path_checked_against_identity` и ещё 2 (`tests/cli/test_cli_identity.py`, `tests/unit/test_identity.py`).

### Requirement: req-003 — `duplicate_of` и упоминания в прозе

`validate` SHALL разрешать `duplicate_of` (голый идентификатор или `[[вики-ссылка]]`) среди документов того же типа: документ со статусом `duplicate_status` без поля — `identity.duplicate_of_missing`, неразрешимая цель или ссылка на себя — `identity.duplicate_of_unresolved`; голое слово с префиксом типа в прозе без такого файла — `identity.mention_unresolved` (всегда warning); код, вики-ссылки и адреса ссылок не сканируются; у каждого кода `identity.*` — своя подсказка guidance.

- **Проверка:** `test_identifier_value_forms`, `test_no_duplicate_status_means_no_duplicate_of_check`, `test_markdown_mentions_skip_code_links_and_paths` и ещё 2 (`tests/unit/test_identity.py`, `tests/cli/test_cli_identity.py`).

### Requirement: req-004 — размещение — проверка, а не запрет

Документ, чей `doc_type` из шапки не входит в `allowed_doc_types` вида его папки, SHALL давать ошибку `folder.doc_type_not_allowed` в `validate` и `sync` с подсказкой ближайшей подходящей неархивной папки проекта (или перечнем видов папок, которые разрешают тип); `sync --apply` файл принимает; `docs move`, `folderize`, `revert` переноса и `project migrate-flat` этой ошибкой не блокируются; предпросмотры `docs new`/`docs move` показывают её предупреждением; JSON-записи, архив, вид от правила папки и папки без `allowed_doc_types` не проверяются.

- **Проверка:** `test_foreign_type_reported_with_move_fix`, `test_rule_assigned_type_not_checked`, `test_no_allowed_list_no_restriction` и ещё 15 (`tests/unit/test_placement.py`, `tests/cli/test_cli_placement.py`, `tests/unit/test_demo_placement.py`).

### Requirement: req-005 — поиск дублей репортов

`docs dedupe [--doc-type T] [--id DOC] [--min-score X] [--scope active|archive|all]` SHALL только читать и отдавать пары с оценкой не ниже порога (по умолчанию 0.3), лучшие первыми: взвешенное среднее мер Жаккара по командам и флагам шагов, кодам диагностик, компоненту и словам; общие флаги (`--root`, `--apply` …) не учитываются, пары, уже связанные `duplicate_of`, не предлагаются; порядок детерминирован; `next_actions` предлагает сравнить шаги первой пары.

- **Проверка:** `test_fingerprint_features`, `test_score_weights_and_shared`, `test_candidates_order_focus_threshold_and_joined_pairs` и ещё 5 (`tests/unit/test_dedupe.py`, `tests/cli/test_cli_dedupe.py`).

### Requirement: req-006 — склейка пары дублей

`docs merge-duplicate --keep A --duplicate B` SHALL предпросмотром с `plan_hash` показывать изменения, а с `--apply --if-hash` ставить дублю статус `duplicate_status` и `duplicate_of: <идентификатор A>`, переносить в «Заметки» канонического репорта только новые блоки шагов и доказательств, переписывать ссылки и перенаправлять дубли дубля; пара из одного документа, разных типов или типа без `identity` — `docs.merge_duplicate_invalid` (exit 3), статус, который тип не разрешает, — `docs.status_not_allowed`; канонический новее дубля — предупреждение `docs.merge_duplicate_keep_newer`.

- **Проверка:** `test_preview_then_apply_glues_the_pair`, `test_keep_newer_warns`, `test_refusals` и ещё 3 (`tests/cli/test_cli_merge_duplicate.py`, `tests/unit/test_dedupe.py`).

## Сценарии

#### Scenario: занятое имя

- **WHEN** `docs new --doc-type bug_report --title T --slug <слаг существующего репорта>`
- **THEN** отказ `identity.taken`, файл не создан; без `--slug` — `identity.slug_required`, с `--slug Bad_Slug` — `identity.slug_invalid`.

#### Scenario: копия репорта в чужой папке

- **WHEN** репорт скопирован в `notes/` под тем же именем, `validate --all`
- **THEN** `identity.duplicate` у обоих файлов и `folder.doc_type_not_allowed` у копии; после переименования копии `sync --apply` её принимает с ошибкой размещения, а `docs move` в `bugs/` не блокируется.

#### Scenario: склейка

- **WHEN** `docs dedupe --id <копия>` находит пару, затем `docs merge-duplicate --keep A --duplicate B --apply --if-hash H`
- **THEN** у дубля `status: duplicate` и `duplicate_of` на A; повторная пара в `dedupe` больше не предлагается.

## Критерии успеха

- Каждое требование req-001…req-006 — запись `requirement` с ребром `verifies` от `test_suite`; `gen_code_docs.py coverage` не показывает требований без проверки.

## Открытые вопросы

- Ни один вид папки демо не объявляет `bug_report` в `allowed_doc_types`: подсказка переноса для репорта называет пустой список, а `docs new` без `--dir` кладёт репорт в `inbox/`.
