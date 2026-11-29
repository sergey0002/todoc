from __future__ import annotations

from pathlib import Path

from todoc.adapters.filesystem.ignore import (
    DEFAULT_TODOCIGNORE_TEXT,
    SYSTEM_CONTROL_FILES,
    SYSTEM_RESERVED_DIRS,
    IgnoreMatcher,
    IgnoreRuleHit,
    load_ignore_matcher,
)


def test_root_and_nested_cascade_with_negation_and_explain(tmp_path: Path) -> None:
    (tmp_path / ".todocignore").write_text(
        "# comment\n"
        "\n"
        "node_modules/\n"
        "/root-only.md\n"
        "skills/**/scripts/\n"
        "\\#literal-hash.md\n"
        "\\!literal-bang.md\n",
        encoding="utf-8",
    )
    pkg = tmp_path / "skills" / "pack"
    pkg.mkdir(parents=True)
    (pkg / ".todocignore").write_text(
        "**\n"
        "!/*/\n"
        "!/*/SKILL.md\n"
        "!/.config.json\n",
        encoding="utf-8",
    )
    matcher, diags = load_ignore_matcher(tmp_path)
    assert diags == []
    assert len(matcher.ignore_files) == 2

    assert matcher.is_ignored("node_modules", is_dir=True) is True
    assert matcher.is_ignored("node_modules/pkg/index.js") is True
    assert matcher.is_ignored("root-only.md") is True
    assert matcher.is_ignored("notes/root-only.md") is False
    assert matcher.is_ignored("#literal-hash.md") is True
    assert matcher.is_ignored("!literal-bang.md") is True
    assert matcher.is_ignored("skills/coding/scripts/run.sh") is True
    assert matcher.is_ignored("skills/pack/sub/helper.md") is True
    assert matcher.is_ignored("skills/pack/sub/prompts/p1.md") is True
    assert matcher.is_ignored("skills/pack/sub/SKILL.md") is False
    assert matcher.is_ignored("skills/pack/.config.json") is False
    assert matcher.is_ignored("") is False
    assert matcher.is_ignored(".") is False

    hit = matcher.explain("skills/pack/sub/prompts/p1.md")
    assert hit == IgnoreRuleHit(
        ignored=True,
        source_path="skills/pack/.todocignore",
        line=1,
        pattern="**",
    )
    unmuted = matcher.explain("skills/pack/sub/SKILL.md")
    assert unmuted == IgnoreRuleHit(
        ignored=False,
        source_path="skills/pack/.todocignore",
        line=3,
        pattern="!/*/SKILL.md",
    )
    dir_hit = matcher.explain("node_modules", is_dir=True)
    assert dir_hit == IgnoreRuleHit(
        ignored=True,
        source_path=".todocignore",
        line=3,
        pattern="node_modules/",
    )
    assert matcher.explain("notes/clean.md") is None
    assert matcher.explain(".") is None


def test_can_prune_dir_respects_negations_and_system_invariants(tmp_path: Path) -> None:
    empty_matcher = IgnoreMatcher.empty()
    assert empty_matcher.has_rules is False
    assert empty_matcher.is_ignored("vendor", is_dir=True) is False
    assert empty_matcher.can_prune_dir("vendor") is False
    assert empty_matcher.explain("vendor", is_dir=True) is None

    (tmp_path / ".todocignore").write_text("vendor/\n", encoding="utf-8")
    (tmp_path / "vendor" / "nested").mkdir(parents=True)
    # .todocignore inside pruned dir is not walked
    (tmp_path / "vendor" / "nested" / ".todocignore").write_text("!keep.md\n", encoding="utf-8")
    matcher, diags = load_ignore_matcher(tmp_path)
    assert diags == []
    assert matcher.has_rules is True
    assert len(matcher.ignore_files) == 1
    assert matcher.can_prune_dir("vendor") is True
    assert matcher.can_prune_dir("notes") is False

    (tmp_path / ".todocignore").write_text("vendor/*\n!vendor/keep.md\n", encoding="utf-8")
    matcher_neg, _ = load_ignore_matcher(tmp_path)
    assert matcher_neg.can_prune_dir("vendor") is False

    assert ".todoc" in SYSTEM_RESERVED_DIRS
    assert ".git" in SYSTEM_RESERVED_DIRS
    assert ".todocignore" in SYSTEM_CONTROL_FILES
    assert "__pycache__/" in DEFAULT_TODOCIGNORE_TEXT


def test_invalid_utf8_and_symlinks_and_reserved_dirs_skipped(tmp_path: Path) -> None:
    (tmp_path / ".todoc").mkdir()
    (tmp_path / ".todoc" / ".todocignore").write_text("*\n", encoding="utf-8")
    (tmp_path / "sub").mkdir()
    (tmp_path / "link_dir").symlink_to(tmp_path / "sub", target_is_directory=True)
    (tmp_path / ".todocignore").write_bytes(b"\xff\xfeinvalid")

    matcher, diags = load_ignore_matcher(tmp_path)
    assert len(diags) == 1
    assert diags[0]["code"] == "ignore.unreadable"
    assert diags[0]["path"] == ".todocignore"
    assert matcher.is_ignored("notes/a.md") is False

    absent, absent_diags = load_ignore_matcher(tmp_path / "missing-root")
    assert absent_diags == []
    assert absent.has_rules is False

    nested_only = tmp_path / "nested-only"
    (nested_only / "sub").mkdir(parents=True)
    (nested_only / "sub" / ".todocignore").write_text("*.tmp\n", encoding="utf-8")
    nm, n_diags = load_ignore_matcher(nested_only)
    assert n_diags == []
    assert nm.is_ignored("sub/a.tmp") is True
    assert nm.is_ignored("top.tmp") is False

    import os as _os

    locked = nested_only / "locked"
    locked.mkdir()
    real_scandir = _os.scandir
    try:
        _os.scandir = lambda p, *a, **kw: (_ for _ in ()).throw(OSError("locked")) if str(p).endswith("locked") else real_scandir(p, *a, **kw)  # type: ignore[assignment]
        lm, l_diags = load_ignore_matcher(nested_only)
        assert l_diags == []
        assert lm.is_ignored("sub/a.tmp") is True
    finally:
        _os.scandir = real_scandir
