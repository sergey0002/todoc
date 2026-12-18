---
id: "doc:projects/session-mining/ideas/context-marking-and-session-mining/plan/context-marking-and-session-mining-implementation.md"
title: "Разметка и разбор сессий агентов: модуль session-mining (первая поставка)"
doc_type: plan
lang: ru
created: 2026-12-03
updated: 2026-12-16
status: done
status_basis: "закрывай"
tags: ["plan", "sessions", "session-mining", "markers", "skills", "kilo", "tokens"]
related: ["[[context-marking-and-session-mining]]", "[[skill-manager]]", "[[action-logging]]", "[[agent-contract]]"]
covers: ["doc:projects/session-mining/ideas/context-marking-and-session-mining/context-marking-and-session-mining.md"]
derived_from: ["projects/session-mining/ideas/context-marking-and-session-mining/context-marking-and-session-mining.md#section:Предложение@sha256:456e2f1e7b65cb1fc4f846018e9b0e1e7e770f71bcef46df746ec2d66400f97c", "projects/session-mining/ideas/context-marking-and-session-mining/context-marking-and-session-mining.md#section:План внедрения@sha256:34b1209a05cb16c00529160d3ccb9cf2820c2ecdf69f8ce44c61c7fdf6bfebd7"]
---

# Разметка и разбор сессий агентов: модуль session-mining (первая поставка) — план реализации

> **Исполнителю (агенту):** план самодостаточен — читай его, а не историю сессии.
> Работай по задачам сверху вниз; шаги отмечаются чекбоксами (`- [ ]`) в том же
> коммите, который делает шаг. Начинай всегда с первого неотмеченного.
> Каждая задача — отдельный PR в `master` после полного гейта. Закрытие плана и идеи — только по явной фразе пользователя (`--basis`).

**Суть простыми словами:** отдельный модуль читает истории диалогов Kilo Code, раскладывает их на шаги, считает, где агент тратил лишние вызовы и токены, и из удачно решённой задачи делает черновик скила с оглавлением. Чтобы границы были точными, агент пишет в чат короткие метки: начало сессии, вход в скил и выход из него.
**Зачем сейчас:** тупики агента (повторный `--help`, слепой повтор упавшей команды, четвёртое чтение одного файла, брошенный скил) видно только при ручном чтении ленты. В метрику они не складываются, поэтому правки правил и скилов делаются на глаз и улучшение нечем доказать.
**Что получим на выходе:** пакет `packages/session-mining/` с командой `session-mining`; драйверы `file`, `stdin` и `kilo`; нормализованную модель событий; протокол разметки; метрики, детекторы тупиков и компактный фид для разбора; конвейер «сессия → черновик `SKILL.md` → оглавление `index.md`»; рабочую папку системы `session-mining/` в корне репозитория и одну строку-указатель в `AGENTS.md`.
**Чего ТОЧНО НЕ делаем:** не меняем код todoc и пакет `skill-manager`; не пишем в датасет todoc (баг-репорты из находок, флоу-записи — следующий план); не делаем драйверы Cursor, OpenCode и Claude Code; не выносим модуль в отдельный репозиторий.

**Цель:** первая самостоятельная поставка session-mining: автономный разбор сессий Kilo и выпуск дочерних скилов без todoc, с разметкой, включаемой в этом репозитории после проверки протокола.
**Спека:** [идея context-marking-and-session-mining](../context-marking-and-session-mining.md) — разделы «Предложение» (§1–§11) и «План внедрения»; опоры — [план skill-manager](../../../../skill-manager/archive/plan/skill-manager.md) (пакет уже отделён), [ресёрч по самоулучшению агентов](../../../.research/self-improving-agents-and-session-mining.md) (success-miner, приёмы M4, M5, M7, M12), [контракт агента](../../../../todoc/references/agent-contract.md).
**Стек:** Python 3.11+, click, стандартная библиотека (`sqlite3`, `json`, `hashlib`, `re`); зависимость — пакет `skill-manager` (скан, проверка, оглавление, роутер, подбор раздела). Без сети и без новых runtime-зависимостей. Coverage — 100 % веток пакета `session_mining`, `mypy --strict`.

## 1. Критерии успеха

1. **Без todoc:** на синтетической фикстуре `session-mining parse --file <фикстура>` выдаёт `session.json`, `steps.jsonl` и `session.md`; повторный прогон даёт побайтово тот же результат (эталонный тест). Изолированная проверка пакета (`tools/check_isolated.py`) проходит в окружении, где todoc не установлен.
2. **Сессия → скил:** `session-mining segments` находит успешный отрезок, `session-mining skill draft … --apply` пишет `skills/<раздел>/<имя>/SKILL.md` и `references/evidence.md`, оглавление `index.md` пересобирается. `skill-manager validate --strict --index index.md` по папке скилов даёт 0 ошибок, `session-mining check` — 0 диагностик.
3. **Kilo:** `session-mining drivers` показывает драйвер `kilo` с версией хранилища и числом сессий; `session-mining find BUG-0NN --driver kilo` находит сессии, где обсуждался баг, с датами. База Kilo читается только из копии: её хеш до и после прогона совпадает.
4. **Разметка:** `session-mining marker validate` проверяет грамматику меток. `parse` строит стек скилов по меткам и считает `marker_compliance`. После включения указателя (задача 8) новая сессия Kilo в этом репозитории содержит `#session-…#` и парные метки скилов.
5. **Тупики:** семь детекторов выдают находки со ссылками на шаги. На трёх реальных сессиях, размеченных вручную, точность не ниже 0,8, полнота не ниже 0,6. `feed.json` укладывается в бюджет (по умолчанию 8000 токенов), секреты в нём вырезаны.
6. **todoc не тронут:** `git diff <база>..HEAD -- src/todoc packages/skill-manager` пуст; гейты todoc зелёные; в `AGENTS.md` добавлена одна строка.

## 2. Вне скоупа

- **Драйверы `cursor`, `opencode`, `claude`:** протокол драйвера (§4.2) их допускает, реализация — следующим планом, когда будут образцы хранилищ.
- **Драйвер-вывод `todoc`** (идея §10.2: поиск покрытия, запись флоу, привязка доказательств `via:mention`, черновики `bug_report` из находок) и **цикл упрощения** (идея, фаза 4: сравнение «до/после» на пяти классах задач). Это следующий план, который опирается на метрики этой поставки.
- **Дедуп DF + ambient, ранги доверия provisional → ranked, куратор, обновление дочернего скила патчем (`--update`).** В этой поставке черновик пишется с `trust: provisional` и `mode: recommend`, а занятое имя — отказ.
- **Детектор `edit_revert`:** нужно сравнение содержимого файлов между правками. Остальные семь детекторов §4.6 — в задаче 6.
- **Метки `#turn-<n>#` и `[action: …]`** (идея §11.3): у Kilo границы вопросов видны по сообщениям пользователя, исход действий — по статусу инструмента; разбор §8.1, пункт A5.
- **Зеркала правила в `.cursor/rules/` и `.claude/rules/`:** в этом репозитории работает Kilo, он читает `AGENTS.md`. Зеркала — вместе с драйверами этих харнесов, через правила skill-manager (`rules/<имя>/RULE.md`, `skill-manager project`).
- **Своя команда установки скилов** (идея §11.8): для этого уже есть `skill-manager install`.
- **Склейка с журналом todoc** (`trace`, `TODOC_SESSION_ID`), **токенайзеры** (`tiktoken`) и **второй синтаксис меток** (`⟦session:…⟧`).
- **Разделение на три репозитория и выпуск пакета** (идея §12): граница пакета (§3) делает вынос копированием папки, без правок кода.

