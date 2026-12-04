from __future__ import annotations

from datetime import UTC, datetime

from session_mining import markers as mk

TEXT = """#session-0123456789abcdef0123456789abcdef#
#skill-outer#
#rules-guides/My%20Rules.md#
```
#skill-in-fence#
```
> #skill-quoted#
\\#skill-escaped#
#skill-Bad#
#/skill-outer#
"""


def test_scan_kinds_and_skips() -> None:
    markers, diags = mk.scan(TEXT)
    assert [(m.kind, m.value) for m in markers] == [
        ("session", "0123456789abcdef0123456789abcdef"), ("skill.open", "outer"),
        ("rules", "guides/My Rules.md"), ("skill.close", "outer")]
    assert [d["line"] for d in diags] == [9] and diags[0]["code"] == "marker.invalid"
    assert mk.validate(TEXT) == diags


def codes(text: str) -> list[str]:
    return [d["code"] for d in mk.validate(text)]


def test_sequence_errors() -> None:
    sid = "#session-20261204T101500Z-1a2b3c4d#"
    assert codes(f"{sid}\n#skill-a#\n#/skill-a#") == []
    assert codes("#skill-a#\n#/skill-a#") == ["marker.no_session"]
    assert codes(f"{sid}\n{sid}") == ["marker.duplicate_session"]
    assert codes(f"{sid}\n#/skill-a#") == ["marker.unbalanced"]
    assert codes(f"{sid}\n#skill-a#\n#/skill-b#\n#/skill-a#") == ["marker.unbalanced"]
    assert codes(f"{sid}\n#skill-a#\n#skill-b#\n#skill-c#\n#/skill-a#") == ["marker.nesting"]
    assert codes(f"{sid}\n#skill-a#") == ["marker.unclosed"]


def test_new_session_marker() -> None:
    fixed = mk.new_session_marker(datetime(2026, 12, 4, 10, 15, tzinfo=UTC), "1a2b3c4d")
    assert fixed == "#session-20261204T101500Z-1a2b3c4d#"
    fresh = mk.new_session_marker()
    assert mk.scan(fresh)[0][0].kind == "session"
