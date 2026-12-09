---
id: "doc:projects/todoc/bugs/archive/bug-routing-docs-gap.md"
title: "инструкции и маршрутизация скилов не выводят на обзор статусов — AGENTS.md, описания скилов и CLI расходятся"
doc_type: bug_report
lang: ru
legacy_id: BUG-058
status: fixed
severity: minor
agent_impact: [friction, token_overrun]
tokens_extra_est: 9000
component: docs
found: 2026-11-28
created: 2026-11-28
updated: 2026-12-09
tags: [bugs, bug-report, docs, skills, agents-md, routing, discoverability, cli]
---

# инструкции и маршрутизация скилов не выводят на обзор статусов — AGENTS.md, описания скилов и CLI расходятся

| Поле | Значение |
|---|---|
| Bug ID | bug-routing-docs-gap |
| Компонент | docs (`AGENTS.md`, `SKILL.md`, skills vault, `demo/HOME.md`), cli (help/guidance) |
| Обнаружено | 2026-11-28 — вопрос «какие багфиксы не закрыты» |
| Окружение | todoc 0.1.0, Python 3.14.4, Windows 11 + WSL2 Ubuntu, Kilo CLI |

## Сводка

Правильная команда обзора существует (`docs list --type <t> --status <s>`,
появилась по [[bug-no-type-overview-query]]) и описана в двух местах — `SKILL.md:21-23` и
`demo/skills/docs/todoc-docs/SKILL.md:21`, — но ни один из этих маршрутов не
сработал: диспетчер-скил `todoc` не смонтирован в платформу (`.kilo/skills`
отсутствует), описание `todoc-docs` не упоминает обзор статусов, а
`AGENTS.md` в шпаргалке `docs list` не показывает и в подводном камне про
`records list` не даёт альтернативы. В итоге агент пошёл по
`records list` → `docs search` → ручной `grep`, хотя ответ стоил одного вызова.

## Шаги воспроизведения

1. Вопрос пользователя: «какие багфиксы не закрыты».
2. `todoc records list --root demo --type bug_report` → `ok: true`, `total: 0`,
   `items: []`, `guidance.items: []` ([[bug-records-list-wrong-namespace]]). Ничего не подсказывает `docs list`.
3. `todoc docs search --root demo --type bug_report --limit 50` → `total: 79`,
   `returned: 50`, `truncated: true`; в элементах только `id`, `path`, `title` —
   `status` нет, поэтому вопрос не решается.
4. `todoc docs search --root demo --type bug_report --fields path,status` →
   `ok: false`, `fields.unknown: status`; `next_actions` ведёт только на
   `docs search --help`, хотя `guidance` уже знает про `docs list --fields-help`.
5. `todoc docs list --root demo --type bug_report --status open --limit 1000` →
   `total: 48` (правильный ответ, но команда найдена только после `docs --help`).
6. `todoc docs list --root demo --type bug_report --limit 1000 --fields path` →
   `total: 79`; 18 путей — `records/documents/*.json` (JSON-зеркала тех же
   репортов), `--status-missing` = ровно 18.
7. `todoc skills attach --root demo --to .kilo/skills --preview` → план
   устанавливает ровно 1 файл `SKILL.md` (работает, но никем не запущен).
8. Попытка агрегировать статусы циклом через обёртку
   `wsl -d Ubuntu -- bash -lc '…'` провалилась молча (см. «Доказательства»):
   `printf` вернул `MISSINGtn` вместо строки, `sed`/`awk` получили искажённый
   скрипт. Пришлось считать вручную `grep -H "^status:" demo/bugs/*.md`.

## Ожидаемое поведение

1. Агент, задавший вопрос «что не закрыто», получает маршрут к `docs list`
   хотя бы из одного источника, который он реально читает:
   `AGENTS.md` (шпаргалка), `SKILL.md`/скил-диспетчер или `guidance` CLI.