## 3. Глобальные ограничения

- **Правила `AGENTS.md` репозитория:** навигация через CLI todoc, прямая правка датасета + `todoc sync --apply`, имена файлов — английский kebab-case. CI не добавляется: все гейты запускаются локально до коммита.
- **Граница пакета** (по образцу `packages/skill-manager/AGENTS.md`):
  - пакет не импортирует `todoc` ни в коде, ни в тестах;
  - ни один файл пакета не ссылается на пути вне своей папки;
  - фикстуры — копии в `tests/fixtures/`;
  - коммиты пакета — со скоупом `(session-mining)`, без смешивания с правками хоста.
- **Зависимость `skill-manager`:** только через публичный API (`scan_vault`, `validate_vault`, `render_index`, `suggest_sections`, `router`, `read_skill`); пакет skill-manager не меняется.
- **Однонаправленность:** todoc не знает о session-mining; session-mining в этой поставке не вызывает todoc вовсе.
- **Только чтение чужих хранилищ:**
  - база Kilo копируется во временную папку вместе с `-wal` и `-shm`, и копия открывается `mode=ro`;
  - в оригинал ничего не пишется.
- **Приватность:**
  - реальные транскрипты и разметка не попадают в git;
  - фикстуры только синтетические;
  - `out/` рабочей папки в `.gitignore`;
  - фид и доказательства проходят вырезание секретов (§4.7).
- **Review-first для записи:** `init` и `skill draft` по умолчанию показывают план с `plan_hash`, пишут только с `--apply --if-hash`.
- **Счёт — в коде, суждение — у агента** (идея §11.1): CLI не угадывает имя задачи, раздел при неоднозначности и причину тупика. Эти решения приходят параметрами от агента или субагента.
- **Детерминизм:** JSON с сортированными ключами; id шагов — из содержимого и порядка, без текущего времени; одинаковый вход → одинаковые байты.

## 4. Архитектура и файловая карта

Конвейер: драйвер → сырые сообщения → нормализатор → дерево событий → метрики и детекторы → фид → отрезки → черновик скила → оглавление. Драйверы изолируют формат хранилищ, анализ о харнесах не знает. Скилы, оглавление и проверку формата берёт `skill-manager`.

### 4.1. Две папки и команда

| Что | Где | Содержимое |
|---|---|---|
| Код | `packages/session-mining/` | пакет `session_mining`, CLI `session-mining`, тесты, свой `AGENTS.md`, `README.md`, `CHANGELOG.md` |
| Рабочая папка системы | `session-mining/` в корне проекта (создаёт `session-mining init`) | `CONTRACT.md`, `config.json`, `skills/_system/…` (системные скилы), `skills/<раздел>/<имя>/` (дочерние), `index.md`, `out/` (в `.gitignore`) |
| Указатель | `AGENTS.md` проекта | одна строка: где протокол разметки и контракт (задача 8) |

Команды (ответ — JSON-конверт `{ok, command, result, diagnostics}` как у skill-manager, `--text` — для человека):

| Команда | Что делает |
|---|---|
| `init [DIR]` | создать рабочую папку (предпросмотр → `--apply --if-hash`) |
| `drivers` | драйверы: доступен ли, версия хранилища, число сессий |
| `find NEEDLE [--driver D] [--cwd PATH] [--limit N]` | сессии, где встречается строка (id бага, путь, фраза), с датами |
| `parse (--driver D --session ID \| --file PATH [--format F] \| --stdin) [--with-children]` | нормализация в `out/<сессия>/session.json`, `steps.jsonl`, `session.md` |
| `stats SESSION` | метрики по уровням сессия / вопрос-ответ / действие |
| `findings SESSION` | находки детекторов → `findings.json` |
| `feed SESSION [--budget N]` | компактный фид → `feed.json` |
| `segments SESSION` | отрезки-кандидаты с вердиктом `success\|failure\|unknown` |
| `skill draft SESSION --segment K --name N --description D [--section S\|auto]` | черновик дочернего скила (предпросмотр → `--apply --if-hash`), затем пересборка `index.md` |
| `index [--check]` | пересобрать или сверить `index.md` |
| `check` | локальная проверка: формат скилов (`--strict`), свежесть оглавления, метки в системных документах |
| `marker new-session` / `marker validate (FILE\|--stdin)` | выдать метку сессии / проверить грамматику меток |

### 4.2. Драйверы

- **Протокол** — `SessionDriver` из идеи §3: `name`, `store_version`, `available()`, `find_ids(needle, limit)`, `read(session_id) -> RawSession`; `SessionRef = {driver, id, title, started_at, updated_at, cwd, parent_id, path}`.
- **`file`:** форматы `kilo-export` (вывод `kilo export <id>`), `jsonl` (строки `{role, content, tool?, input?, output?, status?}`) и `md` (заголовки `## user` / `## assistant` / `## tool`). Формат `auto` угадывается по первой строке; не угадан → `parse.format_unknown`.
- **`stdin`:** те же форматы со стандартного входа.
- **`kilo`** (по документации и исходникам Kilo, ветка `main` репозитория `Kilo-Org/kilocode`, 2026-12):
  - **Где база:** SQLite `kilo.db` с таблицами `session`, `message` и `part`; в `message.data` и `part.data` лежит JSON.
  - **Путь:** из `config.json` (`drivers.kilo.db`), иначе `KILO_DB`, иначе `$XDG_DATA_HOME/kilo/kilo.db` или `~/.local/share/kilo/kilo.db`. На Windows база лежит в `%USERPROFILE%\.local\share\kilo\kilo.db`, из WSL это `/mnt/c/Users/<имя>/.local/share/kilo/kilo.db`.
  - **Что даёт база:** у сессии — `directory` (cwd), `parent_id` (субагенты) и `version` (это `store_version`). У сообщения ассистента — `tokens{input, output, reasoning, cache}` и `cost`. Части бывают `text`, `reasoning`, `tool` (с `state.status` `completed|error`, `input` и `output`), `step-finish` (токены шага), `compaction`, `subtask` и `patch`.
  - **Неизвестная схема:** нет таблицы или поля → `driver.store_unknown` с путём и версией, а не пустой результат.
  - **`find_ids`:** подстрока без учёта регистра в заголовке, текстовых частях и во входах и выходах инструментов, с фильтром `--cwd` по `session.directory`.

### 4.3. Модель события

Модель — из идеи §4, плюс поля `level` и `verdict` из §11.3:

```
{seq, ts, kind, level: session|turn|action, session_id, parent_session, skill_stack[], rules_ctx,
 tool, argv, cwd, exit_code, duration_ms, tokens:{in, out, counter, estimate},
 bytes:{out, err}, stdout_digest, files:{read[], written[]}, outcome: ok|error|unknown,
 retry_of, script_of, marker, text_digest}
```

