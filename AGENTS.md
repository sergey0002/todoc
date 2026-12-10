# AGENTS.md — правила работы агентов с этим репозиторием

> **Временный файл** — на время тестирования и эксплуатации в этом чекауте.
> Канонические правила системы живут в самой системе (датасете) и переносятся
> с ней: [demo/projects/todoc/references/agent-contract.md](demo/projects/todoc/references/agent-contract.md),
> стартовые промпты типов (`todoc types prompt <тип> --op create`),
> [demo/projects/todoc/HOME.md](demo/projects/todoc/HOME.md), [SKILL.md](SKILL.md). Этот файл — сжатая
> шпаргалка поверх них, не второй источник истины.

> Файл для кодинг-агентов (Codex, Claude Code, Cursor и др.). Здесь — как
> работать с системой `todoc` и её демо-датасетом: железные правила сессии,
> команды, границы. Для людей — [README.md](README.md), карта демо —
> [demo/projects/todoc/HOME.md](demo/projects/todoc/HOME.md).

## Что это за проект

`todoc` — переносимый типизированный слой знаний поверх обычных файлов
(Markdown/CSV/JSON): source-native валидатор, типизированные записи,
ограниченный поиск и чтение. CLI-first и agent-first. **Файлы — источник
истины; индекс и кэш — производные и пересобираемые.**

## Проекты демо (раскладка `projects`)

Демо — мульти-проектный датасет: всё лежит в `demo/projects/<slug>/`, вне `projects/`
файлов нет (`project migrate-flat`, 2026-12-06).

| Проект | Что внутри |
|---|---|
| `core` | общее для всех проектов: `harness/skills/` (хранилище скилов), `harness/skill/` (скил-диспетчер + `references/`), `guides/`, `glossary/` |
| `todoc` | документация движка todoc: планы, идеи, баги, состояние, спеки, справочник CLI |
| `skill-manager` | отдельный пакет `packages/skill-manager` (CLI `skill-manager`): план, баги, ресёрч |
| `session-mining` | отдельный пакет `packages/session-mining` (CLI `session-mining`): идея, план, задачи, ресёрч |
| `shop-demo` | пилот профиля бизнес-логики «оформление заказа»: флоу, правила, события, изменение |

Карта каждого проекта — его `HOME.md`. Меняешь структуру демо — обнови `HOME.md` затронутых
проектов и счётчики в `demo/projects/todoc/HOME.md`.

- **Окно по умолчанию — только `core`.** Для работы с проектом передавай
  `--project <slug>` (core подключается сам, только на чтение) или один раз
  `todoc project use <slug> --root demo --apply`; переменная `TODOC_PROJECT` — то же.
- Обзор по всем проектам — `--all-projects` (только чтение).
- Править `core` — `--project core` или `--projects 'core|<slug>'` (core назван явно).
- Новый документ: `docs new --project <slug> --path <раздел>/<slug>.md` — путь
  от корня проекта; ID записей проекта получают префикс `<project>-`.
- `validate --all`, `types`, `check-config`, `status`, `tags list`, `plan portfolio`
  работают по всему датасету (флагов окна у них нет, [[bug-scope-flags-inconsistent]]); `sync` и другие записи
  проверяют окно: файлы `core` финализируются с `--project core`.
- Перенос между проектами — `docs move --projects '<цель>|<источник>'` (оба открыты на запись;
  предпросмотр окно не проверяет, [[bug-move-preview-ignores-write-scope]]); папки с точкой (`.research/`) `docs move` не
  переносит ([[bug-move-rejects-dot-directories]]).

## Запуск CLI

**Основной маршрут (проверен, работает без установки)** — `tools/todoc` (он же
`tools/bootstrap.sh`): берёт `.venv/bin/python` или системный `python3` и сам
выставляет `PYTHONPATH` на `src/` и `packages/skill-manager/src/`:

```bash
wsl -d Ubuntu -- bash -lc "cd ~/projects/todoc && tools/todoc --version"
# todoc, version 0.1.0
```

Механика скилов живёт в отделяемом пакете `packages/skill-manager/` (план
skill-manager, фаза C): todoc зависит от него по имени, поэтому прямой запуск
без установки требует обоих путей —
`env PYTHONPATH=src:packages/skill-manager/src python3 -m todoc …`.

