#!/usr/bin/env bash
# Единый прогон тестов панели (план §4.3): python всегда; php — при наличии.
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO="$(cd "$HERE/../../.." && pwd)"
# Предпочитаем проектный .venv (там есть coverage), иначе системный python3
if [ -x "$REPO/.venv/bin/python" ]; then
  PY="$REPO/.venv/bin/python"
else
  PY="${PYTHON:-python3}"
fi

echo "== python: лаунчер (unittest + coverage, гейт 100% строк/веток) =="
# --rcfile=/dev/null: корневой pyproject задаёт coverage source=["src/todoc"],
# иначе run.py в отчёт не попадает (аудит 2026-12-16).
"$PY" -m coverage run --rcfile=/dev/null --branch --include="*/packages/panel/run.py" \
  -m unittest discover -s "$HERE/python" -q
"$PY" -m coverage report --rcfile=/dev/null -m --include="*/packages/panel/run.py" --fail-under=100

echo "== python: статический гейт покрытия PHP-кода (§10.3, исполняется всегда) =="
"$PY" "$HERE/python/static_php_gate.py"

echo "== python: гейт вкладок-плагинов (W3): tabs/*/tab.*/conf.json существует и валиден =="
"$PY" "$HERE/python/tab_confs_gate.py"

echo "== python: гейт оболочки (css-грид слотов, index.html ↔ boot.js) =="
"$PY" "$HERE/python/css_gate.py"

echo "== python: гейт дескрипторов команд (W9/T10, D12) =="
"$PY" "$HERE/python/descriptor_gate.py"

echo "== php: сервер + Reflection-гейт (пропускается честно, если PHP не установлен) =="
if command -v php >/dev/null 2>&1; then
  php "$HERE/php/run.php"
else
  echo "SKIP: php не найден — PHP-тесты и Reflection-гейт исполняются на машине"
  echo "      владельца (WSL: apt install php-cli) или с bundled runtime (W10)."
fi