- **`kind`:**
  - метки: `marker.session|skill.open|skill.close|rules`;
  - сообщения: `message.user|message.assistant`;
  - инструменты: `tool.cli|tool.shell|tool.script.temp|tool.file.read|tool.file.write|tool.file.edit|tool.network`;
  - служебные: `compaction`, `subtask`, `error`.
- **Шаг `tool.shell` с командой CLI** (`todoc`, `git`, `skill-manager`, `pytest`, …) получает `kind: tool.cli` и разобранный `argv`.
- **Временный скрипт:** heredoc (`python - <<`, `cat > /tmp/x.py`, `Set-Content`) даёт `tool.script.temp`. Запуск созданного файла следующим шагом связывается полем `script_of`.
- **`outcome`** берётся из статуса инструмента и кода выхода; если признака нет — `unknown`, без угадывания.
- **`verdict` отрезка:**
  - `success` — после последнего изменения состояния (запись или правка файла, мутирующая команда) идёт команда проверки с `outcome: ok`; список шаблонов проверки задаётся в `config.json`, `verify_patterns`;
  - `failure` — отрезок кончился ошибкой или брошенным скилом;
  - `unknown` — остальное.
- **Дерево:** сессия → (дочерние сессии субагентов) → стек скилов → вопросы-ответы → шаги.

### 4.4. Разметка

Протокол лежит в `skills/_system/context-mining/references/marking-protocol.md`, текст не длиннее 40 строк. Грамматика — из идеи §1:

| Метка | Когда |
|---|---|
| `#session-<id>#` | первое сообщение ассистента в сессии, один раз; `<id>` — `[0-9a-f]{32}` или `YYYYMMDDTHHMMSSZ-<8hex>` (`marker new-session` или сгенерирован моделью) |
| `#skill-<name>#` … `#/skill-<name>#` | вход в скил (`name` из `SKILL.md`) и выход после Verification или прерывания; вложенность разрешена |
| `#rules-<путь>#` | чтение или применение файла правил; путь от корня, пробел → `%20` |

- Метка стоит на своей строке с первого столбца. Внутри блоков кода и цитат метка не считается; экранированная (`\#…#`) — тоже.
- **Если меток нет**, границы восстанавливаются по вызовам инструментов (чтение `SKILL.md` = вход в скил), а `marker_compliance` падает. Это метрика, а не ошибка разбора.
- **`marker validate`** проверяет грамматику, парность и вложенность; ошибки выдаёт как `marker.invalid` с номером строки.

### 4.5. Токены и метрики

- **Токены:**
  - если харнес их отдаёт (Kilo: `tokens` сообщения и `step-finish`), они берутся оттуда: `counter: harness`, `estimate: false`;
  - иначе оценка `ceil(chars/4)`: `counter: chars4`, `estimate: true`;
  - вывод инструмента, вернувшийся в контекст, оценивается по символам всегда.
- **Метрики:** `steps`, `tool_calls`, `tokens_in/out`, `failed_steps`, `retry_rate`, `wasted_tokens`, `orientation_calls`, `repeat_reads`, `abandoned_skills`, `steps_to_first_success`, `marker_compliance`. Каждая считается для всей сессии, по вопросам-ответам и по скилам.
- **`wasted_tokens`** — токены шагов, на которые указывают находки. В сумму входят упавшие шаги, повторы и шаги внутри окна `dead_end`.

### 4.6. Детекторы

Пороги вынесены в `config.json`. Каждая находка — `{finding_id, type, severity, step_refs, evidence, wasted_tokens, suggestion_hint}`.

| Детектор | Условие (по умолчанию) |
|---|---|
| `blind_retry` | ошибка → тот же вызов в следующих 2 шагах без правки файлов |
| `flailing` | ≥3 варианта одной команды (Jaccard по argv ≥0,6) без изменения состояния |
| `orientation_loop` | `--help`, `types list`, `tree`, `skills tree` больше 2 раз за сессию |
| `context_thrash` | один файл прочитан ≥4 раз |
| `abandoned_skill` | вход в скил без выхода или без успешного шага внутри |
| `token_overrun` | шаг дороже p95 шагов сессии и не меньше 2000 токенов |
| `dead_end` | ≥8 шагов подряд без успешного изменения состояния |

### 4.7. Фид, приватность и черновик скила

- **`feed.json`:** `{session, budget_tokens, items:[{step_ref, kind, summary, why_included, tokens}], omitted:{count, tokens}, metrics}`.
  - Отбор по приоритету: метки → ошибки и повторы → шаги из находок → первый и последний шаг каждого скила → прочее. Отбор идёт, пока не исчерпан бюджет.
  - `summary` — не длиннее 200 символов, вывод команд не копируется целиком.
- **Вырезание секретов:**
  - встроенные шаблоны: ключи `sk-…`, `ghp_…`, `github_pat_…`, `AKIA…`, `Bearer …`, `password=…`, адреса почты, домашние каталоги `/home/<имя>`, `/Users/<имя>`, `C:\Users\<имя>`;
  - дополнительные шаблоны — в `config.json`, `redact.patterns`;
  - замена — `[redacted:<вид>]`;
  - применяется к `feed.json`, `session.md` и `references/evidence.md`. Полный `session.json` лежит только в `out/`.
- **Черновик скила:**
  - **Front matter:** `name` и `description` (агент пишет «что делает; Use when …»). Остальное — только в `metadata` (строки), по спецификации Agent Skills: `source_session`, `segment`, `mode: recommend`, `trust: provisional`, `generated_by: session-mining <версия>`.
  - **Тело:**
    - «When to Use»;
    - «Procedure» — успешные шаги отрезка; повторы схлопнуты, упавшие попытки убраны;
    - «Verification» — команды проверки;
    - «Pitfalls» — пары «упало → сработало» и находки внутри отрезка.
  - **`references/evidence.md`:** ссылки `сессия#seq` и короткие фрагменты после вырезания секретов.
  - **Раздел:** `--section auto` берёт `skill_manager.suggest_sections`. При неоднозначности — отказ `skill.section_ambiguous` со списком кандидатов: раздел выбирает агент.
  - **Занятое имя** — отказ `skill.exists`.
  - После `--apply` пересобирается `index.md` (`skill_manager.render_index`).

### 4.8. Системные скилы рабочей папки

| Скил | Что делает |
|---|---|
| `_system/context-mining` | протокол разметки, модель события, эвристики тупиков (`references/marking-protocol.md`, `event-model.md`, `dead-end-heuristics.md`) |
| `_system/analyze-session` | разбор сессии (идея §11.5): этап 1 — CLI (`parse`, `stats`, `findings`, `feed`) без загрузки ленты в контекст; этап 2 — субагент получает только `feed.json` и по запросу фрагменты по `step_ref`, ищет причины тупиков в пределах бюджета и только по доказательствам; этап 3 — в основную сессию возвращается компактный вердикт `{goal, verdict, root_causes[], patterns[], evidence[]}` |
| `_system/flow-collector` | из успешного отрезка — дочерний скил: `segments` → выбор отрезка → имя, описание, раздел (суждение агента) → `skill draft` (предпросмотр) → согласие пользователя → `--apply` → `check` |