Зависимости (`click`, `jsonschema`, `markdown-it-py`, `pytest`) уже стоят в
системном Python 3.14 WSL — ставить ничего не нужно (`skill-manager` берётся
из `packages/skill-manager/src`). Внутри WSL-шелла это просто `tools/todoc …`; из харнесса (PowerShell на Windows) —
обёртка `wsl -d Ubuntu -- bash -lc "cd ~/projects/todoc && …"` выше.

Дальше в документе запись `todoc <аргументы>` означает именно этот запуск
(`env PYTHONPATH=src:packages/skill-manager/src python3 -m todoc <аргументы>`); из харнесса — та же
команда в обёртке `wsl -d Ubuntu -- bash -lc "cd ~/projects/todoc && …"`.

**`.venv` для гейта покрытия (проверено 2026-11-28).** В Ubuntu нет пакета
`python3.14-venv`, поэтому `.venv` создан без `pip`. Ставить `coverage` в
системный Python не нужно: dev-зависимости кладутся в проектный `.venv`
системным pip через `--python`:

```bash
wsl -d Ubuntu -- bash -lc "cd ~/projects/todoc && python3 -m pip --python .venv/bin/python install -e packages/skill-manager -e '.[dev]'"
wsl -d Ubuntu -- bash -lc "cd ~/projects/todoc && .venv/bin/python -m coverage --version"
```

После этого гейт покрытия идёт через `.venv/bin/python` (см. правило 6).
Маршрут без установки для обычных вызовов CLI — `tools/todoc …` или
`env PYTHONPATH=src:packages/skill-manager/src python3 -m todoc …`.

**Гейты (из WSL)** — тот же префикс, без установки пакета:

```bash
wsl -d Ubuntu -- bash -lc "cd ~/projects/todoc && env PYTHONPATH=src:packages/skill-manager/src python3 -m pytest tests/cli/test_unified_e2e.py"
wsl -d Ubuntu -- bash -lc "cd ~/projects/todoc && env PYTHONPATH=src:packages/skill-manager/src python3 -m todoc validate --root demo --all"
```

Python 3.11+. Запуск из Windows-Python тоже возможен
(`$env:PYTHONPATH="src"; python -m todoc …`), но он отдаёт UNC-пути
(`\\wsl.localhost\…`) и другую кодировку stdout — для контрактных проверок
используй WSL-маршрут.

## Железные правила сессии

1. **Навигация и шаблоны — через CLI, редактирование — напрямую + `todoc sync`.**
   Поиск, оглавление и чтение секций (`docs search/read/tree`, `records list/read/query`),
   а также создание новых каркасов по шаблонам (`docs new`, `records create`) выполняй
   через CLI `todoc`. **Существующие файлы датасета (`.md`, `.json`, `.csv`) редактируй
   напрямую штатным инструментом редактора, сразу после чего обязательно запускай короткую
   команду финализации `todoc sync --apply --root demo <path>`** (без `--apply` это только предпросмотр — [[bug-sync-preview-default-agents-md]]; она обновит `updated:`, историю,
   кэш индекса и проверит валидность). Не правь руками даты `created`/`updated` и
   автособираемые витрины (`export`, рендеры `flow render --write`).

2. **Перепроверяй каждый шаг.** После мутации — обратное чтение результата
   (`docs read`, `records read`, `explain-path`); после изменений данных —
   `todoc validate --root demo --all` = 0 диагностик. Для read-only обзора
   достаточно проверить `complete`/`truncated`/`next_cursor` и не дублировать
   чтение (иначе каждый обзор удваивает вызовы). Не переходи к следующему шагу,
   пока проверка не прошла. Сломалось — фиксируй баг-репорт (правило 3), чини,
   повторяй проверку.