2. `records list` по `doc_type` не выглядит как «данных нет»: пустой успех
   заменён диагностикой с готовым argv `docs list --type … --status …`
   ([[bug-records-list-wrong-namespace]], [[bug-usage-errors-without-guidance]]).
3. `docs search` либо отдаёт `status`/`doc_type` в проекции, либо честно
   говорит, что для статусов есть `docs list` ([[bug-no-type-overview-query]] не закрыт для search).
4. Неизвестные `--type`/`--status` в `docs list` дают диагностику, а не
   `ok: true, total: 0` ([[bug-unknown-search-filter-silent-empty]] покрывает только `docs search`).
5. Обзор по типу не смешивает md-документы и JSON-зеркала без пометки:
   нужен `origin`/`source` или фильтр, иначе «сколько репортов» имеет
   три разных ответа (79 / 61 / 48).
6. Внешняя обёртка Windows→WSL не теряет аргументы молча: либо argv доходит
   целиком, либо команда падает ([[bug-no-runtime-contract-for-windows-wsl-harness]]).

## Фактическое поведение

- **Диспетчер не смонтирован.** `.kilo/kilo.jsonc` содержит только
  `snapshot: false`; каталога `.kilo/skills` нет. В списке доступных скилов
  платформы — только сторонние `graphify` и `kilo-config`; `todoc`-скила нет.
  `AGENTS.md:156-161` предписывает `todoc skills attach --to <каталог скилов>`,
  но для этого чекаута команда ни разу не выполнялась.
- **Описание скила не матчит задачу.** `demo/skills/docs/todoc-docs/SKILL.md:8`
  обещает «bounded search/read»; про обзор по типу/статусу (тело, строка 21)
  в описании нет ни слова, поэтому при выборе по описанию скил не находится.
  Отдельного скила «бэклог/триаж/что открыто» в vault нет.
- **AGENTS.md не содержит маршрута.** Шпаргалка (`AGENTS.md:163-215`) даёт
  `docs search`, `docs read`, `docs tree`, `records list`, `types`, `sync`,
  `validate` — `docs list` отсутствует. Подводный камень `AGENTS.md:210-212`
  констатирует «`records list --type bug_report` вернёт пустой `ok` — это
  [[bug-records-list-wrong-namespace]], не считай результат «нет данных»», но не говорит, чем заменить.
- **Справка CLI не подсказывает переход.** `todoc --help` перечисляет 30
  команд без карты «намерение → команда»; `docs search --help` упоминает
  только generic `--attr-NAME`, а `status` недоступен в `--fields`.
- **Две копии диспетчера разошлись.** `SKILL.md` (корень) содержит абзац про
  `docs list` (строка 23), а `demo/skill/SKILL.md` — старая копия без него
  (разные sha256); какая из них попадёт агенту, зависит от источника attach.
- **Шпаргалка скила устарела.** `demo/skills/docs/todoc-docs/references/query-cheatsheet.md`
  имеет `doc_type: unknown`, не содержит строки про `docs list` и советует
  `records list --type document` — ровно тот неймспейс, который даёт пустой
  успех.
- **Обёртка теряет аргументы молча.** Форма с внешними одинарными кавычками и
  внутренними двойными (естественная для bash) обрезает всё после первого
  значения с пробелом и снимает `\n`; ошибки нет, результат выглядит
  правдоподобно. В одном случае это привело к плану `docs new` с путём
  `inbox/bug-058.md` и заголовком `bug-routing-docs-gap:` вместо заданных — файл не создан
  только потому, что вместе с `--path` потерялся и `--apply`.

## Доказательства

