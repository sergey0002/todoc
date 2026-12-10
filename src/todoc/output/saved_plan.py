"""Saved previews: ``--save-plan FILE`` now, ``todoc plan apply --plan-file FILE`` later (design-q-review-first-cost, option b).

A preview of any write command that answers with a CAS hash can be saved to a file:
the command line (without ``--preview``/``--save-plan``), the working directory, the
hash and the preview itself. Applying the file replays that command line with
``--apply --if-hash <hash>``, so exactly the previewed change lands or nothing does
(``write.hash_mismatch`` when the data moved on). The agent's second call shrinks to
``plan apply --plan-file FILE`` and the user can open the file to see what was shown.
"""

from __future__ import annotations

import json
import os
from contextvars import ContextVar, Token
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

#: ``kind`` of a saved-preview file; ``plan apply`` tells it apart from an SDK BatchPlan.
SAVED_PLAN_KIND = "todoc.saved_plan"
SAVED_PLAN_VERSION = 1

#: Result keys holding the hash ``--if-hash`` checks, in order of preference.
HASH_KEYS = ("plan_hash", "expected_hash")

#: Tokens a saved command line never carries: the replay adds its own apply flags.
FORBIDDEN_TOKENS = ("--apply", "--if-hash", "--if-plan-hash", "--expected-hash", "--save-plan")

_REQUEST: ContextVar[dict[str, Any] | None] = ContextVar("todoc_save_plan", default=None)


def strip_argv(argv: list[str]) -> list[str]:
    """The command line to replay: drop ``--preview`` and ``--save-plan [=]FILE``."""
    out: list[str] = []
    skip = False
    for token in argv:
        if skip:
            skip = False
        elif token == "--save-plan":
            skip = True
        elif token == "--preview" or token.startswith("--save-plan="):
            continue
        else:
            out.append(token)
    return out


def request_save(path: str, argv: list[str], command: str) -> Token:
    """Arm the hook for this invocation; the first emitted envelope is saved."""
    return _REQUEST.set({"path": path, "argv": strip_argv(argv), "command": command, "cwd": os.getcwd()})


def reset(token: Token) -> None:
    _REQUEST.reset(token)


def _warning(dataset_id: str, path: str, message: str) -> dict[str, Any]:
    return {"dataset_id": dataset_id, "id": "plan.not_saved", "code": "plan.not_saved",
            "severity": "warning", "path": path, "message": message}


def _inside(path: Path, root: str | None) -> bool:
    if not root:
        return False
    try:
        path.relative_to(Path(root).resolve())
    except ValueError:
        return False
    return True


def on_emit(envelope: Any) -> None:
    """Save the preview carried by ``envelope`` when ``--save-plan`` armed this call."""
    request = _REQUEST.get()
    if request is None:
        return
    _REQUEST.set(None)
    result = envelope.data.get("result")
    if not envelope.ok or not isinstance(result, dict):
        return
    scope = (envelope.data.get("meta") or {}).get("scope") or {}
    dataset_id = str(scope.get("dataset_id") or "")
    target = Path(request["cwd"], request["path"]).resolve()
    hash_value = next((result[key] for key in HASH_KEYS if isinstance(result.get(key), str)), None)
    problem = None
    if result.get("applied") is True:
        problem = "Команда уже применена — сохранять нечего."
    elif hash_value is None:
        problem = "Ответ без хэша плана (plan_hash / expected_hash) — такой предпросмотр не сохраняется."
    elif _inside(target, scope.get("root")):
        problem = "Файл плана внутри датасета стал бы его документом: укажите путь вне корня датасета."
    if problem is not None:
        envelope.diagnostics.append(_warning(dataset_id, request["path"], problem))
        envelope.ok = not any(item.get("severity") == "error" for item in envelope.diagnostics)
        return
    payload = {
        "kind": SAVED_PLAN_KIND,
        "version": SAVED_PLAN_VERSION,
        "command": request["command"],
        "argv": request["argv"],
        "cwd": request["cwd"],
        "dataset_id": dataset_id,
        "if_hash": hash_value,
        "created": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "preview": result,
    }
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp = target.with_name(target.name + ".tmp")
    tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    os.replace(tmp, target)
    result["saved_plan"] = str(target)
    envelope.next_actions = [{"argv": ["todoc", "plan", "apply", "--plan-file", str(target)],
                              "purpose": "Применить сохранённый предпросмотр (тот же план или отказ при изменениях)"},
                             *envelope.next_actions]


def replay_argv(data: dict[str, Any]) -> tuple[list[str], str]:
    """Validated command line (with ``--apply --if-hash``) and working directory of a saved plan.

    Raises ``ValueError`` with a human message on a malformed file.
    """
    if data.get("version") != SAVED_PLAN_VERSION:
        raise ValueError(f"Unsupported saved plan version: {data.get('version')!r}.")
    argv, if_hash, cwd = data.get("argv"), data.get("if_hash"), data.get("cwd")
    if not isinstance(argv, list) or not argv or not all(isinstance(token, str) for token in argv):
        raise ValueError("Saved plan needs a non-empty argv list of strings.")
    if not isinstance(if_hash, str) or not if_hash or not isinstance(cwd, str) or not cwd:
        raise ValueError("Saved plan needs if_hash and cwd strings.")
    for token in argv:
        if token.split("=", 1)[0] in FORBIDDEN_TOKENS:
            raise ValueError(f"Saved argv must not carry {token.split('=', 1)[0]}: the replay adds it.")
    return [*argv, "--apply", "--if-hash", if_hash], cwd
