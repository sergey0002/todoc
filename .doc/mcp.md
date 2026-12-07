# Набор MCP-серверов для проекта: пошаговая настройка

> Универсальная инструкция: как поднять тот же набор из 10 MCP-серверов для
> **любого** проекта в **любой** папке WSL. Эталонная реализация — SEFW
> (`/home/newuser/projects/sefw`), её факты и ограничения —
> `../state/agent-mcp.md` (в репозитории SEFW).
>
> Документ рассчитан на исполнителя, который не видел ни этот проект, ни прошлые
> обсуждения: все пути, имена и значения указаны явно.

## 0. Что получится

десять серверов, доступных Kilo-клиенту под Windows, при этом сами серверы
исполняются в WSL:

| # | Сервер | Транспорт | Что нужно |
|---|---|---|---|
| 1 | `codebase-memory-mcp` | remote HTTP, один общий на машину (`9131`) | индексация проекта через MCP |
| 2 | `codegraph` | stdio | npm-пакет `@colbymchenry/codegraph` + `.codegraph/` |
| 3 | `codeprism` | remote HTTP, свой порт на проект | venv с `codeprism-ai==0.1.11` + user-юнит |
| 4 | `mysql` | stdio | relay к базе проекта + `@f4ww4z/mcp-mysql-server` |
| 5 | `phpstan-mcp` | stdio | `php-toolchain` + `vendor/bin/phpstan` |
| 6 | `php-deps-mcp` | stdio | тот же `php-toolchain`, режим `php-deps` |
| 7 | `context7` | stdio | `npx @upstash/context7-mcp` |
| 8 | `git` | stdio | `uvx mcp-server-git` |
| 9 | `semgrep` | stdio | `uvx semgrep mcp` |
| 10 | `playwright` | stdio | `npx @playwright/mcp` + Chrome в WSL |

**Главное правило.** Kilo запускается в Windows, а инструменты стоят в WSL.
Поэтому каждый `local` сервер запускается как `bash <обёртка>`, а не напрямую:
`bash.exe -lc` корректно пробрасывает stdin/stdout, но login-shell **не** видит
`node`, `codegraph`, `uvx`. Обёртка `.doc/agents/mcp/_env.sh` выставляет PATH и
грузит секреты.

## 1. Предпосылки

Проверить одной командой в WSL:

```bash
node -v && npm -v && npx -v
uvx --version
php -v | head -1
composer --version | head -1
python3 -V
command -v git && command -v mysql
```

Минимально нужны: Node 22+ (лучше 24), `uv`/`uvx`, PHP 8.1+ с `pdo_mysql`,
Composer, Python 3.11+ с рабочим `venv`, git. Для `playwright` —
`~/.local/chrome-for-testing/chrome-wrap.sh` и `~/.local/chrome-deps/`
(см. раздел 11).

Установка глобальных бинарников, если их нет:

```bash
npm install -g @colbymchenry/codegraph
# uv ставится скриптом astral.sh; uvx идёт в комплекте
```

> Обновление CodeGraph выполнять осознанно: индекс и сервер должны быть одной
> версии. После `codegraph upgrade` пересобрать индекс (раздел 5).

## 2. Соглашения об именах и портах

Выберите для проекта три значения и держите их неизменными:

| Переменная | Пример (SEFW) | Как выбирать |
|---|---|---|
| `ROOT` | `/home/newuser/projects/sefw` | абсолютный путь проекта в WSL |
| `CP_PORT` | `9202` | **уникальный** порт CodePrism на проект: `9201`, `9202`, `9203`… |
| `MYSQL_LISTEN` | `127.0.0.2:3306` | **уникальный** loopback-адрес на проект: `.1`, `.2`, `.3`… |

CBM (`9131`) — **один общий** процесс на машину, отдельный порт не нужен: он
хранит много проектов и различает их по пути.

Проверка занятости портов и адресов:

```bash
ss -ltn | grep -E '9131|920[0-9]|3306'
```

Loopback-адреса `127.0.0.2`, `127.0.0.3` свободны по умолчанию (Linux направляет
весь блок `127.0.0.0/8` на loopback). Проверка одного адреса:

```bash
python3 - <<'PY'
import socket
s = socket.socket()
try:
    s.bind(("127.0.0.2", 3306)); print("FREE")
except OSError as e:
    print("BUSY", e)
finally:
    s.close()
PY
```

## 3. Каталог обвязки

Всё, что не является кодом приложения, складывать в dev-зону проекта:

