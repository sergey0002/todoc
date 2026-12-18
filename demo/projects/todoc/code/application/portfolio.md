---
id: doc:projects/todoc/code/application/portfolio.md
title: "Модуль todoc.application.portfolio"
doc_type: module_doc
lang: ru
created: 2026-12-07
updated: 2026-12-17
diataxis: explanation
audience: ["developer", "agent"]
tags: ["code", "module-doc", "application"]
derived_from: ["projects/todoc/records/code_modules/application-portfolio.json#/facts@sha256:cce22b22c349077ba45b8180840be011b69db89a85d3ba38ebe8bd0d387dc495"]
---

# Модуль `todoc.application.portfolio`

## Ответственность

`todoc plan portfolio`: сквозной обзор статусов планов и идей через общие фазы, проверка покрытия, готовности волн и коллизий open↔open и open↔done; `plan report`: чистый расчёт прогресса по чекбоксам, `next_step`, `updated` и отбор кандидатов по типам, фазам и окну проектов.

Файл `src/todoc/application/portfolio.py` (строк кода: 409), слой `application`.

## Устройство

Публичные символы (первая строка докстроки):

- `build_plan_report` — Flat report items with project, updated date, checkbox progress and next step.
- `build_portfolio` — Items with comparable phases, phase counts, coverage findings and warnings.
- `coverage_is_empty`
- `plan_report_candidates` — Authored markdown documents of the selected types/phases/projects — texts to read for the report.
- `progress_of` — Checkbox progress of one Markdown document, ignoring fenced code blocks.
- `touched_files` — Files a plan declares in ``files_touched`` or ``- Create:/Modify:`` lines.
- `wave_candidates` — Authored ``plan`` / ``roadmap`` documents in the selected phases (default ``open``) — the texts the CLI must read.
- `wave_report` — ``file_collisions``, ``done_collisions``, ``wave_cards_lint``, ``ready_waves`` and dependency warnings.
- `wave_cards_failing`

Импортирует модули todoc: [`todoc.adapters.formats.markdown`](../../code/adapters/formats-markdown.md), [`todoc.application.documents`](../../code/application/documents.md), [`todoc.domain.projects`](../../code/domain/projects.md), [`todoc.typing_system.descriptors`](../../code/typing-system/descriptors.md).

## Инварианты

- Каждый тип отображает свои статусы на общие фазы через `status_phases`.
- Раздел покрытия только сообщает о расхождениях, статусы не меняет.
- `plan report` не возвращает `coverage`, `covers` и волновые ключи и не читает файлы сам: тексты передаёт CLI.
- Поля прогресса плоские (`steps_done`, `steps_total`, `progress_percent`, `next_step`), у идеи/плана без чекбоксов — `null`.
- `file_collisions` сравнивает только открытые планы (open↔open); `done_collisions` — пересечения файлов открытых и завершённых планов (`{file, open, done}`), `ready_waves` и карточки считаются по открытым.

## Подводные камни

- Статус без фазы — `portfolio.unmapped_status`; ссылка на неизвестную волну — `portfolio.unknown_wave_dependency`.
- Чекбоксы внутри fenced-блоков не считаются; заголовки `parse_markdown` нумеруются с 1, `next_step` берёт ближайший предыдущий заголовок.

Коды отказа, которые испускает модуль (причина и исправление — в записях диагностик):

[`portfolio.unknown_wave_dependency`](../../records/diagnostics/portfolio-unknown-wave-dependency.json), [`portfolio.unmapped_status`](../../records/diagnostics/portfolio-unmapped-status.json).

## Связи

- Запись: [`code_module:todoc-application-portfolio`](../../records/code_modules/application-portfolio.json) — факты генератора (`facts`), от них зависит этот текст через `derived_from`.
- Возможность: [`capability:todoc-search-read`](../../records/capabilities/todoc-search-read.json), спека — [search-read](../../specs/search-read/spec.md).
- Используется в: [`todoc.cli`](../../code/root/cli.md).
- Тесты: `tests/unit/test_plan_report.py`, `tests/unit/test_portfolio.py`, `tests/unit/test_roadmap_doc_type.py`, `tests/unit/test_wave_cli_helpers.py`.
- Архитектура: [arc42](../../architecture/arc42.md), [слои и адаптеры](../../architecture/system-architecture.md).
