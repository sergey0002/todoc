#!/usr/bin/env bash
# stdio-запуск CodeGraph для проекта todoc. Корень берётся из окружения обвязки,
# PATH уже подготовлен _env.sh.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="${PROJECT_ROOT:-$(cd "$HERE/../../.." && pwd)}"
export PROJECT_ROOT

if ! command -v codegraph >/dev/null 2>&1; then
    for candidate in "$HOME"/.nvm/versions/node/*/bin/codegraph; do
        if [ -x "$candidate" ]; then
            PATH="$(dirname "$candidate"):$PATH"
            break
        fi
    done
fi

if ! command -v codegraph >/dev/null 2>&1; then
    echo "codegraph not found: npm i -g @colbymchenry/codegraph" >&2
    exit 127
fi

exec codegraph serve --mcp --path "$PROJECT_ROOT"
