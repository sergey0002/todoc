from __future__ import annotations

import io
import json
import sqlite3
from pathlib import Path

import pytest
from conftest import FIXTURES, KILO_SESSION, build_kilo_db, kilo_rows

from session_mining.config import DEFAULTS
from session_mining.drivers import DRIVERS, FileDriver, KiloDriver, StdinDriver, get_driver, parse_text
from session_mining.drivers.file import detect_format
from session_mining.drivers.kilo import kilo_message, kilo_part, resolve_db
from session_mining.errors import MiningError


def test_registry() -> None:
    assert DRIVERS == ("kilo", "file", "stdin")
    assert isinstance(get_driver("kilo", DEFAULTS), KiloDriver)
    assert isinstance(get_driver("file", DEFAULTS), FileDriver)
    assert isinstance(get_driver("stdin", DEFAULTS), StdinDriver)
    with pytest.raises(MiningError) as exc:
        get_driver("cursor", DEFAULTS)
    assert exc.value.code == "driver.unknown"


def test_resolve_db(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    configured = {"drivers": {"kilo": {"db": "~/k.db"}}}
    assert resolve_db(configured, {}) == Path("~/k.db").expanduser()
    assert resolve_db({}, {"KILO_DB": "/a/b.db"}) == Path("/a/b.db")
    assert resolve_db({}, {"XDG_DATA_HOME": "/x"}) == Path("/x/kilo/kilo.db")
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    assert resolve_db({}, {}) == tmp_path / ".local/share/kilo/kilo.db"
    monkeypatch.setenv("KILO_DB", "/env.db")
    assert KiloDriver({}).location() == "/env.db"


def test_kilo_parts_and_messages() -> None:
    assert kilo_part({"type": "text", "text": "a"}) == {"type": "text", "text": "a"}
    assert kilo_part({"type": "text", "text": "a", "synthetic": True}) is None
    assert kilo_part({"type": "step-start"}) is None
    assert kilo_part({"type": "compaction"}) == {"type": "compaction"}
    assert kilo_part({"type": "subtask", "description": "d"}) == {"type": "subtask", "description": "d"}
    assert kilo_part({"type": "patch", "files": ["/a"]}) == {"type": "patch", "files": ["/a"]}
    failed = kilo_part({"type": "tool", "tool": "bash", "state": {"status": "error", "error": "boom",
                                                                  "time": {"start": 1, "end": None}}})
    assert failed is not None and (failed["status"], failed["output"], failed["duration_ms"]) == ("error", "boom", None)
    running = kilo_part({"type": "tool", "tool": "bash", "state": {"status": "running"}})
    assert running is not None and running["status"] == "unknown" and running["exit_code"] is None
    msg = kilo_message({"role": "assistant", "tokens": {"input": 1, "output": 2, "reasoning": 3,
                                                        "cache": {"read": 4, "write": 5}}, "time": {"created": True}},
                       [])
    assert msg["tokens"] == {"in": 10, "out": 5} and msg["ts"] is None
    assert kilo_message({"role": "user"}, [])["tokens"] is None


def test_kilo_store(kilo_db: Path, tmp_path: Path) -> None:
    driver = KiloDriver({"drivers": {"kilo": {"db": str(kilo_db)}}})
    Path(str(kilo_db) + "-wal").write_bytes(b"")
    assert driver.available() and driver.store_version() == "7.8.40" and driver.count() == 1
    session = driver.read(KILO_SESSION, with_children=True)
    assert session["children"] == [] and len(session["messages"]) == 6
    with pytest.raises(MiningError) as exc:
        driver.read("ses_missing")
    assert exc.value.code == "session.not_found"
    missing = KiloDriver({"drivers": {"kilo": {"db": str(tmp_path / "none.db")}}})
    assert not missing.available()
    with pytest.raises(MiningError) as exc:
        missing.count()
    assert exc.value.code == "driver.unavailable" and exc.value.exit_code == 4


def test_kilo_readonly_failure_falls_back_to_copy(kilo_db: Path,
                                                  monkeypatch: pytest.MonkeyPatch) -> None:
    """When read-only opening fails (e.g. a WAL store without a readable -shm), the store is read from a copy."""
    Path(str(kilo_db) + "-wal").write_bytes(b"")
    real = sqlite3.connect

    def flaky(path: str | Path, *args: object, **kwargs: object) -> sqlite3.Connection:
        if str(path).startswith("file:"):
            raise sqlite3.OperationalError("attempt to write a readonly database")
        return real(path, *args, **kwargs)

    monkeypatch.setattr("session_mining.drivers.kilo.sqlite3.connect", flaky)
    driver = KiloDriver({"drivers": {"kilo": {"db": str(kilo_db)}}})
    assert driver.store_version() == "7.8.40" and driver.count() == 1
    session = driver.read(KILO_SESSION)
    assert len(session["messages"]) == 6


def test_kilo_children_and_empty(tmp_path: Path) -> None:
    rows = kilo_rows()
    child = dict(rows["session"][0], id="ses_child", parent_id=KILO_SESSION, time_created=rows["session"][0]["time_created"] + 1)
    rows["session"].append(child)
    rows["message"].append(dict(rows["message"][0], id="msg_child", session_id="ses_child"))
    db = build_kilo_db(tmp_path / "k.db", rows)
    session = KiloDriver({"drivers": {"kilo": {"db": str(db)}}}).read(KILO_SESSION, with_children=True)
    assert [c["id"] for c in session["children"]] == ["ses_child"]
    assert session["children"][0]["messages"][0]["parts"] == []
    empty = build_kilo_db(tmp_path / "e.db", {})
    assert KiloDriver({"drivers": {"kilo": {"db": str(empty)}}}).store_version() is None


def test_kilo_unknown_layout(tmp_path: Path) -> None:
    db = tmp_path / "old.db"
    conn = sqlite3.connect(db)
    conn.execute("CREATE TABLE session (id text, version text, time_updated integer)")
    conn.execute("INSERT INTO session VALUES ('s', '0.1', 1)")
    conn.commit()
    conn.close()
    with pytest.raises(MiningError) as exc:
        KiloDriver({"drivers": {"kilo": {"db": str(db)}}}).count()
    assert exc.value.code == "driver.store_unknown" and exc.value.details["store_version"] == "0.1"
    bare = tmp_path / "bare.db"
    sqlite3.connect(bare).close()
    with pytest.raises(MiningError) as exc:
        KiloDriver({"drivers": {"kilo": {"db": str(bare)}}}).count()
    assert exc.value.details["store_version"] is None
    empty = tmp_path / "empty.db"
    conn = sqlite3.connect(empty)
    conn.execute("CREATE TABLE session (id text, version text, time_updated integer)")
    conn.commit()
    conn.close()
    with pytest.raises(MiningError) as exc:
        KiloDriver({"drivers": {"kilo": {"db": str(empty)}}}).count()
    assert exc.value.details["store_version"] is None


def test_detect_and_parse_formats() -> None:
    export = (FIXTURES / "kilo-export.json").read_text(encoding="utf-8")
    assert detect_format(export) == "kilo-export"
    assert detect_format('{"role": "user", "content": "x"}\n') == "jsonl"
    assert detect_format("## user\nhi\n") == "md"
    for bad in ("plain text", "{not json", '{"a": 1}'):
        with pytest.raises(MiningError) as exc:
            detect_format(bad)
        assert exc.value.code == "parse.format_unknown"
    with pytest.raises(MiningError) as exc:
        parse_text("x", fmt="yaml")
    assert exc.value.code == "parse.format_unknown"
    with pytest.raises(MiningError) as exc:
        parse_text("{oops", fmt="kilo-export")
    assert exc.value.code == "parse.invalid_json"
    with pytest.raises(MiningError) as exc:
        parse_text('{"role": "user"}\nnot json\n', fmt="jsonl")
    assert exc.value.code == "parse.invalid_line"
    minimal = parse_text('{"info": {}, "messages": [{"info": {"role": "user"}}]}', cwd="/c")
    assert minimal["id"].startswith("file-") and minimal["cwd"] == "/c" and minimal["messages"][0]["parts"] == []
    full = parse_text(export, cwd="/override")
    assert full["id"] == KILO_SESSION and full["cwd"] == "/override" and full["store_version"] == "7.8.40"


def test_jsonl_and_md_shapes() -> None:
    jsonl = "\n".join(json.dumps(r) for r in [
        {"role": "tool", "tool": "bash", "input": "ls", "status": "ok", "exit_code": 0},
        {"role": "assistant", "content": "a", "tokens": {"in": 3}},
        {"role": "system", "content": "s"},
        {"role": "tool", "input": {"command": "x"}, "exit_code": "bad"},
    ]) + "\n\n"
    session = parse_text(jsonl)
    first, second, third, fourth = session["messages"]
    assert first["role"] == "assistant" and first["parts"][0]["input"] == {"command": "ls"}
    assert second["tokens"] == {"in": 3, "out": 0} and third["role"] == "user"
    assert fourth["role"] == "assistant" and fourth["parts"][0]["tool"] == "bash"
    assert fourth["parts"][0]["exit_code"] is None and fourth["parts"][0]["status"] == "unknown"
    md = "preamble\n## assistant\nhello\n## tool: read\n$ /w/a.txt\ncontent\n## tool (exit 1)\nno command\n## tool: bash\n$ ls\n"
    parts = parse_text(md, cwd="/w")["messages"][0]["parts"]
    assert parts[1]["input"] == {"filePath": "/w/a.txt"} and parts[1]["output"] == "content"
    assert parts[2]["input"] == {} and parts[2]["status"] == "error" and parts[2]["output"] == "no command"
    assert parts[3]["input"] == {"command": "ls"} and parts[3]["status"] == "unknown"
    assert parse_text("## tool: read\n", fmt="md")["messages"][0]["parts"][0]["input"] == {}


def test_file_and_stdin_drivers(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    for driver in (FileDriver(), StdinDriver()):
        assert driver.available() and driver.location() == "-" and driver.store_version() is None
        assert driver.count() is None
        with pytest.raises(MiningError) as exc:
            driver.find_ids("x")
        assert exc.value.code == "driver.find_unsupported"
    path = tmp_path / "t.md"
    path.write_text("## user\nhi\n", encoding="utf-8")
    assert FileDriver().read(str(path))["messages"][0]["role"] == "user"
    with pytest.raises(MiningError) as exc:
        FileDriver().read(str(tmp_path / "none.md"))
    assert exc.value.code == "parse.unreadable"
    monkeypatch.setattr("sys.stdin", io.StringIO("## user\nhi\n"))
    assert StdinDriver().read()["driver"] == "stdin"