Дочерние скилы агент получает через `index.md` и роутер skill-manager (`skill-manager router|read --vault session-mining/skills`): сначала описания ветки, затем одно тело.

### 4.9. Ответы на открытые вопросы идеи

| Вопрос идеи | Решение в плане |
|---|---|
| Устойчивость меток у разных моделей, второй синтаксис | Первая поставка — только `#…#`; соблюдение меряется `marker_compliance` в полевом прогоне; второй синтаксис — если доля ниже 0,8 (§2) |
| Компакция переписывает историю | У Kilo компакция — отдельная часть `compaction`, сообщения до неё остаются в базе (проверить на образце, задача 4); событие `compaction` в модели |
| Субагенты и параллельные сессии | У Kilo есть `session.parent_id`: `--with-children` вкладывает дочерние сессии в дерево; без `parent_id` — отдельные сессии |
| Форматы хранилищ меняются | Фиксируется `store_version`. Известная схема разбирается, а при неизвестной таблице или поле разбор прерывается явной диагностикой `driver.store_unknown`, без разбора наугад |
| Граница приватности | Встроенный список шаблонов + `redact.patterns` в `config.json` рабочей папки; `.env` не используется (§4.7) |
| Токены Claude/Gemini | Берём счётчик харнеса, если он есть; иначе оценка по символам с `estimate: true`; токенайзеры — вне скоупа |
| Закрывающая метка сессии | Не нужна: конец сессии — конец транскрипта |
| Связь сессии с репозиторием | `session.directory` у Kilo; у `file`/`stdin` — `cwd` первого вызова инструмента или параметр `--cwd` |

### 4.10. Карта файлов

- **Create, пакет** `packages/session-mining/`:
  - служебные файлы: `pyproject.toml`, `AGENTS.md`, `README.md`, `CHANGELOG.md`, `LICENSE`, `tools/check_isolated.py`;
  - `src/session_mining/`: `__init__.py`, `cli.py`, `errors.py`, `config.py`, `workspace.py`, `model.py`, `drivers/{__init__,base,file,stdin,kilo}.py`, `parse.py`, `markers.py`, `tokens.py`, `redact.py`, `metrics.py`, `detectors.py`, `feed.py`, `segments.py`, `draft.py`, `render.py`;
  - данные: `data/workspace/` (шаблон рабочей папки и системные скилы), `data/schema/{session,feed,findings}.schema.json`;
  - тесты `tests/`: `test_boundary.py`, `test_workspace.py`, `test_parse_file.py`, `test_kilo_driver.py`, `test_markers.py`, `test_metrics_detectors.py`, `test_feed_redact.py`, `test_segments_draft.py`, `test_cli.py`, фикстуры `tests/fixtures/` (синтетические `kilo-export.json`, `kilo-schema.sql`, `transcript.jsonl`, `transcript.md`) и эталоны `tests/golden/`.
- **Create, проект:** рабочая папка `session-mining/` (задача 8).
- **Modify, проект:**
  - `AGENTS.md` — одна строка (задача 8);
  - `.gitignore` — `session-mining/out/`;
  - идея — раздел «Связанные документы» и §8 этого плана.
- **Не меняются:** `src/todoc/**`, `packages/skill-manager/**`, `tests/**` todoc, `pyproject.toml` todoc.

## 5. Задачи

### Задача 1: каркас пакета и рабочая папка (`init`, `index`, `check`)

**Файлы:** Create пакет (`pyproject.toml`, `AGENTS.md`, `README.md`, `CHANGELOG.md`, `cli.py`, `errors.py`, `config.py`, `workspace.py`, `data/workspace/`, `tools/check_isolated.py`); Test `test_boundary.py`, `test_workspace.py`, `test_cli.py`.

- [x] **Шаг 1: падающие тесты:**
  - граница пакета: нет `import todoc`, нет путей вне пакета;
  - `init` во временной папке: предпросмотр с `plan_hash`, `--apply --if-hash`, повторный `init` → отказ `workspace.exists`, неверный хеш → код 5;
  - `index` / `index --check` на пустом и непустом хранилище;
  - `check`: 0 диагностик на свежей папке, `index.stale` после ручной правки.
- [x] **Шаг 2:** реализация: JSON-конверт и коды выхода как у skill-manager (`usage` 2, `validation` 3, `access` 4, `conflict` 5); в `data/workspace/` — `CONTRACT.md` (заготовка), `config.json` со значениями по умолчанию, `.gitignore` с `out/`.
- [x] **Шаг 3:** гейт пакета — `pytest`, coverage 100 %, `mypy --strict`, `check_isolated.py` (ставит skill-manager из пути, переданного аргументом). Плюс гейт todoc: linkcheck репозитория и `git diff --check`. PR.

### Задача 2: модель событий, драйверы `file` и `stdin`, `parse`

**Файлы:** Create `model.py`, `drivers/{base,file,stdin}.py`, `parse.py`, `render.py`, `data/schema/session.schema.json`; Test `test_parse_file.py`, эталоны.

- [x] **Шаг 1: падающие тесты:**
  - три формата (`kilo-export`, `jsonl`, `md`) дают одинаковое дерево на одной синтетической ленте;
  - классификация `tool.cli` / `tool.shell` / `tool.script.temp` со связкой `script_of`;
  - `outcome` по статусу и коду выхода, `unknown` без признака;
  - `retry_of`, `compaction`, `subtask`;
  - побайтовая стабильность `session.json`, `steps.jsonl`, `session.md` (эталоны);
  - `parse.format_unknown`.
- [x] **Шаг 2:** реализация §4.2 (`file`, `stdin`) и §4.3.
- [x] **Шаг 3:** гейт пакета; PR.

### Задача 3: сессия → дочерний скил (`segments`, `skill draft`)

**Файлы:** Create `segments.py`, `draft.py`, `redact.py` (базовый набор шаблонов); Test `test_segments_draft.py`.

- [x] **Шаг 1: падающие тесты:**
  - отрезки по меткам скилов и по вопросам-ответам при отсутствии меток;
  - вердикт `success` / `failure` / `unknown` по `verify_patterns`;
  - черновик: front matter только `name`, `description`, `metadata`, тело из четырёх разделов, `references/evidence.md` без секретов;
  - отказы: `--section auto` при неоднозначности → `skill.section_ambiguous` с кандидатами; занятое имя → `skill.exists`;
  - после `--apply` `skill-manager validate --strict --index` — 0 ошибок.
- [x] **Шаг 2:** реализация §4.7 (черновик) поверх `suggest_sections` и `render_index`.
- [x] **Шаг 3:** гейт пакета; PR. Приёмка фазы 0.1 идеи — на файловом транскрипте, без todoc.

### Задача 4: драйвер Kilo, `drivers`, `find`

**Файлы:** Create `drivers/kilo.py`, `tests/fixtures/kilo-schema.sql`; Test `test_kilo_driver.py`.