```
<ROOT>/.doc/agents/mcp/
├── _env.sh                  # PATH + секреты + exec
├── mcp.env                  # секреты, НЕ в git
├── mcp.env.example          # шаблон
├── verify-env.sh            # проверка окружения
├── verify.sh                # приёмка 10 серверов
├── mcp_smoke.py             # stdio-смоук
├── mcp_http.py              # HTTP-смоук (remote)
├── codegraph-mcp.sh         # stdio CodeGraph
├── mysql/
│   ├── mysql-mcp-proxy.mjs  # relay
│   └── mysql-mcp.sh         # обёртка
├── php-toolchain/
│   ├── server.js
│   ├── lib/{resolve-php.js,run.js}
│   ├── package.json / package-lock.json
│   └── php-toolchain-mcp.sh
└── codeprism/
    ├── codeprism_serve.py
    └── venv/                # в git НЕ идёт
```

Если в целевом проекте нет `.doc/`, используйте любую dev-зону, которая не
поставляется в прод (в SEFW это `.doc/agents/`, исключённая из
`deploy.exclude` и `release-manifest.php`). Не кладите обвязку в корень.

## 4. Шаг 1: `_env.sh` — единая точка окружения

Создать `<ROOT>/.doc/agents/mcp/_env.sh`:

```bash
#!/usr/bin/env bash
set -euo pipefail

# Корень проекта: файл лежит в <ROOT>/.doc/agents/mcp/
PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
export PROJECT_ROOT
export MCP_WORKSPACE="$PROJECT_ROOT"

# PATH: node из nvm, локальные бинарники, затем системные
for node_dir in "$HOME"/.nvm/versions/node/*/bin "$HOME/.local/bin"; do
    [ -d "$node_dir" ] && PATH="$node_dir:$PATH"
done
PATH="$PATH:/usr/local/bin:/usr/bin:/bin"
export PATH

# Секреты проекта
MCP_ENV_FILE="${MCP_ENV_FILE:-$PROJECT_ROOT/.doc/agents/mcp/mcp.env}"
if [ -f "$MCP_ENV_FILE" ]; then
    set -a
    . "$MCP_ENV_FILE"
    set +a
fi

[ "$#" -eq 0 ] && { echo "_env.sh: команда обязательна" >&2; exit 2; }
exec "$@"
```

```bash
chmod +x <ROOT>/.doc/agents/mcp/_env.sh
```

> В SEFW переменная корня называется `SEFW_ROOT`; для нового проекта менять имя
> не обязательно — используйте одно имя везде (в обёртках и в `mcp.env`).

**Проверка:** `bash <ROOT>/.doc/agents/mcp/_env.sh bash -c 'echo $PROJECT_ROOT; which node'`
должна напечатать корень и путь к `node`.

## 5. Шаг 2: секреты и `.gitignore`

`mcp.env.example` (коммитится):

```bash
MYSQL_HOST=127.0.0.1
MYSQL_PORT=3306
MYSQL_USER=app
MYSQL_PASSWORD=
MYSQL_DATABASE=app
MYSQL_MCP_LISTEN_HOST=127.0.0.2
MYSQL_MCP_LISTEN_PORT=3306
PHP_BIN=/usr/bin/php
PHPSTAN_MEMORY_LIMIT=1536M
MCP_WORKSPACE=__ROOT__
```

`mcp.env` (копия с реальным паролем, **не** коммитится). Значения БД брать из
окружения приложения (`.env`, `config/*.php`) и **проверить входом**:

```bash
mysql -h127.0.0.1 -P3306 -uapp -p'ПАРОЛЬ' -e 'select version();' app
```

В `<ROOT>/.doc/agents/.gitignore` добавить:

```gitignore
mcp/mcp.env
mcp/venv/
mcp/node_modules/
mcp/artifacts/
```

В корневой `.gitignore` — индексы:

```gitignore
/.codegraph/
```

**Проверка:** `git check-ignore -v .doc/agents/mcp/mcp.env` должен назвать
правило. `git status --porcelain` не должен показывать `mcp.env`.

## 6. Шаг 3: `verify-env.sh`

