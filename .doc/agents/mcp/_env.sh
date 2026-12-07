#!/usr/bin/env bash
# Единая точка окружения для stdio MCP-серверов todoc.
# Подключается обёртками из этого каталога; выставляет PATH к WSL-инструментам
# и подгружает локальный mcp.env (секреты, в git не попадает).
set -euo pipefail

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
export PROJECT_ROOT
export MCP_WORKSPACE="$PROJECT_ROOT"

for node_dir in "$HOME"/.nvm/versions/node/*/bin "$HOME/.local/bin"; do
    [ -d "$node_dir" ] && PATH="$node_dir:$PATH"
done
PATH="$PATH:/usr/local/bin:/usr/bin:/bin"
export PATH

MCP_ENV_FILE="${MCP_ENV_FILE:-$PROJECT_ROOT/.doc/agents/mcp/mcp.env}"
if [ -f "$MCP_ENV_FILE" ]; then
    set -a
    # shellcheck disable=SC1090
    . "$MCP_ENV_FILE"
    set +a
fi

if [ "$#" -eq 0 ]; then
    echo "_env.sh: команда обязательна" >&2
    exit 2
fi

exec "$@"
