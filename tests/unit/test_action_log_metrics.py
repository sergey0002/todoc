from __future__ import annotations

import json
from pathlib import Path

from todoc.application.action_log import (
    begin_call,
    current_call,
    finalize_call,
    logs_dir,
    record_dataset_opened,
    record_emitted_envelope,
    record_history_event,
    record_index_usage,
    record_scan_metrics,
    suppress_current_file_log,
    update_call_options,
)
from todoc.application.history import adopt
from todoc.application.sync import sync_files
from todoc.output.envelope import Envelope, emit
from todoc.service import DatasetContext


def test_noop_hooks_when_no_call_is_active(tmp_path: Path) -> None:
    assert current_call() is None
    update_call_options(cli_level="all", cli_file="x.jsonl", log_stderr=True, cli_session_id="s", command="status")
    record_dataset_opened("ds-none", tmp_path, None)
    record_scan_metrics(1.5, 10, 8)
    record_index_usage(reused=True)
    record_history_event(rev="r1", change_id="c1", degraded=True)
    record_emitted_envelope({"ok": True, "data": {}, "diagnostics": []}, 42)
    suppress_current_file_log()


def test_call_trace_collects_scan_index_history_and_envelope_metrics(
    root: Path, sample_md: Path, capsys
) -> None:
    ctx_init = DatasetContext(root)
    ctx_init.rebuild_index(force=True)

    trace, token = begin_call(
        ["--root", str(root), "docs", "read", "--id", "doc:notes/design.md"],
        default_level="all",
        cli_session_id="sess-metrics",
    )
    assert current_call() is trace
    ctx = DatasetContext(root)
    ctx.scan()
    ctx.ensure_index()
    ctx.read_index()
    recorder = ctx.history_recorder(change_id="chg-01")
    rev = recorder.record("notes/design.md", b"before\n", b"after\n", kind="edit")
    env = Envelope.result(
        {"command": "docs read", "scope": {"dataset_id": ctx.dataset_id}, "truncated": True},
        {"text": "snippet"},
    )
    emit(env, "json")
    capsys.readouterr()
    entry = finalize_call(trace, token, exit_code=0)
    assert current_call() is None

    assert entry is not None
    assert entry["dataset_id"] == ctx.dataset_id
    assert entry["session_id"] == "sess-metrics"
    assert entry["command"] == "docs read"
    assert entry["level"] == "warning"  # truncated=True promotes read to warning
    assert entry["rev"] == rev and entry["change_id"] == "chg-01"
    metrics = entry["metrics"]
    assert metrics["files_scanned"] >= 2
    assert metrics["hash_cache_hits"] >= 2
    assert metrics["index_reused"] is True
    assert metrics["bytes_out"] > 50
    assert metrics["truncated"] is True

    written = [
        json.loads(line)
        for line in (logs_dir() / f"{ctx.dataset_id}.jsonl").read_text(encoding="utf-8").splitlines()
    ]
    assert len(written) == 1 and written[0]["call_id"] == entry["call_id"]


def test_sync_and_adopt_populate_rev_and_index_rebuild_modes(
    root: Path, sample_md: Path, tmp_path: Path, capsys
) -> None:
    # 1. sync_files records rev even without HistoryRecorder
    sample_md.write_text("---\ntitle: Design Updated\n---\n\n# Design\n", encoding="utf-8")
    trace, token = begin_call(["--root", str(root), "sync", "--apply"], default_level="notice")
    update_call_options(
        cli_level="all",
        cli_file=str(tmp_path / "sync-trace.jsonl"),
        log_stderr=False,
        cli_session_id="sess-sync",
        command="sync",
    )
    ctx = DatasetContext(root)
    res = sync_files(ctx, ["notes/design.md"], apply=True)
    assert res["synced"][0]["status"] == "synced"
    emit(Envelope.result({"command": "sync", "scope": {"dataset_id": ctx.dataset_id}}, {"truncated": False}), "json")
    capsys.readouterr()
    entry = finalize_call(trace, token, exit_code=0)
    assert entry is not None
    assert entry["rev"] is not None
    assert entry["metrics"]["index_reused"] is False

    # 2. adopt records baseline rev; rebuild_index(force=False) marks index_reused=True
    trace2, token2 = begin_call(["--root", str(root), "history", "adopt"], default_level="all")
    ctx2 = DatasetContext(root)
    ctx2.rebuild_index(force=False)
    adopted = adopt(root, [{"path": "notes/design.md"}])
    record_history_event(degraded=True)
    entry2 = finalize_call(trace2, token2, exit_code=0)
    assert entry2 is not None
    assert entry2["rev"] == adopted["rev"]
    assert entry2["metrics"]["index_reused"] is True
    assert entry2["metrics"]["history_degraded"] is True

    # 3. Read-only call at default_level="off" returns None without writing; cover repeated open + discovery envelope
    trace3, token3 = begin_call(["status"], default_level="off")
    update_call_options(command="status")
    update_call_options()
    record_dataset_opened("ds-a", root, None)
    record_dataset_opened("ds-b", root, None)
    record_emitted_envelope({"ok": True, "data": {"executed": False, "result": {"truncated": True}}}, 10)
    assert finalize_call(trace3, token3, exit_code=0) is None

    # 4. Read-only call with invalid cli_level in finalize_call degrades safely on fatal exit
    trace4, token4 = begin_call(["--log-level", "bogus"], default_level="notice", cli_level="bogus")
    entry4 = finalize_call(trace4, token4, exit_code=3)
    assert entry4 is not None and entry4["level"] == "error"

    # 5. ensure_index rebuild branch + read_index in-memory branch + suppress_current_file_log
    fresh_root = tmp_path / "fresh"
    fresh_root.mkdir()
    from todoc.config import init_dataset

    init_dataset(fresh_root)
    (fresh_root / "a.md").write_text("# A\n", encoding="utf-8")
    trace5, token5 = begin_call(["--root", str(fresh_root), "docs", "list"], default_level="all")
    fresh_ctx = DatasetContext(fresh_root)
    fresh_ctx.read_index(sections=())
    fresh_ctx.ensure_index()
    suppress_current_file_log()
    entry5 = finalize_call(trace5, token5, exit_code=0)
    assert entry5 is not None and entry5["metrics"]["index_reused"] is False
    assert not (logs_dir() / f"{fresh_ctx.dataset_id}.jsonl").exists()