3. **Фиксируй баги сразу.** Баг — это не только сломанное поведение: **любой
   дефект или недочёт эксплуатации, который потребовал повторных вызовов,
   обходных путей, доставил агенту неудобство или перерасходовал токены по
   сравнению с прямым взаимодействием с файлами без CLI**. Система обязана
   быть дешевле прямого доступа — каждый эпизод обратного фиксируй:

   ```bash
   todoc docs new --root demo --project todoc --doc-type bug_report --title "BUG-NNN: суть" --dir bugs
   todoc types prompt bug_report --op create --root demo   # инструкция по заполнению
   ```

   (Из харнесса — в обёртке `wsl -d Ubuntu -- bash -lc "cd ~/projects/todoc && …"`,
   см. «Запуск CLI»; голый `todoc …` в PowerShell не запускается.)

   Один документ = один баг, **перед созданием — поиск дубликата**
   (`docs search --doc-type bug_report` по симптому и компоненту; нашёл — сослайся
   на `BUG-NNN`, не создавай; канон: `demo/projects/todoc/references/agent-contract.md` → «Баг-репорты»).
   Заполни все секции шаблона: шаги воспроизведения
   с точными командами, ожидание против факта, доказательства — выводы CLI и
   `файл:строка`. Статус (`open|triaged|in_progress|fixed|wontfix|duplicate`),
   `severity` и **`agent_impact`** (`none | friction | token_overrun`, можно
   списком; при перерасходе — `tokens_extra_est`) — во front matter. Номер NNN
   продолжай по папке `bugs/` вместе с `bugs/archive/` (`docs list --scope all`).
   Репорт не удаляется: закрытие — смена статуса с датой и коммитом в «Заметках».
   **Исправленные закрываются автоматически, без подтверждения:** проба в
   `tools/bug_acceptance.py` дала `fixed` → `tools/bug_acceptance.py --root demo --close-fixed`
   (предпросмотр) → `--close-fixed --apply`: `status: fixed`, строка-основание и перенос в
   `bugs/archive/` (`dir_type: archive`, скрыт из дефолтных выборок; смотреть —
   `--scope archive|all`). Все закрытые (`fixed | wontfix | duplicate`) живут в архиве;
   поиск дубликата — с `--scope all`, рецидив закрытого — вернуть репорт из архива.
   Новый репорт с фиксом — сразу с пробой в `probe_registry()`.

   Фильтрация репортов для анализа:
   `todoc records query --root demo --project todoc --query-file demo/.todoc/queries/bugs-agent-friction.json`
   (фрикция) и `…/bugs-token-overrun.json` (перерасход токенов);
   быстрый ранжирующий вариант — `docs search --doc-type bug_report --query "agent_impact friction"`.

4. **Создание по шаблонам и финализация правок (`todoc sync`).** Новые записи —
   `records create --preview` → `--apply` (create-only: дубль отклоняется), новые
   документы — `docs new`. Правки существующих файлов — напрямую в файле + сразу
   `todoc sync --apply --root demo <path>` (при конкуренции — `--if-hash <hash>`). Команда
   `docs edit` сохранена для внешних скриптов, но не навязывается агенту.

5. **Счётчики — от факта.** Источник истины — `todoc types list --root demo`
   и фактический вывод команд, не числа в README. Обнаружил расхождение —
   обнови документ и/или заведи баг-репорт (см. [[bug-readme-counters-stale]] как пример).

6. **Гейты перед коммитом.** Изменения данных: `validate --root demo --all`
   = 0 диагностик (флага `--project` у `validate` нет — проверяется весь датасет)
   + `tools/linkcheck.py` (0 битых). Документация кода — после любого изменения `src/`
   и перед коммитом: `tools/gen_code_docs.py all --check` и `counters --check` (exit 0),
   `todoc stale --root demo --project todoc` = 0; при расхождении — скил
   `docs/code-docs-maintainer` и флоу `agent_flow:todoc-doc-sync` (канон —
   `demo/projects/todoc/references/agent-contract.md` → «Документация кода»). Изменения кода `src/`:
   полный `pytest` и гейт покрытия 100% (`coverage run --branch …`,
   `coverage report --fail-under=100`) — это проектное правило, падение
   останавливает коммит. Гейты запускаются локально: CI (GitHub Actions,
   `.github/workflows/`) в репозитории нет и не добавляется — решение
   владельца репозитория.

   В текущем окружении гейт покрытия идёт через проектный `.venv`
   (установка — см. «Запуск CLI»):
   `env PYTHONPATH=src .venv/bin/python -m coverage run --branch --source=src/todoc -m pytest -q`
   и `.venv/bin/python -m coverage report -m --fail-under=100`.
   Проверено 2026-11-28: `TOTAL 100%` (9660 строк, 3586 ветвей); перепроверено
   2026-12-06 в песочнице: `TOTAL 100%` (17328 стейтментов, 6494 ветвей), 2026-12-07 —
   `TOTAL 100%` (17452 стейтмента, 6558 ветвей). Обычный
   `env PYTHONPATH=src:packages/skill-manager/src python3 -m pytest` остаётся быстрым прогоном без покрытия.

