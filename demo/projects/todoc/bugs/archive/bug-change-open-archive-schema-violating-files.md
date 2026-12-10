---
id: "doc:projects/todoc/bugs/archive/bug-change-open-archive-schema-violating-files.md"
title: "change open/archive материализует proposal.md и tasks.md с front matter, нарушающим схему документа"
doc_type: bug_report
lang: ru
created: 2026-12-06
updated: 2026-12-09
status: fixed
severity: major
agent_impact: friction
tags: [bugs, bug-report, change, front-matter, schema]
legacy_id: "BUG-113"
---

# change open/archive материализует proposal.md и tasks.md с front matter, нарушающим схему документа

| Поле | Значение |
|---|---|
| Bug ID | bug-change-open-archive-schema-violating-files |
| Компонент | engine |
| Обнаружено | 2026-12-06 — полный аудит CLI, жизненный цикл `change` на копии датасета |
| Окружение | todoc 0.1.0, Python 3.11.2, Linux (песочница Arena) |

## Сводка

`todoc change open --apply` создаёт `changes/<slug>/proposal.md` и
`tasks.md` с front matter только из `title` и `doc_type: note`; обязательные
поля схемы документа (`id`, `lang`, `created`, `updated`) отсутствуют, поэтому
после `change archive` датасет несёт 8 диагностик
`document.schema_violation` (error), которые блокируют `docs move`
(`move.baseline_invalid`).

## Шаги воспроизведения

1. На копии датасета: `todoc change open --root R --title "Т" --artifact references/agent-contract.md --apply` → созданы proposal.md, tasks.md.
2. `todoc change archive --root R change:<slug> --apply` → архив `changes/archive/2026-12-06-<slug>/`.
3. `todoc validate --root R --all` → 8 диагностик `document.schema_violation` ('created'/'id'/'lang'/'updated' is a required property) на оба файла.
4. `todoc docs move --root R --from … --to …` → exit 3 `move.baseline_invalid`, «Fix dataset errors before moving.»

## Ожидаемое поведение

Любой файл, материализуемый командами движка, обязан проходить валидацию
сразу (`validate --all` = 0 диагностик — железный гейт AGENTS.md);
[[bug-change-open-note-unknown]] («change open создаёт файлы с doc_type note») помечен fixed —
правило резолвится, но схема по-прежнему нарушается.

## Фактическое поведение

proposal.md записан с front matter:

```
---
title: "Аудит CLI: дельта с записью"
doc_type: note
---
```

— без `id`, `lang`, `created`, `updated`. `validate` даёт по 4 error-диагностики
на каждый из двух файлов.

## Доказательства

```
$ tools/todoc validate --root /tmp/todoc-audit/demo-copy --all | …
changes/archive/2026-12-06-audit-cli-delta-s-zapisyu/proposal.md → document.schema_violation | 'created' is a required property
changes/archive/2026-12-06-audit-cli-delta-s-zapisyu/proposal.md → document.schema_violation | 'id' is a required property
… (lang, updated) — и те же 4 на tasks.md
$ tools/todoc docs move --root … --from notes/audit-move-target.md --to …
exit=3, move.baseline_invalid: Fix dataset errors before moving.
```

Место записи шаблонов: пакет `changes` (`src/todoc/application/changes.py`,
шаблоны proposal/tasks) — файлы создаются без заполнения обязательных полей
метаданных (ср. с `docs new`, которое шаблон заполняет полностью).

## Воздействие

Датасет после штатного жизненного цикла `change` перестаёт быть валидным:
ломаются гейт `validate --all`, `docs move` (baseline_invalid), портфельные
проверки. Агент тратит вызовы на поиск «кто испортил датасет» (в аудите —
3 вызова: move → validate → разбор диагностик). Обход: вручную дописать
front matter + `sync`.

## Предложение по исправлению

Шаблоны proposal.md/tasks.md в `changes.py` заполнять как шаблоны
`docs new`: id (или путь-резолв), lang, created/updated. После `change open
--apply` и `change archive --apply` гонять внутреннюю валидацию затронутых
файлов. Контрактный тест: open → archive → `validate --all` = 0 диагностик.

## Заметки

Связь: [[bug-change-open-note-unknown]] (тот же файл-поток, fixed частично — тип резолвится, схема
нет), [[bug-change-apply-target-outside-root]], [[bug-change-id-grammar]]. Найдено через каскад: docs move → baseline_invalid →
validate → schema_violation; до валидации `change archive` отчитался
успехом (ok: true).

**Заметка 2026-12-07 (пере-расследование «ширины» bug-change-open-archive-schema-violating-files):** каскад
воспроизводится end-to-end на свежей копии датасета (без каскадной истории):
`change open --apply` → `change archive --apply` → `validate --all` даёт
8 диагностик `document.schema_violation` ('created'/'id'/'lang'/'updated' is a
required property) на proposal.md и tasks.md в
`changes/archive/2026-12-07-<slug>/`, после чего `docs move --preview` →
exit 3 `move.baseline_invalid` («Fix dataset errors before moving.»).
Корень отказа move — честная проверка `move.py:136` (`plan_move`): при любых
error-диагностиках индекса move отказывается. На чистом датасете (валидация 0)
`docs move --preview` работает (ok: true) — отдельного дефекта move нет,
«широта» bug-change-open-archive-schema-violating-files в том, что каждый `change archive` создаёт невалидные файлы
и тем самым блокирует move (и любой другой мутатор с CAS-базелином) до ручной
починки front matter.
- 2026-12-07 — закрыт автоматически: проба `tools/bug_acceptance.py` (bug-change-open-archive-schema-violating-files) → `fixed` (doc_types=['change_proposal', 'change_tasks'] validate exit=0 diagnostics=[]); перенесён в `bugs/archive/` (`--close-fixed --apply`).
