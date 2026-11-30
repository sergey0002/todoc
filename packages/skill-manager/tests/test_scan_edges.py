"""Edge cases of the scanner: boundary, strict checks and service directory."""

import os
from pathlib import Path

import pytest

from skill_manager.paths import within
from skill_manager.scan import BODY_MAX_LINES, COMPATIBILITY_MAX, scan_vault


def _write(root: Path, rel: str, front: str, body: str = "") -> Path:
    folder = root / rel
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "SKILL.md").write_text(f"---\n{front}---\n{body}", encoding="utf-8")
    return folder


def _codes(root: Path, **kwargs) -> list[str]:
    return sorted(d["code"] for d in scan_vault(root, **kwargs)[1])


@pytest.mark.skipif(os.name == "nt", reason="symlinks need privileges on Windows")
def test_symlinked_skill_md_outside_vault(tmp_path):
    outside = _write(tmp_path / "outside", "x", "name: x\ndescription: d\n")
    vault = tmp_path / "vault" / "x"
    vault.mkdir(parents=True)
    (vault / "SKILL.md").symlink_to(outside / "SKILL.md")
    skills, diags = scan_vault(tmp_path / "vault")
    assert skills == [] and [d["code"] for d in diags] == ["access.outside_data_root"]
    assert within(tmp_path, outside) and not within(tmp_path / "vault", outside)


def test_non_dict_parser_result_is_missing_front_matter(tmp_path):
    _write(tmp_path, "x", "name: x\ndescription: d\n")
    assert _codes(tmp_path, parse_front_matter=lambda _t: ["not", "a", "map"]) == ["skills.missing_front_matter"]


def test_skill_at_vault_root_and_service_dir_nested(tmp_path):
    (tmp_path / "SKILL.md").write_text("---\nname: vault\ndescription: d\n---\n", encoding="utf-8")
    _write(tmp_path, "a/.skill-manager/x", "name: x\ndescription: d\n")
    skills, _ = scan_vault(tmp_path)
    assert [(s.path, s.section) for s in skills] == [(".", "")]


def test_strict_checks_each_code(tmp_path):
    _write(tmp_path, "compat", f"name: compat\ndescription: d\ncompatibility: {'x' * (COMPATIBILITY_MAX + 1)}\n")
    _write(tmp_path, "meta", "name: meta\ndescription: d\nmetadata:\n  enabled: true\n")
    _write(tmp_path, "allowed", "name: allowed\ndescription: d\nallowed-tools:\n  - Bash\n")
    _write(tmp_path, "long", "name: long\ndescription: d\n", "line\n" * (BODY_MAX_LINES + 1))
    refs = _write(tmp_path, "refs", "name: refs\ndescription: d\n",
                  "See references/ok.md, scripts/gone.sh. Also `assets/gone.png`; not xreferences/no.md\n")
    (refs / "references").mkdir()
    (refs / "references" / "ok.md").write_text("ok\n", encoding="utf-8")
    assert _codes(tmp_path) == []
    diags = scan_vault(tmp_path, strict=True)[1]
    by_path = {(d["path"], d["code"], d["severity"]) for d in diags}
    assert by_path == {
        ("compat/SKILL.md", "skills.long_compatibility", "error"),
        ("meta/SKILL.md", "skills.bad_metadata", "error"),
        ("allowed/SKILL.md", "skills.bad_allowed_tools", "error"),
        ("long/SKILL.md", "skills.long_body", "warning"),
        ("refs/SKILL.md", "skills.missing_reference", "warning"),
    }
    missing = sorted(d["message"] for d in diags if d["code"] == "skills.missing_reference")
    assert len(missing) == 2 and "assets/gone.png" in missing[0] and "scripts/gone.sh" in missing[1]
    long_body = next(d for d in diags if d["code"] == "skills.long_body")
    assert long_body["location"] == {}


def test_strict_accepts_valid_optional_fields(tmp_path):
    _write(tmp_path, "ok", "name: ok\ndescription: d\ncompatibility: Python 3.11\nmetadata:\n  version: \"2\"\n"
                           "allowed-tools: Bash(git:*) Read\n")
    _write(tmp_path, "empty", "name: empty\ndescription: d\nmetadata:\n")
    assert _codes(tmp_path, strict=True) == []
