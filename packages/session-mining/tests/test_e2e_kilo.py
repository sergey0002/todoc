"""End to end on a real Kilo Code 7.8.40 session (DDL and rows dumped from a live store).

The session was produced by `kilo run` against the scripted model in ``tools/mock_llm.py``: the
agent prints the session and skill markers, repeats a failing ``ls --badflag``, writes a file and
verifies it with ``cat``.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

from conftest import KILO_SESSION, Runner, check_golden

from session_mining.jsonio import load_json


def test_full_pipeline(cli: Runner, workspace: Path, kilo_db: Path) -> None:
    env = {"KILO_DB": str(kilo_db)}
    result, drivers = cli("drivers", env=env)
    kilo = drivers["result"]["drivers"][0]
    assert (kilo["available"], kilo["store_version"], kilo["sessions"]) == (True, "7.8.40", 1)

    _, found = cli("find", "BADFLAG", env=env)
    assert [s["id"] for s in found["result"]["sessions"]] == [KILO_SESSION]
    _, none = cli("find", "badflag", "--cwd", "/elsewhere", env=env)
    assert none["result"]["count"] == 0

    result, parsed = cli("parse", "--driver", "kilo", "--session", KILO_SESSION, "--with-children", env=env)
    assert result.exit_code == 0, parsed
    assert parsed["result"]["events"] == 14 and parsed["result"]["turns"] == 1
    folder = workspace / "out" / KILO_SESSION
    for name in ("session.json", "steps.jsonl", "session.md"):
        check_golden(f"kilo/{name}" + (".golden" if name.endswith(".md") else ""), (folder / name).read_text(encoding="utf-8"))

    _, stats = cli("stats", KILO_SESSION)
    session = stats["result"]["session"]
    assert session["tokens_estimate"] is False and session["marker_compliance"] == 1.0
    assert session["failed_steps"] == 2 and session["retry_rate"] == 0.25

    _, findings = cli("findings", KILO_SESSION)
    assert [f["type"] for f in findings["result"]["findings"]] == ["blind_retry"]
    assert findings["result"]["findings"][0]["step_refs"] == [5, 7]
    check_golden("kilo/findings.json", (folder / "findings.json").read_text(encoding="utf-8"))

    _, feed = cli("feed", KILO_SESSION)
    assert feed["result"]["used_tokens"] <= feed["result"]["budget_tokens"]
    check_golden("kilo/feed.json", (folder / "feed.json").read_text(encoding="utf-8"))

    _, segments = cli("segments", KILO_SESSION)
    [segment] = segments["result"]["segments"]
    assert (segment["kind"], segment["name"], segment["verdict"]) == ("skill", "todoc", "success")

    args = ("skill", "draft", KILO_SESSION, "--segment", "1", "--name", "create-and-verify-file",
            "--description", "Creates a text file and verifies it. Use when a task asks to write a file.",
            "--section", "files")
    _, preview = cli(*args)
    assert preview["result"]["applied"] is False
    content = preview["result"]["content"]
    check_golden("kilo/SKILL.md.golden", content["skills/files/create-and-verify-file/SKILL.md"])
    check_golden("kilo/evidence.md.golden", content["skills/files/create-and-verify-file/references/evidence.md"])
    assert not (workspace / "skills" / "files").exists()

    result, applied = cli(*args, "--apply", "--if-hash", preview["result"]["plan_hash"])
    assert result.exit_code == 0 and applied["result"]["applied"] and applied["result"]["index_changed"]
    assert "create-and-verify-file" in (workspace / "index.md").read_text(encoding="utf-8")
    _, check = cli("check")
    assert check["ok"] and check["diagnostics"] == []
    _, index = cli("index", "--check")
    assert index["result"]["fresh"] is True

    result, again = cli(*args)
    assert result.exit_code == 5 and again["diagnostics"][0]["code"] == "skill.exists"
    assert load_json(folder / "session.json")["schema"] == "session-mining/session@1"


def test_export_file_matches_store(cli: Runner, workspace: Path, kilo_db: Path) -> None:
    """``kilo export <id>`` and the store give the same events."""
    fixtures = Path(__file__).parent / "fixtures"
    cli("parse", "--driver", "kilo", "--session", KILO_SESSION, env={"KILO_DB": str(kilo_db)})
    store = (workspace / "out" / KILO_SESSION / "steps.jsonl").read_text(encoding="utf-8")
    result, parsed = cli("parse", "--file", str(fixtures / "kilo-export.json"))
    assert result.exit_code == 0 and parsed["result"]["session"] == KILO_SESSION
    assert (workspace / "out" / KILO_SESSION / "steps.jsonl").read_text(encoding="utf-8") == store


def test_store_untouched_and_parse_deterministic(cli: Runner, workspace: Path, kilo_db: Path) -> None:
    """The store is read from a copy (same hash after the run); a second parse gives the same bytes."""
    before = hashlib.sha256(kilo_db.read_bytes()).hexdigest()
    env = {"KILO_DB": str(kilo_db)}
    folder = workspace / "out" / KILO_SESSION
    cli("parse", "--driver", "kilo", "--session", KILO_SESSION, env=env)
    first = {p.name: p.read_bytes() for p in folder.iterdir()}
    cli("parse", "--driver", "kilo", "--session", KILO_SESSION, env=env)
    assert {p.name: p.read_bytes() for p in folder.iterdir()} == first
    assert hashlib.sha256(kilo_db.read_bytes()).hexdigest() == before