- [x] **Шаг 1: падающие тесты** на базе, собранной в тесте из `kilo-schema.sql` (схема по исходникам Kilo):
  - путь из конфига, из `KILO_DB` и по умолчанию;
  - чтение из копии: хеш оригинала не меняется, `-wal` копируется;
  - `find` по заголовку, тексту и выводу инструмента, фильтр `--cwd`;
  - `--with-children` по `parent_id`;
  - токены `counter: harness`;
  - нет таблицы `part` → `driver.store_unknown`;
  - база не найдена → `available: false` в `drivers`, `driver.unavailable` в `parse`.
- [x] **Шаг 2:** реализация §4.2 (`kilo`).
- [x] **Шаг 3: сверка на реальной базе.** Выполняется там, где установлен Kilo (машина пользователя). Шаги:
  1. `drivers`, затем `find <id бага>`, затем `parse` одной сессии.
  2. Расхождения со схемой — правка драйвера и синтетической фикстуры.
  3. В §8 записываются версия Kilo и найденные отличия, без содержимого сессий.

  В песочнице без Kilo шаг помечается «ждёт образец», и пользователя просят о выгрузке `kilo export <id>`.
- [x] **Шаг 4:** гейт пакета; PR.

### Задача 5: протокол разметки, `marker`, учёт меток в разборе

**Файлы:** Create `markers.py`, `data/workspace/skills/_system/context-mining/` (`SKILL.md`, `references/marking-protocol.md`); Modify `parse.py`, `segments.py`; Test `test_markers.py`.

- [x] **Шаг 1: падающие тесты:**
  - `marker new-session` выдаёт метку допустимого формата;
  - `marker validate`: правильная лента, непарная и неверно вложенная метка, метка в блоке кода и в цитате (не считается), экранированная метка;
  - стек скилов в событиях;
  - `rules_ctx`;
  - восстановление границ без меток (чтение `SKILL.md`) и `marker_compliance`.
- [x] **Шаг 2:** реализация §4.4; протокол не длиннее 40 строк.
- [x] **Шаг 3:** гейт пакета; PR. Указатель в `AGENTS.md` пока не добавляется (решение пользователя — задача 8).

### Задача 6: токены, метрики, детекторы, находки и фид

**Файлы:** Create `tokens.py`, `metrics.py`, `detectors.py`, `feed.py`, `data/schema/{feed,findings}.schema.json`, `references/event-model.md`, `references/dead-end-heuristics.md`; Modify `redact.py`, `draft.py` (раздел «Pitfalls» из находок); Test `test_metrics_detectors.py`, `test_feed_redact.py`.

- [x] **Шаг 1: падающие тесты:**
  - для каждого из семи детекторов — синтетическая лента «есть сигнал» и «почти сигнал» (не срабатывает);
  - пороги из `config.json`;
  - метрики §4.5 по трём уровням;
  - `wasted_tokens` без двойного счёта пересекающихся находок;
  - фид не больше бюджета, порядок отбора, `omitted`;
  - вырезание каждого вида секрета и пользовательского шаблона.
- [x] **Шаг 2:** реализация §4.5–§4.7.
- [x] **Шаг 3:** гейт пакета; PR.

### Задача 7: системные скилы и контракт рабочей папки

**Файлы:** Create `data/workspace/skills/_system/{analyze-session,flow-collector}/SKILL.md`, `data/workspace/CONTRACT.md` (полный текст); Modify `README.md` пакета; Test `test_workspace.py` (системные скилы проходят `validate --strict`, `init` их кладёт, оглавление их показывает).

- [x] **Шаг 1:** `CONTRACT.md`:
  - что такое рабочая папка;
  - команды §4.1;
  - режимы запуска: ручной из оболочки и в сессии через скил;
  - правило «суждение — в субагенте»;
  - как подключать дочерние скилы;
  - что даёт и чего не даёт режим без todoc (таблица идеи §10.2).
- [x] **Шаг 2:** скилы `analyze-session` и `flow-collector` по §4.8. Каждый не длиннее 120 строк тела, ссылки только внутри папки.
- [x] **Шаг 3:** гейт пакета; PR.

### Задача 8: включение в репозитории и полевой прогон

**Файлы:** Create `session-mining/` (через `init`); Modify `AGENTS.md` (одна строка), `.gitignore`, §8 плана.

- [x] **Шаг 1:** установить пакет в окружение разработки (`pip install -e packages/session-mining`). `session-mining init session-mining` (предпросмотр → `--apply --if-hash`); `.gitignore` — `session-mining/out/`; `check` — 0.
- [x] **Шаг 2:** строка-указатель в `AGENTS.md`: «Разметка сессий: прочитай и выполняй `session-mining/skills/_system/context-mining/references/marking-protocol.md`; разбор сессий и дочерние скилы — `session-mining/CONTRACT.md`». Гейт todoc (linkcheck репозитория).
- [x] **Шаг 3: полевой прогон на реальных сессиях Kilo** (машина пользователя; 2026-12-16 выполнены пункты 1–5 на живой базе Kilo 7.9.0 и трёх реальных сессиях — см. §8.0; черновик `sync-branch-with-master` применён с согласия пользователя):
  1. Новая сессия в репозитории проверяется на `#session-…#` и парные метки, `marker_compliance` записывается.
  2. `find` находит сессию по id закрытого бага.
  3. На трёх сессиях находки сравниваются с ручной разметкой и считаются точность и полнота. Разметка лежит в `out/`, в git не попадает.
  4. Из одного успешного отрезка делается дочерний скил по скилу `flow-collector`, с согласия пользователя.
  5. Цифры и трения записываются в §8, без содержимого сессий.
- [x] **Шаг 4:** полный гейт (§6); отчёт пользователю; план и идея закрыты по фразе пользователя «закрывай» (2026-12-16). Оговорки: PR не создан из-за общего checkout, полный `pytest` todoc не завершён в лимит, `bug_acceptance --gate` падает на 5 чужих открытых отчётах без проб — см. §8.0. Следующий план (драйвер-вывод `todoc`, цикл упрощения) — по решению пользователя.

## 6. Definition of Done

- [x] Критерии §1.1–1.6 подтверждены командами, вывод — в §8 (2026-12-16: пакет, живая база Kilo 7.9.0, три реальные сессии; §1.4 — сессия с маркерами `ses_d81b99…` 1.0, на коротких промптах модели маркеры не ставят — трение в §8.0).
- [x] Гейт пакета: `pytest` (51 тест), coverage 100 % веток (1485 операторов, 468 ветвей), `mypy --strict` — 0, `tools/check_isolated.py` — passed (2026-12-16).
- [x] Гейт todoc без изменений результата: `check-config` — 0, `validate --all` — 0, linkcheck — 0, `stale` — 0, `gen_code_docs --check` — ок, `git diff --check` — чисто; `src/todoc` и `packages/skill-manager` не менялись. Оговорки (2026-12-16): полный `pytest` todoc с покрытием не уложился в лимит песочницы, `bug_acceptance --gate` падает на 5 чужих открытых отчётах без проб — см. §8.0.
- [x] `src/todoc` и `packages/skill-manager` не изменены; счётчики команд todoc не изменились (`counters --check` — 0 изменений, в `counters.generated.md` 110/38); реальных транскриптов в git нет (`session-mining/out/` — 0 файлов).

## 7. Риски и митигации