```
$ cat .kilo/kilo.jsonc
{ "$schema": "https://app.kilo.ai/config.json", "snapshot": false }
$ ls .kilo
kilo.jsonc  update-from-git.ps1  update-from-git.sh  .gitignore

$ todoc skills attach --root demo --to .kilo/skills --preview
"path": "/home/newuser/projects/todoc/.kilo/skills/todoc",
"files": 1, "applied": false        # маршрут рабочий, но не применён

$ todoc records list --root demo --type bug_report
"total": 0, "returned": 0, "items": []   # diagnostics: [], guidance.items: []

$ todoc docs search --root demo --type bug_report --limit 50
"total": 79, "returned": 50, "truncated": true
# item keys: id, path, title — status отсутствует

$ todoc docs search --root demo --type bug_report --fields path,status
"ok": false, diagnostics: [{ "code": "fields.unknown", "message": "Unknown fields: status" }]
next_actions: [todoc docs search --help]
guidance: "Для списка документов доступен docs list --fields-help."

$ todoc docs list --root demo --type bug_report --limit 1000 --fields path
"total": 79      # 61 md + 18 JSON-зеркал records/documents/*.json
$ todoc docs list --root demo --type bug_report --status-missing --limit 1000
"total": 18
$ todoc docs list --root demo --type bug_report --status open --limit 1000
"total": 48
$ grep -l "^status: open" demo/bugs/*.md | wc -l
48
$ grep -l "^doc_type: bug_report" demo/bugs/*.md | wc -l
61

$ todoc docs list --root demo --type nope --limit 3
"ok": true, "total": 0     # и с --status zzz то же самое
```

Обрыв аргументов в обёртке (PowerShell → `wsl -d Ubuntu -- bash -lc`):

```
# внешние одинарные кавычки, внутренние двойные — хвост потерян, \n съеден
$ wsl -d Ubuntu -- bash -lc 'printf "[%s]\n" "a b" --limit 5 --fields path,title'
[a]n

# форма из AGENTS.md (внешние двойные, внутренние одинарные) — всё на месте
$ wsl -d Ubuntu -- bash -lc "printf '[%s]' 'a b' --limit 5 --fields path,title"
[a b][--limit][5][--fields][path,title]

# та же потеря на мутирующей команде: --path/--apply/хвост заголовка исчезли
$ todoc docs new --root demo --type bug_report --title "bug-routing-docs-gap: инструкции …" --path bugs/bug-routing-docs-gap.md --apply
target_path: "inbox/bug-058.md", title: "bug-routing-docs-gap:", applied: false
```

Источники ожидания: `AGENTS.md:163-215` (шпаргалка), `AGENTS.md:156-161`
(подключение скилов), `SKILL.md:21-23` (`docs list` для обзора),
`demo/notes/agent-contract.md` (скилы — одна точка входа), приёмка [[bug-no-type-overview-query]]
(`60b9f29`, `9c255fd`).

## Воздействие

Вопрос «какие багфиксы не закрыты» — типовой обзор бэклога, он возникает
регулярно. В этом эпизоде агент сделал ~20 вызовов CLI (2 списка, 3 справки,
2 неудачные shell-агрегации, 2 контрольных запроса, 2 обхода через временные
скрипты) плюс ручной `grep`; правильная команда найдена на 5-м шаге и не
через документацию, а через `docs --help`. Перерасход ≈ 9000 токенов; прямой
путь — один `docs list --type bug_report --status open` (48 строк, ~1.2k
токенов) или, без CLI, один `grep -H '^status:' demo/bugs/*.md`.

Отдельный риск — неверный ответ: для «сколько репортов» есть три числа
(79 с зеркалами, 61 md-файлов, 48 открытых), и ни одно не подписано.
Ещё один риск — молчаливая потеря аргументов: та же форма команды, что
привела к плану `inbox/bug-058.md`, при живом `--apply` создала бы документ
не туда и с обрезанным заголовком.

Severity `minor`: данные не портятся (в эпизоде — по счастливой случайности),
но маршрут к базовой операции отсутствует в трёх местах сразу.

## Предложение по исправлению

Приоритет P0 (дешёво, снимает основной обрыв):

