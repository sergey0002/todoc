---
id: doc:projects/todoc/bugs/archive/bug-docs-new-integer-attribute-rejected.md
title: "docs new --attributes-file отклоняет число tokens_extra_est, которое просит шаблон bug_report, и не называет поле"
doc_type: bug_report
lang: ru
created: 2026-12-06
updated: 2026-12-09
legacy_id: "BUG-098"
status: fixed
severity: "minor"
agent_impact: ["friction"]
component: "engine"
found: "2026-12-06"
tags: ["bugs", "bug-report", "docs-new", "front-matter", "schema"]
---

# docs new --attributes-file отклоняет число tokens_extra_est, которое просит шаблон bug_report, и не называет поле

| Поле | Значение |
|---|---|
| Bug ID | bug-docs-new-integer-attribute-rejected |
| Компонент | engine: `docs new --attributes-file` (`application/write.py`), схема `bug_report` |
| Обнаружено | 2026-12-06 — заведение [[bug-move-preview-ignores-write-scope]] |
| Окружение | todoc 0.1.0, Python 3.11.2, Linux; демо в раскладке projects; ветка `arena/cb2cea85-todoc` |

## Сводка

Шаблон и prompt `bug_report` предлагают поле `tokens_extra_est` (число; оно есть у 52 отчётов).
Но ни одна схема метаданных его не объявляет, поэтому YAML-lite читает `6000` как строку.
`docs new --attributes-file` с `{"tokens_extra_est": 6000}` сверяет круг «записать → прочитать»,
получает `"6000"` вместо `6000` и отказывает `metadata.invalid_patch` с сообщением
«Some attributes cannot be represented in Markdown.» — без имени поля и без подсказки
(передать строкой или объявить тип).

## Шаги воспроизведения

1. `echo '{"tokens_extra_est":6000}' > a.json`
2. `todoc docs new --root demo --project todoc --doc-type bug_report --title x --path bugs/x.md --attributes-file a.json`

## Ожидаемое поведение

Поле, которое предлагает шаблон, объявлено в схеме типа (`integer`) и проходит; при отказе
сообщение называет поле и причину.

## Фактическое поведение

`metadata.invalid_patch` без поля; весь вызов отклонён.

## Доказательства

- `src/todoc/application/write.py:189` — сверка нормализованного круга.
- `src/todoc/typing_system/document_metadata.py:59` — число распознаётся только при `type: integer|number` в схеме.
- `grep tokens_extra_est demo/.todoc` — только `template.md` и `prompts/create.md`.

## Воздействие

Повторный вызов без поля и ручная правка front matter. `agent_impact: friction`.

## Предложение по исправлению

Объявить `tokens_extra_est` (`integer`, `minimum: 0`) в схеме `bug_report` через `types`;
в `metadata.invalid_patch` перечислять ключи, не пережившие круг.

## Заметки

- 2026-12-06 — найден; обход: поле дописано в front matter вручную + `sync --apply`.
- 2026-12-06 — исправлено в `464f469` (ветка `arena/cb2cea85-todoc`), проба `tools/bug_acceptance.py` — `fixed`; статус `open` до приёмки владельцем.
- 2026-12-07 — закрыт автоматически: проба `tools/bug_acceptance.py` (bug-docs-new-integer-attribute-rejected) → `fixed` (docs new preview tokens_extra_est=6000 exit=0 codes=[]); перенесён в `bugs/archive/` (`--close-fixed --apply`).
