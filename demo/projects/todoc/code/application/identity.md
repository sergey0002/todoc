---
id: doc:projects/todoc/code/application/identity.md
title: "Модуль todoc.application.identity"
doc_type: module_doc
lang: ru
created: 2026-12-10
updated: 2026-12-10
diataxis: explanation
audience: ["developer", "agent"]
tags: ["code", "module-doc", "application"]
derived_from: ["projects/todoc/records/code_modules/application-identity.json#/facts@sha256:8830f71ddb6e4d11fcaed51cc6a4f7dd67b12e9c843fd9dbdb831cd52d17bde7"]
---

# Модуль `todoc.application.identity`

## Ответственность

Проверки слаговой идентичности за один проход `validate`: группировка документов по типу, области и идентификатору (`identity.duplicate`), форма имени (`identity.prefix_missing`, `identity.slug_invalid`), разрешение `duplicate_of` и голых упоминаний `bug-…` в прозе; поиск занятого идентификатора для `docs new`/`docs move`. Файлов не читает.

Файл `src/todoc/application/identity.py` (строк кода: 155), слой `application`.

## Устройство

Публичные символы (первая строка докстроки):

- `IdentityIssue` — One finding of :func:`identity_issues`; the validator turns it into a diagnostic.
- `collect_identifiers` — Paths by ``(type_id, scope key, identifier)`` for documents ``(rel_path, doc_type)`` of identity types.
- `find_identifier` — Paths of ``type_id`` documents with ``identifier`` in the uniqueness area of ``rel_path``.
- `identifier_value` — Identifier named by a front-matter value: ``bug-x`` or ``[[bug-x]]``; ``None`` for other shapes.
- `identity_issues` — Identity findings over one validate pass — no file is read here.
- `identity_specs` — Well-formed ``identity`` declarations of the registry's doc_types, by type id.

Импортирует модули todoc: [`todoc.domain.identity`](../../code/domain/identity.md).

## Инварианты

- Файлы не читаются: валидатор передаёт front matter и слова прозы из своего единственного прохода разбора.
- Пока `identity.enforce` = false (окно миграции), находки по имени и дублям — warning, затем error; `identity.mention_unresolved` — всегда warning.
- Упоминание разрешено, если совпадает с основой имени любого файла датасета, а не только документа того же типа.
- Порядок находок детерминирован: группы и пути отсортированы.

## Подводные камни

- `duplicate_of` принимает и голый идентификатор, и вики-ссылку `[[bug-x]]` (якорь и подпись отбрасываются); ссылка на сам документ — `identity.duplicate_of_unresolved`.
- Голое слово с префиксом типа в прозе (`bug-report`) — упоминание, если хвост проходит форму слага и такого файла нет; блоки и спаны кода, вики-ссылки и адреса ссылок не сканируются — примеры имён пишите в обратных кавычках.

Коды отказа, которые испускает модуль (причина и исправление — в записях диагностик):

[`identity.duplicate`](../../records/diagnostics/identity-duplicate.json), [`identity.duplicate_of_missing`](../../records/diagnostics/identity-duplicate-of-missing.json), [`identity.duplicate_of_unresolved`](../../records/diagnostics/identity-duplicate-of-unresolved.json), [`identity.mention_unresolved`](../../records/diagnostics/identity-mention-unresolved.json), [`identity.prefix_missing`](../../records/diagnostics/identity-prefix-missing.json), [`identity.slug_invalid`](../../records/diagnostics/identity-slug-invalid.json).

## Связи

- Запись: [`code_module:todoc-application-identity`](../../records/code_modules/application-identity.json) — факты генератора (`facts`), от них зависит этот текст через `derived_from`.
- Возможность: [`capability:todoc-validation`](../../records/capabilities/todoc-validation.json), спека — [validation](../../specs/validation/spec.md); [`capability:todoc-identity-placement`](../../records/capabilities/todoc-identity-placement.json), спека — [identity-placement](../../specs/identity-placement/spec.md).
- Используется в: [`todoc.application.validator`](../../code/application/validator.md), [`todoc.cli`](../../code/root/cli.md).
- Тесты: `tests/unit/test_identity.py`.
- Связанные документы: [ADR о слаговой идентичности](../../adr/adr-slug-identity.md), план [slug-ids-instead-of-numbers](../../archive/plan/slug-ids-instead-of-numbers.md).
- Архитектура: [arc42](../../architecture/arc42.md), [слои и адаптеры](../../architecture/system-architecture.md).