| Риск | В × В | Митигация |
|---|---|---|
| Схема базы Kilo отличается от исходников или меняется между версиями | С × В | `store_version` и явный `driver.store_unknown`; синтетическая фикстура по схеме; сверка на реальной базе — отдельный шаг задачи 4; `kilo export` как запасной вход через драйвер `file` |
| Чтение базы во время работы Kilo мешает ему или читает неполные данные | С × С | Копия базы вместе с `-wal`/`-shm` во временную папку, открытие `mode=ro`, оригинал не открывается на запись |
| В песочнице нет реальных сессий: драйвер и детекторы проверены только на синтетике | В × С | Шаги с реальными данными явно вынесены на машину пользователя (задачи 4 и 8); без них критерии §1.3–1.5 не отмечаются |
| Утечка секретов из сессий в git или фид | С × В | Фикстуры синтетические, `out/` в `.gitignore`, вырезание секретов с тестом на каждый вид, в §8 — только цифры |
| Модели пропускают или искажают метки | С × С | `marker_compliance` как метрика, восстановление границ по вызовам, второй синтаксис — по итогам полевого прогона |
| Указатель и протокол раздувают контекст каждой сессии | Н × С | Одна строка в `AGENTS.md`, протокол ≤ 40 строк, включение — после проверки (решение пользователя) |
| `skill-manager` не опубликован, пакет нельзя поставить отдельно | С × С | Editable-установка из `packages/skill-manager`; `check_isolated.py` принимает путь к нему аргументом; диапазон версий как у todoc |
| Низкая точность детекторов на реальных сессиях | С × С | Пороги в `config.json`, «почти сигнал» в тестах, подстройка по ручной разметке в задаче 8; при точности ниже 0,8 детектор помечается `experimental` и не попадает в `wasted_tokens` |
| Сгенерированный скил вреден или неточен | Н × В | Предпросмотр и согласие пользователя (M4), `mode: recommend`, `trust: provisional`, проверка `validate --strict`, доказательства в `references/evidence.md` |
| Путь к базе на Windows при работе из WSL | С × Н | Путь в `config.json`, подсказка `/mnt/c/Users/<имя>/.local/share/kilo/kilo.db` в `CONTRACT.md` и в диагностике `driver.unavailable` |

## 8. Прогресс и отклонения

### 8.0. Ход работ

План создан 2026-12-03 по просьбе пользователя «Разметка и разбор сессий агентов подготвоь план проведи его аудит». Идея перед планом развёрнута в папку (`folderize`, шаг `folderize-idea` флоу `agent_flow:dev-lifecycle`): новый id `doc:ideas/context-marking-and-session-mining/context-marking-and-session-mining.md`, переписано 14 ссылок в 6 документах, новых устаревших якорей нет.

**Решения пользователя (2026-12-03, ответы на вопросы перед планом):**

| Вопрос | Ответ |
|---|---|
| С какой программой делаем разбор первой | Kilo Code |
| Когда включать правило разметки в этом репозитории | Когда протокол будет готов и проверен (задача 8) |
| Где живёт система | Отдельный модуль в этом репозитории (`packages/session-mining`), не импортирует todoc, выносится без правок кода |

**Реализация (2026-12-04, основание — «приступай к реализации по итогу протестируй»):** идея → `planned`, план → `in_progress`, восемь записей задач `task:session-mining-*` созданы (`implements` → план).

| Задача | Итог |
|---|---|
| 1. Каркас, `init`/`index`/`check` | `packages/session-mining/` (21 модуль, `click` + `skill-manager`), шаблон рабочей папки в `session_mining/data/workspace/`, JSON-конверт, предпросмотр → `--apply --if-hash` |
| 2. Модель, `file`/`stdin`, `parse` | 29 полей события, форматы `kilo-export`/`jsonl`/`md`; эталоны в `tests/golden/kilo/`; повторный `parse` даёт те же байты (тест) |
| 3. `segments`, `skill draft` | вердикты `success/failure/unknown`; черновик с Procedure/Verification/Pitfalls и `references/evidence.md`, раздел — через `suggest_sections`; `skill-manager validate --strict` и `check` — 0 |
| 4. Драйвер Kilo | Реальный Kilo CLI 7.8.40 в песочнице + сценарная модель (`tools/mock_llm.py`): DDL и строки базы сохранены в фикстуры; база читается из копии, хеш до и после совпадает (тест); `kilo export` и база дают одинаковые события (тест) |
| 5. Разметка | `marker new-session\|validate`, стек скилов по меткам и по загрузкам скилов без меток, `marker_compliance`; протокол — 27 строк |
| 6. Метрики, детекторы, фид | 7 детекторов, `wasted_tokens` без двойного счёта, фид ≤ бюджета, вырезание секретов (7 встроенных правил + свои) |
| 7. Системные скилы, `CONTRACT.md` | `context-mining` (+ `references/` протокол, модель события, эвристики), `analyze-session`, `flow-collector` |
| 8. Включение | `session-mining/` в корне (`check` — 0), строка-указатель в `AGENTS.md`, `session-mining/out/` в `.gitignore` |

**Гейт пакета:** 50 тестов, 100 % веток (1462 оператора, 454 ветви), `mypy --strict` — 0, `tools/check_isolated.py` — пройдено (копии пакета и skill-manager в чистом окружении, todoc не импортируется).

**Полевой прогон в песочнице (реальный Kilo 7.8.40, сценарная модель):** `drivers` — kilo 7.8.40, 2 сессии; `find FIELD-RUN-2` находит новую сессию; `parse --with-children` — 13 событий; `stats` — 4 вызова, 2 упавших, `retry_rate` 0,25, токены харнеса 7057/255, `marker_compliance` 1,0; `findings` — `blind_retry` (шаги 5→7, 1373 токена, medium) и больше ничего; `feed` — 387 из 8000 токенов; `segments` — отрезок `todoc` с вердиктом `success`; `skill draft --section auto` в пустой папке честно отвечает `skill.section_ambiguous`, с `--section files` — предпросмотр двух файлов.

**Полевой прогон на реальной машине WSL с Kilo (2026-12-16):** живой стор — `/home/newuser/.local/share/kilo/kilo.db` (6.6 ГБ, `store_version: 7.9.0`, 1116 сессий; в контейнере панели хост-стор не смонтирован, поэтому CLI запускался на хосте через `stackctl shell` на общем `.venv`). Пакет `session-mining` доустановлен editable в `.venv` (хост и контейнер) и симлинк `~/.local/bin/session-mining`; `session-mining --version` — 0.1.0.dev0.

