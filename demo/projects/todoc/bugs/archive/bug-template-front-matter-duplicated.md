---
id: "doc:projects/todoc/bugs/archive/bug-template-front-matter-duplicated.md"
title: "docs new из шаблона agent_skill даёт второй front matter в теле — name и description скила теряются"
doc_type: bug_report
lang: ru
created: 2026-12-02
updated: 2026-12-09
legacy_id: "BUG-085"
status: fixed
severity: "minor"
agent_impact: ["friction"]
component: "engine"
found: "2026-12-02"
tags: ["bugs", "bug-report", "docs-new", "template", "front-matter", "skills"]
related: ["[[bug-duplicate-front-matter-key-silent]]", "[[projects/todoc/archive/plan/bmad-wave-planning-skills]]"]
---

# docs new из шаблона agent_skill даёт второй front matter в теле — name и description скила теряются

| Поле | Значение |
|---|---|
| Bug ID | bug-template-front-matter-duplicated |
| Компонент | engine (`application/write.py`, `create_document_plan`) + шаблон `demo/.todoc/doc_types/agent_skill/template.md` |
| Обнаружено | 2026-12-02 — создание скила `bmad-forge-idea` по Задаче 4 плана [bmad-wave-planning-skills](../../archive/plan/bmad-wave-planning-skills.md) |
| Окружение | todoc 0.1.0, Python 3.11, Linux; копия датасета `demo` |

## Сводка

Шаблон типа `agent_skill` начинался со своего блока `---` (`name`,
`description`). Движок пишет front matter сам (план doc-tags, З3) и ставит его
перед отрендеренным шаблоном, поэтому блок шаблона оказывался вторым — уже в
теле документа. Индекс его не читает, а подстановка `{name}` не входит в список
плейсхолдеров и оставалась буквально. Агент получал скил с мусором в теле и
должен был вычищать его вручную.

## Шаги воспроизведения

1. Скопировать демо во временный каталог: `cp -r demo /tmp/sk`.
2. `tools/todoc docs new --root /tmp/sk --doc-type agent_skill --title "Скил" --path skills/process/x/SKILL.md --attributes-file a.json --apply`,
   где `a.json` — `{"name": "x", "description": "Use when …"}`.
3. Открыть `/tmp/sk/skills/process/x/SKILL.md`.

## Ожидаемое поведение

Один front matter от движка; поля скила — из `--attributes-file`. Шаблон,
начинающийся со своего блока `---`, отклоняется до записи с понятной
подсказкой, как и шаблон, ломающий структуру типа (`types.template_invalid`).

## Фактическое поведение

После front matter движка в теле стоял второй блок: `name: {name}` и
`description: "Что делает скил …"`. `docs new` и `validate` молчали.

## Доказательства

- Вывод шага 3 (до исправления): строки 13–16 файла — `---`, `name: {name}`,
  `description: "Что делает скил + когда использовать …"`, `---`.
- `TEMPLATE_PLACEHOLDERS` в `typing_system/descriptors.py` — `title`, `slug`,
  `date`, `type_id`, `id`, `format`; `name` среди них нет.
- Других шаблонов с блоком `---` в демо нет (скан `demo/.todoc/doc_types/*/template.*`).

## Воздействие

Каждый новый скил требовал ручной чистки тела; слабая модель могла принять
второй блок за настоящие метаданные и править его, а индекс видел бы старые
значения. `agent_impact: friction`.

## Предложение по исправлению

- `create_document_plan`: если отрендеренный шаблон начинается с `---`,
  отклонять с `types.template_invalid` и подсказкой «уберите блок из шаблона,
  поля передайте через `--attributes-file`».
- Убрать блок из шаблона `agent_skill`, оставить комментарий про
  `--attributes-file`.
- Тесты: CLI-тест на отказ и проверка, что шаблоны демо без front matter;
  проба `tools/bug_acceptance.py --only bug-template-front-matter-duplicated`.

## Заметки

- 2026-12-02, исправление внесено в той же сессии: проверка в
  `create_document_plan`, шаблон `agent_skill` очищен, тесты в
  `tests/cli/test_type_assets_cli.py`, проба bug-template-front-matter-duplicated в `tools/bug_acceptance.py`.
  Статус остаётся `open` до решения пользователя о закрытии.
- 2026-12-02, закрытие по решению пользователя («закрой»): статус `fixed`;
  проба `tools/bug_acceptance.py --only bug-template-front-matter-duplicated` → `fixed`.
