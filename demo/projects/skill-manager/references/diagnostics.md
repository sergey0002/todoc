---
id: doc:skill-manager-ref-diagnostics
title: "Справочник диагностик skill-manager"
doc_type: reference
lang: ru
created: 2026-12-06
updated: 2026-12-07
generated: true
diataxis: reference
audience: [user, agent, developer]
tags: [reference, generated]
---

# Справочник диагностик skill-manager

<!-- Сгенерировано tools/gen_code_docs.py из записей проекта; руками не править — правьте записи (purpose, cause, fix, effect) и перезапустите `render`. -->

Кодов: 66 в 9 семействах. Подсказка — из каталога guidance; причина и исправление — человеческие поля записи `diagnostic_code` («= подсказка» — исправление совпадает с подсказкой). Разбор частых ситуаций — `user/troubleshooting/`.

## access

| Код | Подсказка | Причина | Исправление |
|---|---|---|---|
| `access.outside_data_root` | — | — | — |

## attach

| Код | Подсказка | Причина | Исправление |
|---|---|---|---|
| `attach.exists` | — | — | — |

## file

| Код | Подсказка | Причина | Исправление |
|---|---|---|---|
| `file.not_found` | — | — | — |
| `file.unreadable` | — | — | — |
| `file.write_failed` | — | — | — |

## read

| Код | Подсказка | Причина | Исправление |
|---|---|---|---|
| `read.changed` | — | — | — |

## roles

| Код | Подсказка | Причина | Исправление |
|---|---|---|---|
| `roles.bad_list` | — | — | — |
| `roles.bad_mode` | — | — | — |
| `roles.bad_name` | — | — | — |
| `roles.empty_mask` | — | — | — |
| `roles.missing_description` | — | — | — |
| `roles.missing_front_matter` | — | — | — |
| `roles.not_found` | — | — | — |
| `roles.skill_not_allowed` | — | — | — |
| `roles.unknown_rule` | — | — | — |
| `roles.unknown_target` | — | — | — |

## rules

| Код | Подсказка | Причина | Исправление |
|---|---|---|---|
| `rules.bad_activation` | — | — | — |
| `rules.bad_list` | — | — | — |
| `rules.bad_name` | — | — | — |
| `rules.bad_priority` | — | — | — |
| `rules.missing_description` | — | — | — |
| `rules.missing_front_matter` | — | — | — |
| `rules.missing_globs` | — | — | — |
| `rules.not_found` | — | — | — |
| `rules.shared_block` | — | — | — |
| `rules.unknown_role` | — | — | — |

## skills

| Код | Подсказка | Причина | Исправление |
|---|---|---|---|
| `skills.bad_allowed_tools` | — | — | — |
| `skills.bad_metadata` | — | — | — |
| `skills.bad_name` | — | — | — |
| `skills.duplicate_name` | — | — | — |
| `skills.empty_description` | — | — | — |
| `skills.evals_duplicate` | — | — | — |
| `skills.evals_format_gap` | — | — | — |
| `skills.evals_invalid` | — | — | — |
| `skills.evals_missing` | — | — | — |
| `skills.evals_neighbour` | — | — | — |
| `skills.evals_report_mismatch` | — | — | — |
| `skills.evals_report_unknown` | — | — | — |
| `skills.evals_skill_name` | — | — | — |
| `skills.index_markers` | — | — | — |
| `skills.index_stale` | — | — | — |
| `skills.lint_body_long` | — | — | — |
| `skills.lint_description_short` | — | — | — |
| `skills.lint_no_example` | — | — | — |
| `skills.lint_when` | — | — | — |
| `skills.lock_invalid` | — | — | — |
| `skills.long_body` | — | — | — |
| `skills.long_compatibility` | — | — | — |
| `skills.long_description` | — | — | — |
| `skills.missing_front_matter` | — | — | — |
| `skills.missing_reference` | — | — | — |
| `skills.muted` | — | — | — |
| `skills.name_mismatch` | — | — | — |
| `skills.not_found` | — | — | — |
| `skills.path_exists` | — | — | — |
| `skills.profile_invalid` | — | — | — |
| `skills.scan_blocked` | — | — | — |
| `skills.scan_failed` | — | — | — |
| `skills.unknown_target` | — | — | — |
| `skills.unsupported_source` | — | — | — |
| `skills.update_conflict` | — | — | — |
| `skills.variant_label` | — | — | — |
| `skills.variant_not_found` | — | — | — |

## usage

| Код | Подсказка | Причина | Исправление |
|---|---|---|---|
| `usage.error` | — | — | — |
| `usage.invalid_line_range` | — | — | — |

## write

| Код | Подсказка | Причина | Исправление |
|---|---|---|---|
| `write.hash_mismatch` | — | — | — |
