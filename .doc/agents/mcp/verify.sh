#!/usr/bin/env bash
# Приёмка MCP-стека todoc: 7 серверов (без mysql/php). Печатает PASS/FAIL по
# каждому, выходит 1 при любом FAIL. Без побочных эффектов, кроме перезапуска
# stdio-серверов (они завершаются сразу после initialize/tools/list).
set -uo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$HERE/../../.." || exit 2
ROOT="$(pwd)"
FAIL=0

pass() { printf 'PASS %s\n' "$1"; }
fail() { printf 'FAIL %s — %s\n' "$1" "$2"; FAIL=$((FAIL + 1)); }

smoke_stdio() {
    local name="$1" cmd="$2"; shift 2
    local out
    if out="$(timeout 300 python3 "$HERE/mcp_smoke.py" --command "$cmd" "$@" --timeout 240 2>&1)"; then
        if grep -q 'SMOKE PASS' <<<"$out"; then
            pass "$name"
            return 0
        fi
        fail "$name" "$(tail -2 <<<"$out" | tr '\n' ' ')"
    else
        fail "$name" "$(tail -2 <<<"$out" | tr '\n' ' ')"
    fi
}

smoke_http() {
    local name="$1" url="$2" tool="${3:-}" args="${4:-}"
    local out
    if out="$(timeout 300 python3 "$HERE/mcp_http.py" "$url" "$tool" "$args" 2>&1)"; then
        if grep -q 'SMOKE PASS' <<<"$out"; then
            pass "$name"
            return 0
        fi
        fail "$name" "$(tail -2 <<<"$out" | tr '\n' ' ')"
    else
        fail "$name" "$(tail -2 <<<"$out" | tr '\n' ' ')"
    fi
}

echo "== MCP stack verify: $ROOT"

# 1. CodeGraph (stdio)
smoke_stdio "codegraph" "bash $HERE/codegraph-mcp.sh"

# 2. CBM (remote)
smoke_http "codebase-memory-mcp" "http://127.0.0.1:9131/mcp" "list_projects" "{}"

# 3. CodePrism (remote)
smoke_http "codeprism" "http://127.0.0.1:9203/mcp" "get_graph_stats" '{"path":"."}'

# 4. context7 (stdio)
smoke_stdio "context7" "bash $HERE/_env.sh npx -y @upstash/context7-mcp@3.2.2"

# 5. git (stdio)
smoke_stdio "git" "bash $HERE/_env.sh uvx mcp-server-git --repository $ROOT"

# 6. semgrep (stdio)
smoke_stdio "semgrep" "bash $HERE/_env.sh uvx semgrep mcp"

# 7. playwright (stdio)
smoke_stdio "playwright" "bash $HERE/_env.sh npx -y @playwright/mcp@0.0.38" \
    --env "PLAYWRIGHT_MCP_EXECUTABLE_PATH=/home/newuser/.local/chrome-for-testing/chrome-wrap.sh" \
    --env "CHROME_PATH=/home/newuser/.local/chrome-for-testing/chrome-wrap.sh" \
    --env "LD_LIBRARY_PATH=/home/newuser/.local/chrome-deps/root/usr/lib/x86_64-linux-gnu:/home/newuser/.local/chrome-deps/root/lib/x86_64-linux-gnu"

echo "== summary: $((7 - FAIL))/7 PASS"
if [ "$FAIL" -ne 0 ]; then
    echo "FAILED: $FAIL"
    exit 1
fi
echo "OK: все MCP-серверы доступны"
exit 0
