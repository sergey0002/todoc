from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

import todoc.cli as entry
from todoc.application.action_log import (
    log_file_for,
    parse_trace_bound,
    read_trace_entries,
    summarize_trace,
)
from todoc.service import DatasetContext


def _invoke_main(monkeypatch: pytest.MonkeyPatch, capsys, argv: list[str]) -> tuple[int, dict]:
    monkeypatch.setattr(sys, "argv", ["todoc", *argv])
    code = 0
    try:
        entry.main()
    except SystemExit as exc:
        code = int(exc.code or 0)
    out = capsys.readouterr().out
    return code, json.loads(out)


def test_trace_tail_stats_and_clear_end_to_end(
    root: Path, sample_md: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys
) -> None:
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))

    # Empty trace before any calls exist
    code, empty_tail = _invoke_main(monkeypatch, capsys, ["--root", str(root), "trace", "tail"])
    assert code == 0 and empty_tail["data"]["meta"]["total"] == 0
    code, empty_stats = _invoke_main(monkeypatch, capsys, ["--root", str(root), "trace", "stats"])
    assert code == 0 and empty_stats["data"]["result"]["calls_total"] == 0

    # --fields-help works without writing to log
    code, fhelp = _invoke_main(monkeypatch, capsys, ["--root", str(root), "trace", "tail", "--fields-help"])
    assert code == 0 and fhelp["data"]["executed"] is False
    assert "call_id" in fhelp["data"]["result"]["fields"]

    # Populate trace across two sessions: index rebuild (notice), read (all, reused), truncated read (warning, reused), and error
    _invoke_main(monkeypatch, capsys, ["--root", str(root), "index", "rebuild", "--apply"])
    _invoke_main(monkeypatch, capsys, [
        "--log-level", "all", "--session-id", "s-alpha", "--root", str(root),
        "docs", "search", "--query", "rotation",
    ])
    _invoke_main(monkeypatch, capsys, [
        "--log-level", "all", "--session-id", "s-alpha", "--root", str(root),
        "docs", "read", "--id", "doc:notes/design.md", "--section", "Decision", "--budget", "12",
    ])
    code, _ = _invoke_main(monkeypatch, capsys, [
        "--session-id", "s-beta", "--root", str(root),
        "docs", "read", "--id", "doc:missing",
    ])
    assert code == 3

    # Inject a rotated backup .1 and a corrupted line to verify multi-file + resilient parsing
    ds_id = DatasetContext(root).dataset_id
    active_log = log_file_for(ds_id)
    backup_1 = active_log.with_name(f"{active_log.name}.1")
    backup_1.write_text(
        json.dumps({
            "schema_version": 1,
            "ts": "2026-01-01T00:00:00.000Z",
            "call_id": "call_old00001",
            "session_id": "s-old",
            "level": "notice",
            "dataset_id": ds_id,
            "command": "sync",
            "ok": True,
            "exit_code": 0,
            "duration_ms": 5.0,
            "rev": "r1",
            "change_id": None,
            "argv": ["sync", "--apply"],
            "metrics": {
                "scan_ms": 1.0,
                "files_scanned": 2,
                "hash_cache_hits": 1,
                "index_reused": None,
                "history_degraded": False,
                "bytes_out": 80,
                "truncated": False,
            },
            "diagnostics": [],
            "input_files": None,
        }) + "\n{broken-json-line\n",
        encoding="utf-8",
    )
    # Non-numeric suffix file is ignored
    active_log.with_name(f"{active_log.name}.bak").write_text("ignored\n", encoding="utf-8")

    # 1. trace tail with filters
    code, tail_all = _invoke_main(monkeypatch, capsys, ["--root", str(root), "trace", "tail", "--limit", "10"])
    assert code == 0 and tail_all["data"]["meta"]["total"] == 5
    assert tail_all["data"]["meta"]["corrupted_lines"] == 1
    assert tail_all["data"]["result"]["items"][-1]["call_id"] == "call_old00001"

    code, tail_warn = _invoke_main(monkeypatch, capsys, [
        "--root", str(root), "trace", "tail", "--level", "warning", "--fields", "call_id,level,command,session_id",
    ])
    assert code == 0 and tail_warn["data"]["meta"]["total"] == 2
    assert {item["level"] for item in tail_warn["data"]["result"]["items"]} == {"error", "warning"}

    code, tail_sess = _invoke_main(monkeypatch, capsys, [
        "--root", str(root), "trace", "tail", "--session", "s-alpha", "--command", "docs search",
    ])
    assert code == 0 and tail_sess["data"]["meta"]["total"] == 1

    # 1b. Cursor pagination stays valid even under --log-level all (observer non-interference)
    code, page1 = _invoke_main(monkeypatch, capsys, [
        "--log-level", "all", "--root", str(root), "trace", "tail", "--limit", "1",
    ])
    assert code == 0 and page1["data"]["meta"]["next_cursor"]
    code, page2 = _invoke_main(monkeypatch, capsys, [
        "--log-level", "all", "--root", str(root), "trace", "tail", "--limit", "1",
        "--cursor", page1["data"]["meta"]["next_cursor"],
    ])
    assert code == 0 and page2["data"]["result"]["items"][0]["call_id"] != page1["data"]["result"]["items"][0]["call_id"]

    # 1c. Date-only and full ISO --since/--until; invalid filters -> trace.invalid_filter
    today = page1["data"]["result"]["items"][0]["ts"][:10]
    code, by_day = _invoke_main(monkeypatch, capsys, [
        "--root", str(root), "trace", "tail", "--since", today, "--until", today,
    ])
    assert code == 0 and by_day["data"]["meta"]["total"] == 4
    code, by_iso = _invoke_main(monkeypatch, capsys, [
        "--root", str(root), "trace", "tail",
        "--since", "2026-01-01T00:00:00+00:00", "--until", "2026-01-01T00:00:01Z",
    ])
    assert code == 0 and by_iso["data"]["meta"]["total"] == 1

    for bad_args in (
        ["--root", str(root), "trace", "tail", "--since", "not-a-date"],
        ["--root", str(root), "trace", "tail", "--since", "2026-12-31", "--until", "2026-01-01"],
        ["--root", str(root), "trace", "tail", "--level", "bogus"],
        ["--root", str(root), "trace", "tail", "--global"],
    ):
        bad_code, bad_env = _invoke_main(monkeypatch, capsys, bad_args)
        assert bad_code == 3 and bad_env["diagnostics"][0]["code"] == "trace.invalid_filter"

    # 2. trace stats aggregates sessions, errors, index reuse/rebuild, corrupted_lines, and truncated calls
    code, stats = _invoke_main(monkeypatch, capsys, ["--root", str(root), "trace", "stats", "--top", "5"])
    res = stats["data"]["result"]
    assert code == 0
    assert res["calls_total"] == 8  # 5 initial + 3 dataset-scoped invalid_filter error calls
    assert res["corrupted_lines"] == 1
    assert res["errors_count"] == 4 and res["truncated_count"] == 1
    assert res["index_rebuilt_count"] >= 1 and res["index_reused_count"] >= 1
    sess_map = {s["session_id"]: s["calls"] for s in res["sessions"] if s["session_id"]}
    assert sess_map == {"s-alpha": 2, "s-beta": 1, "s-old": 1}
    assert res["top_error_codes"][0]["code"] == "trace.invalid_filter"

    # 2b. --global works for global.jsonl (has 1 pre-dataset --root+--global error + 1 --bogus-global-opt error)
    err_code, _ = _invoke_main(monkeypatch, capsys, ["--bogus-global-opt"])
    assert err_code == 2
    code, g_tail = _invoke_main(monkeypatch, capsys, ["trace", "tail", "--global"])
    assert code == 0 and g_tail["data"]["meta"]["total"] == 2
    code, g_stats = _invoke_main(monkeypatch, capsys, ["trace", "stats", "--global"])
    assert code == 0 and g_stats["data"]["result"]["calls_total"] == 2
    code, g_clear = _invoke_main(monkeypatch, capsys, ["trace", "clear", "--global", "--apply"])
    assert code == 0 and g_clear["data"]["result"]["applied"] is True

    # 3. trace clear is review-first and suppresses self-logging on both --preview and --apply
    code, preview = _invoke_main(monkeypatch, capsys, ["--root", str(root), "trace", "clear", "--preview"])
    assert code == 0 and preview["data"]["result"]["applied"] is False
    assert preview["data"]["result"]["files_count"] == 2
    plan_hash = preview["data"]["result"]["plan_hash"]

    code, cleared = _invoke_main(monkeypatch, capsys, [
        "--log-level", "all", "--root", str(root), "trace", "clear", "--apply", "--if-plan-hash", plan_hash,
    ])
    assert code == 0 and cleared["data"]["result"]["applied"] is True and cleared["data"]["result"]["files_removed"] == 2

    code, after_clear = _invoke_main(monkeypatch, capsys, ["--root", str(root), "trace", "tail"])
    assert code == 0 and after_clear["data"]["meta"]["total"] == 0