```bash
#!/usr/bin/env bash
set -uo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
FAIL=0
check() { local n="$1"; shift; if "$@" >/dev/null 2>&1; then echo "PASS $n"; else echo "FAIL $n"; FAIL=$((FAIL+1)); fi; }

export PATH="/home/newuser/.local/bin:$PATH"
for d in "$HOME"/.nvm/versions/node/*/bin; do [ -d "$d" ] && PATH="$d:$PATH"; done
export PATH

check "mcp.env" test -f "$HERE/mcp.env"
check "node" command -v node
check "npx" command -v npx
check "codegraph" command -v codegraph
check "uvx" command -v uvx
check "php" command -v php
check "python3" command -v python3

[ "$FAIL" -ne 0 ] && { echo "FAILED: $FAIL"; exit 1; }
echo "OK"
```

## 7. Шаг 4: CodeGraph (stdio, папка проекта)

```bash
cd <ROOT>
codegraph init --yes <ROOT>
codegraph status --json
```

Ожидаемо: `"initialized": true`, ненулевые `fileCount`, `nodeCount`, `edgeCount`,
`pendingChanges` близок к нулю, `index.state: complete`.

Обёртка `codegraph-mcp.sh`:

```bash
#!/usr/bin/env bash
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="${PROJECT_ROOT:-$(cd "$HERE/../../.." && pwd)}"
export PROJECT_ROOT

if ! command -v codegraph >/dev/null 2>&1; then
    for c in "$HOME"/.nvm/versions/node/*/bin/codegraph; do
        [ -x "$c" ] && { PATH="$(dirname "$c"):$PATH"; break; }
    done
fi
command -v codegraph >/dev/null 2>&1 || { echo "codegraph not found: npm i -g @colbymchenry/codegraph" >&2; exit 127; }

exec codegraph serve --mcp --path "$PROJECT_ROOT"
```

```bash
chmod +x <ROOT>/.doc/agents/mcp/codegraph-mcp.sh
```

**Не** используйте в обёртке поиск корня по `.cursor`/`.git`: в проекте может не
быть `.cursor`, а `.git` есть и выше по дереву.

## 8. Шаг 5: Codebase-memory (общий HTTP)

CBM уже обслуживает другие проекты. Добавить новый проект — MCP-вызовом
`index_repository`, а не запуском второго процесса:

```bash
python3 - <<'PY'
import json, urllib.request
req = urllib.request.Request(
    "http://127.0.0.1:9131/mcp",
    data=json.dumps({"jsonrpc":"2.0","id":1,"method":"tools/call",
        "params":{"name":"index_repository","arguments":{"repo_path":"<ROOT>"}}}).encode(),
    headers={"Content-Type":"application/json","Accept":"application/json, text/event-stream"})
print(urllib.request.urlopen(req, timeout=900).read().decode()[:800])
PY
```

Ожидаемо: `"status": "indexed"` и имя проекта вида
`home-newuser-projects-sefw` (путь, где `/` заменён на `-`).

Проверка: `list_projects` содержит новый проект; `search_graph` по имени
известного класса возвращает узлы.

## 9. Шаг 6: MySQL relay

Причина relay: upstream `@f4ww4z/mcp-mysql-server` принимает `host`, но **не**
`port`, поэтому к нестандартному порту напрямую не подключится. Relay слушает
стандартный `3306` на **отдельном loopback-адресе** и переадресует на реальный
порт базы.

1. Скопировать `mysql-mcp-proxy.mjs` (relay на `node:net` + MCP stdio).
2. В `mcp.env` задать `MYSQL_*` и уникальные `MYSQL_MCP_LISTEN_HOST/PORT`.
3. Обёртка `mysql/mysql-mcp.sh`:

```bash
#!/usr/bin/env bash
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
exec bash "$HERE/../_env.sh" node "$HERE/mysql-mcp-proxy.mjs"
```

**Проверка:** в логе `relay 127.0.0.2:3306 -> 127.0.0.1:3307`, затем вызов
`list_tables` возвращает таблицы нужной базы, `describe_table("<таблица>")` —
колонки. Убедиться, что чужие relay на `127.0.0.1:3306` не затронуты.

## 10. Шаг 7: php-toolchain (PHPStan + php-deps)

Скопировать `server.js`, `lib/resolve-php.js`, `lib/run.js`, `package.json`,
`package-lock.json` в `<ROOT>/.doc/agents/mcp/php-toolchain/` и адаптировать:

- `lib/resolve-php.js` — корень брать из `MCP_WORKSPACE`/`PROJECT_ROOT`, а не
  смещением от файла; проверять, что корень похож на проект.
- `lib/run.js` — `resolveVendorBin(name)` ищет `<ROOT>/vendor/bin/<name>`.
- `server.js` — `phpstan_analyze` запускает `vendor/bin/phpstan` с конфигом
  проекта (`-c phpstan.neon`) и `--memory-limit`; ветки Docker убрать.
