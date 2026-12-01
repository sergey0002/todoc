"""``todoc validate`` runs the skill-manager checks of the vault; ``--lint`` adds quality warnings."""
import json

import pytest
from click.testing import CliRunner

from todoc.cli import cli
from todoc.config import init_dataset

GOOD = "Review pull requests for correctness and style. Use when the user asks for a code review of a diff."


@pytest.fixture()
def root(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))
    monkeypatch.delenv("TODOC_PROJECT", raising=False)
    monkeypatch.delenv("TODOC_PROJECTS", raising=False)
    kb = tmp_path / "kb"
    kb.mkdir()
    init_dataset(kb, dataset_id="dataset-skill-checks")
    return kb


def _write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _skill(vault, rel, description, body="## Example\n\nDo it.\n"):
    name = rel.rsplit("/", 1)[-1].lstrip("!")
    _write(vault / rel / "SKILL.md", f"---\nname: {name}\ndescription: {description}\n---\n\n{body}")


def _codes(root, *args):
    result = CliRunner().invoke(cli, ["--root", str(root), "validate", *args])
    return result.exit_code, {(d["code"], d["severity"], d["path"]) for d in json.loads(result.output)["diagnostics"]}


def test_validate_runs_package_checks(root):
    vault = root / "skills"
    _skill(vault, "coding/review", GOOD)
    _write(vault / "coding/review/evals/evals.json", json.dumps({"skill_name": "other", "evals": []}))
    _write(vault / "roles/reviewer/ROLE.md", "---\nname: reviewer\ndescription: Reviews.\nmode: boss\n---\n")
    _write(vault / "rules/style/RULE.md",
           "---\nname: style\ndescription: Style.\nactivation: sometimes\n---\nBe neat.\n")
    code, found = _codes(root)
    assert code == 3
    assert ("skills.evals_skill_name", "error", "skills/coding/review/evals/evals.json") in found
    assert ("roles.bad_mode", "error", "skills/roles/reviewer/ROLE.md") in found
    assert ("rules.bad_activation", "error", "skills/rules/style/RULE.md") in found
    assert not any(c.startswith("skills.lint_") for c, _s, _p in found)


def test_validate_lint_adds_quality_warnings(root):
    vault = root / "skills"
    _skill(vault, "coding/review", GOOD)
    _skill(vault, "coding/short", "Reviews code.", body="Text only.\n")
    assert _codes(root) == (0, set())
    code, found = _codes(root, "--lint")
    assert code == 0 and found == {
        ("skills.lint_when", "warning", "skills/coding/short/SKILL.md"),
        ("skills.lint_description_short", "warning", "skills/coding/short/SKILL.md"),
        ("skills.lint_no_example", "warning", "skills/coding/short/SKILL.md"),
    }


def test_validate_lint_covers_project_vaults(root):
    for slug in ("core", "billing"):
        _write(root / "projects" / slug / ".config.json", json.dumps({"schema_version": 1, "title": slug}))
    _write(root / "projects/billing/.config.json",
           json.dumps({"schema_version": 1, "title": "billing",
                       "disabled_harness": ["doc:projects/core/harness/skills/gone/SKILL.md"]}))
    _skill(root / "projects/billing/harness/skills", "short", "Reviews code.", body="Text only.\n")
    code, found = _codes(root, "--lint")
    assert code == 0
    assert ("skills.lint_when", "warning", "projects/billing/harness/skills/short/SKILL.md") in found
    # The passport check runs once (without --lint duplicates).
    assert sum(1 for c, _s, _p in found if c == "folder.config.unknown_harness_id") == 1
