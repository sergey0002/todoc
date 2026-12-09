"""bug-sync-preview-default-agents-md: a sync preview that would write says so and offers the --apply command."""
import json
from pathlib import Path

from click.testing import CliRunner

from todoc.cli import cli


def _kb(tmp_path: Path) -> Path:
    kb = tmp_path / "kb"
    runner = CliRunner()
    assert runner.invoke(cli, ["init", "--apply", "--root", str(kb)]).exit_code == 0
    assert runner.invoke(cli, ["docs", "new", "--apply", "--root", str(kb), "--type", "note",
                               "--title", "N", "--path", "notes/n.md"]).exit_code == 0
    return kb


def _sync(kb: Path, *args: str) -> dict:
    result = CliRunner().invoke(cli, ["sync", "--root", str(kb), *args])
    assert result.exit_code == 0, result.output
    return json.loads(result.output)


def test_preview_of_a_change_offers_apply(tmp_path):
    kb = _kb(tmp_path)
    note = kb / "notes" / "n.md"
    note.write_text(note.read_text(encoding="utf-8") + "\nНовый абзац.\n", encoding="utf-8")
    env = _sync(kb, "notes/n.md")
    assert env["data"]["result"]["preview"] is True
    assert [item["code"] for item in env["guidance"]["items"]] == ["sync.preview_only"]
    assert env["next_actions"][0]["argv"][-3:] == ["sync", "--apply", "notes/n.md"]
    flags = _sync(kb, "--dirty", "--allow-derived", "--no-history")
    assert flags["next_actions"][0]["argv"][-4:] == ["--apply", "--dirty", "--allow-derived", "--no-history"]
    current = env["data"]["result"]["synced"][0]["current_hash"]
    cas = _sync(kb, "notes/n.md", "--if-hash", current)
    assert cas["next_actions"][0]["argv"][-4:] == ["--apply", "--if-hash", current, "notes/n.md"]
    applied = _sync(kb, "--apply", "notes/n.md")
    assert applied["guidance"]["items"] == [] and applied["next_actions"] == []


def test_preview_without_changes_is_silent(tmp_path):
    kb = _kb(tmp_path)
    env = _sync(kb, "notes/n.md")
    assert env["data"]["result"]["synced"][0]["status"] == "unchanged"
    assert env["guidance"]["items"] == [] and env["next_actions"] == []
