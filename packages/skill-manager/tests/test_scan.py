"""Vault scanner: parity with the host scanner plus package-only behaviour.

The first nine tests are ports of the host tests for its skills scanner and
duplicate check. They run with ``parse_front_matter=parse_yaml_lite``, the
host's YAML-lite semantics, which is what parity means.
"""

from pathlib import Path

from skill_manager.frontmatter import parse_yaml_lite
from skill_manager.scan import check_duplicates, effective_name, scan_vault


def _skill(root: Path, rel: str, name: str, desc: str = "Описание скила") -> None:
    d = root / "skills" / rel
    d.mkdir(parents=True)
    (d / "SKILL.md").write_text(
        f"---\nname: {name}\ndescription: {desc}\n---\n\n# {name}\n", encoding="utf-8")


def _scan(root: Path, **kwargs):
    return scan_vault(root, parse_front_matter=parse_yaml_lite, **kwargs)


def test_scan_detects_skill_and_sections(tmp_path):
    _skill(tmp_path, "coding/git/commit-message", "commit-message")
    _skill(tmp_path, "coding/git/!legacy-deploy", "legacy-deploy")
    (tmp_path / "skills/coding/git/release").mkdir(parents=True)  # a section, not a skill
    skills, diags = _scan(tmp_path / "skills")
    assert [s.name for s in skills] == ["commit-message", "legacy-deploy"]
    assert [s.section for s in skills] == ["coding/git", "coding/git"]
    assert [s.muted for s in skills] == [False, True]
    assert effective_name("!legacy-deploy") == "legacy-deploy"
    assert diags == []


def test_scan_counts_resources_and_top_level(tmp_path):
    _skill(tmp_path, "kb-guide", "kb-guide")
    d = tmp_path / "skills/kb-guide"
    (d / "references").mkdir()
    (d / "references/cheatsheet.md").write_text("x\n", encoding="utf-8")
    (d / "scripts").mkdir()
    (d / "scripts/run.sh").write_text("#!/bin/sh\n", encoding="utf-8")
    skills, diags = _scan(tmp_path / "skills")
    assert [s.section for s in skills] == [""]
    assert (skills[0].refs, skills[0].scripts, skills[0].assets) == (1, 1, 0)
    assert skills[0].muted is False
    assert diags == []


def test_scan_reports_front_matter_problems(tmp_path):
    d = tmp_path / "skills/writing/broken"
    d.mkdir(parents=True)
    (d / "SKILL.md").write_text("# Нет front matter\n", encoding="utf-8")
    skills, diags = _scan(tmp_path / "skills")
    assert skills == []
    assert {x["code"] for x in diags} == {"skills.missing_front_matter"}
    assert diags[0]["path"].endswith("writing/broken/SKILL.md")
    assert "line" in diags[0]["location"]
    assert diags[0]["suggested_fixes"]


def test_scan_unreadable_skill_md(tmp_path):
    d = tmp_path / "skills" / "broken"
    d.mkdir(parents=True)
    (d / "SKILL.md").write_bytes(b"\xff\xfe\x00not-utf8")
    skills, diags = _scan(tmp_path / "skills")
    assert skills == []
    assert any("не читается" in x["message"] for x in diags)


def test_scan_unparseable_skill_md(tmp_path):
    d = tmp_path / "skills" / "boom"
    d.mkdir(parents=True)
    (d / "SKILL.md").write_text("---\nname: boom\ndescription: x\n---\n\n# ok\n", encoding="utf-8")

    def boom(_text):
        raise RuntimeError("parse exploded")

    skills, diags = scan_vault(tmp_path / "skills", parse_front_matter=boom)
    assert skills == []
    assert any("не парсится" in x["message"] for x in diags)


def test_all_skill_codes(tmp_path):
    _skill(tmp_path, "coding/a", "a", "x" * 1100)            # long_description
    b = tmp_path / "skills/coding/b"                          # bad_name + name_mismatch
    b.mkdir(parents=True)
    (b / "SKILL.md").write_text("---\nname: Wrong_Name\ndescription: ok\n---\n", encoding="utf-8")
    _skill(tmp_path, "coding/silent", "silent", "")           # empty_description
    _skill(tmp_path, "coding/p/c", "c", "первый")             # duplicate_name (two folders,
    _skill(tmp_path, "coding/q/c", "c", "второй")             # one name)
    skills, diags = _scan(tmp_path / "skills")
    codes = {d["code"] for d in diags + check_duplicates(skills)}
    assert {"skills.long_description", "skills.bad_name", "skills.name_mismatch",
            "skills.empty_description", "skills.duplicate_name"} <= codes
    loc = [d for d in diags if d["code"] == "skills.bad_name"][0]
    assert loc["path"].endswith("coding/b/SKILL.md") and "line" in loc["location"]
    assert loc["suggested_fixes"]


def test_valid_vault_has_no_diagnostics(tmp_path):
    _skill(tmp_path, "coding/git/commit-message", "commit-message", "Пишет commit message.")
    _skill(tmp_path, "coding/git/!legacy-deploy", "legacy-deploy", "Мьютнутый, но валидный.")
    skills, diags = _scan(tmp_path / "skills")
    assert diags == []
    assert check_duplicates(skills) == []


def test_muted_folder_validates_by_effective_name(tmp_path):
    _skill(tmp_path, "tracker/!jira-fetch", "jira-fetch", "Тянет задачу.")
    skills, diags = _scan(tmp_path / "skills")
    assert skills[0].muted is True and skills[0].name == "jira-fetch"
    assert diags == []
    assert check_duplicates(skills) == []


def test_missing_vault_yields_nothing_and_paths_are_vault_relative(tmp_path):
    """Port of the host dataset-merge test: the package has no dataset, only the vault part."""
    _skill(tmp_path, "coding/b", "Wrong_Name", "ok")
    skills, diags = _scan(tmp_path / "skills")
    assert {d["code"] for d in diags} == {"skills.bad_name", "skills.name_mismatch"}
    assert all(d["path"] == "coding/b/SKILL.md" for d in diags)
    assert [s.skill_md for s in skills] == ["coding/b/SKILL.md"]
    assert _scan(tmp_path / "absent") == ([], [])


def test_parser_port_and_ignore(tmp_path):
    d = tmp_path / "a" / "x"; d.mkdir(parents=True)
    (d / "SKILL.md").write_text("---\nname: x\ndescription: d\n---\n", encoding="utf-8")
    calls = []
    skills, _ = scan_vault(tmp_path, parse_front_matter=lambda t: calls.append(t) or {"name": "x", "description": "p"})
    assert calls and skills[0].description == "p"
    assert scan_vault(tmp_path, ignore=lambda rel: rel == "a/x/SKILL.md") == ([], [])


def test_service_dir_and_strict(tmp_path):
    v = tmp_path / ".skill-manager" / "variants" / "x@b"; v.mkdir(parents=True)
    (v / "SKILL.md").write_text("---\nname: x\ndescription: d\n---\n", encoding="utf-8")
    s = tmp_path / "a" / "y"; s.mkdir(parents=True)
    (s / "SKILL.md").write_text("---\nname: y\ndescription: d\nmetadata: oops\n---\nсм. references/gone.md\n",
                                encoding="utf-8")
    skills, diags = scan_vault(tmp_path)
    assert [k.name for k in skills] == ["y"] and diags == []
    codes = {d["code"] for d in scan_vault(tmp_path, strict=True)[1]}
    assert codes == {"skills.bad_metadata", "skills.missing_reference"}
