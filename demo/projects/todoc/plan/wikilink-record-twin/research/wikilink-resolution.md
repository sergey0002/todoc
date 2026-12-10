---
id: doc:projects/todoc/plan/wikilink-record-twin/research/wikilink-resolution.md
title: "bug-docs-move-wikilink-ambiguous-record-twin: как move и валидатор разрешают вики-ссылку"
doc_type: research_report
lang: ru
created: 2026-12-08
updated: 2026-12-09
---

# bug-docs-move-wikilink-ambiguous-record-twin: как move и валидатор разрешают вики-ссылку

## Суть

`docs move` отказывает `move.wikilink_ambiguous`, когда у переносимого документа есть одноимённая запись `records/documents/<stem>.json` и на документ ведут вики-ссылки по имени. Причина — в `rewrite_links`: кандидаты вики-ссылки ищутся по всем путям с тем же именем (`.md`, `.json`, `.csv`), и требуется ровно один; правила «Markdown важнее записи-двойника» нет.

## Воспроизведение

- 2026-12-08, демо на коммите `6c3365e`: `TODOC_PROJECT=todoc todoc docs move --root demo --from projects/todoc/references/agent-contract.md --to projects/todoc/notes/agent-contract.md --preview` → `ok: false`, `move.wikilink_ambiguous`, «Ambiguous wikilink.», `path` пуст, `evidence` пуст.
- `todoc validate --root demo --all` на том же снимке — 0 диагностик.
- В демо три пары «документ + двойник» с вики-ссылками по имени: `agent-contract` (17 ссылок), `constitution` (7), `implementation-plan` (1).

## Код

- `src/todoc/application/move_rewrite.py`, `rewrite_links`: `candidates = _wikilink_candidates(link.target, old_index, source_path=path)`; отказ, если `len(candidates) != 1` или после переноса кандидаты не равны `[target]`. Ошибка — `ValidationError('Ambiguous wikilink.', 'move.wikilink_ambiguous')` без файла и ссылки в тексте; у `ValidationError` нет полей `path`/`evidence`, в диагностику CLI попадает только сообщение.
- `src/todoc/application/validator.py`, `_wikilink_candidates`: имена `target`, `target.md`, `target.json`, `target.csv` по индексу имён и основ, затем сужение по проекту (`scoped_link_candidates`). Валидатор проверяет только наличие кандидата (`if _wikilink_candidates(...)`), неоднозначность не флагует; упоминания (`mentions`) неоднозначную ссылку просто пропускают.
- Тест `tests/unit/test_move_rewrite.py::test_reference_and_ambiguity` закрепляет отказ для двух Markdown-файлов `a.md` в разных папках — настоящая неоднозначность, её надо сохранить.

## Выводы

- Правило: вики-ссылка без расширения при нескольких кандидатах, из которых ровно один — Markdown, означает этот Markdown-документ (двойники `.json`/`.csv` — записи, вики-ссылка по имени к ним не ведёт). Два и больше Markdown-кандидата — по-прежнему отказ.
- Правило нужно в одном месте — рядом с `_wikilink_candidates` в `validator.py`, — и `rewrite_links` применяет его к старому и новому индексу.
- Сообщение отказа должно называть файл со ссылкой, саму ссылку и кандидатов: без этого причину ищут отладкой (≈3000 лишних токенов на эпизод по [[bug-docs-move-wikilink-ambiguous-record-twin]]).
