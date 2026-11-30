"""Every ``project.*``/``layout.*``/``migration.*`` code has its own guidance (plan multi-project, §4.1 M)."""
import re
from pathlib import Path

from todoc.output.guidance import _catalog, guidance_for

SRC = Path(__file__).resolve().parents[2] / "src" / "todoc"
FALLBACK = _catalog()["usage.error"]
#: History event kinds, not diagnostic codes.
EVENT_KINDS = {"project.init", "project.migrate"}


def emitted_codes() -> set[str]:
    codes: set[str] = set()
    for py in SRC.rglob("*.py"):
        text = py.read_text(encoding="utf-8")
        codes |= set(re.findall(r"""["']((?:project|layout|migration)\.[a-z_]+)["']""", text))
    return (codes | {"folder.config.unknown_harness_id"}) - EVENT_KINDS


def test_every_project_code_has_own_guidance():
    codes = emitted_codes()
    assert {"project.not_selected", "project.core_readonly", "project.core_protected", "project.out_of_scope",
            "project.exists", "project.not_found", "project.invalid_slug", "project.all_projects_readonly",
            "layout.outside_projects", "migration.target_exists"} <= codes
    catalog = _catalog()
    for code in sorted(codes):
        assert code in catalog, code
        item = guidance_for([{"code": code, "severity": "error"}])["items"][0]
        assert item["hint"] != FALLBACK and item["hint"].strip(), code


def test_migration_guidance_names_the_command():
    catalog = _catalog()
    assert "migrate-flat" in catalog["project.outside_projects"]
    assert "migrate-flat" in catalog["layout.not_projects"]
    assert "todoc project use" in catalog["project.not_selected"]