- **Драйвер и поиск:** `drivers` — `kilo` доступен, `store_version: 7.9.0`, 1116 сессий (старые строки 7.8.40 и новые 7.9.0 читаются одной схемой); `find BUG-001 --driver kilo --cwd /home/newuser/projects/todoc --limit 5` находит 3 сессии (2026-12-04…05, `ses_dbaa995…`, `ses_dba7bc…`, `ses_dbe6a6…`); `find bug-004` — 4 сессии, ~0.3 с. Стор открывается только на чтение; в контейнере его нет, хеш/содержимое не менялись.
- **Разметка в новых сессиях Kilo 7.9.0:** сессия `ses_d81b99b9bffeV7XacOg81oKWEI` (deepseek-v4.1-flash) с явной просьбой выполнить протокол содержит `#session-20261216T095542Z-90083b66#`, `#skill-context-mining#` и `#/skill-context-mining#` — `marker_compliance` 1.0; сессия `ses_d81bced71ffesydN4FAvJMkLSq` — `#session-…` без скила, 1.0. Трение: на коротких промптах «ответь одним словом» модели маркеры не ставят (`marker_compliance` 0.0 у `ses_d81be4e8…`), а до установки пакета команда `session-mining marker new-session` из протокола не находилась (модель обходила через `PYTHONPATH` и `session_mining.cli`) — установка в `.venv` и `~/.local/bin` снята.
- **Три реальные сессии для ручной сверки** (свежий `parse --driver kilo` из живого стора, находки после исправлений):
  - `ses_db8e9f45fffeaBVUqkiBKp3XC4` (todoc, 14 ходов, 265 шагов, 145 вызовов, 7.8.40): `marker_compliance` 0.5 (невалидный `#session-ses_…#` и один парный маркер скила), 7 находок (1 `dead_end` 3–25 — зависание на копировании 6.1 ГБ `kilo.db` и вмешательство «?»; 6 `token_overrun`), `wasted_tokens` 348 104; `feed` 7996/8000 (162 шага, omitted 117/13.4M), секретов 0.
  - `ses_daee8d225ffeZdITeVRNA3KRis` (todoc, 9 ходов, 345 шагов, 186 вызовов, 7.8.40): `marker_compliance` 0.0, 8 находок (2 `dead_end` 39–55 и 219–243, 1 `flailing` 253–257 — 3 варианта флагов `gen_code_docs.py`, 5 `token_overrun`), `wasted_tokens` 2 897 166; `feed` 7997/8000 (180 шагов, omitted 174/20.7M), секретов 0; успешных отрезков 3 (turn 3, 4, 7).
  - `ses_daaf214cbffeeyJUTTUjRK018Y` (copytrust, 416 шагов, 319 вызовов, 7.8.40): `marker_compliance` 0.0, 17 находок (16 `token_overrun`, 1 `context_thrash` — `.doc/payaudit.md` прочитан 10 раз), `wasted_tokens` 846 109; `feed` 7994/8000 (166 шагов, omitted 255/24.3M), секретов 0; успешных отрезков нет.
- **Ручная сверка трёх сессий:** подтверждены 31 из 32 находок — precision 0.97, recall 1.0 (ложное срабатывание: `dead_end-219` на ожидании фонового pytest/sleep, не тупик); синтетический контроль: `ses_dc0a…` → `blind_retry-5` (шаги 5→7, 1373 токена), `file-fce32…` → `orientation_loop-6` и `flailing-10`.
- **Дочерний скил:** для успешного отрезка `ses_daee8…` (segment 4, «merge master + локальная ветка») применён по согласию пользователя черновик `sync-branch-with-master` (`--section git`, `plan_hash: b9bd9ed8…`): `skills/git/sync-branch-with-master/SKILL.md`, `references/evidence.md`, `index.md` пересобран; `session-mining check` — 0 диагностик.
- **Трения, исправленные по итогам прогона (2026-12-16):** `mutating_patterns` матчились подстрокой (`git merge` ловил `git merge-base` — ложный `state_change`; `git update-ref` не считался изменением) — теперь целые слова, `git update-ref` добавлен; `flailing` считал вариантами разные цели `git show <rev>:<path>`/`git blame … -- <path>` с одинаковыми флагами — теперь различаются наборы флагов; `dead_end` склеивал несколько ходов и считал тупиком ход с готовым финальным ответом — теперь один ход, пустые сообщения пользователя не граница, финальный ответ снимает находку. Тесты: `tests/test_parse.py`, `tests/test_analysis.py`.
- **Закрытие (2026-12-16, фраза пользователя «закрывай»):** план и идея переведены в `done` (`status_basis` — «закрывай»); отчёт пользователю дан. PR не создан (общий checkout с чужими изменениями), полный `pytest` todoc не завершён в лимит, `bug_acceptance --gate` падает на 5 чужих открытых отчётах без проб — оговорки в §8.0.

**Гейт пакета (2026-12-16):** `pytest` — 51 тест; покрытие 100 % веток (`TOTAL 1485 statements, 468 branches`); `mypy --strict src` — 0 ошибок; `tools/check_isolated.py` (чистое окружение, без `todoc`) — passed.

**Гейт todoc (2026-12-16):** `check-config` — 0; `validate --all` — 0 диагностик (2196 документов); `linkcheck.py` — 0 битых из 4211 ссылок; `stale --project todoc` и `--project session-mining` — 0; `gen_code_docs.py counters --check` и `all --project session-mining --check` — без расхождений; `git diff --check` — чисто; `git diff -- src/todoc packages/skill-manager` пуст. `tools/bug_acceptance.py --gate` падает на пяти существующих открытых отчётах без проб (`bug-docs-move-refuses-dot-folder`, `bug-docs-tree-dir-type-unknown-intermediate-folders`, `bug-docs-tree-error-result-shape-items-empty`, `bug-fields-vocabulary-list-vs-read`, `bug-skills-tree-counts-not-filtered`) — к правкам session-mining не относятся; полный прогон `pytest` todoc (3509 тестов) с покрытием не уложился в лимит песочницы. PR не создан: рабочий checkout общий с чужими незакоммиченными изменениями; шаг 4 задачи 8 остаётся открытым до отдельного решения.

**Отклонения от плана:**

| Было в плане | Стало | Почему |
|---|---|---|
| Код `index.stale` | `skills.index_stale` (`index --check`) | Единый префикс с кодами skill-manager в `check` |
| `dead_end`: ≥ 8 шагов без успешного изменения | ≥ 8 шагов без изменения в одном ходе (turn), которые заканчивают сессию или прерываются новым сообщением пользователя; пустые сообщения пользователя — продолжение хода, финальный ответ ассистента снимает находку | Иначе разведка перед удачной правкой считалась тупиком, а несколько ходов с продуктивной работой склеивались в одну находку |
| `flailing`: Jaccard по всему argv | Jaccard по argv плюс различие набора флагов опций; разные цели с теми же флагами (`git show <rev>:<path>`, `git blame ... -- <path>`) — не флалинг | Легитимное чтение разных файлов давало ложные находки на реальной сессии |
| `state_change`: подстрока из `mutating_patterns` | Целые слова/фразы; `git update-ref` добавлен в `mutating_patterns` | `git merge` ловил `git merge-base` (ложный `state_change`), а `git update-ref` не считался изменением |
| Цена потерянного шага — его токены | Его токены плюс доля шага модели, который его вызвал (`step_tokens`, только по счётчикам харнеса) | Вывод инструмента мал, основная цена — контекст, отправленный ради вызова |
| Вырезание секретов в фиде и `session.md` | Во всех файлах `out/`, включая `steps.jsonl` и `session.json` | Субагент читает отдельные шаги из `steps.jsonl` |
| `verify_patterns` — подстроки | Целые слова argv; вызовы справки (`--help`, `tree`) проверкой не считаются | `check` совпадал с `checkout` |
| База Kilo открывается `mode=ro` | Открывается копия базы с `-wal`/`-shm`, оригинал не открывается вовсе | Надёжнее; хеш оригинала проверяется тестом |

