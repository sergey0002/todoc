---
id: "doc:projects/todoc/bugs/archive/bug-duplicate-front-matter-key-silent.md"
title: "повторный ключ front matter молча перекрывается — validate не предупреждает, первое значение теряется"
doc_type: bug_report
lang: ru
created: 2026-11-30
updated: 2026-12-09
legacy_id: "BUG-084"
status: fixed
severity: "minor"
agent_impact: ["friction"]
component: "engine"
found: "2026-11-30"
tags: ["bugs", "bug-report", "front-matter", "validate", "tags"]
related: ["[[bug-yaml-lite-quote-escape]]", "[[projects/todoc/archive/plan/overview-tags-reanchor]]"]
---

# повторный ключ front matter молча перекрывается — validate не предупреждает, первое значение теряется

| Поле | Значение |
|---|---|
| Bug ID | bug-duplicate-front-matter-key-silent |
| Компонент | engine (`adapters/formats/markdown.py`, `_parse_front_matter`) + validate |
| Обнаружено | 2026-11-30 — проверка риска R4 при Задаче 5 сводного плана ([overview-tags-reanchor](../../archive/plan/overview-tags-reanchor.md)) |
| Окружение | todoc 0.1.0, Python 3.11, Linux; датасет `demo` |

## Сводка

Если ключ front matter встречается дважды, YAML-lite парсер берёт последнее
значение («last wins»), а первое пропадает без диагностики: `validate --all`
проходит с 0 ошибок и 0 предупреждений. В демо так потерялись теги у двух
баг-репортов и устаревший `derived_from` у одного плана; каталог `tags list`
([[bug-no-tag-listing-or-record-filter]]) показывает только второе значение.

## Шаги воспроизведения

1. Документ с двумя строками `tags:` во front matter, например
   `tags: [a, b]` и ниже `tags: [c]`.
2. `tools/todoc validate --root demo --all` → `ok: true`, диагностик по файлу нет.
3. `tools/todoc docs read --root demo --id doc:<путь>` → `tags: ["c"]`; тегов
   `a`, `b` нет ни в выдаче, ни в `tags list`.

## Ожидаемое поведение

Повтор ключа — ошибка автора: строгий YAML-парсер его отклоняет. Парсер уже
собирает предупреждения о значениях, которые YAML не примет (`_yaml_unsafe`,
см. [bug-yaml-lite-quote-escape](bug-yaml-lite-quote-escape.md)),
так что ожидается предупреждение `validate` со строкой повторного ключа и
подсказкой «оставьте одну строку».

## Фактическое поведение

`_parse_front_matter` записывает `fm[key] = …` на каждой строке; docstring
прямо говорит «Duplicate keys: last wins», предупреждение не создаётся.

## Доказательства

- На 2026-11-30 в демо три файла с повтором ключа (скан строк front matter):
  `bugs/bug-docs-read-headings-bypass-budget.md` (`tags`),
  `bugs/bug-no-plans-ideas-implementation-overview.md` (`tags`),
  `plan/interop-exports-dmn-asl-rasa.md` (`derived_from`, два разных хэша).
- `docs read` по [[bug-no-plans-ideas-implementation-overview]] отдавал `tags` из второй строки; тег `plans` первой
  строки в каталоге не учитывался.
- `validate --root demo --all` → 0 ошибок при этих файлах.

Данные исправлены в той же сессии: первая (перекрытая) строка удалена, итоговые
значения не изменились.

## Воздействие

Молчаливая потеря метаданных: теги, связи и `derived_from` расходятся с тем,
что автор видит в файле. Агент правит первую строку, а индекс читает вторую —
лишние вызовы и неверные выводы о каталоге тегов. `agent_impact: friction`.

## Предложение по исправлению

В `_parse_front_matter` при повторном ключе добавлять предупреждение в
`warnings` («ключ X повторяется в строке N, действует последнее значение —
оставьте одну строку»); `validate` уже выводит эти предупреждения. Тест:
файл с двумя `tags:` → одно предупреждение со строкой второго ключа. Писатель
`rewrite_markdown_attributes` при правке ключа уже оставляет одну строку.

## Заметки

- 2026-11-30, исправление: `_parse_front_matter` при повторном ключе добавляет
  предупреждение с кодом `markdown.front_matter.duplicate_key` (строка повтора,
  ссылка на строку первого вхождения); `validate` выводит его как `warning`.
  Предупреждения парсера теперь несут код (`(строка, текст, код)`), версии
  `PARSER_VERSION` и `DOC_PAYLOAD_VERSION` подняты — старый кэш разбора
  отбрасывается. Подсказка `ru.json`, строка в `docs/state/06`. Тесты:
  `tests/unit/test_formats_hardened.py` (парсер и валидатор). Проба
  `tools/bug_acceptance.py --only bug-duplicate-front-matter-key-silent` → `fixed`. На демо повторов нет.
- 2026-11-30, закрытие по решению пользователя: статус `fixed`.
