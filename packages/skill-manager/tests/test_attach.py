"""Dispatcher package installer: preview, no-overwrite, substitutions, CAS."""

import hashlib
import os
from pathlib import Path

import pytest

from skill_manager.attach import AttachPlan, apply_attach, plan_attach
from skill_manager.errors import SkillError


def _package(tmp_path: Path) -> Path:
    pkg = tmp_path / "pkg" / "dispatcher"
    (pkg / "references").mkdir(parents=True)
    (pkg / "SKILL.md").write_text("---\nname: dispatcher\ndescription: Entry.\n---\nRun at {ROOT}.\n",
                                  encoding="utf-8")
    (pkg / "references" / "usage.md").write_text("Literal {ROOT} stays.\n", encoding="utf-8")
    (pkg / "references" / "SKILL.md").write_text("Nested {ROOT} too.\n", encoding="utf-8")
    (pkg / "logo.bin").write_bytes(b"\x00\xff{ROOT}")
    return pkg


def _snapshot(root: Path) -> list[str]:
    return sorted(p.relative_to(root).as_posix() for p in root.rglob("*"))


def _code(call) -> str:
    with pytest.raises(SkillError) as err:
        call()
    return err.value.code


def test_preview_writes_nothing_and_substitutes_only_skill_md(tmp_path):
    pkg = _package(tmp_path)
    platform = tmp_path / "platform"
    platform.mkdir()
    before = _snapshot(tmp_path)
    plan = plan_attach(pkg, platform, name="dispatcher", substitutions={"{ROOT}": "/data"})
    assert _snapshot(tmp_path) == before and not (platform / "dispatcher").exists()
    assert isinstance(plan, AttachPlan) and plan.dest == platform.resolve() / "dispatcher"
    assert [m["path"] for m in plan.manifest] == ["SKILL.md", "logo.bin", "references/SKILL.md",
                                                  "references/usage.md"]
    content = {rel: data for rel, (data, _) in plan.files.items()}
    assert content["SKILL.md"].endswith(b"Run at /data.\n")
    assert content["references/SKILL.md"] == b"Nested /data too.\n"
    assert content["references/usage.md"] == b"Literal {ROOT} stays.\n"
    assert content["logo.bin"] == b"\x00\xff{ROOT}"
    for entry in plan.manifest:
        assert entry["source_hash"] == "sha256:" + hashlib.sha256(content[entry["path"]]).hexdigest()
        assert entry["expected_hash"] is None
    assert plan.plan_hash == plan_attach(pkg, platform, name="dispatcher",
                                         substitutions={"{ROOT}": "/data"}).plan_hash
    assert plan.plan_hash != plan_attach(pkg, platform, name="dispatcher",
                                         substitutions={"{ROOT}": "/other"}).plan_hash


def test_apply_installs_and_repeat_needs_force(tmp_path):
    pkg = _package(tmp_path)
    platform = tmp_path / "platform"
    apply_attach(plan_attach(pkg, platform, name="dispatcher", substitutions={"{ROOT}": "/data"}))
    installed = platform / "dispatcher"
    assert (installed / "SKILL.md").read_text(encoding="utf-8").endswith("Run at /data.\n")
    assert (installed / "logo.bin").read_bytes() == b"\x00\xff{ROOT}"
    assert _code(lambda: plan_attach(pkg, platform, name="dispatcher")) == "attach.exists"
    plan = plan_attach(pkg, platform, name="dispatcher", substitutions={"{ROOT}": "/new"}, force=True)
    assert all(m["expected_hash"] for m in plan.manifest)
    apply_attach(plan, force=True)
    assert (installed / "SKILL.md").read_text(encoding="utf-8").endswith("Run at /new.\n")
    # without substitutions the bytes are copied as they are
    raw = plan_attach(pkg, platform, name="dispatcher", force=True)
    assert raw.files["SKILL.md"][0].endswith(b"Run at {ROOT}.\n")


def test_target_changed_between_plan_and_apply(tmp_path):
    pkg = _package(tmp_path)
    platform = tmp_path / "platform"
    apply_attach(plan_attach(pkg, platform, name="dispatcher"))
    plan = plan_attach(pkg, platform, name="dispatcher", force=True)
    (platform / "dispatcher" / "SKILL.md").write_text("edited\n", encoding="utf-8")
    assert _code(lambda: apply_attach(plan, force=True)) == "write.hash_mismatch"
    assert (platform / "dispatcher" / "SKILL.md").read_text(encoding="utf-8") == "edited\n"
    plan = plan_attach(pkg, platform, name="dispatcher", force=True)
    (platform / "dispatcher" / "logo.bin").unlink()
    assert _code(lambda: apply_attach(plan, force=True)) == "write.hash_mismatch"


def test_new_target_appearing_after_plan_is_exists(tmp_path):
    pkg = _package(tmp_path)
    platform = tmp_path / "platform"
    plan = plan_attach(pkg, platform, name="dispatcher")
    (platform / "dispatcher").mkdir(parents=True)
    assert _code(lambda: apply_attach(plan)) == "attach.exists"          # dest itself appeared
    (platform / "dispatcher" / "SKILL.md").write_text("raced\n", encoding="utf-8")
    assert _code(lambda: apply_attach(plan, force=True)) == "attach.exists"
    assert (platform / "dispatcher" / "SKILL.md").read_text(encoding="utf-8") == "raced\n"


@pytest.mark.skipif(os.name == "nt", reason="symlinks are POSIX only here")
def test_symlinks_are_refused(tmp_path):
    pkg = _package(tmp_path)
    platform = tmp_path / "platform"
    platform.mkdir()
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    (platform / "dispatcher").symlink_to(elsewhere, target_is_directory=True)
    assert _code(lambda: plan_attach(pkg, platform, name="dispatcher", force=True)) == "attach.exists"
    (platform / "dispatcher").unlink()
    (platform / "dispatcher" / "references").mkdir(parents=True)
    (platform / "dispatcher" / "references" / "usage.md").symlink_to(elsewhere / "x.md")
    assert _code(lambda: plan_attach(pkg, platform, name="dispatcher", force=True)) \
        == "access.outside_data_root"
    (platform / "dispatcher" / "references" / "usage.md").unlink()
    plan = plan_attach(pkg, platform, name="dispatcher", force=True)
    (platform / "dispatcher" / "references" / "usage.md").symlink_to(elsewhere / "x.md")
    assert _code(lambda: apply_attach(plan, force=True)) == "access.outside_data_root"
    assert not (elsewhere / "x.md").exists()
    (platform / "dispatcher" / "references" / "usage.md").unlink()
    (pkg / "link.md").symlink_to(elsewhere / "x.md")
    assert _code(lambda: plan_attach(pkg, platform, name="dispatcher", force=True)) \
        == "access.outside_data_root"


def test_bad_package_and_name(tmp_path):
    platform = tmp_path / "platform"
    assert _code(lambda: plan_attach(tmp_path / "absent", platform, name="x")) == "skills.not_found"
    (tmp_path / "nofile").mkdir()
    assert _code(lambda: plan_attach(tmp_path / "nofile", platform, name="x")) == "skills.not_found"
    pkg = _package(tmp_path)
    for name in ("", ".", "..", "a/b", "../escape"):
        assert _code(lambda: plan_attach(pkg, platform, name=name)) == "access.outside_data_root"
    (pkg / "SKILL.md").write_bytes(b"\xff\xfe")
    assert _code(lambda: plan_attach(pkg, platform, name="dispatcher")) == "file.unreadable"
