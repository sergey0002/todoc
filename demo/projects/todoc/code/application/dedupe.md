---
id: doc:projects/todoc/code/application/dedupe.md
title: "Модуль todoc.application.dedupe"
doc_type: module_doc
lang: ru
created: 2026-12-10
updated: 2026-12-10
diataxis: explanation
audience: ["developer", "agent"]
tags: ["code", "module-doc", "application"]
derived_from: ["projects/todoc/records/code_modules/application-dedupe.json#/facts@sha256:9a03132a62cd74464070eaff3677fd54e2f006930fbef6ef0293f758b11f5ca8"]
---

# Модуль `todoc.application.dedupe`

## Ответственность

Дубли среди репортов одного типа: отпечаток репорта (команды и флаги шагов, коды диагностик, компонент, слова слага и заголовка), взвешенная оценка пар (`docs dedupe`) и заметка о склейке для канонического репорта (`docs merge-duplicate`); чистые функции, файлов не пишет.

Файл `src/todoc/application/dedupe.py` (строк кода: 245), слой `application`.

## Устройство

Публичные символы (первая строка докстроки):

- `Fingerprint` — Feature sets of one report.
- `blocks` — Blank-line separated blocks of a section body; a fenced code block stays one block.
- `candidates` — Pairs scoring at least ``min_score``, best first; with ``focus`` only pairs with that document.
- `codes_of` — Dotted diagnostic codes in ``text`` (file names and dotted paths are not codes).
- `commands_of` — ``(commands, flags)`` named in ``text``.
- `fingerprint` — Fingerprint of one report from its text and front matter.
- `merge_note` — ``keep_text`` with a «Заметки» note on the merged duplicate and its new steps and evidence.
- `score` — Weighted mean of per-feature Jaccard similarities and the shared features.
- `words` — Stemmed content words of ``text`` (three letters and longer, no stop words).

Импортирует модули todoc: [`todoc.adapters.formats.markdown`](../../code/adapters/formats-markdown.md).

## Инварианты

- Оценка — взвешенное среднее мер Жаккара по признакам, которые есть хотя бы у одной стороны; веса — `WEIGHTS` (шаги и коды весят больше слов).
- Пара, уже связанная `duplicate_of` (по id-слагу или id документа), не кандидат.
- Детерминированно: пары упорядочены по оценке, затем по путям.
- `merge_note` переносит блок «Шагов воспроизведения» / «Доказательств» дубля, только если его текста (пробелы свёрнуты) нет в каноническом; заголовки внутри разделов не переносятся, код-блок — целиком.

## Подводные камни

- Флаги, которые есть у любой команды (`--root`, `--apply`, `--output` …), в отпечаток не входят — иначе любые два репорта похожи.
- Точечные пути Python (`todoc.application.move`, `inspect.signature`) и имена файлов — не коды диагностик.

Кодов отказа не испускает: `docs dedupe` только читает, отказы `docs merge-duplicate` ([`docs.merge_duplicate_invalid`](../../records/diagnostics/docs-merge-duplicate-invalid.json), [`docs.merge_duplicate_keep_newer`](../../records/diagnostics/docs-merge-duplicate-keep-newer.json), [`docs.status_not_allowed`](../../records/diagnostics/docs-status-not-allowed.json), [`write.hash_mismatch`](../../records/diagnostics/write-hash-mismatch.json)) испускает [`todoc.cli`](../../code/root/cli.md).

## Связи

- Запись: [`code_module:todoc-application-dedupe`](../../records/code_modules/application-dedupe.json) — факты генератора (`facts`), от них зависит этот текст через `derived_from`.
- Возможность: [`capability:todoc-validation`](../../records/capabilities/todoc-validation.json), спека — [validation](../../specs/validation/spec.md); [`capability:todoc-identity-placement`](../../records/capabilities/todoc-identity-placement.json), спека — [identity-placement](../../specs/identity-placement/spec.md).
- Используется в: [`todoc.cli`](../../code/root/cli.md).
- Тесты: `tests/unit/test_dedupe.py`.
- Связанные документы: [ADR о слаговой идентичности](../../adr/adr-slug-identity.md), план [slug-ids-instead-of-numbers](../../archive/plan/slug-ids-instead-of-numbers.md) (задача 14).
- Архитектура: [arc42](../../architecture/arc42.md), [слои и адаптеры](../../architecture/system-architecture.md).
