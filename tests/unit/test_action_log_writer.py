from __future__ import annotations

import io
import json
from pathlib import Path

from todoc.application.action_log import (
    FILE_PAYLOAD_FLAGS,
    LoggingConfig,
    classify_event_level,
    compact_diagnostics,
    sanitize_argv,
    should_emit_log,
    write_log_entry,
)


class _BrokenStream:
    def write(self, _text: str) -> int:
        raise OSError("broken stderr pipe")

    def flush(self) -> None:
        raise OSError("broken stderr pipe")


def test_sanitize_argv_truncates_and_hashes_payload_files(tmp_path: Path) -> None:
    assert "--filter-file" in FILE_PAYLOAD_FLAGS
    payload = tmp_path / "draft.json"
    payload.write_text('{"secret":"body-not-in-log"}', encoding="utf-8")
    long_query = "x" * 400
    argv, files = sanitize_argv([
        "--root", "demo", "records", "create",
        "--input-file", str(payload),
        f"--patch-file={tmp_path / 'missing.json'}",
        "--query", long_query,
        "--attributes-file",
    ])
    assert len(argv[-2]) == 256 and argv[-2].endswith("...")
    assert argv[-1] == "--attributes-file"
    assert len(files) == 2
    assert files[0]["flag"] == "--input-file" and files[0]["exists"] is True
    assert files[0]["size"] == payload.stat().st_size
    assert files[0]["sha256"].startswith("sha256:") and "body-not-in-log" not in json.dumps(files)
    assert files[1] == {"flag": "--patch-file", "path": str(tmp_path / "missing.json"), "exists": False}


def test_classify_event_level_and_inclusion_matrix() -> None:
    assert classify_event_level("docs search", [], False, 2, [], {}) == "error"
    assert classify_event_level("validate", [], True, 0, [{"severity": "error", "code": "x"}], {}) == "error"
    assert classify_event_level("init", [], True, 0, [], {"executed": False}) == "all"
    assert classify_event_level("docs read", [], True, 0, [], {"truncated": True}) == "warning"
    assert classify_event_level("trace tail", [], True, 0, [], {"truncated": True}) == "all"
    assert classify_event_level("sync", ["--apply"], True, 0, [], {"history_degraded": True}) == "warning"
    assert classify_event_level("validate", [], True, 0, [{"severity": "warning", "code": "w"}], {}) == "warning"
    assert classify_event_level("docs new", ["--preview"], True, 0, [], {}) == "notice"
    assert classify_event_level("records edit", ["--preview"], True, 0, [], {}) == "notice"
    assert classify_event_level("docs status", ["--id", "doc:a", "--set", "done"], True, 0, [], {}) == "notice"
    assert classify_event_level("stale", ["--ack=plan/a.md"], True, 0, [], {}) == "notice"
    assert classify_event_level("docs status", ["--id", "doc:a"], True, 0, [], {}) == "all"
    assert classify_event_level("docs search", ["--query", "q"], True, 0, [], {}) == "all"

    assert not should_emit_log("error", "off")
    assert should_emit_log("error", "error") and not should_emit_log("warning", "error")
    assert should_emit_log("warning", "notice") and should_emit_log("notice", "notice")
    assert not should_emit_log("all", "notice") and should_emit_log("all", "all")
    compacted = compact_diagnostics([{"code": f"c{i}", "severity": "warning", "path": "p"} for i in range(30)])
    assert len(compacted) == 20 and compacted[0] == {"code": "c0", "severity": "warning", "path": "p"}


def test_rotating_jsonl_writer_stderr_suppress_and_fail_open(tmp_path: Path) -> None:
    log_path = tmp_path / "logs" / "dataset-1.jsonl"
    stderr_buf = io.StringIO()
    cfg = LoggingConfig(
        level="all", log_file=log_path, log_stderr=True, session_id="s1",
        max_bytes=1024, backup_count=2, source="cli",
    )
    for idx in range(25):
        ok = write_log_entry({"schema_version": 1, "seq": idx, "pad": "a" * 80}, cfg, stderr_stream=stderr_buf)
        assert ok is True

    assert log_path.is_file()
    assert (tmp_path / "logs" / "dataset-1.jsonl.1").is_file()
    assert (tmp_path / "logs" / "dataset-1.jsonl.2").is_file()
    assert not (tmp_path / "logs" / "dataset-1.jsonl.3").exists()
    assert len(stderr_buf.getvalue().strip().splitlines()) == 25

    # Broken stderr stream does not block file logging (fail-open)
    assert write_log_entry({"schema_version": 1, "seq": 99}, cfg, stderr_stream=_BrokenStream()) is True

    # suppress_file=True or log_file=None skips file write cleanly
    stderr_only = io.StringIO()
    assert write_log_entry({"schema_version": 1, "seq": 100}, cfg, suppress_file=True, stderr_stream=stderr_only) is True
    assert len(stderr_only.getvalue().strip().splitlines()) == 1

    no_file_cfg = LoggingConfig(level="all", log_file=None, log_stderr=False, session_id=None)
    assert write_log_entry({"schema_version": 1}, no_file_cfg) is True

    # Read-only directory: fail-open returns False without raising
    ro_dir = tmp_path / "readonly"
    ro_dir.mkdir()
    ro_dir.chmod(0o555)
    try:
        ro_cfg = LoggingConfig(level="all", log_file=ro_dir / "sub" / "log.jsonl", log_stderr=False, session_id=None)
        assert write_log_entry({"schema_version": 1}, ro_cfg) is False
    finally:
        ro_dir.chmod(0o755)