def test_trace_reader_and_summarizer_edge_cases(tmp_path: Path) -> None:
    naive = parse_trace_bound("2026-06-01T12:00:00", is_upper=False)
    assert naive.tzinfo is not None

    log_path = tmp_path / "edge.jsonl"
    # Directory exists, backup .1 exists without active edge.jsonl first
    b1 = tmp_path / "edge.jsonl.1"
    b1.write_text(
        "\n"
        "[1, 2, 3]\n"
        + json.dumps({"ts": "not-iso", "call_id": "c0", "level": "all", "session_id": "s1", "command": "status"})
        + "\n"
        + json.dumps({"ts": "2026-06-01T12:00:00Z", "call_id": "c1", "level": "all", "session_id": "s2", "command": "status"})
        + "\n",
        encoding="utf-8",
    )
    entries, corrupted = read_trace_entries(
        log_path, sessions=["s1"], since="2026-06-01T00:00:00"
    )
    assert entries == [] and corrupted == 2

    summary = summarize_trace(
        [
            {
                "level": "unknown",
                "ok": True,
                "exit_code": 0,
                "duration_ms": 1.5,
                "metrics": "malformed",
                "diagnostics": [{"severity": "warning", "code": "warn.only"}],
            }
        ],
        corrupted_lines=corrupted,
    )
    assert summary["calls_total"] == 1 and summary["corrupted_lines"] == 2
    assert summary["top_error_codes"] == []