7. **Прогрессивная опора и самодокументация ошибок для моделей (`P15`).**
   На старте флоу модель получает общий компактный скил без лишних рамок;
   если модель падает на тесте или валидации CLI, стандартное поле `guidance`
   (обязательное в любом ошибочном и неошибочном выводе `json/table/markdown`)
   выдаёт ей подробную рекомендацию и ссылки на развёрнутый скил (`--mode guided`)
   и документы. В Python-коде зашиваются только коды ситуаций (`code`), а сами
   подсказки и ссылки хранятся в переключаемом `i18n`-каталоге и покрываются
   контрактными тестами CLI.

## Слияние с master

Сгенерированное руками не сливают ([[slug-ids-instead-of-numbers]], задачи 11–13). Один раз на клон —
`tools/after_merge.sh --install` (драйвер слияния записей `todoc-record`). Затем:

```bash
git fetch origin master
git show origin/master:demo/projects/todoc/attachments/id-migration.csv > /tmp/id-map.csv
python3 tools/migrate_numbered_ids.py --catch-up --mapping /tmp/id-map.csv --apply   # пока живы ветки до миграции
git merge origin/master
tools/after_merge.sh
```

- Сначала разберите конфликты авторских файлов; `after_merge.sh` откажет, пока в неслитых файлах есть
  маркеры.
- Страницы-выводы генераторов (`-merge` в `.gitattributes`) остаются копией ветки без маркеров;
  записи пяти генерируемых типов сливаются по ключам (`facts` пересоберётся).
- `after_merge.sh` пересобирает записи, страницы, [счётчики](demo/projects/todoc/state/counters.generated.md)
  и агентов Kilo, делает `sync`, проверяет `--check` и добавляет пересобранное в индекс; остаётся
  `git status` и коммит.
- Номеров у багов и ADR нет — id это имя файла (`bug-<слаг>`, `adr-<слаг>`), поэтому параллельные
  ветки больше не сталкиваются номерами.

## Именование: русский заголовок — в метаданных, файл — на английском

Канон — в системе: `demo/projects/todoc/references/agent-contract.md` → «Именование документов»
и раздел «Именование файла» в каждом стартовом промпте
(`todoc types prompt <тип> --op create`). Коротко:

- **Заголовок — на русском, в поле `title`** (front matter md / поле записи json);
  поле `name` для заголовка не вводится — `title` уже стандарт.
- **Файл — на английском** (латиница, kebab-case); при кириллическом заголовке —
  явный путь: `todoc docs new --path <dir>/<english-slug>.md` (слаг наследует
  кириллицу — [[bug-cyrillic-slug-docs-new]]).
- Существующие кириллические имена (`plan/`, `bugs/`) — legacy, не размножать.
- **На пункт другого документа — только по якорю; номер внутри документа можно менять.**
  Пункт, на который ссылаются снаружи, получает явный якорь в заголовке
  (`### AD-28. Тонкий транспорт {#ad-thin-transport}`), ссылка —
  `[[architecture-spine#ad-thin-transport|AD-28]]` (в ячейке таблицы — `\|`). Номер волны —
  атрибут `wave: N`, имя файла плана — слаг; id багов и ADR — имя файла (`bug-<slug>`,
  `adr-<slug>`, [[adr-slug-identity]]).

## Скилы: подключение движка к агенту

Канон — в системе: `demo/projects/todoc/references/agent-contract.md` → «Скилы: хранилище,
диспетчер, мьют, импорт». Коротко: перед нетривиальной задачей —
`todoc skills tree --root demo --project todoc` → выбрать скил по описанию →
`todoc skills read --root demo --project todoc --path <путь>` → следовать SKILL.md.
Платформам с нативными скилами — только диспетчер:
`todoc skills attach --to <каталог скилов платформы> --root demo`
(витрина в платформы не монтируется). В этом чекауте диспетчер уже смонтирован
в `.kilo/skills/todoc/SKILL.md`; после `git pull` его нужно обновлять той же
командой с `--apply`.

Разметка сессий: прочитай и выполняй [протокол разметки](session-mining/skills/_system/context-mining/references/marking-protocol.md); разбор сессий и дочерние скилы — [session-mining/CONTRACT.md](session-mining/CONTRACT.md).

