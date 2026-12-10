---
id: doc:projects/todoc/bugs/archive/bug-show-diff-wrong-version-for-sync-revisions.md
title: "show/diff возвращают чужую версию для ревизий sync"
doc_type: bug_report
lang: ru
created: 2026-12-07
updated: 2026-12-09
legacy_id: "BUG-104"
status: fixed
severity: "major"
agent_impact: ["friction"]
component: "engine"
found: "2026-12-07"
tags: ["bugs", "bug-report", "history", "show", "diff", "revert"]
---

# show/diff возвращают чужую версию для ревизий sync

| Поле | Значение |
|---|---|
| Bug ID | bug-show-diff-wrong-version-for-sync-revisions |
| Компонент | engine: журнал изменений (`application/history.py::content_at`) |
| Обнаружено | 2026-12-07 — волна 5 плана code-documentation-sdd, проверка how-to по истории в учебном датасете |
| Окружение | todoc 0.1.0, Python 3.11.2, Linux; ветка `arena/cb2cea85-todoc` |

## Сводка

Журнал хранит только образы «до». Содержимое на ревизии R `content_at` брал как образ «до»
первого *восстановимого* изменения после R. Прямая правка файла, зафиксированная `sync`,
образа «до» не имеет, поэтому такие события пропускались, и `show R` / `diff R` отвечали
содержимым более поздней версии — без предупреждения и с exit 0.

## Шаги воспроизведения

1. `todoc init --root kb --apply`; `todoc docs new --root kb --doc-type note --title "Заметка" --dir notes --apply`
2. Заменить плейсхолдер в `notes/zametka.md` на «Версия 1.», `todoc sync --root kb notes/zametka.md --apply`;
   `todoc log --root kb --path notes/zametka.md --limit 1` → ревизия R1.
3. Заменить «Версия 1.» на «Версия 2.», снова `sync --apply`.
4. `todoc show R1 --root kb --path notes/zametka.md`

## Ожидаемое поведение

Шаг 4 возвращает текст с «Версия 1.», а если журнал его не сохранил — честный отказ
(`history.revision_unknown` с объяснением), но не содержимое другой ревизии. Журнал
— источник правды об истории (конституция: ответ CLI либо верный, либо явный отказ).

## Фактическое поведение

Шаг 4: exit 0, `content` содержит «Версия 2.». Все ревизии `sync` подряд показывают одно и то
же содержимое; `diff` между ними пуст; `revert` строит план от неверной базы.

## Доказательства

- Проба `tools/bug_acceptance.py` bug-show-diff-wrong-version-for-sync-revisions до исправления: `show <first sync rev> exit=0 wrong_version=True`.
- `history.py::content_at` — цикл по событиям после R пропускал запись без `before` и без
  читаемого `git_head` и брал следующую; хэш `after` ревизии R не сверялся.

## Воздействие

Агент, разбирающий «что было в документе вчера», получает неверный ответ и строит на нём
решения (major: неверный результат без признака ошибки). Обнаружить подмену без повторного
сравнения хэшей вручную нельзя (friction, ~3000 токенов на расследование).

## Предложение по исправлению

`content_at` получает хэш `after`, записанный ревизией R: снимок с этим хэшем отдаётся сразу;
кандидат из журнала или git сверяется с хэшем; несовпадение или отсутствие образа даёт
статус `not_recorded`, который `history_unavailable_error` переводит в
`history.revision_unknown` с пояснением «файл правили напрямую, журнал хранит только образы «до»».

## Заметки

- 2026-12-07: исправлено в рабочем дереве — `content_at` сверяет хэш ревизии; тесты
  `tests/unit/test_history.py::test_content_at_never_answers_with_another_version`,
  `test_content_at_without_revision_hash_stops_at_first_unrecoverable`, обновлён
  `tests/cli/test_cli_history.py::test_show_binary_content_reports_unreadable`; проба
  bug-show-diff-wrong-version-for-sync-revisions → `fixed`. Статус репорта — `open` до подтверждения владельцем.
- Полное решение — хранить и образ «после» для событий `sync`; это отдельное улучшение.
- 2026-12-07 — закрыт автоматически: проба `tools/bug_acceptance.py` (bug-show-diff-wrong-version-for-sync-revisions) → `fixed` (show <first sync rev> exit=6 wrong_version=False codes=['history.revision_unknown']); перенесён в `bugs/archive/` (`--close-fixed --apply`).
