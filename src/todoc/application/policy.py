"""Unified path-containment policy (stage 3).

Every write scenario that resolves a target path inside a dataset root must
go through this module, so containment is enforced by one mechanism — not by
per-handler checks. Symlinks, ``..`` traversal and absolute paths are all
resolved before the containment test, so a target cannot escape the root.

The primitive predicate (``is_within_root``) lives in the filesystem adapter;
this module adds the canonical write-boundary API on top of it and turns
violations into an explicit access error (exit-code contract).
"""

from __future__ import annotations

from pathlib import Path

from todoc.adapters.filesystem.scanner import is_within_root
from todoc.errors import AccessError

PATH_OUT_OF_ROOT = "path.out_of_root"
PATH_SCOPE_VIOLATION = "path.scope_violation"


def within_root(root: Path, candidate: Path) -> bool:
    """Return True if ``candidate`` resolves inside ``root``."""
    return is_within_root(root, candidate)


def normalize_within(root: Path, target: Path) -> Path:
    """Resolve ``target`` and require it to stay inside ``root``.

    Returns the resolved ``target``. Raises :class:`AccessError` if the
    resolved path escapes the root (via ``..``, an absolute path, or a
    symlink that resolves outside).
    """
    root_resolved = root.resolve()
    resolved = target.resolve()
    if not is_within_root(root_resolved, resolved):
        raise AccessError(
            f"Target leaves the dataset root: {target}",
            code=PATH_OUT_OF_ROOT,
        )
    return resolved


def assert_within_root(root: Path, target: Path) -> Path:
    """Alias for :func:`normalize_within` — the write-boundary assertion."""
    return normalize_within(root, target)


def check_scope(root: Path, scope: Path | str) -> Path:
    """Resolve a sub-root scope and require it to stay inside ``root``.

    A scope is a directory (or path prefix) under which operations are
    confined. It must resolve inside the root; otherwise an
    :class:`AccessError` (``path.scope_violation``) is raised.
    """
    target = Path(scope)
    if not target.is_absolute():
        target = root / target
    root_resolved = root.resolve()
    resolved = target.resolve()
    if not is_within_root(root_resolved, resolved):
        raise AccessError(
            f"Scope leaves the dataset root: {scope}",
            code=PATH_SCOPE_VIOLATION,
        )
    return resolved


def relative_within(root: Path, target: Path) -> str:
    """Return the POSIX relative path of ``target`` within ``root``.

    Useful for diagnostics/history when the target is already verified to be
    inside the root. Raises :class:`AccessError` if it is not.
    """
    resolved = normalize_within(root, target)
    root_resolved = root.resolve()
    return resolved.relative_to(root_resolved).as_posix()


def resolve_output_within(root: Path, out: str) -> Path:
    """Resolve an ``--out`` target and refuse targets outside ``root``.

    Containment is checked on the resolved path, so symlinks and ``..`` cannot
    be used to write outside the dataset root. Raises :class:`AccessError`.
    """
    candidate = Path(out)
    if not candidate.is_absolute():
        candidate = root / candidate
    resolved = candidate.resolve()
    base = Path(root).resolve()
    if base not in resolved.parents:
        raise AccessError(f"--out must stay inside DATA_ROOT ({base}): {resolved}",
                          "access.outside_data_root")
    return resolved
