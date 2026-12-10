---
id: doc:projects/todoc/code/typing-system/resolver.md
title: "Модуль todoc.typing_system.resolver"
doc_type: module_doc
lang: ru
created: 2026-12-07
updated: 2026-12-10
diataxis: explanation
audience: ["developer", "agent"]
tags: ["code", "module-doc", "typing-system"]
derived_from: ["projects/todoc/records/code_modules/typing-system-resolver.json#/facts@sha256:0a74b421086864fc78eec9b3b21f306a4e635e8586c002875f50ffae58926011"]
---

# Модуль `todoc.typing_system.resolver`

## Ответственность

Назначение `dir_type`/`doc_type` пути по правилам с явными приоритетами и грамматикой масок.

Файл `src/todoc/typing_system/resolver.py` (строк кода: 196), слой `typing_system`.

## Устройство

Публичные символы (первая строка докстроки):

- `glob_to_regex` — Compile the v1 mask grammar to a regex.
- `glob_match`
- `literal_segments` — Number of literal (non-wildcard) segments; higher is more specific.
- `RuleMatch` (класс)
- `resolve_type` — Resolve a type for path.

Импортирует модули todoc: [`todoc.domain.projects`](../../code/domain/projects.md).

## Инварианты

- Порядок: hard-exclude → явное объявление → ближайшие локальные правила, затем правила датасета → умолчания зарезервированных имён → generic.
- Внутри правил: точный путь → точное имя → маска; при равном приоритете побеждает маска с большим числом литеральных сегментов.
- Правило папки `match.main_doc_type` (волна 18) совпадает, когда вид одноимённого главного файла папки равен значению; его специфичность `MAIN_DOC_TYPE_SPECIFICITY` = 150 — выше точного имени (100), ниже шапки (200). Вид главного файла передаёт вызывающий (`resolve_type(..., main_doc_type=...)`).

## Подводные камни

- Равный результат от разных правил — ошибка: валидатор показывает её как `config.ambiguous_rule`.
- `match.main_doc_type` не строка — правило молча не совпадает: проверки формы правил в `check-config` нет.
- Зарезервированные имена (`RESERVED_DIR_TYPES`, в том числе `ideas`, `audits`, `notes`) действуют на любой глубине, включая `archive/`: новое имя меняет `dir_type` и там.

## Связи

- Запись: [`code_module:todoc-typing-system-resolver`](../../records/code_modules/typing-system-resolver.json) — факты генератора (`facts`), от них зависит этот текст через `derived_from`.
- Возможность: [`capability:todoc-types-config`](../../records/capabilities/todoc-types-config.json), спека — [types-config](../../specs/types-config/spec.md); [`capability:todoc-paths-navigation`](../../records/capabilities/todoc-paths-navigation.json), спека — [paths-navigation](../../specs/paths-navigation/spec.md).
- Используется в: [`todoc.application.sync`](../../code/application/sync.md), [`todoc.application.validator`](../../code/application/validator.md), [`todoc.service`](../../code/root/service.md), [`todoc.typing_system.__init__`](../../code/typing-system/init.md).
- Тесты: `tests/unit/test_archive_snapshot.py`, `tests/unit/test_coverage_extra.py`, `tests/unit/test_project_rules.py`, `tests/unit/test_resolver.py`, `tests/unit/test_state_taxonomy.py`.
- Архитектура: [arc42](../../architecture/arc42.md), [слои и адаптеры](../../architecture/system-architecture.md).
