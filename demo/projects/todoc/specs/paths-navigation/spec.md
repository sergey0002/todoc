---
id: doc:projects/todoc/specs/paths-navigation/spec.md
title: "Спека: разбор путей, размещение и дерево"
doc_type: spec_doc
lang: ru
created: 2026-12-10
updated: 2026-12-10
status: active
status_basis: "владелец: «да делай» — ревью 9 черновиков (PR #222)"
audience: [agent, developer]
diataxis: reference
tags: ["specs", "spec-doc", "capability", "paths-navigation"]
---

# Спека: разбор путей, размещение и дерево

**Capability:** `capability:todoc-paths-navigation` · **Изменение:** — (спека текущего поведения)
**Источники:** [справочник CLI](../../state/03-cli-reference.md), [спека types-config](../types-config/spec.md), [модуль `typing_system.resolver`](../../code/typing-system/resolver.md).

## Пользовательские истории

- **P1.** Как агент, я узнаю, каким правилом пути назначен тип, прежде чем класть туда документ.
- **P2.** Как пользователь, я понимаю, почему файл не виден todoc.
- **P2.** Как агент, я получаю дерево только из нужных типов и кандидатов папки для нового документа.

## Требования

### Requirement: req-001 — тип и правило пути

`explain-path PATH` SHALL называть для файла `doc_type`, формат и правило (`rule_source`, например `rule:fm-moc`), для папки — `dir_type`, правило и `allowed_doc_types`, для исключённого пути — `ignored: true`, источник и шаблон игнора; путь, которого нет, — `explain.path_not_found` (exit 3) с действием `docs tree --limit 20`, путь с лишним префиксом корня — подсказка рабочего argv.

- **Проверка:** `test_explain_path`, `test_explain_path_missing`, `test_explain_path_root_prefixed_suggests_a_working_argv` и ещё 5 (`tests/cli/test_cli.py`, `tests/cli/test_cli_folder_meta.py`, `tests/cli/test_cli_placement.py`, `tests/cli/test_bugfixes.py`).

### Requirement: req-002 — исключён ли путь

`ignore check PATH … | --stdin` SHALL для каждого пути сообщать `ignored`, источник (`.todocignore` с номером строки и шаблоном или `system` для `.todoc/` и `.git/`) и итог `ignored_count`; без путей — `usage.error`; запись в исключённый путь отклоняется `write.path_ignored`, а ссылка на исключённый файл вне скилов — предупреждение `markdown.link.target_ignored`.

- **Проверка:** `test_ignore_check_explain_path_status_and_write_guard`, `test_links_to_ignored_files_silent_in_skills_and_warn_outside` (`tests/cli/test_ignore_cli.py`).

### Requirement: req-003 — кандидаты папки для документа

`docs suggest --query Q [--limit N] [--within P] [--dir-type T]` SHALL детерминированно (байт в байт) ранжировать папки по заголовкам, описаниям, тегам и псевдонимам: кандидаты не ниже порога `meta.threshold` (0.25) — в `items` со `score` и `reason` (точный псевдоним — «exact alias …»), остальные — в `discarded`; пустой запрос — `usage.error`; первым действием предлагается `explain-path` лучшего кандидата.

- **Проверка:** `test_suggest_exact_alias_top_with_reason`, `test_suggest_miss_returns_all_discarded`, `test_suggest_deterministic_byte_for_byte` и ещё 1 (`tests/cli/test_cli_docs_suggest.py`).

### Requirement: req-004 — дерево нужных типов

`tree [--within P] [--doc-type|--dir-type|--entity-type T …] [--tag-in|--tag-all G] [--lineage-for P] [--max-depth N] [--limit N]` SHALL строить дерево только из папок и файлов нужных типов, схлопывая промежуточные папки (`skipped_dirs`) и объединяя фильтры документов и записей; `--lineage-for` показывает цепочку предков; архив скрыт без `--scope archive|all` (`--within archive` без него — `usage.scope_conflict`); курсор не переносится на другую выборку; неполный скан — отказ `file.unreadable` с `complete: false`.

- **Проверка:** `test_contracted_tree_with_skipped_dirs`, `test_records_and_union_of_doc_and_entity_types`, `test_tags_filter` и ещё 7 (`tests/cli/test_tree_cli.py`, `tests/cli/test_unified_failures.py`, `tests/cli/test_unified_docs.py`).

## Сценарии

#### Scenario: файл, папка, служебный путь

- **WHEN** `explain-path projects/todoc/HOME.md`, `explain-path projects/todoc/specs`, `explain-path .todoc/index`
- **THEN** `doc_type: moc` по `rule:fm-moc`; `dir_type: specs` по `rule:demo-dir-specs`; `ignored: true`, `rule_source: system`, шаблон `.todoc/`.

#### Scenario: опечатка в пути

- **WHEN** `explain-path projects/todoc/nope.md`
- **THEN** `explain.path_not_found`, exit 3, действие `docs tree --limit 20`.

#### Scenario: дерево спек

- **WHEN** `tree --project todoc --within specs --doc-type spec_doc --max-depth 1`
- **THEN** узел `projects/todoc/specs` с дочерними папками спек и их `spec.md`; без `--project` тот же `--within projects/todoc` — `project.out_of_scope`, exit 4.

## Критерии успеха

- Каждое требование req-001…req-004 — запись `requirement` с ребром `verifies` от `test_suite`; `gen_code_docs.py coverage` не показывает требований без проверки.

## Открытые вопросы

- `tree --within projects/<slug>` без фокус-проекта отказывает `project.out_of_scope` (exit 4), хотя путь явный (проверено вживую); `explain-path`, `ignore check` и `docs suggest` `--project` не принимают вовсе. Решение владельца (2026-12-10): `--project` — во все команды; исправление — по репорту [bug-scope-flags-inconsistent](../../bugs/bug-scope-flags-inconsistent.md).
