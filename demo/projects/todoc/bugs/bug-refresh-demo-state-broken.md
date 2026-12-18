---
id: "doc:projects/todoc/bugs/bug-refresh-demo-state-broken.md"
title: "tools/refresh_demo_state.py не запускается и расходится с demo-копиями"
doc_type: bug_report
lang: ru
legacy_id: BUG-059
status: triaged
severity: minor
agent_impact: [friction, token_overrun]
tokens_extra_est: 4000
component: docs
found: 2026-11-28
created: 2026-11-28
updated: 2026-12-12
tags: [bugs, bug-report, docs, demo, tooling, refresh-demo-state]
---

# tools/refresh_demo_state.py не запускается и расходится с demo-копиями

| Поле | Значение |
|---|---|
| Bug ID | bug-refresh-demo-state-broken |
| Компонент | docs (`tools/refresh_demo_state.py`, `demo/references/state/`) |
| Обнаружено | 2026-11-28 — применение правок [[bug-routing-docs-gap]] к `docs/state/*` |
| Окружение | todoc 0.1.0, Python 3.14.4, WSL2 Ubuntu |

## Сводка

`tools/refresh_demo_state.py` — единственный способ обновить производные
`demo/references/state/*` из `docs/state/*` — не запускается: он требует demo-копию
для каждого `docs/state/*.md`, но у сгенерированного `docs/state/cli.md` её нет,
и скрипт выходит с кодом 1 до записи. Обход через частичный запуск показал ещё
три дефекта: теряются `created`/`updated` (валидатор даёт
`document.schema_violation`), после front matter пропадает пустая строка
(перезаписываются все 20 файлов), а ссылки на repo-only цели (`../../ideas`,
`../../src/...`) становятся битыми в demo (10 × `markdown.link.target_missing`).

## Шаги воспроизведения

1. `python3 tools/refresh_demo_state.py` → `no demo copy for: ['cli.md']`,
   exit 1, ни один файл не обновлён.
2. Обойти проверку и обновить один файл тем же кодом → front matter теряет
   `created`/`updated` → `todoc validate --root demo --all` даёт
   `document.schema_violation` на `references/state/07-search-and-read.md`.
3. `python3 tools/refresh_demo_state.py` после обхода → пишет `---\n#` без
   пустой строки, поэтому «refreshed 20 of 21» при отсутствии смысловых правок.
4. После обновления `demo/references/state/13-demo-dataset.md` →
   `markdown.link.target_missing` для `[Идеи](../../../ideas)`, `[планы](../../../plan)`
   и ещё 6 каталогов, `[ru.json](../../../src/todoc/data/guidance/ru.json)`.

## Ожидаемое поведение

- Скрипт пропускает `docs/state/cli.md` (или явно перечисляет файлы без
  demo-копии) и завершается успешно, если остальные копии актуальны.
- `created`/`updated` сохраняются из существующей demo-копии.
- Формат вывода идемпотентен: повторный запуск без изменений источника не
  меняет файлы.
- Ссылки, у которых нет цели внутри demo, де-линкуются или остаются GitHub-URL,
  а не превращаются в битые относительные пути.

## Фактическое поведение

- Жёсткий выход на `cli.md`; инструмент нельзя использовать по назначению.
- Front matter пересобирается из пяти полей, даты теряются.
- Нет пустой строки после `---`, поэтому диффы «на весь каталог».
- `REMAP`/`DELINK` не покрывают repo-root каталоги и `src/`, из-за чего demo
  перестаёт проходить `validate`.

## Доказательства

```
$ python3 tools/refresh_demo_state.py
no demo copy for: ['cli.md']
$ echo $?
1

# обход: тот же код для одного файла
$ todoc validate --root demo --all
document.schema_violation: 'created' is a required property
document.schema_violation: 'updated' is a required property

# после обхода и записи
refreshed 20 of 21: ['01-overview.md', ..., 'README.md']

$ todoc validate --root demo --all
diagnostic_count: 10
markdown.link.target_missing: "[Идеи](../../../ideas)"
markdown.link.target_missing: "[ru.json](../../../src/todoc/data/guidance/ru.json)"
```

## Воздействие

Обновление demo-копий после правки `docs/state/*` требует ручного скрипта,
чистки 10 файлов и повторной валидации; в этом эпизоде ~15 вызовов и ≈4000
токенов вместо одного запуска инструмента. Риск: несогласованные копии
`docs/state` и `demo/references/state` (источник и витрина расходятся).

## Предложение по исправлению

- `NO_DEMO_COPY = {"cli.md"}` — пропускать в проверке и цикле.
- Сохранять `created`/`updated` из существующей demo-копии.
- `rendered = f"{front}\n\n{new_body}"`.
- Де-линковать repo-only цели (`../../ideas`, `../../plan`, `../../src/...`,
  `cli.md`) или оставлять абсолютный GitHub-URL.