- Цели артефактов (`callgraph.svg`, `phpda.svg`) — в
  `.doc/agents/mcp/artifacts/` (игнорируется git).

Установка зависимостей:

```bash
cd <ROOT>/.doc/agents/mcp/php-toolchain
npm install --omit=dev --no-audit --no-fund
```

Обёртка `php-toolchain-mcp.sh`:

```bash
#!/usr/bin/env bash
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
exec bash "$HERE/../_env.sh" node "$HERE/server.js"
```

Режим выбирается переменной окружения `MCP_PHP_TOOLCHAIN_MODE` (`phpstan` или
`php-deps`), её задаёт конфиг клиента — один и тот же скрипт обслуживает два
сервера.

**Проверка:** `phpstan_analyze` с `paths=["<файл>"]` возвращает JSON PHPStan
или `No errors`. Если `phpcallgraph`/`phpda` не установлены, инструменты должны
вернуть понятную инструкцию, а **не** стектрейс. Совместимость: пакет
`mamuz/php-dependency-analysis` v2 требует PHP ^7.3 и не ставится на PHP 8.4+ —
это допустимое ограничение, а не ошибка настройки.

## 11. Шаг 8: CodePrism (свой HTTP-порт)

Каждому проекту — свой процесс и свой порт: CodePrism хранит активный проект и
своё SQLite-хранилище в `~/.local/share/codeprism/<hash>.db`.

```bash
CP_DIR=<ROOT>/.doc/agents/mcp/codeprism
mkdir -p "$CP_DIR"
# codeprism_serve.py — обёртка с watcher из скилла codeprism проекта-донора
cp /путь/к/codeprism_serve.py "$CP_DIR/"

uv venv --python 3.12 "$CP_DIR/venv"
uv pip install --python "$CP_DIR/venv/bin/python" "codeprism-ai==0.1.11"
"$CP_DIR/venv/bin/python" -c "import importlib.metadata as m; print(m.version('codeprism-ai'))"
```

`<ROOT>/.codeprism.toml` (локальный, вне git — см. ниже):

```toml
[codeprism]
languages = ["php", "javascript"]
respect_gitignore = true
auto_index = true
enable_embeddings = false
enable_security_gate = true
watch_debounce_ms = 800

[codeprism.security]
block_on_secrets = true
warn_on_weak_crypto = true
check_new_dependencies = true
ignore_paths = ["*/vendor/*", "*/node_modules/*", "*/templates_c/*", "*/.doc/*", "*/*.min.js"]
```

User-юнит `~/.config/systemd/user/mcp-codeprism-<slug>.service`:

```ini
[Unit]
Description=CodePrism MCP for <slug> (127.0.0.1:<CP_PORT>)
After=network.target

[Service]
Type=simple
WorkingDirectory=<ROOT>
ExecStart=<CP_DIR>/venv/bin/python <CP_DIR>/codeprism_serve.py <ROOT> --transport http --port <CP_PORT>
Restart=on-failure
RestartSec=3
Environment=PYTHONUNBUFFERED=1

[Install]
WantedBy=default.target
```

```bash
systemctl --user daemon-reload
systemctl --user enable --now mcp-codeprism-<slug>
systemctl --user is-active mcp-codeprism-<slug>
```

Индексация занимает от десятков секунд до нескольких минут (у SEFW ~1500
файлов). Готовность проверять вызовом `get_graph_stats` с `path="."`:
`index_status: "ready"`, ненулевые `file_count` и `edge_count`.

Если `.codeprism.toml` лежит в корне проекта, а корень — не dev-зона, держать
его вне git (`echo .codeprism.toml >> .git/info/exclude`) и вне поставки.

> Служба `--user` останавливается при выходе из сессии WSL. Для работы «всегда»
> нужен `loginctl enable-linger $USER` — решать по политике машины.

## 12. Шаг 9: context7, git, semgrep, playwright

Эти четыре сервера не требуют файлов проекта, только PATH и (для playwright)
путей к Chrome.

`context7`: `npx -y @upstash/context7-mcp@3.2.2`, ключ не нужен.
`git`: `uvx mcp-server-git --repository <ROOT>`.
`semgrep`: `uvx semgrep mcp`.
`playwright`: `npx -y @playwright/mcp@0.0.38` с переменными:

