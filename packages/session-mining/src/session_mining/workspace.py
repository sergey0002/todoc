"""The system workspace: a folder with the contract, config, skills and the derived index.

Layout (``session-mining init``)::

    <workspace>/
      CONTRACT.md      what the system does and how an agent uses it
      config.json      thresholds, driver paths, redaction patterns
      .gitignore       keeps ``out/`` (raw analysis artefacts) out of git
      index.md         derived table of contents of ``skills/`` (skill-manager)
      skills/_system/  system skills shipped with the package
      skills/<section>/<name>/  child skills drafted from sessions
      out/<session>/   parse results: session.json, steps.jsonl, session.md, ...
"""

from __future__ import annotations

import os
import tempfile
from dataclasses import dataclass
from importlib import resources
from pathlib import Path
from typing import Any

from skill_manager import load_section_meta, render_index, scan_vault, validate_vault

from session_mining.config import CONFIG_NAME
from session_mining.errors import MiningError
from session_mining.jsonio import atomic_write, canonical_hash, digest

ENV_WORKSPACE = "SESSION_MINING_HOME"
DEFAULT_WORKSPACE = "session-mining"
INDEX_NAME = "index.md"
SKILLS_DIR = "skills"
OUT_DIR = "out"
PROTOCOL = "skills/_system/context-mining/references/marking-protocol.md"
COMMAND = "session-mining"


def resolve_workspace(option: str | None) -> Path:
    """``--workspace``, else ``$SESSION_MINING_HOME``, else ``./session-mining``."""
    return Path(option or os.environ.get(ENV_WORKSPACE) or DEFAULT_WORKSPACE)


def require_workspace(path: Path) -> Path:
    if not (path / CONFIG_NAME).is_file():
        raise MiningError("workspace.missing", f"No session-mining workspace at {path}.", kind="usage",
                          hint=f"Create it: {COMMAND} init {path} (preview), then --apply --if-hash <plan_hash>.")
    return path


def _template_files() -> dict[str, str]:
    root = resources.files("session_mining") / "data" / "workspace"
    files: dict[str, str] = {}

    def walk(node: Any, prefix: str) -> None:
        for child in sorted(node.iterdir(), key=lambda c: c.name):
            rel = f"{prefix}{child.name}"
            if child.is_dir():
                walk(child, rel + "/")
            else:
                files[rel] = child.read_text(encoding="utf-8")

    walk(root, "")
    return files


def skills_dir(workspace: Path) -> Path:
    return workspace / SKILLS_DIR


def render_workspace_index(workspace: Path) -> str:
    vault = skills_dir(workspace)
    skills, _ = scan_vault(vault)
    return render_index(skills, load_section_meta(vault))


@dataclass(frozen=True)
class InitPlan:
    target: Path
    files: dict[str, str]

    @property
    def plan_hash(self) -> str:
        return canonical_hash({rel: digest(text, 64) for rel, text in self.files.items()})

    def as_dict(self) -> dict[str, Any]:
        return {"target": str(self.target), "files": sorted(self.files), "plan_hash": self.plan_hash}


def plan_init(target: Path) -> InitPlan:
    if target.exists() and (not target.is_dir() or any(target.iterdir())):
        raise MiningError("workspace.exists", f"{target} already exists and is not empty.", kind="conflict",
                          hint="Choose another folder or keep the existing workspace.")
    files = _template_files()
    # The derived index is rendered from the template skills exactly as `index` would render it.
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        for rel, text in files.items():
            (root / rel).parent.mkdir(parents=True, exist_ok=True)
            (root / rel).write_text(text, encoding="utf-8")
        files[INDEX_NAME] = render_workspace_index(root)
    return InitPlan(target, files)


def check_hash(plan_hash: str, if_hash: str | None) -> None:
    if if_hash is None:
        raise MiningError("usage.if_hash_required", "--apply needs --if-hash with the plan_hash of the preview.",
                          kind="usage", hint="Run the command without --apply, then repeat with --if-hash.")
    if if_hash != plan_hash:
        raise MiningError("plan.hash_mismatch", "The plan changed since the preview.", kind="conflict",
                          hint="Preview again and pass the new plan_hash.",
                          details={"expected": if_hash, "actual": plan_hash})


def apply_init(plan: InitPlan) -> None:
    for rel, text in plan.files.items():
        atomic_write(plan.target / rel, text.encode("utf-8"))


def write_index(workspace: Path) -> bool:
    """Rebuild ``index.md``; ``True`` when the file changed."""
    text = render_workspace_index(workspace)
    path = workspace / INDEX_NAME
    if path.is_file() and path.read_text(encoding="utf-8") == text:
        return False
    atomic_write(path, text.encode("utf-8"))
    return True


def check_workspace(workspace: Path) -> list[dict[str, Any]]:
    """skill-manager strict validation with the index, plus workspace invariants."""
    diags = validate_vault(skills_dir(workspace), index_file=workspace / INDEX_NAME, strict=True, command=COMMAND)
    if not (workspace / PROTOCOL).is_file():
        diags.append({"code": "workspace.protocol_missing", "severity": "error", "path": PROTOCOL,
                      "message": "The marking protocol is missing.",
                      "suggested_fixes": [f"Restore {PROTOCOL} from a fresh `{COMMAND} init`."]})
    ignore = workspace / ".gitignore"
    if not ignore.is_file() or "out/" not in ignore.read_text(encoding="utf-8").split():
        diags.append({"code": "workspace.out_not_ignored", "severity": "warning", "path": ".gitignore",
                      "message": "out/ holds raw session data and must be ignored by git.",
                      "suggested_fixes": ["Add a line `out/` to .gitignore of the workspace."]})
    return diags


def out_dir(workspace: Path, key: str) -> Path:
    return workspace / OUT_DIR / key