## Быстрая шпаргалка

**Правило запуска.** Из харнесса (PowerShell на Windows) голая строка `todoc …`
не работает. Все команды ниже даны в полном виде: внешние кавычки — двойные,
значения с пробелами — в одинарных (такая форма работает и в PowerShell, и в
POSIX-шелле). Внутри WSL-шелла обёртку `wsl -d Ubuntu -- bash -lc "…"`
отбрасывай и оставляй `env PYTHONPATH=src:packages/skill-manager/src python3 -m todoc …` после
`cd ~/projects/todoc`. Если в аргументе есть `$`, внешние двойные кавычки
PowerShell его подставят — экранируй обратным апострофом.

**Не используй внешние одинарные кавычки** (`wsl … -- bash -lc '…'` с
внутренними двойными): такой argv молча теряет хвост — всё после первого
значения с пробелом, а `\n` съедается ([[bug-no-runtime-contract-for-windows-wsl-harness]]). Ошибки не будет, результат
выглядит правдоподобно. Перед мутирующей командой проверь обёртку:

```bash
wsl -d Ubuntu -- bash -lc "printf '[%s]' 'a b' --limit 5 --fields path,title"
# ожидается: [a b][--limit][5][--fields][path,title]
```

```bash
# обзор документов типа и статуса — одна команда (вместо N чтений тел)
wsl -d Ubuntu -- bash -lc "cd ~/projects/todoc && env PYTHONPATH=src:packages/skill-manager/src python3 -m todoc docs list --root demo --project todoc --doc-type bug_report --status open --fields id,path,title,status --limit 1000"

# что из планов и идей открыто, отложено, сделано; расхождения покрытия план↔идея
wsl -d Ubuntu -- bash -lc "cd ~/projects/todoc && env PYTHONPATH=src:packages/skill-manager/src python3 -m todoc plan portfolio --root demo"

# незакрытые планы и идеи списком; документы без статуса входят
wsl -d Ubuntu -- bash -lc "cd ~/projects/todoc && env PYTHONPATH=src:packages/skill-manager/src python3 -m todoc docs list --root demo --project todoc --doc-type 'plan|idea|after_plan' --status-not 'done|superseded|rejected' --origin document --fields id,doc_type,status"

# найти документы; в ответе поле id — его передавай в docs read
wsl -d Ubuntu -- bash -lc "cd ~/projects/todoc && env PYTHONPATH=src:packages/skill-manager/src python3 -m todoc docs search --root demo --project todoc --query 'лимит' --limit 5"

# прочитать секцию: --section — точный текст заголовка без '#'
wsl -d Ubuntu -- bash -lc "cd ~/projects/todoc && env PYTHONPATH=src:packages/skill-manager/src python3 -m todoc docs read --root demo --project todoc --id 'doc:bug-fm-doc-type-unknown' --section 'Сводка'"

# карта папок; по умолчанию отдаёт 50 узлов — смотри truncated/next_cursor
wsl -d Ubuntu -- bash -lc "cd ~/projects/todoc && env PYTHONPATH=src:packages/skill-manager/src python3 -m todoc docs tree --root demo --project todoc --max-depth 2 --limit 200"

# какие теги есть: каталог со счётчиками документов, записей, папок (перед tags set — не плоди синонимы)
wsl -d Ubuntu -- bash -lc "cd ~/projects/todoc && env PYTHONPATH=src:packages/skill-manager/src python3 -m todoc tags list --root demo --match sec"

# поставить тег: без --apply — preview с expected_hash, затем --apply --if-hash <hash>
wsl -d Ubuntu -- bash -lc "cd ~/projects/todoc && env PYTHONPATH=src:packages/skill-manager/src python3 -m todoc tags set --root demo --project todoc --id 'doc:<путь>' --tags 'a|b' --mode add"

# записи entity_type (json); фильтр — --entity-type, не doc_type
wsl -d Ubuntu -- bash -lc "cd ~/projects/todoc && env PYTHONPATH=src:packages/skill-manager/src python3 -m todoc records list --root demo --project todoc --entity-type task"

# все объявленные типы: doc_type / entity_type / dir_type / relation_type
wsl -d Ubuntu -- bash -lc "cd ~/projects/todoc && env PYTHONPATH=src:packages/skill-manager/src python3 -m todoc types list --root demo"

# стартовый промпт типа — инструкция, как заполнять запись/документ
wsl -d Ubuntu -- bash -lc "cd ~/projects/todoc && env PYTHONPATH=src:packages/skill-manager/src python3 -m todoc types prompt bug_report --op create --root demo"

# финализация прямой правки файла: updated, история, индекс, валидация
wsl -d Ubuntu -- bash -lc "cd ~/projects/todoc && env PYTHONPATH=src:packages/skill-manager/src python3 -m todoc sync --apply --root demo projects/todoc/bugs/archive/bug-cli-not-reachable-from-harness.md"

# гейт данных: 0 диагностик
wsl -d Ubuntu -- bash -lc "cd ~/projects/todoc && env PYTHONPATH=src:packages/skill-manager/src python3 -m todoc validate --root demo --all"

# операционный лог вызовов вне DATA_ROOT (дефолт notice; TODOC_SESSION_ID для корреляции сессии)
wsl -d Ubuntu -- bash -lc "cd ~/projects/todoc && env PYTHONPATH=src:packages/skill-manager/src python3 -m todoc trace stats --root demo"
wsl -d Ubuntu -- bash -lc "cd ~/projects/todoc && env PYTHONPATH=src:packages/skill-manager/src python3 -m todoc trace tail --root demo --level warning --limit 20"
```