```json
{
  "PLAYWRIGHT_MCP_EXECUTABLE_PATH": "/home/newuser/.local/chrome-for-testing/chrome-wrap.sh",
  "CHROME_PATH": "/home/newuser/.local/chrome-for-testing/chrome-wrap.sh",
  "LD_LIBRARY_PATH": "/home/newuser/.local/chrome-deps/root/usr/lib/x86_64-linux-gnu:/home/newuser/.local/chrome-deps/root/lib/x86_64-linux-gnu"
}
```

Проверка браузера — не `tools/list`, а фактический вызов
`browser_navigate` с `about:blank`: он должен поднять Chrome и вернуть
`Page URL: about:blank`.

## 13. Шаг 10: конфиг клиента

Проектный конфиг Kilo — `<ROOT>/.kilo/kilo.jsonc` (JSON с комментариями). Шаблон
для проекта `<slug>`:

```jsonc
{
  "$schema": "https://app.kilo.ai/config.json",
  "snapshot": false,
  "mcp": {
    "codebase-memory-mcp": { "type": "remote", "url": "http://127.0.0.1:9131/mcp", "enabled": true },
    "codeprism":           { "type": "remote", "url": "http://127.0.0.1:<CP_PORT>/mcp", "enabled": true },
    "codegraph": {
      "type": "local",
      "command": ["bash", "<ROOT>/.doc/agents/mcp/codegraph-mcp.sh"],
      "enabled": true
    },
    "mysql": {
      "type": "local",
      "command": ["bash", "<ROOT>/.doc/agents/mcp/mysql/mysql-mcp.sh"],
      "enabled": true
    },
    "phpstan-mcp": {
      "type": "local",
      "command": ["bash", "<ROOT>/.doc/agents/mcp/php-toolchain/php-toolchain-mcp.sh"],
      "enabled": true,
      "environment": { "MCP_PHP_TOOLCHAIN_MODE": "phpstan" }
    },
    "php-deps-mcp": {
      "type": "local",
      "command": ["bash", "<ROOT>/.doc/agents/mcp/php-toolchain/php-toolchain-mcp.sh"],
      "enabled": true,
      "environment": { "MCP_PHP_TOOLCHAIN_MODE": "php-deps" }
    },
    "context7": {
      "type": "local",
      "command": ["bash", "<ROOT>/.doc/agents/mcp/_env.sh", "npx", "-y", "@upstash/context7-mcp@3.2.2"],
      "enabled": true
    },
    "git": {
      "type": "local",
      "command": ["bash", "<ROOT>/.doc/agents/mcp/_env.sh", "uvx", "mcp-server-git", "--repository", "<ROOT>"],
      "enabled": true
    },
    "semgrep": {
      "type": "local",
      "command": ["bash", "<ROOT>/.doc/agents/mcp/_env.sh", "uvx", "semgrep", "mcp"],
      "enabled": true
    },
    "playwright": {
      "type": "local",
      "command": ["bash", "<ROOT>/.doc/agents/mcp/_env.sh", "npx", "-y", "@playwright/mcp@0.0.38"],
      "enabled": true,
      "environment": {
        "PLAYWRIGHT_MCP_EXECUTABLE_PATH": "/home/newuser/.local/chrome-for-testing/chrome-wrap.sh",
        "CHROME_PATH": "/home/newuser/.local/chrome-for-testing/chrome-wrap.sh",
        "LD_LIBRARY_PATH": "/home/newuser/.local/chrome-deps/root/usr/lib/x86_64-linux-gnu:/home/newuser/.local/chrome-deps/root/lib/x86_64-linux-gnu"
      }
    }
  }
}
```

Требования безопасности:

- в конфиге **нет** паролей/токенов — только пути и режимы; секреты в `mcp.env`;
- `type: "local"` принимает массив `command`, а не строку;
- `type: "remote"` принимает только `url`.

**Проверка:** после сохранения клиент валидирует JSON; затем
`grep -nE 'PASSWORD|TOKEN|API_KEY' <ROOT>/.kilo/kilo.jsonc` ничего не находит.

## 14. Шаг 11: смоук и приёмка

`mcp_smoke.py` (stdio) делает `initialize` → `tools/list` → опциональный
`tools/call`; `mcp_http.py` — то же для HTTP. `verify.sh` прогоняет все десять и
печатает `PASS`/`FAIL`, выходя с кодом 1 при любом `FAIL`.

Запуск:

```bash
bash <ROOT>/.doc/agents/mcp/verify-env.sh
bash <ROOT>/.doc/agents/mcp/verify.sh
```

