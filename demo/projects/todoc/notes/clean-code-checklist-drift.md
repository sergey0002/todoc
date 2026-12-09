---
id: doc:projects/todoc/notes/clean-code-checklist-drift.md
title: "Чек-лист чистого кода этапа 16 расходится с кодом"
doc_type: note
lang: ru
created: 2026-12-09
updated: 2026-12-09
claim: "В production-коде нет broad except, type: ignore, noqa и assert (чек-лист этапа 16)"
source: "docs/refactoring-cli/16-cruft-and-removal.md@1a2d5bc#7. Чек-лист «чистый код»"
verify_by: "grep -rn 'type: ignore|noqa|except Exception' src/todoc и grep -rnE '^\\s*assert ' src/todoc — пусто или каждое место обосновано"
scope: "src/todoc"
tags: ["notes", "note", "code-quality"]
status: "open"
---

# Чек-лист чистого кода этапа 16 расходится с кодом

- Тип: `note`
- Создан: 2026-12-09
- Идентификатор: `doc:projects/todoc/notes/clean-code-checklist-drift.md`

## Утверждение

«Нет broad except, `type: ignore` и `assert` в production-коде» — чек-лист «чистый код» этапа 16
плана рефакторинга CLI (снимок `docs/refactoring-cli/16-cruft-and-removal.md`, коммит `1a2d5bc`,
раздел 7), отмечен выполненным.

## Почему не подтверждено

Проверка 2026-12-09 нашла в `src/todoc` девять мест:

| Вид | Где |
|---|---|
| `# noqa: E402` | `application/interop.py:169`, `:171` |
| `# type: ignore` | `application/project_scope.py:50`; `cli.py:291`, `:323` (`__click_params__`) |
| `assert path is not None` | `application/changes.py:638`, `:645` |
| `except Exception` | `application/migrate.py:562` (откат миграции с уборкой пустой `projects/`); `typing_system/document_metadata.py:46` (обёртка jsonschema) |

Часть мест обоснована комментарием рядом; остальные — нет.

## Как проверить

Пройти места по одному: обосновать комментарием (и смягчить пункт чек-листа до «каждое место
обосновано») или убрать. Исход — `verified` / `refuted` с `status_basis` и `evidence`.

## Итог

Открыта (2026-12-09).
