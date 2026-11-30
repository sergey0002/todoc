"""Stage 3 — unified path policy: containment and escape rejection."""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from todoc.application.policy import (
    PATH_OUT_OF_ROOT,
    PATH_SCOPE_VIOLATION,
    assert_within_root,
    check_scope,
    normalize_within,
    relative_within,
    within_root,
)
from todoc.application.write import apply_write_plan, plan_edit_ops
from todoc.domain.models import WritePlan
from todoc.errors import AccessError, ValidationError


def test_within_root_accepts_nested_target(tmp_path: Path) -> None:
    root = tmp_path / "root"
    target = root / "notes" / "a.md"
    root.mkdir()
    (root / "notes").mkdir()
    assert within_root(root, target) is True


def test_normalize_within_returns_resolved_path(tmp_path: Path) -> None:
    root = tmp_path / "root"
    (root / "notes").mkdir(parents=True)
    target = root / "notes" / ".." / "notes" / "a.md"
    resolved = normalize_within(root, target)
    assert resolved == (root / "notes" / "a.md").resolve()


def test_normalize_within_rejects_dotdot_escape(tmp_path: Path) -> None:
    root = tmp_path / "root"
    root.mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    target = root / ".." / "outside" / "evil.md"
    with pytest.raises(AccessError) as exc:
        normalize_within(root, target)
    assert exc.value.code == PATH_OUT_OF_ROOT


def test_normalize_within_rejects_absolute_outside_root(tmp_path: Path) -> None:
    root = tmp_path / "root"
    root.mkdir()
    outside = tmp_path / "elsewhere" / "evil.md"
    with pytest.raises(AccessError) as exc:
        normalize_within(root, outside)
    assert exc.value.code == PATH_OUT_OF_ROOT


def test_normalize_within_rejects_symlink_escape(tmp_path: Path) -> None:
    if os.name == "nt":
        pytest.skip("symlink containment semantics differ on Windows")
    root = tmp_path / "root"
    (root / "notes").mkdir(parents=True)
    outside = tmp_path / "outside"
    outside.mkdir()
    link = root / "notes" / "link.md"
    link.symlink_to(outside / "secret.md")
    with pytest.raises(AccessError) as exc:
        normalize_within(root, link)
    assert exc.value.code == PATH_OUT_OF_ROOT


def test_assert_within_root_is_alias(tmp_path: Path) -> None:
    root = tmp_path / "root"
    (root / "notes").mkdir(parents=True)
    resolved = assert_within_root(root, root / "notes" / "a.md")
    assert resolved.name == "a.md"


def test_check_scope_accepts_relative_and_absolute(tmp_path: Path) -> None:
    root = tmp_path / "root"
    (root / "notes").mkdir(parents=True)
    rel_scope = check_scope(root, "notes")
    abs_scope = check_scope(root, root / "notes")
    assert rel_scope == abs_scope == (root / "notes").resolve()


def test_check_scope_rejects_escape(tmp_path: Path) -> None:
    root = tmp_path / "root"
    root.mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    with pytest.raises(AccessError) as exc:
        check_scope(root, outside)
    assert exc.value.code == PATH_SCOPE_VIOLATION


def test_check_scope_violation_code_when_scope_escapes(tmp_path: Path) -> None:
    root = tmp_path / "root"
    root.mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    # An absolute scope outside the root surfaces as a scope violation.
    with pytest.raises(AccessError) as exc:
        check_scope(root, outside / "deep")
    assert exc.value.code == PATH_SCOPE_VIOLATION


def test_relative_within_returns_posix_relative(tmp_path: Path) -> None:
    root = tmp_path / "root"
    (root / "notes").mkdir(parents=True)
    rel = relative_within(root, root / "notes" / "a.md")
    assert rel == "notes/a.md"


def test_relative_within_rejects_escape(tmp_path: Path) -> None:
    root = tmp_path / "root"
    root.mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    with pytest.raises(AccessError) as exc:
        relative_within(root, outside / "x.md")
    assert exc.value.code == PATH_OUT_OF_ROOT


def test_scope_violation_code_is_reserved_constant() -> None:
    assert PATH_SCOPE_VIOLATION == "path.scope_violation"


# --- Write-scenario control tests: escapes must be rejected, not silently skipped. ---


def test_plan_edit_ops_rejects_escaping_rel_path(tmp_path: Path) -> None:
    root = tmp_path / "root"
    root.mkdir()
    (root / "notes").mkdir()
    (root / "notes" / "keep.md").write_text("# keep\n", encoding="utf-8")
    with pytest.raises(ValidationError) as exc:
        plan_edit_ops(root, "../escape.md", [{"line": 1, "text": "x"}])
    assert exc.value.code == "docs.unsafe_path"


def test_apply_write_plan_rejects_symlink_escape(tmp_path: Path) -> None:
    if os.name == "nt":
        pytest.skip("symlink containment semantics differ on Windows")
    root = tmp_path / "root"
    (root / "notes").mkdir(parents=True)
    outside = tmp_path / "outside"
    outside.mkdir()
    outside_file = outside / "secret.json"
    link = root / "notes" / "link.json"
    link.symlink_to(outside_file)
    plan = WritePlan(
        dataset_id="d",
        target_path="notes/link.json",
        new_content="{}\n",
        expected_hash=None,
        new_hash="sha256:deadbeef",
        basis="test",
        validations=(),
    )
    with pytest.raises(AccessError) as exc:
        apply_write_plan(root, plan)
    assert exc.value.code == "access.outside_data_root"
