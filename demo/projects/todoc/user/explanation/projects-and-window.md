---
id: doc:projects/todoc/user/explanation/projects-and-window.md
title: "Проекты и окно чтения"
doc_type: explanation
status: active
lang: ru
created: 2026-12-07
updated: 2026-12-09
diataxis: explanation
audience: ["user", "agent", "developer"]
tags: ["explanation", "docs", "user-docs", "projects", "scope"]
---

# Проекты и окно чтения

Зачем один датасет делится на проекты и почему команда «не видит» часть файлов. Как
работать с окном — в [how-to](../howto/projects-and-window.md); отказы — в
[troubleshooting](../troubleshooting/projects-window.md).

## Две раскладки

- **Плоская** (`legacy_flat`): документы лежат прямо в DATA_ROOT, окна нет — всё видно
  всем командам.
- **Проектная** (`projects`): появляется, как только есть папка `projects/`. Каждый файл
  принадлежит проекту `projects/<slug>/`; файл вне `projects/` — ошибка
  `layout.outside_projects`.

Плоский датасет переводится одной транзакцией `project migrate-flat --into <slug>
[--extract-core]` с предпросмотром и откатом. Первый `project init` в плоском датасете
тоже переключает раскладку, поэтому требует явного согласия (`--allow-layout-switch`).

## core и прикладные проекты

`core` — разделяемый проект: харнес агентов (`harness/`), гайды, глоссарий, конституция.
Он подключается к окну неявно и **только для чтения**: случайная запись в общие данные
из прикладного проекта невозможна, менять `core` можно лишь явным `--project core`.
Прикладные проекты (`todoc`, `shop-demo`, `skill-manager` в демо) держат свои документы,
записи, баги, планы и свой `HOME.md`. Id записей проекта получают префикс проекта
(`cli_command:todoc-…`), чтобы проекты не конфликтовали.

## Окно

Окно — набор проектов, которые видит команда: `core` плюс проект-фокус. Источники, по
убыванию силы:

1. флаги вызова: `--project <slug>`, `--projects 'a|b'`, `--all-projects`, `--no-core`;
2. переменные `TODOC_PROJECT` / `TODOC_PROJECTS`;
3. стейт сессии: `todoc project use <slug> --apply`.

Чтение работает во всём окне; запись — только в проект-фокус. `--all-projects` — окно
для чтения всего датасета, записи в нём запрещены (`project.all_projects_readonly`).

## Почему так

- **Ограниченный контекст** (P7): агент, работающий над одним проектом, не получает в
  поиске тысячи документов соседних проектов.
- **Безопасность записи**: фокус явный, `core` защищён, ошибка проекта видна кодом
  (`project.out_of_scope`, `project.not_selected`), а не тихой записью не туда.
- **Один датасет — одна история и один индекс**: связи между проектами возможны, а
  ссылки и `derived_from` проверяются по всему датасету.

Известное ограничение: не у всех команд чтения есть флаги окна (`tags list`,
`docs links`, `docs suggest` и др.) — они работают по всему датасету или сужаются через
`--within` ([[bug-scope-flags-inconsistent]]).

## Связанные тексты

- [Модель типов](type-model.md)
- [DATA_ROOT и «файлы — истина»](files-are-truth.md)
