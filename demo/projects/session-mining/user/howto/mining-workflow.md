---
id: doc:projects/session-mining/user/howto/mining-workflow.md
title: "Разбор сессии агента через session-mining"
doc_type: howto
lang: ru
created: 2026-12-10
updated: 2026-12-10
diataxis: howto
audience: ["user", "agent"]
tags: ["howto", "session-mining", "sessions", "user-docs"]
---

# Разбор сессии агента через session-mining

## Задача

Взять одну сессию ИИ-агента (из хранилища Kilo Code или из сохранённого транскрипта), найти,
где агент тратил вызовы и токены впустую, отдать анализирующей модели компактную обезличенную
ленту и превратить успешный кусок работы в черновик дочернего скила.

## Рецепт

Рабочая папка — `--workspace DIR` (перед командой), иначе `$SESSION_MINING_HOME`, иначе
`./session-mining`. Каждая команда печатает JSON-конверт `{ok, command, result, diagnostics}`;
`--text` — читаемый вид. Пишущие команды без `--apply` показывают план с `plan_hash`.

### 1. Рабочая папка

```bash
session-mining init session-mining                           # предпросмотр
session-mining init session-mining --apply --if-hash <plan_hash>
session-mining check --text                                  # скилы, индекс, протокол, игнор out/
session-mining index --check --text                          # fresh: true — индекс свеж
```

`init` создаёт `CONTRACT.md`, `config.json` (пороги детекторов, пути драйверов, шаблоны
редактирования), `.gitignore` с `out/`, системные скилы `skills/_system/` и производный
`index.md`. После правки скилов `session-mining index` пересобирает оглавление.

### 2. Найти и разобрать сессию

```bash
session-mining drivers --text                                # какие хранилища доступны
session-mining find "failing test" --driver kilo --limit 5   # сессии с текстом, новые первыми
session-mining parse --driver kilo --session ses_… --with-children
session-mining parse --file transcript.md --format md --cwd ~/proj
cat transcript.jsonl | session-mining parse --stdin
```

`parse` пишет `out/<session>/session.json`, `steps.jsonl` и `session.md` и печатает ключ
сессии (`result.session`, например `file-ea97a8d17ad2`) — его принимают все команды анализа.
Хранилище Kilo открывается только для чтения; транскрипты бывают `kilo-export`, JSON Lines и
Markdown (`## user`, `## assistant`, `## tool: bash (exit 1)`).

### 3. Анализ

```bash
session-mining stats <key> --text        # метрики: сессия, ходы, скилы (retry_rate, failed_steps…)
session-mining findings <key> --text     # тупики → out/<key>/findings.json, wasted_tokens
session-mining feed <key> --budget 8000  # лента для модели → out/<key>/feed.json
session-mining segments <key> --text     # сегменты с вердиктом success | failure | unknown
```

Детекторы (`blind_retry`, `flailing`, `orientation_loop`, `context_thrash`, `abandoned_skill`,
`token_overrun`, `dead_end`) детерминированы, пороги — в `config.json` → `detectors`. Всё, что
попадает в ленту и `session.md`, проходит редактирование секретов.

### 4. Черновик скила

```bash
session-mining skill draft <key> --segment 1 --name fix-failing-test \
  --description "Fixes a failing test. Use when pytest reports a failure." --section python
session-mining skill draft <key> --segment 1 --name fix-failing-test \
  --description "Fixes a failing test. Use when pytest reports a failure." --section python \
  --apply --if-hash <plan_hash>
```

Скилом становится только сегмент с вердиктом `success`; `--section auto` выбирает раздел по
словам имени и описания и отказывает, если выбор неоднозначен.

### 5. Протокол разметки

Чтобы сегменты совпадали со скилами, агент печатает маркеры отдельными строками ответа:

```bash
session-mining marker new-session                    # свежая строка #session-<id>#
session-mining marker validate reply.md --text       # грамматика, парность, вложенность
```

## Проверка

- `session-mining check --text` — `diagnostics: 0`.
- После `parse` в `out/<key>/` есть `session.json`, `steps.jsonl`, `session.md`; после
  `findings` и `feed` — `findings.json` и `feed.json`.
- Новый скил виден в `index.md` после `session-mining index`.

## Подводные камни

- Команды анализа требуют разобранную сессию: без `parse` — `session.not_parsed`.
- `parse` принимает ровно один источник (`usage.source`): `--driver` с `--session`, `--file`
  или `--stdin`.
- Сегмент с вердиктом `unknown` (нет проверочного шага после последнего изменения) скилом не
  станет: `segment.not_successful`.
- Маркер `#session-<id>#` должен соответствовать грамматике протокола — берите строку из
  `marker new-session`, иначе `marker.invalid`.
- `find` работает только с драйвером хранилища (`driver.find_unsupported` для `file`/`stdin`).
- Причины и исправления всех кодов — в [справочнике диагностик](../../references/diagnostics.md);
  флаги — в [справочнике CLI](../../references/cli.md).
