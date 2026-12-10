"""Stage 5 — capability registry: metadata, canonical keys, two-way checks."""

from __future__ import annotations

import re
from pathlib import Path

import click

from todoc.cli import cli
from todoc.output.capabilities import (
    CANONICAL_CAS_KEYS,
    CANONICAL_LAUNCH_KEYS,
    CANONICAL_OPTION_ALIASES,
    CANONICAL_TYPE_KEYS,
    EFFECT_PREVIEW,
    EFFECT_READ,
    EFFECT_WRITE,
    SCOPE_NO_ROOT,
    SCOPE_SINGLE_ROOT,
    capability_registry,
    canonical_key,
    command_inventory,
    is_deprecated_spelling,
    metadata_for,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
REFERENCE = REPO_ROOT / "demo" / "projects" / "todoc" / "references" / "cli"  # tools/gen_code_docs.py render

VALID_EFFECTS = {EFFECT_READ, EFFECT_WRITE, EFFECT_PREVIEW}
VALID_SCOPES = {SCOPE_SINGLE_ROOT, "multi-root", SCOPE_NO_ROOT}


def _leaves() -> list[tuple[str, ...]]:
    return [entry.path for entry in command_inventory(cli) if not entry.group]


def test_registry_matches_click_tree() -> None:
    """Every registry entry is a real Click command and the counts agree."""
    registry = capability_registry(cli)
    leaves = [entry for entry in registry if not entry.group]
    # All registry paths resolve to real Click commands.
    for entry in registry:
        command = cli
        for part in entry.path:
            command = command.commands[part]
        assert isinstance(command, click.Command)
    # No leaf command is missing from the registry.
    click_leaves = {" ".join(path) for path in _leaves()}
    registry_leaves = {" ".join(entry.path) for entry in leaves}
    assert click_leaves == registry_leaves
    assert len(leaves) == 110


def test_every_command_has_valid_metadata() -> None:
    """Every leaf command carries well-formed capability metadata."""
    for entry in capability_registry(cli):
        if entry.group:
            continue
        meta = entry.metadata
        assert meta.effect in VALID_EFFECTS, entry.path
        assert meta.scope in VALID_SCOPES, entry.path
        assert meta.formats == ("json", "table", "markdown"), entry.path
        assert meta.guidance_profile in ("compact", "guided"), entry.path


def test_metadata_classification_is_sensible() -> None:
    """Read/write/preview and scope classification follow the registry tables."""
    by_name = {" ".join(entry.path): entry.metadata for entry in capability_registry(cli)}
    assert by_name["validate"].effect == EFFECT_READ
    assert by_name["sync"].effect == EFFECT_WRITE
    assert by_name["change validate"].effect == EFFECT_PREVIEW
    assert by_name["init"].scope == SCOPE_NO_ROOT
    assert by_name["docs read"].scope == SCOPE_SINGLE_ROOT
    # Guidance profile is guided for mutations, compact for reads.
    assert by_name["sync"].guidance_profile == "guided"
    assert by_name["docs read"].guidance_profile == "compact"


def test_registry_vs_cli_reference_document() -> None:
    """Every leaf command appears as a section of the generated reference ``references/cli/*.md``."""
    registry_leaves = {" ".join(entry.path) for entry in capability_registry(cli) if not entry.group}
    headings = {heading for page in REFERENCE.glob("*.md")
                for heading in re.findall(r"^## `todoc (.+)`$", page.read_text(encoding="utf-8"), re.M)}
    assert registry_leaves.issubset(headings)
    assert len(registry_leaves) == 110


def test_canonical_launch_keys_exist() -> None:
    canonical = {key.canonical for key in CANONICAL_LAUNCH_KEYS}
    assert {"--root", "--output", "--no-input"}.issubset(canonical)


def test_canonical_key_resolves_aliases() -> None:
    assert canonical_key("--depth") == "--depth"
    assert canonical_key("--max-depth") == "--depth"
    assert canonical_key("--dry-run") == "--dry-run"
    assert canonical_key("--preview") == "--dry-run"
    assert canonical_key("--history-tag") == "--history-tag"
    assert canonical_key("--tag") == "--history-tag"


def test_cas_keys_canonical_and_deprecated() -> None:
    cas = {key.canonical: key for key in CANONICAL_CAS_KEYS}
    assert "--if-hash" in cas
    assert cas["--if-hash"].deprecated == ("--if-plan-hash", "--expected-hash")
    assert canonical_key("--if-hash") == "--if-hash"
    assert is_deprecated_spelling("--if-plan-hash")
    assert is_deprecated_spelling("--expected-hash")
    assert not is_deprecated_spelling("--if-hash")


def test_type_keys_split_and_deprecated() -> None:
    types = {key.canonical: key for key in CANONICAL_TYPE_KEYS}
    assert "--doc-type" in types
    assert "--entity-type" in types
    assert "--type" in types["--doc-type"].deprecated
    assert "--type" in types["--entity-type"].deprecated
    assert is_deprecated_spelling("--type")
    assert canonical_key("--type") == "--doc-type"
    assert canonical_key("--doc-type") == "--doc-type"


def test_unknown_spelling_returns_none() -> None:
    assert canonical_key("--not-a-key") is None
    assert is_deprecated_spelling("--not-a-key") is False


def test_metadata_for_default_is_read() -> None:
    meta = metadata_for(("docs", "read"))
    assert meta.effect == EFFECT_READ
    assert meta.next_actions == ()


def test_unified_command_keeps_explicit_log_level() -> None:
    """A command that declares --log-level itself is not given a duplicate."""
    import click
    from todoc.output.capabilities import UnifiedCommand

    @click.group()
    def root_group() -> None:
        pass

    @root_group.command(cls=UnifiedCommand)
    @click.option("--log-level", default=None)
    def read() -> None:
        click.echo("ok")

    from click.testing import CliRunner

    result = CliRunner().invoke(root_group, ["read"])
    assert result.exit_code == 0 and result.output == "ok\n"
    log_levels = [p.name for p in read.params if p.name == "log_level"]
    assert len(log_levels) == 1
