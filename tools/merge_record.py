#!/usr/bin/env python3
"""git merge driver ``todoc-record`` for records whose ``facts`` the generator owns.

Plan ``slug-ids-instead-of-numbers``, task 11. A code-documentation record (``cli_command``,
``code_module``, ``diagnostic_code``, ``config_option``, ``test_suite``) mixes two owners:
``facts`` is written by ``tools/gen_code_docs.py``, every other key (``purpose``, ``cause``,
``fix``, ``relations`` …) by a person or an agent. A text merge of such a file conflicts on
``facts`` (line counts, test lists) on almost every merge; ``-merge`` would throw away the other
branch's human keys. This driver merges by top-level key:

* ``facts`` — the current branch's copy: ``tools/after_merge.sh`` regenerates it from the merged code;
* every other key — three-way: one side changed it → that side wins; both changed it the same way
  → that value; both changed it differently → a conflict (exit 1, the current branch's value stays
  and the file is listed by ``git status`` as conflicted).

A file that is not a JSON object on any side falls back to ``git merge-file``.

Install once per clone (``tools/after_merge.sh --install`` does it)::

    git config merge.todoc-record.name "todoc record: facts regenerated, other keys three-way"
    git config merge.todoc-record.driver "python3 tools/merge_record.py %O %A %B %P"

Without the config git ignores the attribute and merges the file as text, as before.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from typing import Any

#: Keys the generator rewrites on every run: never a reason for a conflict.
GENERATED_KEYS = ("facts",)
_MISSING = object()


def dump_json(data: Any) -> str:
    """The generator's format (``tools/gen_code_docs.py`` ``dump_json``)."""
    return json.dumps(data, ensure_ascii=False, indent=2) + "\n"


def merge(base: dict[str, Any], ours: dict[str, Any], theirs: dict[str, Any]) -> tuple[dict[str, Any], list[str]]:
    """Key-wise three-way merge; returns the merged object and the conflicting keys (ours kept)."""
    merged: dict[str, Any] = {}
    conflicts: list[str] = []
    keys = list(ours) + [key for key in theirs if key not in ours]
    keys += [key for key in base if key not in keys]
    for key in keys:
        b, o, t = base.get(key, _MISSING), ours.get(key, _MISSING), theirs.get(key, _MISSING)
        if key in GENERATED_KEYS:
            value = o if o is not _MISSING else t
        elif o == t or t == b:
            value = o
        elif o == b:
            value = t
        else:
            value = o
            conflicts.append(key)
        if value is not _MISSING:
            merged[key] = value
    return merged, conflicts


def _load(path: Path) -> dict[str, Any] | None:
    try:
        data = json.loads(path.read_text(encoding="utf-8")) if path.stat().st_size else {}
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return None
    return data if isinstance(data, dict) else None


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) < 3:
        print("usage: merge_record.py BASE OURS THEIRS [PATH]", file=sys.stderr)
        return 2
    base_path, ours_path, theirs_path = (Path(a) for a in args[:3])
    name = args[3] if len(args) > 3 else ours_path.name
    loaded = [_load(p) for p in (base_path, ours_path, theirs_path)]
    if any(data is None for data in loaded):
        return subprocess.run(["git", "merge-file", "-L", "ours", "-L", "base", "-L", "theirs",
                               str(ours_path), str(base_path), str(theirs_path)], check=False).returncode
    base, ours, theirs = loaded
    merged, conflicts = merge(base, ours, theirs)  # type: ignore[arg-type]
    ours_path.write_text(dump_json(merged), encoding="utf-8")
    if conflicts:
        print(f"todoc-record: {name}: both branches changed {', '.join(conflicts)}; "
              "the current branch's value is kept — edit the file, then `git add`.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
