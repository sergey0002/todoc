---
id: doc:projects/todoc/code/adapters/formats-markdown.md
title: "Модуль todoc.adapters.formats.markdown"
doc_type: module_doc
lang: ru
created: 2026-12-07
updated: 2026-12-09
diataxis: explanation
audience: ["developer", "agent"]
tags: ["code", "module-doc", "adapters"]
derived_from: ["projects/todoc/records/code_modules/adapters-formats-markdown.json#/facts@sha256:32fed5600355109b1397361683c2f60402eb8fe21abd31e699624ddd508f3cd3"]
---

# Модуль `todoc.adapters.formats.markdown`

## Ответственность

Разбор Markdown на токенах markdown-it-py: заголовки, ссылки, front matter (YAML-lite), границы разделов и индекс бэклинков.

Файл `src/todoc/adapters/formats/markdown.py` (строк кода: 627), слой `adapters`.

## Устройство

Публичные символы (первая строка докстроки):

- `Heading` (класс)
- `Link` (класс)
- `MarkdownDoc` (класс)
- `body_text` — Document text without its front matter (a leading BOM is dropped).
- `parse_markdown`
- `resolve_link_target` — Normalize a link target to a root-relative path (pure, no filesystem).
- `build_backlink_index` — Map normalized target path -> sorted source paths linking to it.
- `heading_path_for`
- `section_bounds` — Границы раздела в тексте: ``(start, end)``, 1-based, включительно.
- `doc_to_payload` — Разобранный документ как JSON-совместимый словарь.
- `doc_from_payload` — Обратное к :func:`doc_to_payload`.
- `LinkEditSpan` (класс) — Proven destination offsets in the original text, never display columns.
- `editable_link_spans` — Locate a deliberately small, verified subset; ambiguous forms fail closed.

Модулей todoc не импортирует.

## Инварианты

- Ссылки и заголовки берутся только из токенов; регулярки — для колонок найденной ссылки и wikilinks вне кода ([[adr-token-links]]).
- Front matter — безопасное подмножество YAML; повтор ключа — предупреждение со строкой.
- Якорь заголовка — явный `{#слаг}` в конце заголовка (латиница, цифры, дефисы; вне код-спана), иначе слаг текста; атрибут в `title` не входит. Повтор якоря получает суффикс `-1`, `-2`. Ссылки на пункт другого документа идут по явному якорю ([[adr-slug-identity]]).
- `MarkdownDoc.mentions` — голые слова прозы из трёх и более частей через дефис вне кода, вики-ссылок, адресов ссылок и путей; хранятся в кэше разбора (версия 4), чтобы `identity.mention_unresolved` не перечитывал файлы ([ADR: слаг вместо номера](../../adr/adr-slug-identity.md)).

## Подводные камни

- Строку ссылки считают по `softbreak`/`hardbreak`, а перевод строки внутри код-спана markdown-it превращает в пробел — `_code_span_newlines` досчитывает такие переводы по исходнику абзаца ([[bug-link-line-drift-after-multiline-code-span]]); при расхождении числа код-спанов с токенами поправка не угадывается. Смена правил разбора — новая `PARSER_VERSION`, иначе кэш разбора отдаст старые строки.
- `section_bounds` возвращает 1-based включительные границы — легко ошибиться на единицу при правке строк.

Коды отказа, которые испускает модуль (причина и исправление — в записях диагностик):

[`markdown.front_matter.duplicate_key`](../../records/diagnostics/markdown-front-matter-duplicate-key.json), [`markdown.front_matter.yaml_unsafe`](../../records/diagnostics/markdown-front-matter-yaml-unsafe.json).

## Связи

- Запись: [`code_module:todoc-adapters-formats-markdown`](../../records/code_modules/adapters-formats-markdown.json) — факты генератора (`facts`), от них зависит этот текст через `derived_from`.
- Возможность: [`capability:todoc-formats`](../../records/capabilities/todoc-formats.json), спека — [formats](../../specs/formats/spec.md).
- Используется в: [`todoc.adapters.formats.__init__`](../../code/adapters/formats-init.md), [`todoc.application.changes`](../../code/application/changes.md), [`todoc.application.documents`](../../code/application/documents.md), [`todoc.application.fingerprint`](../../code/application/fingerprint.md), [`todoc.application.folderize`](../../code/application/folderize.md), [`todoc.application.history`](../../code/application/history.md), [`todoc.application.metadata_patch`](../../code/application/metadata-patch.md), [`todoc.application.migrate`](../../code/application/migrate.md), [`todoc.application.move_rewrite`](../../code/application/move-rewrite.md), [`todoc.application.plan_bind`](../../code/application/plan-bind.md), [`todoc.application.portfolio`](../../code/application/portfolio.md), [`todoc.application.read`](../../code/application/read.md), [`todoc.application.registry`](../../code/application/registry.md), [`todoc.application.search`](../../code/application/search.md), [`todoc.application.skills`](../../code/application/skills.md), [`todoc.application.staleness`](../../code/application/staleness.md), [`todoc.application.sync`](../../code/application/sync.md), [`todoc.application.validator`](../../code/application/validator.md), [`todoc.application.write`](../../code/application/write.md), [`todoc.cli`](../../code/root/cli.md).
- Тесты: `tests/cli/test_cli_coverage_gaps.py`, `tests/unit/test_coverage_extra.py`, `tests/unit/test_dedupe.py`, `tests/unit/test_demo_agent_roles.py`, `tests/unit/test_demo_context_pack_flow.py`, `tests/unit/test_demo_context_packs.py`, `tests/unit/test_demo_team_task_flow.py`, `tests/unit/test_entity_catalog_coverage.py`, `tests/unit/test_formats_hardened.py`, `tests/unit/test_identity.py`, `tests/unit/test_markdown.py`, `tests/unit/test_metadata_predicates.py`, `tests/unit/test_move_guards.py`, `tests/unit/test_move_spans.py`, `tests/unit/test_staleness.py`, `tests/unit/test_type_assets.py`, `tests/unit/test_write_usecases.py`.
- Архитектура: [arc42](../../architecture/arc42.md), [слои и адаптеры](../../architecture/system-architecture.md).
