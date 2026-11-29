"""Stage 15 — read-commands must not modify the data root (constitution: read не пишет).

Snapshot the data root before and after every read-only command; any change is a
bug. Write commands are excluded by design (they apply reviewed plans).
"""

from __future__ import annotations

import hashlib
from pathlib import Path

import pytest
from click.testing import CliRunner

from todoc.cli import cli


def _snapshot(root: Path) -> str:
    """Deterministic content digest of every file under the data root."""
    digests: list[tuple[str, str]] = []
    for path in sorted(p for p in root.rglob("*") if p.is_file()):
        digests.append((str(path.relative_to(root)), hashlib.sha256(path.read_bytes()).hexdigest()))
    return hashlib.sha256(repr(digests).encode("utf-8")).hexdigest()


@pytest.mark.parametrize("argv", [
    ["docs", "list"],
    ["docs", "search", "--query", "token"],
    ["docs", "read", "--id", "doc:notes/a.md", "--section", "Top"],
    ["docs", "tree"],
    ["docs", "suggest"],
    ["docs", "links"],
    ["docs", "status"],
    ["records", "list"],
    ["records", "read", "--id", "rec:x"],
    ["records", "status", "--id", "rec:x"],
    ["records", "aggregate"],
    ["explain-path", "notes"],
    ["relations", "tree", "--from", "notes"],
    ["history", "timeline"],
    ["timeline"],
    ["blame", "notes/a.md"],
])
def test_read_command_does_not_write(root, argv):
    runner = CliRunner()
    before = _snapshot(root)
    result = runner.invoke(cli, ["--root", str(root), *argv])
    after = _snapshot(root)
    # exit code may be nonzero for missing inputs, but the data root must be untouched
    assert before == after, f"read command {argv} modified the data root"
