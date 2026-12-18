"""Workspace configuration: defaults merged with ``<workspace>/config.json``."""

from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any

from session_mining.errors import MiningError

CONFIG_NAME = "config.json"

DEFAULTS: dict[str, Any] = {
    "schema_version": 1,
    "drivers": {"kilo": {"db": ""}},
    "cli_commands": ["todoc", "git", "gh", "skill-manager", "session-mining", "pytest", "python", "python3",
                     "pip", "npm", "npx", "node", "kilo", "make", "uv", "cargo", "go"],
    "verify_patterns": ["pytest", "unittest", "npm test", "make test", "cargo test", "go test", "validate", "check",
                        "check-config", "linkcheck", "mypy", "ruff", "git diff", "cat", "diff", "test", "ls"],
    "mutating_patterns": [">", "tee ", "mv ", "cp ", "rm ", "mkdir ", "touch ", "sed -i", "git commit",
                          "git add", "git push", "git merge", "git update-ref", "--apply", "pip install", "npm install"],
    "orientation_patterns": ["--help", "-h", "types list", "tree", "help"],
    "detectors": {
        "blind_retry": {"window": 2},
        "flailing": {"min_variants": 3, "jaccard": 0.6},
        "orientation_loop": {"max_calls": 2},
        "context_thrash": {"min_reads": 4},
        "token_overrun": {"percentile": 95, "min_tokens": 2000},
        "dead_end": {"min_steps": 8},
    },
    "feed": {"budget_tokens": 8000, "summary_chars": 200},
    "redact": {"patterns": []},
}


def _merge(base: dict[str, Any], extra: dict[str, Any]) -> dict[str, Any]:
    merged = copy.deepcopy(base)
    for key, value in extra.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = _merge(merged[key], value)
        else:
            merged[key] = value
    return merged


def load_config(workspace: Path | None) -> dict[str, Any]:
    """Defaults, overlaid by ``config.json`` of ``workspace`` when it exists."""
    if workspace is None or not (workspace / CONFIG_NAME).is_file():
        return copy.deepcopy(DEFAULTS)
    path = workspace / CONFIG_NAME
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise MiningError("config.invalid", f"{path}: {exc.msg} (line {exc.lineno}).", kind="validation",
                          hint="Fix the JSON syntax of config.json.") from exc
    if not isinstance(value, dict):
        raise MiningError("config.invalid", f"{path}: the top level must be an object.", kind="validation",
                          hint="Wrap the settings in { }.")
    return _merge(DEFAULTS, value)
