#!/usr/bin/env bash
# Проверка окружения обвязки MCP: PATH, инструменты, env-файл.
set -uo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
FAIL=0

check() {
    local name="$1"
    shift
    if "$@" >/dev/null 2>&1; then
        printf 'PASS %s\n' "$name"
    else
        printf 'FAIL %s\n' "$name"
        FAIL=$((FAIL + 1))
    fi
}

export PATH="/home/newuser/.local/bin:$PATH"
for node_dir in "$HOME"/.nvm/versions/node/*/bin; do
    [ -d "$node_dir" ] && PATH="$node_dir:$PATH"
done
export PATH

check "mcp.env exists" test -f "$HERE/mcp.env"
check "node on PATH" command -v node
check "npx on PATH" command -v npx
check "codegraph on PATH" command -v codegraph
check "uvx on PATH" command -v uvx
check "python3 on PATH" command -v python3
check "_env.sh exports PROJECT_ROOT" bash "$HERE/_env.sh" bash -c 'test -n "$PROJECT_ROOT" && test -d "$PROJECT_ROOT/src"'

if [ "$FAIL" -ne 0 ]; then
    echo "FAILED: $FAIL"
    exit 1
fi
echo "OK: окружение обвязки MCP готово"
