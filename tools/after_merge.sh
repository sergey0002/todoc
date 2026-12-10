#!/usr/bin/env bash
# Rebuild everything the generators own after `git merge` (plan slug-ids-instead-of-numbers, task 11).
#
# Usage:
#   tools/after_merge.sh            regenerate, sync, check, stage the rebuilt paths
#   tools/after_merge.sh --install  register the `todoc-record` merge driver in this clone (once)
#
# Order: resolve the conflicts of hand-written files first; files marked `-merge` in .gitattributes
# keep the current branch's copy without markers and are rebuilt here, records keep their human keys
# through the `todoc-record` driver and get fresh `facts` here. Then commit.
#
# Env: PYTHON — interpreter with todoc installed (default: .venv/bin/python, else python3).
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

if [[ "${1:-}" == "--install" ]]; then
  git config merge.todoc-record.name "todoc record: facts regenerated, other keys three-way"
  git config merge.todoc-record.driver "python3 tools/merge_record.py %O %A %B %P"
  echo "after_merge: merge driver todoc-record registered"
  exit 0
fi

PY="${PYTHON:-}"
if [[ -z "$PY" ]]; then
  if [[ -x .venv/bin/python ]]; then PY=.venv/bin/python; else PY=python3; fi
fi

if git diff --name-only --diff-filter=U | xargs -r grep -l '^<<<<<<< ' -- 2>/dev/null | grep -q .; then
  echo "after_merge: conflict markers left in:" >&2
  git diff --name-only --diff-filter=U | xargs -r grep -l '^<<<<<<< ' -- >&2
  echo "after_merge: resolve them first, then run again" >&2
  exit 1
fi

projects="$(cd demo/projects && ls -d */ | tr -d / | paste -sd '|' -)"

"$PY" tools/gen_code_docs.py all --no-sync
"$PY" tools/gen_kilo_agents.py
# `--allow-derived`: git itself has just rewritten generated views (counters, -merge copies); they are
# rebuilt right below, so `docs.derived_edited_directly` is expected here and must not stop the script.
"$PY" -m todoc --root demo sync --projects "$projects" --apply --allow-derived --output json > /dev/null
# Counters read the index, so they go after `sync`; twice — the page counts itself.
"$PY" tools/gen_code_docs.py counters > /dev/null
"$PY" tools/gen_code_docs.py counters > /dev/null
"$PY" tools/gen_code_docs.py all --check > /dev/null
"$PY" tools/gen_kilo_agents.py --check > /dev/null

# Stage what the generators own; hand-written files stay for the person to review.
generated=()
for kind in cli_commands code_modules diagnostics config_options test_suites; do
  generated+=(":(glob)demo/projects/*/records/$kind/*.json")
done
generated+=(':(glob)demo/projects/*/references/cli/**' ':(glob)demo/projects/*/references/cli.md'
  ':(glob)demo/projects/*/references/diagnostics.md' ':(glob)demo/projects/*/references/config.md'
  ':(glob).kilo/agents/*.md' 'demo/projects/todoc/state/counters.generated.md')
git add -A -- "${generated[@]}"
echo "after_merge: generated paths rebuilt and staged; review \`git status\`, then commit"
