---
id: "doc:projects/todoc/bugs/archive/bug-template-h1-placeholder.md"
title: "шаблон bug_report оставляет заголовок H1 с буквальными плейсхолдерами вместо title"
doc_type: bug_report
lang: ru
created: 2026-12-06
updated: 2026-12-09
legacy_id: "BUG-089"
status: fixed
severity: "minor"
agent_impact: ["friction"]
component: "demo"
found: "2026-12-06"
tags: ["bugs", "bug-report", "template", "docs-new"]
---

# шаблон bug_report оставляет заголовок H1 с буквальными плейсхолдерами вместо title

| Поле | Значение |
|---|---|
| Bug ID | bug-template-h1-placeholder |
| Компонент | demo (`demo/.todoc/doc_types/bug_report/template.md:1`) |
| Обнаружено | 2026-12-06 — создание [[bug-migrate-flat-term-schema-glossary-path]], [[bug-project-init-flat-layout-hides-corpus]] через `docs new` |
| Окружение | todoc 0.1.0, Python 3.11.2, Linux; чекаут `arena/cb2cea85-todoc` |

## Сводка

Шаблон `bug_report` начинается с `# BUG-{номер}: {короткая суть в одной строке}`.
Это не плейсхолдеры движка (`TEMPLATE_PLACEHOLDERS`: `title`, `slug`, `date`,
`type_id`, `id`, `format`), поэтому `docs new --title "bug-migrate-flat-term-schema-glossary-path: …"` создаёт документ,
у которого H1 остаётся буквальным текстом шаблона, а не заголовком из `--title`.
Остальные 32 шаблона демо используют `# {title}`.

## Шаги воспроизведения

1. `cp -r demo /tmp/b && tools/todoc docs new --root /tmp/b --doc-type bug_report --title "BUG-999: проба" --path bugs/bug-999-probe.md --apply`
2. `sed -n '/^# /p' /tmp/b/bugs/bug-999-probe.md | head -1`

## Ожидаемое поведение

`# BUG-999: проба` — заголовок из `--title`.

## Фактическое поведение

`# BUG-{номер}: {короткая суть в одной строке}`.

## Доказательства

- `demo/.todoc/doc_types/bug_report/template.md:1`.
- `src/todoc/typing_system/descriptors.py:189` — `TEMPLATE_PLACEHOLDERS`.
- Скан первых H1 всех `demo/.todoc/doc_types/*/template.md`: 32 содержат `{title}`,
  только `bug_report` — нет.

## Воздействие

Каждый новый баг-репорт требует ручной правки H1; слабая модель оставляет мусорный
заголовок. `agent_impact: friction`.

## Предложение по исправлению

- H1 шаблона → `# {title}` (заголовок уже содержит `BUG-NNN: суть` по конвенции).
- Тест: первый H1 каждого шаблона `doc_type` демо содержит `{title}`.

## Заметки

- 2026-12-06 — заведён задним числом (правило 3): при создании [[bug-migrate-flat-term-schema-glossary-path]], [[bug-project-init-flat-layout-hides-corpus]] H1 был
  переписан вручную без репорта.
- 2026-12-06, исправление: H1 шаблона `bug_report` — `# {title}`. Тест `tests/unit/test_agent_entry_consistency.py::test_every_demo_doc_template_heading_uses_title` держит это для всех шаблонов демо. Подтверждено на [[bug-demo-skill-copy-drift]]: заголовок подставился из `--title`. Проверка: полный `pytest` 3118 passed, покрытие 100%; `validate --all` 0; linkcheck 0 broken; проба `tools/bug_acceptance.py --only 089` → `fixed` (на HEAD `1a2d5bc` → `open`). Не закоммичено (ветка `arena/cb2cea85-todoc`). Статус остаётся `open` до решения пользователя о закрытии.
- 2026-12-06 — исправление в коммите `54fedac`; после переноса демо в `projects/` проба `tools/bug_acceptance.py` → `fixed`, полный pytest 3125 passed, покрытие 100%. Статус `open` до подтверждения закрытия пользователем.
- 2026-12-07 — закрыт автоматически: проба `tools/bug_acceptance.py` (bug-template-h1-placeholder) → `fixed` (bug_report template H1='# {title}'); перенесён в `bugs/archive/` (`--close-fixed --apply`).
