"""Path boundary helpers."""

from __future__ import annotations

from pathlib import Path


def within(root: Path, candidate: Path) -> bool:
    """True when ``candidate`` resolves inside the resolved ``root`` (symlinks followed)."""
    try:
        candidate.resolve().relative_to(root.resolve())
    except ValueError:
        return False
    return True