Подводные камни (проверено на этом чекауте):

- `--section` принимает точный текст заголовка без `#`; при промахе —
  `docs.section_not_found`. Если сообщение обрезало имя до первого слова,
  виновата потеря кавычек в обёртке, а не CLI: перейди на форму с внешними
  двойными кавычками (см. выше).
- Без `--budget` секция ограничена 40 строками; ответ даёт честные
  `section_total_lines` и `truncated` ([[bug-section-ignores-budget]] исправлен) — дочитывай
  `--line-range` или задавай `--budget`.
- `docs tree` усекает вывод (default `--limit 50`), но честно сообщает
  `truncated`/`next_cursor`; сужай `--within` или поднимай `--limit` (≤1000).
- `records …` работает только с `entity_type`; для документов — `docs …`.
  `records list --entity-type bug_report` теперь даёт `query.namespace_mismatch`
  ([[bug-records-list-wrong-namespace]] исправлен), а неизвестное имя — `query.unknown_type`. Для обзора
  документов используй
  `docs list --doc-type bug_report --status open --fields id,path,title,status`.
- `docs search` отдаёт `status` и `doc_type` в проекции ([[bug-no-type-overview-query]], [[bug-open-bugs-list-not-discoverable]] исправлены),
  но `docs search --doc-type <t>` дополнительно считает JSON-зеркала из
  `records/documents/`, поэтому `total` больше числа md-файлов. Для обзора
  бери `docs list --doc-type <t> --status <s> --origin document`; отсутствие
  статуса проверяй через `--status-missing` (это и есть зеркала без fm `status`).
- Неизвестные `--doc-type`/`--status` в `docs list` теперь дают диагностику
  `docs.unknown_type`/`docs.unknown_status` с guidance ([[bug-unknown-search-filter-silent-empty]] закрыт для list);
  `docs search` по-прежнему отвечает пустым результатом — сверяй имя типа с
  `todoc types list --root demo`.
- После прямой правки любого файла датасета обязательно `sync` — иначе
  индекс/`validate` разойдутся с файлом.
- Явный `doc_type` во front matter резолвится в себя
  (`rule_source: front-matter`), `unknown` больше не появляется ([[bug-fm-doc-type-unknown]]
  исправлен). Чтобы тип получил правила и шаблоны, объяви его в `.todoc/`.
- По умолчанию `--output json`; для человека — `--output table` или
  `--output markdown`.

## Границы

- Не менять `.todoc/` руками без необходимости: типы и правила — данные,
  правятся осознанно, каждый шаг — через `check-config`/`validate`.
- Никаких фоновых процессов, скрытой сети и `eval`; каждый шаг воспроизводим.
- Не удалять и не переименовывать репорт-документы и журналы; история —
  это часть знания (append-only для версий и репортов).
- Обновлённые счётчики и HOME-карта (`demo/projects/todoc/HOME.md`) — часть любого PR,
  меняющего структуру демо.