- Тест: временный каталог с `docs/state/cli.md` + одной копией; повторный
  запуск не меняет байты; `validate` на demo — 0 диагностик.

## Заметки

Поиск перед созданием (2026-11-28): `--type bug_report --query "refresh demo
state tool"` — совпадений нет. Связанные: [[bug-routing-docs-gap]] (правки docs/state и
demo-копий), [[bug-linkcheck-command-missing]] (`docs links` вместо linkcheck), [[bug-skills-noise-no-todocignore]] (шум скилов в
индексе). Инструмент возвращён к HEAD; правки demo-копий 03/07 сделаны вручную
и проверены `validate` (0 диагностик).

- 2026-11-28: `fixed` — коммит `8c79559`. Preflight больше не требует demo-копию сгенерированного `cli.md`; `created`/`updated` копии сохраняются; повторный запуск не меняет ни одного байта (`refreshed 0 of 20`); ссылки без документной цели (`cli.md`, `../guides`, `../../src`, папки, `.todoc`-схема) де-линкуются, поэтому `validate` и `linkcheck` чистые. Тесты: `tests/unit/test_refresh_demo_state.py`.

### Повторный эпизод 2026-11-28: потеря остальных полей front matter

При выполнении A4 плана закрытия бэклога штатный `.venv/bin/python tools/refresh_demo_state.py` изменил все 20 копий вместо двух: из каждой удалён `tags`. Причина та же — пересборка шапки по белому списку (`tools/refresh_demo_state.py:134–148` в базе `8b5d281`); прежний фикс сохранил даты, но не произвольные поля. Дополнительно разделитель в `:123` искал две соседние строки `---`, поэтому текст тела с `title:` мог подменить заголовок копии. Новый дубликат bug-refresh-demo-state-broken не создан; прежняя запись о закрытии не переписана.

Ожидание: обновляется только производное тело; все метаданные, порядок полей и комментарии копии сохраняются. Воспроизведение закреплено в `tests/unit/test_refresh_demo_state.py::test_refresh_preserves_entire_front_matter_and_ignores_body_metadata`: шапка с tags/related/status/x-owner и строка `title:` в теле; до исправления тест падал на сравнении байтов шапки. Второй тест `test_refresh_refuses_unterminated_front_matter_without_writing` до исправления получал exit 0 вместо 1.

В рабочем дереве исправлено: разбор ограничен настоящим front matter, шапка сохраняется целиком; незакрытый блок отклоняется без записи. Удалённые этим запуском теги восстановлены из исходных версий; повторная генерация меняет только 03/07. `.venv/bin/python -m pytest tests/unit/test_refresh_demo_state.py` — 8 passed; `refresh_demo_state.py --check` — 20 copies up to date. Эпизод потребовал просмотра diff, восстановления и повторной генерации (agent_impact: friction/token_overrun; оценка дополнительных затрат около 2000 токенов). Реализация пока без нового коммита; статус репорта этим дополнением не меняется.
- 2026-11-28: в рамках плана [`plan/todocignore-state-and-archive-taxonomy.md`](../archive/plan/todocignore-state-and-archive-taxonomy.md) (Задача 7) целевой каталог `tools/refresh_demo_state.py` переведён с `demo/references/state/` на `demo/state/` (`doc_type: state_doc`, сохранение всей шапки front matter, пересчёт глубины ссылок).
- 2026-12-06: причина устранена окончательно — второй копии больше нет. По решению Р2 плана [документации кода](../archive/plan/code-documentation-sdd.md) демо стало единственным источником истины: файлы `docs/state/*` удалены (в `docs/` осталась карта `README.md`), `tools/refresh_demo_state.py`, `tests/unit/test_refresh_demo_state.py`, `tools/render_cli_reference.py` и `docs/state/cli.md` удалены; справочник команд генерирует `tools/gen_code_docs.py` в `references/cli/`. Проба `tools/bug_acceptance.py` bug-refresh-demo-state-broken проверяет отсутствие инструмента и копий.
- 2026-12-12: **рецидив** — возвращён из архива аудитом [процессов](../audits/process-registry-audit.md) (P5). `docs/state/` снова в репозитории (22 файла) и расходится с демо: «99 листовых команд» против 110 записей `cli_command`, `diff docs/state/03-cli-reference.md demo/projects/todoc/state/03-cli-reference.md` — 39 строк. Проба `probe_bug_059` — `open`; `bug_acceptance --gate` лишь предупреждал (`WARNING recurrence?`), см. [[bug-acceptance-recurrence-not-gated]]. Исправление (удалить копии, оставить карту `docs/README.md`) — по команде владельца.
