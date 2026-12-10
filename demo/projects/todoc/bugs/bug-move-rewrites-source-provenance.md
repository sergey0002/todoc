---
id: doc:projects/todoc/bugs/bug-move-rewrites-source-provenance.md
title: "migrate-flat и docs move переписывают поле source: (путь в репозитории) как ссылку датасета"
doc_type: bug_report
lang: ru
created: 2026-12-06
updated: 2026-12-09
legacy_id: "BUG-093"
status: "open"
severity: "minor"
agent_impact: ["friction"]
component: "engine"
found: "2026-12-06"
tags: ["bugs", "bug-report", "move", "migrate", "front-matter"]
---

# migrate-flat и docs move переписывают поле source: (путь в репозитории) как ссылку датасета

| Поле | Значение |
|---|---|
| Bug ID | bug-move-rewrites-source-provenance |
| Компонент | engine: `project migrate-flat`, `docs move` (переписывание ссылок) |
| Обнаружено | 2026-12-06 — перенос демо в projects (волна 0 плана code-documentation-sdd) |
| Окружение | todoc 0.1.0, Python 3.11.2, Linux; демо в раскладке projects (5 проектов, ~560 документов); ветка `arena/cb2cea85-todoc` |

## Сводка

Поле `source:` у копий (`copied: true`) хранит путь **в репозитории** (`references/workflow.md`,
`docs/state/01-overview.md`) — откуда скопирован документ. `migrate-flat` и `docs move` считают
его ссылкой датасета, если строка случайно совпадает с путём документа датасета, и переписывают:
`source: references/workflow.md` → `source: "projects/todoc/references/workflow.md"`, а после
`docs move` — `source: "projects/core/harness/skill/references/workflow.md"`. Происхождение
копии теряется молча.

## Шаги воспроизведения

1. Флэт-датасет с `references/x.md` (fm `source: references/x.md`, `copied: true`).
2. `todoc project migrate-flat --into p --apply --if-hash <h>`.
3. `grep ^source projects/p/references/x.md`.

## Ожидаемое поведение

Поля происхождения (`source`, вероятно и `source_url`) не переписываются: это не ссылки на
документы датасета. Либо явный список полей-ссылок в схеме метаданных.

## Фактическое поведение

9 копий `references/*.md` демо получили переписанный `source:` (сверка старых и новых
значений по `git show 54fedac:demo/...`); у остальных копий (`docs/...`) путь не совпал с
документом датасета и уцелел.

## Доказательства

- Сверка 2026-12-06: 9 расхождений `source:` из ~40 копий, все — `references/*.md`.
- После `docs move` в core: `source: "projects/core/harness/skill/references/workflow.md"`.

## Воздействие

Тихая порча метаданных; инструменты, которые сверяют копию с источником по `source:`,
перестают находить источник. Пришлось вернуть 9 значений руками. `agent_impact: friction`.

## Предложение по исправлению

Переписывать только ссылки тела и поля, объявленные как ссылки (`derived_from`, `related`,
relations); `source`/`copied` исключить. Тест на флэт-датасете с совпадающим `source:`.

## Заметки

- 2026-12-06 — найден при переносе; значения восстановлены вручную, `sync --apply`.
- 2026-12-07 — добавлена проба `probe_bug_093` в `tools/bug_acceptance.py` (временный датасет): статус `open` — move apply → `source: "b/x.md"`.
