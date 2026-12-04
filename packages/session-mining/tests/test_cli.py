from __future__ import annotations

import sqlite3
from pathlib import Path

from conftest import FIXTURES, Runner

from session_mining import __version__
from session_mining.cli import _text


def test_text_renderer() -> None:
    assert _text({"a": [{}, {"b": 1, "c": [1, 2]}], "d": {}, "e": []}) == [
        "a:", "  -", "  - b: 1", "    c:", "      - 1", "      - 2", "d: {}", "e: []"]
    assert _text("x") == ['"x"']


def test_version_and_init(cli: Runner, tmp_path: Path) -> None:
    result, _ = cli("--version", ws=None, text=True)
    assert __version__ in result.output
    target = str(tmp_path / "new")
    _, preview = cli("init", target, ws=None)
    assert preview["result"]["applied"] is False and not Path(target).exists()
    result, refused = cli("init", target, "--apply", ws=None)
    assert result.exit_code == 2 and refused["diagnostics"][0]["code"] == "usage.if_hash_required"
    result, applied = cli("init", target, "--apply", "--if-hash", preview["result"]["plan_hash"], ws=None)
    assert result.exit_code == 0 and applied["result"]["applied"] is True
    result, again = cli("init", "--text", ws=Path(target), text=True)
    assert result.exit_code == 5 and "workspace.exists" in result.output


def test_missing_workspace(cli: Runner, tmp_path: Path) -> None:
    result, payload = cli("check", ws=tmp_path / "none")
    assert result.exit_code == 2 and payload["ok"] is False and payload["result"] is None


def test_drivers_states(cli: Runner, tmp_path: Path) -> None:
    _, payload = cli("drivers")
    assert payload["result"]["drivers"][0]["available"] is False
    broken = tmp_path / "broken.db"
    sqlite3.connect(broken).close()
    _, payload = cli("drivers", env={"KILO_DB": str(broken)})
    assert payload["result"]["drivers"][0]["error"]["code"] == "driver.store_unknown"
    result, payload = cli("find", "x", "--driver", "file")
    assert result.exit_code == 2 and payload["diagnostics"][0]["code"] == "driver.find_unsupported"


def test_parse_sources(cli: Runner, workspace: Path, tmp_path: Path) -> None:
    for args in ([], ["--stdin", "--file", "x"], ["--driver", "kilo"], ["--session", "s"]):
        result, payload = cli("parse", *args)
        assert result.exit_code == 2 and payload["diagnostics"][0]["code"] == "usage.source", args
    result, payload = cli("parse", "--file", str(tmp_path / "none.md"))
    assert result.exit_code == 4 and payload["diagnostics"][0]["code"] == "parse.unreadable"
    result, payload = cli("parse", "--stdin", input="## user\nhi\n## tool: bash (exit 0)\n$ ls\n", )
    assert result.exit_code == 0 and payload["result"]["driver"] == "stdin"
    result, payload = cli("parse", "--file", str(FIXTURES / "plain.jsonl"), "--format", "jsonl", "--cwd", "/data")
    key = payload["result"]["session"]
    assert (workspace / "out" / key / "session.json").is_file()
    result, payload = cli("parse", "--driver", "file", "--session", str(FIXTURES / "flailing.md"), "--cwd", "/c")
    assert result.exit_code == 0 and payload["result"]["driver"] == "file"
    result, payload = cli("parse", "--stdin", input="nothing here")
    assert result.exit_code == 3 and payload["diagnostics"][0]["code"] == "parse.format_unknown"


def test_analysis_commands_on_md(cli: Runner, workspace: Path) -> None:
    _, payload = cli("parse", "--file", str(FIXTURES / "flailing.md"))
    key = payload["result"]["session"]
    _, findings = cli("findings", key)
    assert [f["type"] for f in findings["result"]["findings"]] == ["orientation_loop", "flailing"]
    _, stats = cli("stats", key)
    assert stats["result"]["session"]["orientation_calls"] == 3
    _, feed = cli("feed", key, "--budget", "500")
    assert feed["result"]["budget_tokens"] == 500 and feed["result"]["used_tokens"] <= 500
    result, segments = cli("segments", key, "--text", text=True)
    assert "verdict: \"success\"" in result.output
    result, payload = cli("stats", "nope")
    assert result.exit_code == 2 and payload["diagnostics"][0]["code"] == "session.not_parsed"
    result, payload = cli("skill", "draft", key, "--segment", "1", "--name", "fix-calc", "--description",
                          "Fixes calc. Use when add is wrong.", "--section", "python", "--apply", "--if-hash", "0")
    assert result.exit_code == 5 and payload["diagnostics"][0]["code"] == "plan.hash_mismatch"


def test_index_and_check(cli: Runner, workspace: Path) -> None:
    _, payload = cli("index")
    assert payload["result"]["changed"] is False
    (workspace / "index.md").write_text("stale\n", encoding="utf-8")
    result, payload = cli("index", "--check")
    assert result.exit_code == 3 and payload["diagnostics"][0]["code"] == "skills.index_stale"
    result, payload = cli("check", "--text", text=True)
    assert result.exit_code == 3 and "skills." in result.output
    (workspace / "index.md").unlink()
    _, payload = cli("index", "--check")
    assert payload["result"]["fresh"] is False
    _, payload = cli("index")
    assert payload["result"]["changed"] is True


def test_marker_commands(cli: Runner, tmp_path: Path) -> None:
    _, payload = cli("marker", "new-session", ws=None)
    assert payload["result"]["marker"].startswith("#session-")
    reply = tmp_path / "reply.md"
    reply.write_text("#session-0123456789abcdef0123456789abcdef#\n#skill-a#\n#/skill-a#\n", encoding="utf-8")
    result, payload = cli("marker", "validate", str(reply), ws=None)
    assert result.exit_code == 0 and len(payload["result"]["markers"]) == 3
    result, payload = cli("marker", "validate", "--stdin", ws=None, input="#skill-a#\n")
    assert result.exit_code == 3 and {d["code"] for d in payload["diagnostics"]} == {"marker.no_session",
                                                                                    "marker.unclosed"}
    for args in ([], [str(reply), "--stdin"]):
        result, payload = cli("marker", "validate", *args, ws=None)
        assert result.exit_code == 2 and payload["diagnostics"][0]["code"] == "usage.source"
