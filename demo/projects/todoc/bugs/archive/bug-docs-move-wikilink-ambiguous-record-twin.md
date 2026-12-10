---
id: doc:projects/todoc/bugs/archive/bug-docs-move-wikilink-ambiguous-record-twin.md
title: "docs move отказывает move.wikilink_ambiguous, когда у документа есть одноимённая запись records/documents/<stem>.json"
doc_type: bug_report
lang: ru
created: 2026-12-07
updated: 2026-12-09
status: fixed
severity: "minor"
agent_impact: "friction"
tokens_extra_est: 3000
tags: ["bugs", "bug-report", "move", "wikilinks", "records"]
legacy_id: "BUG-127"
---

# docs move отказывает move.wikilink_ambiguous, когда у документа есть одноимённая запись records/documents/<stem>.json

| Поле | Значение |
|---|---|
| Bug ID | bug-docs-move-wikilink-ambiguous-record-twin |
| Компонент | engine |
| Обнаружено | 2026-12-07 — перенос `notes/agent-contract.md` → `references/agent-contract.md` (план agent-friendly-product-spec, редакция 5) |
| Окружение | todoc 0.1.0, Python 3.11.2, Linux (песочница Arena) |

## Сводка

`docs move` отказывает с `move.wikilink_ambiguous`, если на переносимый документ ведут
вики-ссылки по имени (`[[agent-contract]]`), а в датасете есть запись-двойник
`records/documents/agent-contract.json` с тем же именем файла. `validate --all` при этом
даёт 0 диагностик: валидатор считает ту же ссылку однозначной.

## Шаги воспроизведения

1. В демо (до переноса): `projects/todoc/notes/agent-contract.md`, запись
   `projects/todoc/records/documents/agent-contract.json`, и 13 документов с
   `related: ["[[agent-contract]]", …]`.
2. `TODOC_PROJECT=todoc todoc docs move --root demo --from projects/todoc/notes/agent-contract.md --to projects/todoc/references/agent-contract.md`
   → `ok: false`, `move.wikilink_ambiguous`, «Ambiguous wikilink.», без `path`.
3. `todoc validate --root demo --all` → `ok: true`, 0 диагностик.

## Ожидаемое поведение

`docs move` разрешает вики-ссылку так же, как валидатор: markdown-документ важнее
одноимённой JSON-записи (или записи-двойники `records/documents/*.json` не считаются
кандидатами для вики-ссылки без расширения). Перенос проходит; ссылки по имени
не меняются, потому что имя файла не меняется.

## Фактическое поведение

`move_rewrite.rewrite_links` берёт кандидатов `_wikilink_candidates(link.target, old_index)`
по всем путям, включая `.json`, и требует ровно одного кандидата:
`['projects/todoc/notes/agent-contract.md', 'projects/todoc/records/documents/agent-contract.json']`
→ `len(candidates) != 1` → отказ. Диагностика не называет ни файл со ссылкой, ни саму ссылку.

## Доказательства

```
$ TODOC_PROJECT=todoc tools/todoc docs move --root demo --from projects/todoc/notes/agent-contract.md --to projects/todoc/references/agent-contract.md
ok=false diagnostics=[{"code": "move.wikilink_ambiguous", "message": "Ambiguous wikilink.", "path": "", "location": {}}]
candidates old=['projects/todoc/notes/agent-contract.md', 'projects/todoc/records/documents/agent-contract.json']
           new=['projects/todoc/records/documents/agent-contract.json', 'projects/todoc/references/agent-contract.md']
```

Те же переносы `token-economy.md` и `how-to-read-this-demo.md` (у них тоже есть записи-двойники,
но нет вики-ссылок по имени) прошли без замечаний.

## Воздействие

- Перенос невозможен штатной командой: пришлось `git mv` + переписать 24 относительные ссылки
  в 20 файлах скриптом на тех же примитивах (`editable_link_spans`, `resolve_link_target`) и
  `sync --apply`. Без `next_actions` и без пути в диагностике причину пришлось искать отладкой.
- `agent_impact: friction`, ~3000 лишних токенов на эпизод.

## Предложение по исправлению

1. В `rewrite_links` использовать то же правило разрешения, что `validator` (предпочтение
   `.md`/документа перед записью), либо исключить из кандидатов пути вне типа документа ссылки.
2. В диагностике отдавать `path` файла со ссылкой и `evidence` с самой ссылкой и кандидатами.
3. Тест: перенос документа с записью-двойником и вики-ссылкой по имени проходит, ссылка не меняется.

## Повторное воспроизведение

- 2026-12-08 — волна 2, задача 5: `docs move --from projects/todoc/plan/constitution.md --to projects/todoc/constitution/constitution.md` → `move.wikilink_ambiguous` (двойник `records/documents/constitution.json`); обход — `git mv`, 61 файл со ссылками переписан скриптом, `source_path` двойника поправлен. Переносы `implementation-plan.md` и `15-benchmark.md` с двойниками прошли штатно.

## Заметки

- 2026-12-08 — закрыт автоматически: проба `tools/bug_acceptance.py` (bug-docs-move-wikilink-ambiguous-record-twin) → `fixed` (docs move preview exit=0 codes=[]); перенесён в `bugs/archive/` (`--close-fixed --apply`).
- 2026-12-08 — исправлено в репетиции флоу `team-task` ([план](../../plan/wikilink-record-twin/wikilink-record-twin.md), коммит `722721c`): `prefer_markdown` (`src/todoc/application/validator.py`) — короткая вики-ссылка без расширения с одним Markdown-кандидатом ведёт на документ, а не на запись-двойник; `rewrite_links` применяет правило до и после переноса, отказ `move.wikilink_ambiguous` называет файл, ссылку и кандидатов. Перенос `agent-contract.md` в демо упирается в отдельный [bug-link-line-drift-after-multiline-code-span](bug-link-line-drift-after-multiline-code-span.md).