1. Смонтировать диспетчер и зафиксировать это в setup:
   `todoc skills attach --root demo --to .kilo/skills --apply`, файл
   `.kilo/skills/todoc/SKILL.md` — в репозиторий (или в скрипт
   `.kilo/update-from-git.sh`). Проверка: скил `todoc` виден платформе.
2. `AGENTS.md`, шпаргалка: добавить строку
   `docs list --type bug_report --status open --fields id,path,title,status`
   и в подводном камне [[bug-records-list-wrong-namespace]] дописать «вместо `records list` используй
   `docs list --type … --status …`».
3. `demo/skills/docs/todoc-docs/SKILL.md`: в `description` добавить
   «список документов по типу/статусу (`docs list`)», а не только
   «bounded search/read». Проверка: `skills tree` ищется по «статус».
4. Новый скил `process/todoc-backlog` (или раздел в `todoc-docs`): обзор
   открытых баг-репортов/идей, правило счёта (только md, `--status-missing`
   отдельно), ссылка на [[bug-open-bugs-list-not-discoverable]], bug-routing-docs-gap.

Приоритет P1 (контракт CLI):

5. `docs search`: разрешить `status`/`doc_type` в `--fields` или включать их
   при `--type` (остаток [[bug-no-type-overview-query]]); в `next_actions` ошибки `fields.unknown`
   добавить `docs list --fields-help`.
6. `docs list`: поле `origin` (`document` | `record`) и режим без JSON-зеркал
   (или `--origin document`); отсутствующий статус — `null`, а не пропуск.
7. Неизвестные `--type`/`--status` в `docs list` → диагностика +
   `suggested_fixes` (расширить [[bug-unknown-search-filter-silent-empty]] на `docs list`).
8. `records list` по `doc_type` → диагностика с argv `docs list …` ([[bug-records-list-wrong-namespace]], [[bug-usage-errors-without-guidance]]).

Приоритет P2 (гигиена документации):

9. Удалить/перегенерировать устаревшую копию `demo/skill/SKILL.md` из
   `src/todoc/data/agent-skill/todoc/SKILL.md` ([[bug-two-skill-stores-no-unified-listing]]), чтобы копии не
   расходились.
10. `query-cheatsheet.md`: добавить строку `docs list`, убрать
    `records list --type document`, исправить `doc_type: unknown`.
11. `AGENTS.md` правило 2: обратное чтение — после мутаций; для read-only
    достаточно проверить `complete`/`truncated`/`cursor` (иначе каждый обзор
    удваивает вызовы).
12. Обёртка Windows→WSL: либо `tools/todoc-wsl.sh` с готовым argv, либо в
    `AGENTS.md` явно запретить внешние одинарные кавычки и дать probe
    `printf '[%s]' 'a b' --limit 5`, чтобы ловить потерю аргументов до
    мутирующей команды ([[bug-no-runtime-contract-for-windows-wsl-harness]]).

## Заметки

Поиск перед созданием (2026-11-28): `docs search --type bug_report --query
"AGENTS.md docs list cheatsheet missing"` и `--query "skill description
routing status overview"` — точного дубликата нет; найдены [[bug-two-skill-stores-no-unified-listing]] (два
хранилища скилов), [[bug-skills-noise-no-todocignore]] (шум скилов в индексе), [[bug-usage-errors-without-guidance]] (guidance),
[[bug-docs-tree-silent-truncation]] (усечение дерева). Связанные: [[bug-open-bugs-list-not-discoverable]] (CLI-обзор), [[bug-no-type-overview-query]]
(`docs list` как таковой), [[bug-records-list-wrong-namespace]] (`records list` пустой успех), [[bug-id-resolve-output-contracts]]
(ручной grep для резолва), [[bug-query-filters-undocumented]] (фильтры не документированы), [[bug-no-runtime-contract-for-windows-wsl-harness]]
(обёртка Windows/WSL).

Числа на 2026-11-28 после [[bug-open-bugs-list-not-discoverable]]: 61 md-документ `bug_report`, из них 48
`open`, 12 `fixed`, 1 `duplicate`; 18 JSON-зеркал в `demo/records/documents/`
без `status`; `docs list` без фильтра статуса = 79.

