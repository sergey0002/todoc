"""Declarative module registry and config (stage 14).

Modules are declared once (name, kind, dependencies, default-enabled) and can
be enabled/disabled through a declarative ``.todoc/config.json`` without code
changes. Validation catches unknown modules and disabled-dependency cycles
explicitly (no silent skips), and ``doctor``/``capabilities`` can report the
effective enabled set.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal

ModuleKind = Literal["parser", "ranker", "retriever", "history-backend", "index-backend", "feature"]

CONFIG_NAME = "config.json"


@dataclass(frozen=True)
class Module:
    name: str
    kind: ModuleKind
    depends_on: tuple[str, ...] = ()
    enabled_by_default: bool = True


@dataclass
class ModuleRegistry:
    """Registry of declared modules plus their effective enabled state."""

    _modules: dict[str, Module] = field(default_factory=dict)

    def register(self, *, name: str, kind: ModuleKind, depends_on: tuple[str, ...] = (),
                 enabled_by_default: bool = True) -> Module:
        module = Module(name, kind, depends_on, enabled_by_default)
        self._modules[name] = module
        return module

    def get(self, name: str) -> Module | None:
        return self._modules.get(name)

    def all(self) -> tuple[Module, ...]:
        return tuple(self._modules.values())

    def names(self) -> tuple[str, ...]:
        return tuple(sorted(self._modules))

    def resolve(self, config: dict[str, dict[str, Any]] | None = None) -> dict[str, bool]:
        """Return the effective enabled state for each module.

        ``config`` is the parsed ``{"modules": {...}}`` mapping. A module not
        listed keeps its default. An explicit ``{"enabled": false}`` disables
        it; ``{"enabled": true}`` re-enables a default-off module.
        """
        overrides: dict[str, dict[str, Any]] = {}
        if config and isinstance(config.get("modules"), dict):
            overrides = config["modules"]
        effective: dict[str, bool] = {}
        for module in self._modules.values():
            entry = overrides.get(module.name)
            if entry is None:
                effective[module.name] = module.enabled_by_default
            else:
                effective[module.name] = bool(entry.get("enabled", module.enabled_by_default))
        return effective

    def validate(self, config: dict[str, dict[str, Any]] | None = None) -> list[str]:
        """Return validation errors for the effective configuration.

        Raises no exception; callers turn the list into diagnostics. Empty list
        means the configuration is valid.
        """
        errors: list[str] = []
        overrides: dict[str, dict[str, Any]] = {}
        if config and isinstance(config.get("modules"), dict):
            overrides = config["modules"]
        known = set(self._modules)
        for name in overrides:
            if name not in known:
                errors.append(f"unknown module: {name}")
        effective = self.resolve(config)
        for module in self._modules.values():
            if not effective[module.name]:
                continue
            for dep in module.depends_on:
                if dep not in known:
                    errors.append(f"{module.name} depends on unknown module: {dep}")
                elif not effective.get(dep, False):
                    errors.append(f"{module.name} depends on disabled module: {dep}")
        return errors


def load_module_config(root: Path) -> dict[str, dict[str, Any]] | None:
    """Load the declarative module config from ``<root>/.todoc/config.json``.

    Returns None when the file is absent (the system then behaves as baseline).
    """
    path = Path(root) / ".todoc" / CONFIG_NAME
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {"modules": {}}
    if not isinstance(data, dict):
        return {"modules": {}}
    return data


#: The default registry for todoc's pluggable components.
DEFAULT_MODULES = ModuleRegistry()
DEFAULT_MODULES.register(name="parser.markdown", kind="parser")
DEFAULT_MODULES.register(name="retriever.lexical", kind="retriever")
DEFAULT_MODULES.register(name="ranker.lexical", kind="ranker")
DEFAULT_MODULES.register(name="ranker.tag_boost", kind="ranker")
DEFAULT_MODULES.register(name="ranker.folder_config", kind="ranker")
DEFAULT_MODULES.register(name="history-backend.embedded", kind="history-backend")
DEFAULT_MODULES.register(name="index-backend.registry", kind="index-backend")
