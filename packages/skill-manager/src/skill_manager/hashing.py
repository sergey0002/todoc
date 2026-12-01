"""Hashes shared with the host: content hash of a file and canonical hash of a plan."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any


def file_hash(path: Path) -> str:
    """``sha256:<hex>`` of the file bytes, read in chunks."""
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return "sha256:" + digest.hexdigest()


def canonical_hash(payload: Any) -> str:
    """Bare hex sha256 of ``json.dumps(payload, sort_keys=True)``: the host plan hash formula."""
    return hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()
