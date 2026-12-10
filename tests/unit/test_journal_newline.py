"""Journal durability on every OS: LF newlines and size accounting (bug-history-tests-windows-chmod-line-endings)."""

from todoc.adapters.history import journal


def test_append_event_writes_lf_only(root):
    journal.append_event(root, {"kind": "doc.edit", "paths": []})
    journal.append_event(root, {"kind": "doc.edit", "paths": []})
    raw = journal.journal_path(root).read_bytes()
    assert b"\r\n" not in raw, "journal must use LF, not CRLF"
    assert raw.endswith(b"\n")


def test_events_bytes_matches_file_size(root):
    journal.append_event(root, {"kind": "doc.edit", "paths": [{"path": "a.md"}]})
    events = journal.read_events(root)
    on_disk = journal.journal_path(root).stat().st_size
    assert journal.events_bytes(events) == on_disk