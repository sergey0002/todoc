"""Verified reads and atomic writes."""

from __future__ import annotations

import hashlib
import os
import tempfile
from pathlib import Path

from skill_manager.errors import SkillError
from skill_manager.paths import within


def read_verified(root: Path, rel: str, expected_hash: str) -> str:
    """Text of ``root/rel`` if its bytes still match ``expected_hash``; newlines normalized to LF.

    A target outside ``root`` or with other bytes is ``read.changed``; an
    unreadable or non-UTF-8 file is ``file.unreadable``. Both are incomplete.
    """
    target = root / rel
    if not within(root, target):
        raise SkillError(f"Source left the dataset: {rel}", "read.changed", "incomplete")
    try:
        content = target.read_bytes()
        if "sha256:" + hashlib.sha256(content).hexdigest() != expected_hash:
            raise SkillError(f"Source changed while reading: {rel}", "read.changed", "incomplete")
        return content.decode("utf-8").replace("\r\n", "\n").replace("\r", "\n")
    except (OSError, UnicodeError) as exc:
        raise SkillError(f"Could not read source: {rel}", "file.unreadable", "incomplete") from exc


def atomic_write(path: Path, content: bytes, *, exclusive: bool = False) -> None:
    """Publish complete bytes atomically; ``exclusive`` requires an absent target."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(dir=str(path.parent), prefix=path.name + ".tmp.")
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
        if exclusive:
            os.link(tmp_name, path)
            os.unlink(tmp_name)
        else:
            os.replace(tmp_name, path)
    except BaseException:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise
