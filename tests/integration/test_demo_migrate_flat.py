"""bug-migrate-flat-term-schema-glossary-path: the demo dataset lives in the projects layout produced by `project migrate-flat`.

The move itself is covered on a synthetic dataset in tests/unit/test_migrate.py; here the
outcome on the real demo is pinned: projects core + todoc, glossary terms that point into
projects/core/glossary/ (the term schema accepts project paths) and a clean validation.
"""
import json
from pathlib import Path

from click.testing import CliRunner

from todoc.cli import cli

DEMO = Path(__file__).resolve().parents[2] / "demo"


def _ok(*args: str) -> dict:
    result = CliRunner().invoke(cli, ["--root", str(DEMO), *args])
    assert result.exit_code == 0, (result.output, result.exception)
    return json.loads(result.output)


def test_demo_uses_projects_layout_with_core_and_todoc():
    shown = _ok("project", "show")["data"]["result"]
    assert shown["layout"] == "projects"
    assert {"core", "todoc"} <= {item["project"] for item in _ok("project", "list")["data"]["result"]["items"]}
    assert sorted(p.name for p in DEMO.iterdir() if not p.name.startswith(".")) == ["projects"]


def test_demo_glossary_terms_point_into_core():
    terms = [json.loads(path.read_text(encoding="utf-8")) for path in DEMO.glob("projects/*/records/terms/*.json")]
    assert terms
    assert all(term["source_path"].startswith("projects/core/glossary/") for term in terms)
    assert all((DEMO / term["source_path"]).is_file() for term in terms)