Ожидаемо: 8/8 и `10/10 PASS`, код возврата 0.

> В PowerShell `echo $?` даёт не код процесса. Проверять через обёртку:
> `bash verify.sh; echo "EXIT=$?"` внутри bash-скрипта.

## 15. Шаг 12: запуск в клиенте

Серверы читаются при старте сессии Kilo. После смены `.kilo/kilo.jsonc`
перезапустить сессию/приложение; в текущем диалоге новые инструменты не
появятся. Проверка в клиенте — `/mcps`: десять серверов в состоянии connected.

## 16. Чек-лист переноса на другой проект

При копировании набора в новую папку заменить ровно эти значения:

| Что | Где | Было (SEFW) | Стало |
|---|---|---|---|
| корень | `_env.sh`, `mcp.env`, обёртки, `.kilo/kilo.jsonc` | `/home/newuser/projects/sefw` | `<ROOT>` |
| порт CodePrism | юнит, `.kilo/kilo.jsonc` | `9202` | `<CP_PORT>` |
| адрес relay | `mcp.env` | `127.0.0.2` | свободный `127.0.0.N` |
| порт базы | `mcp.env` (`MYSQL_PORT`) | `3307` | порт базы проекта |
| база/логин | `mcp.env` | `sefw` / `sefw` | значения проекта |
| git-репозиторий | `.kilo/kilo.jsonc` (`--repository`) | `…/sefw` | `<ROOT>` |
| имя юнита | `~/.config/systemd/user/` | `mcp-codeprism-sefw` | `mcp-codeprism-<slug>` |
| `.codeprism.toml` | корень проекта | ignore-paths SEFW | ignore-paths проекта |

Всё остальное (обёртки, смоуки, `verify.sh`, версии пакетов) копируется без
изменений, кроме путей внутри `verify.sh` к корню, если он там захардкожен.

## 17. Диагностика

| Симптом | Причина | Что делать |
|---|---|---|
| сервер `failed`/`offline` в `/mcps` | login-shell без `node` | запускать через `_env.sh`, проверить `verify-env.sh` |
| `codegraph: command not found` | PATH обёртки | в обёртке добавить `~/.nvm/versions/node/*/bin` |
| CBM отвечает, но проекта нет | не вызван `index_repository` | выполнить вызов из раздела 8 |
| `codeprism` connection refused | юнит неактивен | `systemctl --user status`, затем `restart` |
| CodePrism пустой граф | идёт индексация | ждать, `get_graph_stats` → `ready` |
| `mysql` `describe_table` падает | неверные креды или relay | проверить вход `mysql -h… -e 'select 1'`, лог relay |
| relay занял чужой порт | `MYSQL_MCP_LISTEN_HOST` совпал | сменить `127.0.0.N` |
| playwright не стартует Chrome | нет `CHROME_PATH`/библиотек | проверить `chrome-wrap.sh`, `LD_LIBRARY_PATH` |
| `phpstan_analyze`: конфиг не найден | нет `-c phpstan.neon` | указать конфиг проекта в `server.js` |
| `phpcallgraph`/`phpda` «не установлен» | пакет отсутствует/несовместим | ожидаемо, см. раздел 10 |
| после `git clone` всё пусто | индексы и venv не в git | `codegraph init`, `index_repository`, `uv venv` |

## 18. Стоимость и гигиена

- `.codegraph/` — десятки МБ; `~/.local/share/codeprism/<hash>.db` — десятки МБ;
  venv CodePrism — около 120 МБ; `node_modules` php-toolchain — около 20 МБ.
- В git попадают только скрипты и `package-lock.json`. Не коммитить:
  `mcp.env`, `venv/`, `node_modules/`, `artifacts/`, `.codegraph/`,
  `.codeprism.toml`.
- Индексы строятся локально на каждой машине; переносить их между машинами не
  нужно.
- `.doc/agents/` (или выбранная dev-зона) должна быть исключена из поставки и
  из статического анализа продукта.

## 19. Ограничения набора

- CodeGraph и CodePrism не индексируют Smarty-шаблоны (`.tpl`) и Markdown; для
  них остаются `Read`/`Grep`, для `.doc` — CBM.
- Один WSL-дистрибутив обслуживает все проекты: сбой `bash.exe` ломает сразу все
  stdio-серверы. Это проверяется `verify.sh`.
- CBM общий: переиндексация одного проекта не мешает другим, но процесс один.
- `phpcallgraph` не входит в набор; граф вызовов дают CodeGraph и CBM.