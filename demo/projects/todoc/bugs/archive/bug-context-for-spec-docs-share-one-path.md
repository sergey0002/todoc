---
id: doc:projects/todoc/bugs/archive/bug-context-for-spec-docs-share-one-path.md
title: "context --for пишет пакеты всех спек в один файл contexts/spec-task.md — вторая запись получает docs.target_exists без подсказки"
doc_type: bug_report
lang: ru
created: 2026-12-10
updated: 2026-12-18
status: fixed
severity: minor
agent_impact: friction
component: cli
found: "2026-12-10"
tags: [bugs, bug-report, context, task-context, guidance]
---

# context --for пишет пакеты всех спек в один файл contexts/spec-task.md — вторая запись получает docs.target_exists без подсказки

| Поле | Значение |
|---|---|
| Bug ID | bug-context-for-spec-docs-share-one-path |
| Компонент | cli: `context --for … --write` (`src/todoc/application/context_pack.py`, `subject_slug`/`target_path`) |
| Обнаружено | 2026-12-10 — проба сценариев спеки [context-planning](../../specs/context-planning/spec.md) на копии `demo` |
| Окружение | todoc 0.1.0, Python 3.11.2, Linux (песочница Arena); копия демо в раскладке projects |

## Сводка

Путь пакета `task_context` строится из имени файла субъекта. Для `HOME`/`README`/`index` берётся
имя папки, а для `spec.md` — нет, поэтому пакеты ко всем спекам проекта получают один путь
`projects/<проект>/contexts/spec-task.md`. Первая запись проходит, вторая (к другой спеке)
отказывает `docs.target_exists` (exit 5) с общей подсказкой «Проверьте синтаксис в справке
команды.» и действием `context --help` — ни причины, ни рабочего обхода.

## Шаги воспроизведения

1. `todoc context --root demo --project todoc --for projects/todoc/specs/changes/spec.md --budget 1500` → `path: projects/todoc/contexts/spec-task.md`.
2. То же для `projects/todoc/specs/history/spec.md` → тот же `path: projects/todoc/contexts/spec-task.md`.
3. Шаг 1 с `--write`, затем `--write --apply --if-hash <plan_hash>` → `applied: true`, файл `contexts/spec-task.md` создан.
4. Шаг 2 с `--write` → exit 5, `docs.target_exists` «Target already exists: projects/todoc/contexts/spec-task.md»; guidance — «Проверьте синтаксис в справке команды.», `next_actions` — только `todoc context --help`.
5. Шаг 2 с `--purpose review --write` → предпросмотр проходит, цель `projects/todoc/contexts/spec-review.md` (единственный обход без выхода из CLI).

## Ожидаемое поведение

Отказ называет причину и даёт рабочий следующий шаг: подсказка кода `docs.target_exists` для
`context --for` («пакет к этому субъекту или к одноимённому файлу уже записан: прочитайте его,
выберите другой `--purpose` или перенесите старый пакет») и `next_actions` — `docs read` занятого
пакета и тот же вызов с другим `--purpose`. Контракт подсказок: каждый код отказа несёт свою
подсказку из i18n-каталога (`src/todoc/data/guidance/ru.json`), а не общий `usage.error`.

## Фактическое поведение

- Подсказка — общий текст `usage.error` про синтаксис, хотя синтаксис верен.
- Единственное действие — `context --help`, где о занятом пути ничего нет.
- Из ответа не видно, что занятый файл — пакет к **другой** спеке.

## Доказательства

```
$ todoc context --root demo --project todoc --for projects/todoc/specs/history/spec.md --budget 1500 --write --output json
ok=False  exit=5
diagnostics: [('docs.target_exists', 'Target already exists: projects/todoc/contexts/spec-task.md')]
next_actions: [['todoc', 'context', '--help']]
guidance: ['Проверьте синтаксис в справке команды.']
$ todoc context … --for projects/todoc/specs/history/spec.md --purpose review --write
ok=True  target_path=projects/todoc/contexts/spec-review.md
```

Код: `context_pack.py` — `subject_slug` подменяет имя файла папкой только для
`("home", "readme", "index")`, `target_path` собирает `<slug>-<purpose>.md`. Проба
`probe_context_for_shared_path` в `tools/bug_acceptance.py` воспроизводит отказ на временном
датасете с `notes/a/spec.md` и `notes/b/spec.md`: `open`.

## Воздействие

Агент, готовящий пакеты субагентам по нескольким спекам, на второй спеке получает отказ без
объяснения: читает справку (лишний вызов), ищет занятый файл (`docs list`/`docs read`), догадывается
сменить `--purpose` — 3–4 лишних вызова, ~1,5 тыс. токенов на эпизод. Данные не теряются (запись
create-only), поэтому `minor`.

## Предложение по исправлению

Решение владельца (2026-12-10): **путь не менять**, улучшить отказ.

1. В `cli.py` (ветка `context --for --write`) перехватывать `docs.target_exists` и добавлять
   `next_actions`: `docs read --id doc:<занятый путь>` и тот же argv с `--purpose <другой>`
   (первый свободный из `task|review|research|onboarding|handoff`).
2. В `src/todoc/data/guidance/ru.json` — подсказка для `docs.target_exists` (сейчас записи для этого кода
   нет — отказ падает на общий текст `usage.error`).
3. Проверка: проба `probe_context_for_shared_path` → `fixed`; тест в
   `tests/cli/test_cli_context_for.py` на второй `spec.md` (код, подсказка, действие с `--purpose`).
4. Снять открытый вопрос в спеке [context-planning](../../specs/context-planning/spec.md).

## Заметки

- Поиск перед созданием (2026-12-10): `--doc-type bug_report --scope all --query "context --for путь"`, `"spec-task"`, `"target_exists"` — совпадений по сути нет (ближайший — архивный bug-create-only-concurrent-overwrite про гонку create-only, другой дефект).
- 2026-12-10 — вопрос задан владельцу с вариантами (имя папки для типовых имён / правило в типе / слаг полного пути / оставить путь и улучшить отказ). Выбрано: **оставить путь, улучшить отказ**; исправление — отдельной командой после репорта. `status: triaged`.
- 2026-12-18 — закрыт автоматически: проба `tools/bug_acceptance.py` (bug-context-for-spec-docs-share-one-path) → `fixed` (exit=5 codes=['docs.target_exists'] hint='Документ с таким путём уже существует: прочитайте его (`todo' purpose_actions=1); перенесён в `bugs/archive/` (`--close-fixed --apply`).
