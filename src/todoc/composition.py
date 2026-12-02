"""Default storage wiring for CLI and standalone application entry points."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, Any

from todoc.adapters.history.backends import EmbeddedBackend, GitBackend, resolve_backend
from todoc.adapters.history.store import FileHistoryStore

if TYPE_CHECKING:
    from todoc.application.modules import ModuleRegistry
    from todoc.application.storage import IndexStore, ParseCache
    from todoc.ports.history import HistoryBackend


def default_index(root: Path) -> IndexStore:
    from todoc.application.registry import RegistryStore

    return RegistryStore(root)


def default_parse_cache(root: Path) -> ParseCache:
    from todoc.application.registry import JsonParseCache

    return JsonParseCache(root)


def default_history_store(root: Path) -> FileHistoryStore:
    return FileHistoryStore(root)


def open_history_backend(root: Path, configured: str | None) -> tuple[HistoryBackend, str | None]:
    return resolve_backend(root, configured)


def default_history_backend(root: Path) -> HistoryBackend:
    return EmbeddedBackend(root)


def open_git(root: Path) -> GitBackend:
    """Read-only git access for ``stale --git-range`` regardless of the configured history backend."""
    return GitBackend(root)


@dataclass(frozen=True)
class ServiceBundle:
    """The wired-together services for one data root.

    Built by :func:`build_service` — the composition root for CLI and
    standalone entry points. Carries the effective module configuration
    alongside the storage services so enabled/disabled modules are visible
    to diagnostics (``doctor``/``capabilities``).
    """

    root: Path
    index: Any
    parse_cache: Any
    history_store: FileHistoryStore
    history_backend: HistoryBackend
    modules: dict[str, bool] = field(default_factory=dict)
    registry: ModuleRegistry | None = None


def build_service(
    root: Path,
    config: dict[str, dict[str, Any]] | None = None,
    *,
    registry: ModuleRegistry | None = None,
    backend_name: str | None = None,
) -> ServiceBundle:
    """Composition root: wire the services for ``root`` from ``config``.

    ``config`` is the parsed ``.todoc/config.json`` (or ``None`` for the
    baseline). Module validation happens here: unknown modules and disabled
    dependencies raise explicitly instead of being silently skipped. The
    resulting bundle carries the effective enabled state for diagnostics.
    """
    from todoc.application.modules import DEFAULT_MODULES, load_module_config

    registry = registry if registry is not None else DEFAULT_MODULES
    if config is None:
        config = load_module_config(root)
    if config is None:
        config = {}
    errors = registry.validate(config)
    if errors:
        from todoc.errors import EXIT_USAGE, TodocError

        raise TodocError("; ".join(errors), EXIT_USAGE, "config.invalid")
    effective = registry.resolve(config)
    index, parse_cache = default_index(root), default_parse_cache(root)
    backend, resolved_name = open_history_backend(root, backend_name)
    return ServiceBundle(
        root=root,
        index=index,
        parse_cache=parse_cache,
        history_store=default_history_store(root),
        history_backend=backend,
        modules=effective,
        registry=registry,
    )
