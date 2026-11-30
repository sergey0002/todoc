from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest
from click.testing import CliRunner

import todoc.cli as entry
from todoc.application.action_log import preparse_log_flags
from todoc.cli import cli


def test_main_defaults_to_notice_while_clirunner_defaults_to_off(
    root: Path, sample_md: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys
) -> None:
    xdg = tmp_path / "state"
    monkeypatch.setenv("XDG_STATE_HOME", str(xdg))

    # 1. Direct CliRunner without log flags leaves zero files in XDG_STATE_HOME
    res = CliRunner().invoke(cli, ["--root", str(root), "docs", "new", "--title", "PreviewDoc", "--preview"])
    assert res.exit_code == 0
    assert not xdg.exists()

    # 2. Direct CliRunner WITH explicit --log-level all (both group and trailing leaf positions) writes the trace
    res = CliRunner().invoke(cli, ["--root", str(root), "docs", "list", "--log-level", "all"])
    assert res.exit_code == 0
    log_files = list((xdg / "todoc" / "logs").glob("dataset-*.jsonl"))
    assert len(log_files) == 1
    first = json.loads(log_files[0].read_text(encoding="utf-8").splitlines()[0])
    assert first["command"] == "docs list" and first["level"] == "all" and first["exit_code"] == 0
    assert "--log-level" in first["argv"] and "docs" in first["argv"]

    # Subgroup log flags also propagate
    custom_sub_log = tmp_path / "sub.jsonl"
    res_sub = CliRunner().invoke(
        cli,
        [
            "--root", str(root),
            "docs", "--log-level", "all", "--log-file", str(custom_sub_log),
            "--session-id", "sub-sess", "--log-stderr", "tree",
        ],
    )
    assert res_sub.exit_code == 0
    sub_entry = json.loads(custom_sub_log.read_text(encoding="utf-8").splitlines()[0])
    assert sub_entry["command"] == "docs tree" and sub_entry["session_id"] == "sub-sess"

    # 2b. Invalid --log-level and --log-file inside DATA_ROOT return canonical codes + guidance
    bad_lvl = CliRunner().invoke(cli, ["--log-level", "bogus", "--root", str(root), "status"])
    assert getattr(bad_lvl.exception, "code", None) == "config.invalid_logging"
    bad_sub_lvl = CliRunner().invoke(cli, ["--root", str(root), "docs", "--log-level", "bogus", "list"])
    assert getattr(bad_sub_lvl.exception, "code", None) == "config.invalid_logging"
    bad_leaf_lvl = CliRunner().invoke(cli, ["--root", str(root), "status", "--log-level", "bogus"])
    assert getattr(bad_leaf_lvl.exception, "code", None) == "config.invalid_logging"
    with pytest.raises(SystemExit) as ver_exc:
        cli(["--version"])
    assert ver_exc.value.code == 0
    assert cli(["--version"], standalone_mode=False) == 0
    assert cli([], standalone_mode=False) is None
    capsys.readouterr()
    bad_file = CliRunner().invoke(
        cli, ["init", "--root", str(tmp_path / "kb"), "--log-file", str(tmp_path / "kb" / "x.jsonl"), "--preview"]
    )
    assert getattr(bad_file.exception, "code", None) == "trace.log_inside_data_root"
    bad_env_root = CliRunner().invoke(
        cli, ["status", "--log-file", str(root / "in.jsonl")], env={"TODOC_ROOT": str(root)}
    )
    assert getattr(bad_env_root.exception, "code", None) == "trace.log_inside_data_root"

    # 3. Real main() without flags defaults to notice: read-only call is NOT logged,
    #    but preview/mutation and errors ARE logged; stdout stays a pure JSON envelope.
    monkeypatch.setattr(sys, "argv", ["todoc", "--root", str(root), "status"])
    entry.main()
    assert json.loads(capsys.readouterr().out)["ok"] is True
    assert len(log_files[0].read_text(encoding="utf-8").splitlines()) == 1  # unchanged

    monkeypatch.setattr(
        sys, "argv",
        ["todoc", "--session-id=sess-main", "--log-stderr", "--root", str(root),
         "docs", "new", "--title", "FromMain", "--preview"],
    )
    entry.main()
    captured = capsys.readouterr()
    assert json.loads(captured.out)["ok"] is True
    stderr_entry = json.loads(captured.err.strip())
    assert stderr_entry["level"] == "notice" and stderr_entry["session_id"] == "sess-main"
    assert len(log_files[0].read_text(encoding="utf-8").splitlines()) == 2

    # 3b. sync --apply via main() records rev in JSONL
    sample_md.write_text("---\ntitle: Design v2\n---\n\n# Design\n", encoding="utf-8")
    monkeypatch.setattr(sys, "argv", ["todoc", "--root", str(root), "sync", "--apply", "notes/design.md"])
    entry.main()
    assert json.loads(capsys.readouterr().out)["ok"] is True
    sync_entry = json.loads(log_files[0].read_text(encoding="utf-8").splitlines()[-1])
    assert sync_entry["command"] == "sync" and sync_entry["rev"] is not None

    # 4. Early usage error before --root goes to global.jsonl with exit_code == 2 (and attached --log-file= works)
    monkeypatch.setattr(sys, "argv", ["todoc", "--log-level=error", "--bogus-flag"])
    with pytest.raises(SystemExit) as exc:
        entry.main()
    assert exc.value.code == 2
    capsys.readouterr()
    global_entries = [
        json.loads(line)
        for line in (xdg / "todoc" / "logs" / "global.jsonl").read_text(encoding="utf-8").splitlines()
    ]
    assert len(global_entries) == 1
    assert global_entries[0]["level"] == "error" and global_entries[0]["exit_code"] == 2

    explicit_err_log = tmp_path / "early-err.jsonl"
    monkeypatch.setattr(sys, "argv", ["todoc", f"--log-file={explicit_err_log}", "--bogus-flag"])
    with pytest.raises(SystemExit):
        entry.main()
    capsys.readouterr()
    assert explicit_err_log.is_file()
    assert preparse_log_flags(["--", "--log-stderr"])["log_stderr"] is False
