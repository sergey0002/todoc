from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from click.testing import CliRunner
import pytest

from todoc.cli import cli, main


def _run_main(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], argv: list[str]) -> tuple[int, dict]:
    monkeypatch.setattr(sys, "argv", ["todoc", *argv])
    code = 0
    try:
        main()
    except SystemExit as exc:
        code = int(exc.code or 0)
    return code, json.loads(capsys.readouterr().out)


def test_links_to_ignored_files_silent_in_skills_and_warn_outside(root: Path) -> None:
    (root / ".todocignore").write_text("dumps/\nskills/**/scripts/\n", encoding="utf-8")
    (root / "dumps").mkdir()
    (root / "dumps" / "raw.txt").write_text("raw", encoding="utf-8")
    (root / "notes").mkdir(exist_ok=True)
    (root / "notes" / "report.md").write_text(
        "---\ntitle: Report\ndoc_type: note\n---\n\n# Report\n\n## Суть\n\nSee [raw](../dumps/raw.txt).\n",
        encoding="utf-8",
    )
    skill_dir = root / "skills" / "ops" / "runner"
    (skill_dir / "scripts").mkdir(parents=True)
    (skill_dir / "scripts" / "go.sh").write_text("#!/bin/sh\n", encoding="utf-8")
    (skill_dir / "SKILL.md").write_text(
        "---\nname: runner\ndescription: Runner.\n---\n\n# Runner\n\nRun [script](scripts/go.sh).\n",
        encoding="utf-8",
    )

    runner = CliRunner()
    res = runner.invoke(cli, ["--root", str(root), "validate", "--all", "--output", "json"])
    assert res.exit_code == 0, res.output
    payload = json.loads(res.output)
    assert payload["ok"] is True
    assert len(payload["diagnostics"]) == 1
    diag = payload["diagnostics"][0]
    assert diag["code"] == "markdown.link.target_ignored"
    assert diag["severity"] == "warning"
    assert diag["path"] == "notes/report.md"
    assert diag["evidence"] == ".todocignore:1 (dumps/)"

    # Несуществующая цель и системный файл (.config.json) при активном .todocignore остаются target_missing
    (root / "notes" / ".config.json").write_text('{"schema_version": 1, "title": "Notes"}', encoding="utf-8")
    (root / "notes" / "missing-links.md").write_text(
        "---\ntitle: Missing\ndoc_type: note\n---\n\n# Missing\n\n## Суть\n\n"
        "See [gone](gone.md) and [cfg](.config.json).\n",
        encoding="utf-8",
    )
    res2 = runner.invoke(cli, ["--root", str(root), "validate", "--all", "--output", "json"])
    codes = [d["code"] for d in json.loads(res2.output)["diagnostics"] if d["path"] == "notes/missing-links.md"]
    assert codes == ["markdown.link.target_missing", "markdown.link.target_missing"]


def test_ignore_check_explain_path_status_and_write_guard(
    root: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    (root / ".todocignore").write_text("scratch/\nrecords/person/ignored-*.json\n", encoding="utf-8")
    (root / "scratch").mkdir()
    (root / "scratch" / "draft.md").write_text("[broken](nope.md)\n", encoding="utf-8")
    (root / "notes").mkdir(exist_ok=True)
    (root / "notes" / "ok.md").write_text(
        "---\ntitle: Ok\n---\n\n# Ok\n\n## Суть\n\nSee [draft](../scratch/draft.md).\n",
        encoding="utf-8",
    )
    runner = CliRunner()

    no_args_code, no_args_payload = _run_main(monkeypatch, capsys, ["--root", str(root), "ignore", "check"])
    assert no_args_code == 2
    assert no_args_payload["diagnostics"][0]["code"] == "usage.error"

    chk = json.loads(runner.invoke(
        cli, ["--root", str(root), "ignore", "check", "scratch/draft.md", "notes/ok.md", ".todoc/dataset.json", ".todocignore"]
    ).output)
    assert chk["ok"] is True
    assert chk["data"]["result"]["ignored_count"] == 3
    items = chk["data"]["result"]["items"]
    assert items[0] == {
        "path": "scratch/draft.md",
        "ignored": True,
        "source": ".todocignore",
        "line": 1,
        "pattern": "scratch/",
    }
    assert items[1]["ignored"] is False
    assert items[2]["source"] == "system"
    assert items[3]["source"] == "system"

    chk_stdin = json.loads(runner.invoke(
        cli, ["--root", str(root), "ignore", "check", "--stdin"], input="scratch/draft.md\nnotes/ok.md\n"
    ).output)
    assert chk_stdin["data"]["result"]["ignored_count"] == 1

    exp = json.loads(runner.invoke(
        cli, ["--root", str(root), "explain-path", "scratch/draft.md"]
    ).output)
    assert exp["ok"] is True
    assert exp["data"]["result"] == {
        "path": "scratch/draft.md",
        "ignored": True,
        "rule_source": ".todocignore:1",
        "pattern": "scratch/",
    }

    exp_sys = json.loads(runner.invoke(
        cli, ["--root", str(root), "explain-path", ".todocignore"]
    ).output)
    assert exp_sys["ok"] is True
    assert exp_sys["data"]["result"]["rule_source"] == "system"

    st = json.loads(runner.invoke(cli, ["--root", str(root), "status"]).output)
    assert st["data"]["result"]["datasets"][0]["ignored"] >= 1

    blocked_code, blocked_payload = _run_main(
        monkeypatch, capsys,
        ["--root", str(root), "docs", "new", "--apply", "--type", "note", "--title", "X", "--path", "scratch/x.md"],
    )
    assert blocked_code == 3
    assert blocked_payload["diagnostics"][0]["code"] == "write.path_ignored"

    rec_in = tmp_path / "rec.json"
    rec_in.write_text(
        json.dumps({"record_id": "person:ignored-one", "entity_type": "person", "name": "Ignored"}),
        encoding="utf-8",
    )
    blocked_rec_code, blocked_rec_payload = _run_main(
        monkeypatch, capsys,
        ["--root", str(root), "records", "create", "--apply", "--type", "person", "--input-file", str(rec_in)],
    )
    assert blocked_rec_code == 3
    assert blocked_rec_payload["diagnostics"][0]["code"] == "write.path_ignored"

    blocked_sys_code, blocked_sys_payload = _run_main(
        monkeypatch, capsys,
        ["--root", str(root), "docs", "new", "--apply", "--type", "note", "--title", "X", "--path", ".todocignore"],
    )
    assert blocked_sys_code == 3
    assert blocked_sys_payload["diagnostics"][0]["code"] == "write.path_ignored"

    # docs links reports non-skill links to ignored targets, while allowing skills/ links to existing ignored helpers
    (root / "skills" / "demo-skill").mkdir(parents=True, exist_ok=True)
    (root / "skills" / "demo-skill" / "SKILL.md").write_text(
        "---\nname: demo-skill\ndescription: Demo\n---\n\nSee [draft](../../scratch/draft.md).\n",
        encoding="utf-8",
    )
    dlinks = json.loads(runner.invoke(cli, ["--root", str(root), "docs", "links"]).output)
    assert [b["source"] for b in dlinks["data"]["result"]["items"]] == ["notes/ok.md"]

    # linkcheck skips broken links inside scratch/draft.md while accepting notes/ok.md -> ../scratch/draft.md
    lc = subprocess.run(
        [sys.executable, "tools/linkcheck.py", str(root)],
        capture_output=True,
        text=True,
        check=True,
    )
    assert "broken 0" in lc.stdout
