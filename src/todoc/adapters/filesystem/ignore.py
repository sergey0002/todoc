"""Cascading .todocignore matcher built on pathspec.GitIgnoreSpec."""

from __future__ import annotations

import hashlib
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pathspec

SYSTEM_RESERVED_DIRS: frozenset[str] = frozenset({".todoc", ".git", ".skill-manager"})
SYSTEM_CONTROL_FILES: frozenset[str] = frozenset({".todoc.json", ".config.json", ".todocignore"})

DEFAULT_TODOCIGNORE_TEXT = (
    "# Границы индексации todoc (синтаксис gitignore)\n"
    ".obsidian/\n"
    "__pycache__/\n"
    "*.py[cod]\n"
    "node_modules/\n"
    ".venv/\n"
    "venv/\n"
    ".pytest_cache/\n"
    ".ruff_cache/\n"
    ".mypy_cache/\n"
    "dist/\n"
    "build/\n"
    ".DS_Store\n"
    "tmp_kb_skills_audit/\n"
)


@dataclass(frozen=True)
class IgnoreRuleHit:
    """Winning .todocignore rule for a dataset-relative path."""

    ignored: bool
    source_path: str
    line: int
    pattern: str


@dataclass(frozen=True)
class _IgnoreLayer:
    base_dir: str  # "" for root, else posix relative dir ("skills/pack")
    source_path: str  # ".todocignore" or "skills/pack/.todocignore"
    digest: str
    spec: pathspec.GitIgnoreSpec
    rules: tuple[tuple[int, str], ...]  # (1-based line_no, raw_pattern) aligned with spec.patterns
    has_negation: bool


def _normalize_rel(rel_path: str) -> str:
    cleaned = rel_path.strip().replace("\\", "/").strip("/")
    return "" if cleaned == "." else cleaned


def _parse_ignore_file(rel_file: str, raw_bytes: bytes) -> _IgnoreLayer:
    digest = "sha256:" + hashlib.sha256(raw_bytes).hexdigest()
    text = raw_bytes.decode("utf-8")
    active: list[tuple[int, str]] = []
    has_negation = False
    for idx, line in enumerate(text.splitlines(), start=1):
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if stripped.startswith("!"):
            has_negation = True
        active.append((idx, line.rstrip("\r\n")))
    spec = pathspec.GitIgnoreSpec.from_lines(pattern for _, pattern in active)
    parent = os.path.dirname(rel_file)
    return _IgnoreLayer(
        base_dir=parent,
        source_path=rel_file,
        digest=digest,
        spec=spec,
        rules=tuple(active),
        has_negation=has_negation,
    )


class IgnoreMatcher:
    """Deterministic root-to-leaf .todocignore evaluator."""

    def __init__(self, layers: tuple[_IgnoreLayer, ...]) -> None:
        self._layers = layers
        self._by_base = {layer.base_dir: layer for layer in layers}
        self._any_negation = any(layer.has_negation for layer in layers)
        self.ignore_files: tuple[tuple[str, str], ...] = tuple(
            (layer.source_path, layer.digest) for layer in layers
        )

    @classmethod
    def empty(cls) -> IgnoreMatcher:
        return cls(())

    @property
    def has_rules(self) -> bool:
        return bool(self._layers)

    def _applicable_layers(self, clean_path: str) -> list[tuple[_IgnoreLayer, str]]:
        applicable: list[tuple[_IgnoreLayer, str]] = []
        root_layer = self._by_base.get("")
        if root_layer is not None:
            applicable.append((root_layer, clean_path))
        parts = clean_path.split("/")
        prefix = ""
        for idx in range(len(parts) - 1):
            prefix = parts[idx] if not prefix else f"{prefix}/{parts[idx]}"
            layer = self._by_base.get(prefix)
            if layer is not None:
                sub_rel = "/".join(parts[idx + 1 :])
                applicable.append((layer, sub_rel))
        return applicable

    def explain(self, rel_path: str, *, is_dir: bool = False) -> IgnoreRuleHit | None:
        if not self._layers:
            return None
        clean = _normalize_rel(rel_path)
        if not clean:
            return None
        last_hit: IgnoreRuleHit | None = None
        for layer, sub_rel in self._applicable_layers(clean):
            target = f"{sub_rel}/" if is_dir else sub_rel
            res = layer.spec.check_file(target)
            if res.index is not None and res.include is not None:
                line_no, raw_pattern = layer.rules[res.index]
                last_hit = IgnoreRuleHit(
                    ignored=bool(res.include),
                    source_path=layer.source_path,
                    line=line_no,
                    pattern=raw_pattern,
                )
        return last_hit

    def is_ignored(self, rel_path: str, *, is_dir: bool = False) -> bool:
        hit = self.explain(rel_path, is_dir=is_dir)
        return hit.ignored if hit is not None else False

    def can_prune_dir(self, rel_dir: str) -> bool:
        if not self._layers or self._any_negation:
            return False
        return self.is_ignored(rel_dir, is_dir=True)


def load_ignore_matcher(root: Path) -> tuple[IgnoreMatcher, list[dict[str, Any]]]:
    """Discover and parse all active .todocignore files under ``root``."""
    if not root.is_dir():
        return IgnoreMatcher.empty(), []
    root_resolved = root.resolve()
    layers: list[_IgnoreLayer] = []
    diagnostics: list[dict[str, Any]] = []

    def _walk(dir_path: Path, rel_dir: str) -> None:
        ignore_candidate = dir_path / ".todocignore"
        rel_ignore = ".todocignore" if rel_dir == "" else f"{rel_dir}/.todocignore"
        if ignore_candidate.is_file() and not ignore_candidate.is_symlink():
            try:
                raw = ignore_candidate.read_bytes()
                layers.append(_parse_ignore_file(rel_ignore, raw))
            except (OSError, UnicodeDecodeError) as exc:
                diagnostics.append({
                    "code": "ignore.unreadable",
                    "severity": "error",
                    "path": rel_ignore,
                    "message": f"Не удалось прочитать {rel_ignore} как UTF-8: {exc}",
                })
        current = IgnoreMatcher(tuple(layers))
        try:
            entries = sorted(os.scandir(dir_path), key=lambda e: e.name)
        except OSError:
            return
        for entry in entries:
            name = entry.name
            if name in SYSTEM_RESERVED_DIRS or entry.is_symlink():
                continue
            if entry.is_dir(follow_symlinks=False):
                child_rel = name if rel_dir == "" else f"{rel_dir}/{name}"
                if current.can_prune_dir(child_rel):
                    continue
                _walk(Path(entry.path), child_rel)

    _walk(root_resolved, "")
    layers.sort(key=lambda item: item.base_dir)
    return IgnoreMatcher(tuple(layers)), diagnostics
