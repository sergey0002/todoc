---
id: "doc:projects/todoc/bugs/bug-sync-outside-git-empty-before-revert-impossible.md"
title: "sync для файлов вне git-бэкенда записывает событие-модификацию с пустым before — revert таких ревизий невозможен"
doc_type: bug_report
lang: ru
created: 2026-12-06
updated: 2026-12-09
status: open
severity: major
agent_impact: friction
tokens_extra_est: 6000
tags: [bugs, bug-report, sync, history, git]
legacy_id: "BUG-115"
---

# sync для файлов вне git-бэкенда записывает событие-модификацию с пустым before — revert таких ревизий невозможен

| Поле | Значение |
|---|---|
| Bug ID | bug-sync-outside-git-empty-before-revert-impossible |
| Компонент | engine |
| Обнаружено | 2026-12-06 — полный аудит CLI, расследование `revert` на копии датасета |
| Окружение | todoc 0.1.0, Python 3.11.2, Linux (песочница Arena) |

## Сводка

Когда файл датасета ещё не закоммичен в git-бэкенд (например, только что создан
`docs new` или распакован без коммита), `todoc sync` при его последующей правке
записывает в журнал событие-модификацию, у которого `before` пуст (`∅`), — хотя
файл физически существовал до правки. Такие ревизии невозможно откатить:
`revert` отвечает `history.revision_unknown`, при этом `show`
той же ревизии работает и показывает корректный путь.

## Шаги воспроизведения

Воспроизводится на любой копии датасета; ниже — фактический прогон на
`/tmp/todoc-audit/flat3` (копия demo) и на demo.

1. Создать новый файл и править его до первого git-коммита (файл вне git HEAD):
   `tools/todoc docs new --root demo --doc-type bug_report --title "BUG-NNN: ..." --dir bugs --apply`
   — файл создан, но в git HEAD его ещё нет.
2. Внести правку в файл редактором и синхронизировать:
   `tools/todoc sync --root demo bugs/bug-NNN-*.md`
   — sync отвечает `ok: true`, в журнал пишется событие.
3. Прочитать журнал: `grep bug-NNN .todoc/history/journal.jsonl` — у события
   `kind: doc.sync` путь найден, но `before: null`, хотя файл
   существовал на диске.
4. Попытаться откатить эту ревизию (REV — поле rev из `log --root demo --limit 5`):
   `tools/todoc revert --root demo --path <путь-файла> <REV> --apply`
   — envelope: `ok: false`, diagnostic `history.revision_unknown`, exit 6.
5. Показать ту же ревизию:
   `tools/todoc show demo <REV>` — `ok: true`, путь и diff показываются
   корректно. Ревизия «известна» для show и «неизвестна» для revert.

Демонстрация на demo (реальные ревизии из журнала аудита): revert sync-ревизии
`842ae38d3e8e` (файл `bugs/bug-086-...md`, создан `docs new` той же сессии) —
`history.revision_unknown`; revert sync-ревизии `HOME.md` с непустым before —
`ok: true` (частичный откат с `history.range_conflict`, что корректно).

Дополнительно: revert ревизии `doc.create` тоже отклоняется
`history.revision_unknown`, хотя до-состояние («отсутствие файла») известно
точно — откат создания должен давать план удаления.

## Ожидаемое поведение

1. Для before-состояния источником истины должен быть диск/индекс, а не только
   git HEAD: файл существовал до правки — событие модификации обязано нести
   before-хэш (и снимок/данные для отката).
2. `revert` обязан либо откатывать такие ревизии, либо честно сообщать
   причину («до-снимок отсутствует, откат невозможен»), а не
   `revision_unknown` — ревизия заведомо известна, `show` её показывает.
3. Revert ревизии `doc.create` должен предлагать план удаления (до-состояние
   «отсутствие» известно), а не отказ.

Источник ожидания: докстринг `record_write` в `src/todoc/application/history.py:82-130`
сам признаёт: «before is None = создание», «образа „до" не существует» — но для
файла, существовавшего на диске, это ложь; контракт симметрии show/revert.