### Применено 2026-11-28 (рабочее дерево, до коммита)

- `.kilo/skills/todoc/SKILL.md` смонтирован командой
  `todoc skills attach --root demo --to .kilo/skills --apply` (1 файл).
- `AGENTS.md`: в шпаргалку добавлен `docs list --type … --status … --fields …`;
  подводный камень [[bug-records-list-wrong-namespace]] получил альтернативу; правило 2 ограничено
  мутациями (read-only — `complete`/`truncated`/`cursor`); добавлен запрет
  внешних одинарных кавычек в обёртке и `printf`-пробник.
- `demo/skills/docs/todoc-docs/SKILL.md`: описание упоминает обзор по
  типу/статусу, процедура переведена на прямую правку + `todoc sync`,
  добавлены pitfall-ы про `origin`, `--status-missing` и неизвестные тип/статус.
- Новый скил `process/todoc-backlog`: обзор бэклога одним `docs list`,
  разделение md и JSON-зеркал, правило счёта.
- `references/query-cheatsheet.md`: `doc_type: reference`, добавлены
  `docs list`/`--origin`, убран `records list --type document`.
- `docs/state/07-search-and-read.md` и `03-cli-reference.md` описывают
  `origin`, `status`/`doc_type` в search и диагностики `docs.unknown_*`;
  `docs/state/cli.md` перегенерирован.
- Статус `open` до ревью и коммита.

### Дополнение 2026-11-28 (эпизод «список нереализованных планов и идей»)

- Шпаргалка после правки учит только одному `--type`; альтернативы `--type 'plan|idea|after_plan'` не упомянуты, маршрута «что из планов/идей не реализовано» нет. Цена эпизода: ~30 вызовов, 10 дампов `--help`, `types list` 30 306 байт, ~124 тыс. токенов контекста.
- Разбор вынесен в отдельные репорты: [[bug-no-plans-ideas-implementation-overview]] (несравнимые статусы типов, `after_plan` без `status`, нет отрицательного фильтра, нет `todoc plan portfolio`) и [[bug-docs-read-headings-bypass-budget]] (стоимость чтения шапки `docs read`).
- Статус остаётся `open`: правка `AGENTS.md` не покрыла кросс-типовой обзор и отрицательный фильтр статуса.

- 2026-11-30, план: маршрут «что из планов и идей не реализовано» и исполняемые примеры
  шпаргалки — задача 4, фаза A [сводного плана](../../archive/plan/overview-tags-reanchor.md). Статус `open`.

- 2026-11-30, задача 4 [сводного плана](../../archive/plan/overview-tags-reanchor.md), доказательства:
  - в шпаргалке `AGENTS.md` и в скиле `process/todoc-backlog` — маршрут обзора
    планов и идей: `plan portfolio` и `docs list … --status-not …`;
  - устаревший `--type` у `docs list/search/new` заменён на `--doc-type`
    (у `records list` — на `--entity-type`) в `AGENTS.md`, `todoc-backlog`,
    `todoc-docs` и его шпаргалке, в подсказках `docs.unknown_type` / `docs.unknown_status`;
  - `tests/unit/test_published_examples.py` исполняет read-only примеры из
    `AGENTS.md`, диспетчера и двух скилов на копии демо: exit 0, без `deprecated`;
  - `tools/bug_acceptance.py --only bug-routing-docs-gap` → `fixed`.
  Статус `open` до подтверждения пользователя.

- 2026-11-30: `fixed` по указанию пользователя «закрывай». Реализация — задача 4
  сводного плана, коммит `6a69778`, PR #112 (`c4d5599`). Приёмка:
  `tools/bug_acceptance.py --only bug-routing-docs-gap` → `fixed` (маршрут в `AGENTS.md`,
  `tests/unit/test_published_examples.py` проходит).
