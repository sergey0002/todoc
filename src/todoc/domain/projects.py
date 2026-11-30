"""Project geometry of a DATA_ROOT: ``projects/<slug>/...`` (pure, no I/O).

Ownership is lexical: the first segment after the ``projects`` container names
the project at any depth. Nothing here reads state, flags or the filesystem.
"""
from __future__ import annotations

import re

PROJECTS_DIR = "projects"
CORE_PROJECT = "core"
SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")


def project_of(rel_path: str) -> str | None:
    """Slug of the project owning ``rel_path`` (POSIX, DATA_ROOT-relative), else ``None``."""
    parts = [part for part in rel_path.split("/") if part]
    if len(parts) >= 2 and parts[0] == PROJECTS_DIR:
        return parts[1]
    return None


def project_relative(rel_path: str) -> str | None:
    """Path inside its project (``projects/a/specs/x.md`` → ``specs/x.md``), else ``None``.

    The project folder itself has no inner path and returns ``None``.
    """
    parts = [part for part in rel_path.split("/") if part]
    if len(parts) >= 3 and parts[0] == PROJECTS_DIR:
        return "/".join(parts[2:])
    return None


def is_valid_slug(value: str) -> bool:
    return bool(SLUG_RE.match(value))