## Фактическое поведение

1. `sync` пишет модификацию с `before: ∅` для файлов вне git HEAD — модификация
   неотличима в журнале от события создания по до-состоянию.
2. `revert` на таких ревизиях — `history.revision_unknown` (exit 6),
   при этом `show` той же ревизии — `ok: true`.
3. В demo-журнале набралось 9 sync-событий с before `∅` — все по файлам,
   созданным `docs new` в той же сессии (до коммита).
4. Revert `doc.create` — тоже `history.revision_unknown`.

## Доказательства

Корень в коде — before-байты берутся только из git-бэкенда:

```python
# src/todoc/application/sync.py:85-105 (_previous_hash_and_bytes)
# before читается как backend.read_at(head, path) — только git HEAD;
# файл вне HEAD → (None, None) → record_write(before=None)
# src/todoc/application/history.py:82-130 (record_write)
# before is None → снапшот «до» не пишется, докстринг: «образа „до" не существует»
# src/todoc/application/history.py (history_unavailable_error):
# status no_before → «У события нет состояния «до» для <path>: это создание
# файла или базовая линия — откатывать некуда» → history.revision_unknown.
# Для правки существовавшего файла сообщение ложно: это не создание.
```

Выводы CLI (прогон аудита):

```
# журнал: событие модификации с пустым before
doc.sync | before: null | after: sha256:… | git_head: null

# revert такой ревизии
tools/todoc revert --root demo --path bugs/bug-086-…md 492b2cb34d10 --apply
ok: false  diagnostic: history.revision_unknown  exit=6

# show той же ревизии — работает
tools/todoc show demo 492b2cb34d10
ok: true  (путь и diff показываются)
```

## Воздействие

- Агент/человек теряет возможность отката для всех файлов, созданных и правленных
  в одной сессии до коммита — типичный сценарий работы агента с датасетом
  (создал репорт → дополнил → хочет откатить). Частота: каждый новый файл.
- Обходной путь (восстановление из внешней копии/backup) стоит серию вызовов;
  честный revert стоил бы один вызов. Оценка перерасхода: ~6k токенов на эпизод
  (поиск ревизии, show, попытка revert, разбор отказа, обходной путь).
- Обоснование severity major: неверные результаты подсистемы отката (журнал
  обещает историю, revert отказывает на легитимных ревизиях) + тихая потеря
  до-состояния в журнале; данные не портятся (обходимо), поэтому не critical.
- `agent_impact: friction`: потребовались повторные вызовы (log → show → revert →
  разбор отказа) и внешний обходной путь.

## Предложение по исправлению

1. `sync.py::_previous_hash_and_bytes`: при отсутствии файла в git HEAD читать
   before-байты с диска/индекса (файл существует — до-состояние известно);
   `before=None` оставлять только для действительно новых файлов (создание).
2. `history.py::record_write`: для модификации с before=None — либо отказ sync
   (честный «не могу определить до-состояние»), либо явная маркировка события.
3. `revert`: различать «ревизия неизвестна» и «до-снимок отсутствует»
   (отдельный diagnostic, например `history.before_missing`); для `doc.create`
   возвращать план удаления.
4. Проверка после фикса: создать файл → правка до коммита → sync → revert
   возвращает план отката (или честный before_missing); `validate --all` = 0.

## Заметки

- Связан с [[bug-change-revert-empty-change-revision-unknown]] (revert пустого change — тоже `revision_unknown` вместо
  честного отказа) — общая подсистема `revert` отвечает
  `revision_unknown` на валидные ревизии.
- 9 событий с before `∅` в demo-журнале на момент аудита (все — `docs new`
  той же сессии); список в журнале аудита 2026-12-06.
- В demo-журнале ревизия-пример: `842ae38d3e8e` (`bugs/bug-086-*.md`),
  на копии flat3: `492b2cb34d10`.
