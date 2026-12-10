---
id: doc:projects/todoc/specs/formats/spec.md
title: "Спека: форматы источников"
doc_type: spec_doc
lang: ru
created: 2026-12-07
updated: 2026-12-10
status: active
status_basis: "владелец: «переводи все» (ревью 14 спек, PR #219)"
audience: [agent, developer]
diataxis: reference
tags: ["specs", "spec-doc", "capability", "formats"]
---

# Спека: форматы источников

**Capability:** `capability:todoc-formats` · **Изменение:** — (спека текущего поведения)
**Источники:** [05. Форматы источников](../../state/05-formats.md).

## Пользовательские истории

- **P1.** Как агент, я читаю часть JSON или CSV предметным селектором, а не весь файл.

## Требования

### Requirement: req-001 — Markdown

Адаптер Markdown SHALL разбирать front matter ограниченного YAML-профиля, заголовки с якорями, ссылки и wikilinks; повтор ключа front matter даёт предупреждение `markdown.front_matter.duplicate_key`.

- **Проверка:** `test_headings_and_title`, `test_heading_path`, `test_front_matter` и ещё 9 (`tests/unit/test_markdown.py`).

### Requirement: req-002 — JSON

Адаптер JSON SHALL выявлять дубликаты ключей, нечисловые константы и превышение глубины, классифицировать объект с `record_id` как запись и выдавать фрагмент по `--pointer` (RFC 6901).

- **Проверка:** `test_duplicate_key_is_rejected`, `test_json_bom_is_stripped`, `test_depth_limit_is_enforced_iteratively` и ещё 19 (`tests/unit/test_formats_hardened.py`, `tests/unit/test_csv_json.py`).

### Requirement: req-003 — CSV

Адаптер CSV SHALL определять разделитель (при строках разной ширины — по строке заголовка), диагностировать дубли заголовков и неверную ширину строк и применять `--where` до `--rows`.

- **Проверка:** `test_csv_comma`, `test_csv_semicolon_and_tab`, `test_csv_bom` и ещё 8, в том числе `test_csv_wrong_width_semicolon_and_tab_keep_their_delimiter` (`tests/unit/test_csv_json.py`).

## Сценарии

#### Scenario: JSON-фрагмент

- **WHEN** `docs read --id doc:x.json --pointer /a/b`
- **THEN** `result.value` содержит только значение по указателю, рядом — `id`, `path`, `hash` документа (строки и колонки нет).

## Критерии успеха

- Каждое требование req-001…req-003 — запись `requirement` с ребром `verifies` от `test_suite`; `gen_code_docs.py coverage` не показывает требований без проверки.

## Открытые вопросы

- Нет.
