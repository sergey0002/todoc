"""Q28 of the orientation benchmark and the three pilot packages (wave 19, task 18 step 6, spec §4.20, AD-27).

Q28: «Какой контекст прикреплён к задаче и не устарел ли он?» — recipe: ``docs list --doc-type task_context
--attribute subject <id>``, then ``stale --path <package>``. Reference answer: one package per pilot subject,
no drift, no ``context.*`` diagnostics. Runs on a copy of the demo (the index is rebuilt there).
"""
from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest
from click.testing import CliRunner

from todoc.adapters.formats.markdown import parse_markdown
from todoc.cli import cli

DEMO = Path(__file__).resolve().parents[2] / "demo"
#: Pilot subject -> its package (audits/context-pack-pilot.md).
PILOT = {
    "doc:projects/todoc/plan/wikilink-record-twin/wikilink-record-twin.md":
        "projects/todoc/plan/wikilink-record-twin/context.md",
    "task:todoc-wikilink-record-twin-01-markdown-over-twin": "projects/todoc/contexts/todoc-wikilink-record-twin-01-markdown-over-twin-task.md",
    "doc:projects/todoc/bugs/bug-stale-result-summary-only.md":
        "projects/todoc/contexts/stale-result-summary-only-task.md",
}


@pytest.fixture(scope="module")
def kb(tmp_path_factory) -> Path:
    root = tmp_path_factory.mktemp("kb") / "demo"
    shutil.copytree(DEMO, root, ignore=shutil.ignore_patterns("index", "cache"))
    return root


def run(*args: str) -> dict:
    result = CliRunner().invoke(cli, list(args))
    assert result.exit_code == 0, (result.output, result.exception)
    return json.loads(result.stdout)


@pytest.mark.parametrize("subject", sorted(PILOT))
def test_q28_attached_package_is_fresh(kb, subject, monkeypatch, tmp_path):
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))
    found = run("docs", "list", "--root", str(kb), "--project", "todoc", "--doc-type", "task_context",
                "--attribute", "subject", subject)
    assert [item["path"] for item in found["data"]["result"]["items"]] == [PILOT[subject]]
    drift = run("stale", "--root", str(kb), "--path", PILOT[subject])
    assert drift["data"]["result"]["stale"] == 0 and drift["diagnostics"] == []


def test_pilot_packages_are_finished():
    for subject, rel in PILOT.items():
        text = (DEMO / rel).read_text(encoding="utf-8")
        fm = parse_markdown(text).front_matter
        assert subject in fm["subject"], rel
        assert "<!-- ЗАПОЛНИ" not in text, rel
        assert all("@sha256:" in anchor for anchor in fm["derived_from"]), rel
        assert all("HOME.md" not in anchor for anchor in fm["derived_from"]), rel
