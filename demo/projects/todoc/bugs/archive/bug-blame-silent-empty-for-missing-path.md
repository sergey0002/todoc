---
id: "doc:projects/todoc/bugs/archive/bug-blame-silent-empty-for-missing-path.md"
title: "blame молча отдаёт пустой результат для несуществующего пути или секции"
doc_type: bug_report
lang: ru
created: 2026-12-06
updated: 2026-12-10
status: fixed
severity: minor
agent_impact: friction
tags: [bugs, bug-report, history, blame, diagnostics]
legacy_id: "BUG-109"
---

# blame молча отдаёт пустой результат для несуществующего пути или секции

| Поле | Значение |
|---|---|
| Bug ID | bug-blame-silent-empty-for-missing-path |
| Компонент | cli |
| Обнаружено | 2026-12-06 — полный аудит CLI 130 команд, проверка атрибутов `blame` |
| Окружение | todoc 0.1.0, Python 3.11.2, Linux (песочница Arena) |

## Сводка

`todoc blame` для несуществующего файла, несуществующей секции или пути,
по которому нет событий истории, возвращает одинаковый успешный пустой ответ
(`items: []`, `complete: true`, `diagnostics: []`) — невозможно отличить
«истории нет» от «опечатка в пути/секции».

## Шаги воспроизведения

1. `todoc blame --root demo --path net-takogo-fayla.md` → `items: []`, `diagnostics: []`, exit 0.
2. `todoc blame --root demo --path references/agent-contract.md --section "Нет такой секции"` → `items: []`, `diagnostics: []`, exit 0.
3. Для контраста `todoc docs read --root demo --id doc:doc-home --section "Нет такой"` → диагностика `docs.section_not_found`.

## Ожидаемое поведение

Путь, которого нет в датасете, — диагностика уровня warning/error
(например, `history.path_not_found`); секция, которой нет в файле, —
`history.section_not_found` (паритет с `docs read --section`, где код
`docs.section_not_found` уже реализован). Пустая история по существующему
пути — легитимный пустой ответ без диагностики.

## Фактическое поведение

Во всех трёх случаях — один и тот же пустой успех; агент тратит вызовы,
чтобы понять, в пути, секции или в отсутствии истории дело. В коде
отсутствие секции обрабатывается сознательно (`application/history.py`,
`blame`: «Раздела в файле нет: отдавать всю историю файла нельзя»), но
молчаливо; существование самого файла не проверяется вообще.

## Доказательства

```
$ tools/todoc blame --root demo --path net-takogo-fayla.md | python3 -c "import json,sys; d=json.load(sys.stdin); print(d['ok'], d['data']['result']['items'], d['diagnostics'])"
True [] []
$ tools/todoc blame --root demo --path references/agent-contract.md --section "Нет такой секции" | python3 -c "import json,sys; d=json.load(sys.stdin); print(d['ok'], len(d['data']['result']['items']), d['diagnostics'])"
True 0 []
```

Код: `src/todoc/application/history.py:417-436` — `blame()`:
`bounds = _section_bounds(...) if section else None`; при `bounds is None`
возвращается пустой список без диагностики; существование `root/rel_path`
не проверяется. Комментарий в коде подтверждает намерение для секции, но
молчаливость — недочёт эксплуатации.

## Воздействие

Агент: при опечатке в `--path`/`--section` получает «истории нет» и делает
ложный вывод о файле; распознавание требует повторных вызовов (перечитать
файл через `docs read`, сравнить заголовки). В этом аудите на установку
причины ушло 3 вызова вместо 1. Обход: всегда перепроверять путь отдельным
чтением — лишний токенный расход на каждый blame-вызов с фильтром.

## Предложение по исправлению

В `blame()` (или в CLI-обёртке `blame_cmd`, `src/todoc/cli.py:1362-1382`):
если `section` задана и `_section_bounds` вернул None — warning
`history.section_not_found` в `diagnostics` (ответ остаётся `ok: true`,
список пустым); если `root/rel_path` не существует — warning
`history.path_not_found`. Контрактный тест на оба кода.

## Заметки

Родственный класс дефекта: [[bug-unknown-search-filter-silent-empty]] (неизвестный фильтр поиска молча давал
пустоту), [[bug-section-ignores-budget]] (честные `section_total_lines`/`truncated` у
`docs read --section`). Связь с [[bug-incomplete-command-call-returns-descriptor]]: обе находки — «успешный» ответ на
несостоявшийся запрос.

**Дополнение 2026-12-06 (тот же класс, аудит CLI):** `log --path` молча
отдаёт пустой результат для пути не в форме журнала: `--path demo/HOME.md`
(cwd-стиль) → `items: []`, `diagnostics: []`, exit 0, при том что
`--path HOME.md` (root-relative) на том же журнале даёт 3 события. Пути
журнала — root-relative, но команда не проверяет ни существование файла, ни
форму пути. Агент, читающий команды из документации с cwd-путями, делает
ложный вывод «событий нет».
- 2026-12-10 — закрыт автоматически: проба `tools/bug_acceptance.py` (bug-blame-silent-empty-for-missing-path) → `fixed` (blame missing=['history.path_not_found'] section=['history.section_not_found'] log cwd-path=['history.path_not_found'] blame HOME=4 events []); перенесён в `bugs/archive/` (`--close-fixed --apply`).

**Исправлено 2026-12-10:** `blame` и `log --path` при пустом ответе отдают warning
`history.path_not_found` (пути нет ни в датасете, ни в журнале; подсказка называет путь от
DATA_ROOT, если путь без первого сегмента существует) или `history.section_not_found`
(раздела нет в текущем файле); ответ остаётся `ok: true`. Удалённый файл с событиями в журнале
по-прежнему отдаёт историю без предупреждения. Код — `scope_diagnostics` в
`application/history.py`; требование `req-005` спеки истории; проба в `tools/bug_acceptance.py`.