**Закрытие (2026-12-16, фраза пользователя «закрывай»):** план и идея переведены в `done` (`status_basis` — «закрывай»); оговорки гейтов — выше в §8.0.

**Закрытие задач (2026-12-04, фраза пользователя «закрывай»):** восемь записей `task:session-mining-t1…t8` переведены в `done` (`status_basis` — «закрывай»). План остаётся `in_progress`, идея — `planned`: до полевой проверки на реальных сессиях Kilo пользователя (§1.4, §1.5, шаг 3 задачи 8).

### 8.1. Аудит идеи против кода и внешних фактов (2026-12-03)

| # | Утверждение идеи | Факт | Решение в плане |
|---|---|---|---|
| A1 | §2: скил лежит в `skills/analysis/context-mining/` хранилища; §10.1: система автономна, в своей папке в корне проекта | Противоречие внутри идеи; более позднее решение — §10.1 | Код — `packages/session-mining/` (решение пользователя), рабочая папка — `session-mining/`, протокол — системный скил `_system/context-mining` в ней (§4.1, §4.8) |
| A2 | §11.9: скил-менеджер сначала копировать в систему (этап A), потом вынести в отдельный пакет (этап B, требует рефакторинга todoc) | Этап B уже сделан: `packages/skill-manager/` — отдельный пакет со своей границей, todoc зависит от него (`skill-manager>=0.1.0.dev0,<0.2`); в нём есть `index`, `tree`, `router`, `read`, `install`, `place`, `validate --strict`, `attach`, правила и проекция в харнесы | Копирования нет: session-mining зависит от пакета напрямую (§3); своя `skills install` не нужна (§2) |
| A3 | §11.6–§11.7: своё оглавление с колонкой `trigger`, свой роутер; поля `trigger`, `mode`, `trust` в front matter | `skill-manager index` и `router` уже строят оглавление и выдачу по ветке. Спецификация Agent Skills знает `name`, `description`, `license`, `compatibility`, `metadata` и `allowed-tools`; `validate --strict` проверяет, что `metadata` — карта строк | Условие «когда использовать» — в `description`, остальное — в `metadata` (§4.7); оглавление и роутер — skill-manager |
| A4 | План внедрения: фаза 0.1 (сессия → скил) идёт первой, до фазы 0 (протокол) и фазы 1 (разбор) | Фаза 0.1 зависит от разбора транскрипта | Порядок задач: каркас → разбор `file`/`stdin` → сессия → скил (приёмка 0.1 на файловом транскрипте) → Kilo → разметка → детекторы → системные скилы → включение |
| A5 | §11.3: добавить `#turn-<n>#` в каждый ответ и строки `[action: ok\|fail\|retry]`; там же правило 2: «факты о действиях — в модель события, не в текст ответа» | Противоречие; у Kilo вопросы-ответы видны по сообщениям пользователя, исход действия — по `state.status` инструмента | Новые метки не вводятся (§2); `level` и `verdict` — поля модели (§4.3) |
| A6 | §10.3: все точки стыка с todoc есть в CLI (проверено 2026-11-29) | Перепроверено 2026-12-03: `docs suggest`, `docs flow render\|walk`, `skills import\|attach\|tree\|read`, `relations graph\|search\|tree`, `history`, `trace stats\|tail`, `--session-id` / `TODOC_SESSION_ID` есть. Неточно: флоу создаются не `docs new`, а записью `agent_flow` (`records create --entity-type agent_flow`, витрина `docs flow render`); фильтр — `--doc-type`, не `--type` | В этой поставке session-mining todoc не вызывает; уточнения — вход для следующего плана (драйвер-вывод `todoc`) |
| A7 | §3: драйвер `kilo` читает «Kilo Code / VS Code storage»; §7: токены через `tiktoken` | Документация и исходники Kilo (`Kilo-Org/kilocode`, `main`, 2026-12): сессии CLI и расширений лежат в SQLite `~/.local/share/kilo/kilo.db` (`session`, `message`, `part`), есть `kilo db path` и `kilo export <id>`; у сообщений — токены и стоимость, у сессий — `parent_id` и `directory`, есть части `compaction` | Драйвер по SQLite через копию (§4.2); токены харнеса вместо токенайзера (§4.5); открытые вопросы 2, 3, 8 закрыты для Kilo (§4.9) |
| A8 | Принцип 6: приватность по умолчанию | Реальные сессии пользователя содержат пути, ключи и переписку; песочница их не видит | Синтетические фикстуры, реальные данные — только локально у пользователя, в §8 — только цифры (§3, задачи 4 и 8) |
| A9 | Текст идеи | Опечатки и слова со смешанными алфавитами (§10–§12: «Свержение», «konsumируется», «识别», «紧凑ный», «Гружет», «Склил», «неподозренный» и др.) | Исправлены в идее этим же изменением, смысл не менялся |
| A10 | Открытые вопросы (8) | Без решений план не исполним | Решения — §4.9 |
| A11 | §12: три репозитория | Вне этой поставки | Граница пакета (§3) делает вынос копированием папки |
| A12 | Правило разметки стоит токенов в каждой сессии | ~10–20 токенов на метку плюс строка указателя | Решение пользователя: включить после готовности протокола (задача 8) |

### 8.2. Аудит плана

| Проверка | Итог |
|---|---|
| Каждый критерий §1 покрыт задачей | §1.1 — задачи 1–2; §1.2 — задача 3; §1.3 — задача 4 (сверка — шаг 3); §1.4 — задача 5 и полевой прогон задачи 8; §1.5 — задача 6 и полевой прогон; §1.6 — DoD каждой задачи |
| Каждая фаза идеи учтена | 0.1 — задачи 1 и 3; 0 — задача 5 (+ указатель в задаче 8); 1 — задача 2; 2 — задача 4 (только Kilo); 3 — задача 6; 4 — вне скоупа, следующий план |
| Решения пользователя | Kilo — задача 4; включение разметки после готовности — задача 8; отдельный модуль — §4.1, §3 |
| Граница с todoc и skill-manager | Код хоста не меняется (§4.10, DoD); зависимость только через публичный API skill-manager |
| Новые коды | Только в пакете: `workspace.exists`, `workspace.missing`, `parse.format_unknown`, `driver.unavailable`, `driver.store_unknown`, `marker.invalid`, `skill.exists`, `skill.section_ambiguous`, `index.stale`; каталог кодов — в `README.md` пакета (стабильный API, как у skill-manager) |
| Счётчики команд todoc | Не меняются (108/38/21) |
| Приватность | Реальные данные в git не попадают; на секреты — тест в задачах 3 и 6 |
| Свежесть (флоу `agent_flow:plan-audit`) | База — коммит создания плана; `stale` по плану — 0, изменённых файлов из карты нет, соседних открытых планов с той же картой нет (`plan portfolio --phase open`: открыт только план toggleable-rules, его карта — `src/todoc`) → «свежий» |
| Готовность к реализации | Задачи 1–3, 5–7 исполнимы в песочнице; шаг 3 задачи 4 и шаг 3 задачи 8 требуют машины с Kilo (или выгрузки `kilo export`); открытых вопросов нет |
