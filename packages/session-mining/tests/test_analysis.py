from __future__ import annotations

import copy
from pathlib import Path

import pytest
from conftest import asst, events_of, raw, sh, tool, user

from session_mining.config import DEFAULTS
from session_mining.detectors import detect, wasted_total
from session_mining.errors import MiningError
from session_mining.feed import build
from session_mining.metrics import by_level, compute, marker_compliance, skill_spans
from session_mining.parse import normalize
from session_mining.redact import Redactor
from session_mining.render import load, write_outputs
from session_mining.segments import find_segments

SID = "#session-0123456789abcdef0123456789abcdef#"


def types(events: list[dict], config: dict | None = None) -> list[str]:
    return [f["type"] for f in detect(events, config or DEFAULTS)]


def test_blind_retry_variants() -> None:
    assert types(events_of(user("x"), asst(sh("ls -z", 2), sh("ls -z", 2)))) == ["blind_retry"]
    assert types(events_of(user("x"), asst(sh("ls -z", 2), sh("a"), sh("b"), sh("ls -z", 2)))) == []
    assert types(events_of(user("x"), asst(sh("ls -z", 2), sh("touch f"), sh("ls -z", 2)))) == []


def test_flailing() -> None:
    base = [sh("pytest -k a -x", 1), sh("pytest -k a -x -q", 1), sh("pytest -k a -q --tb=short", 1)]
    found = detect(events_of(user("x"), asst(*base)), DEFAULTS)
    assert [f["type"] for f in found] == ["flailing"] and len(found[0]["wasted_steps"]) == 2
    # a different command family, a state change or an unrelated variant break the run
    assert "flailing" not in types(events_of(user("x"), asst(base[0], base[1], sh("touch f"), base[2])))
    assert "flailing" not in types(events_of(user("x"), asst(base[0], sh("pytest -k zz yy ww vv"), base[1])))
    assert "flailing" not in types(events_of(user("x"), asst(base[0], tool("read", {"filePath": "a"}), base[1])))
    same_flags = [sh("git show 86566f3b8:lib/A.php | nl -ba"), sh("git show 86566f3b8:lib/B.php | nl -ba"),
                  sh("git show 86566f3b8:lib/C.php | nl -ba")]
    assert "flailing" not in types(events_of(user("x"), asst(*same_flags)))


def test_orientation_and_thrash() -> None:
    help_calls = [sh("todoc --help"), sh("todoc tree"), sh("git help log")]
    assert types(events_of(user("x"), asst(*help_calls))) == ["orientation_loop"]
    assert types(events_of(user("x"), asst(*help_calls[:2]))) == []
    reads = [tool("read", {"filePath": "/w/a.py"})] * 4
    found = detect(events_of(user("x"), asst(*reads)), DEFAULTS)
    assert [f["type"] for f in found] == ["context_thrash"] and len(found[0]["wasted_steps"]) == 3


def test_abandoned_skills() -> None:
    never = events_of(user("x"), asst(sh("ls"), text=f"{SID}\n#skill-a#"))
    assert types(never) == ["abandoned_skill"]
    failed = events_of(user("x"), asst(sh("ls -z", 2), text="#skill-a#"), asst(text="#/skill-a#"))
    assert detect(failed, DEFAULTS)[0]["evidence"] == "skill `a` closed without a successful step"
    fine = events_of(user("x"), asst(sh("ls"), text="#skill-a#"), asst(text="#/skill-a#"))
    implicit = events_of(user("x"), asst(tool("skill", {"name": "s"}), sh("ls -z", 2)))
    assert types(fine) == [] and types(implicit) == []


def test_token_overrun_and_dead_end() -> None:
    big = tool("read", {"filePath": "/w/big"}, out="x" * 40000)
    events = events_of(user("x"), asst(*[sh(f"echo {i}") for i in range(3)], big, sh("touch f")))
    found = detect(events, DEFAULTS)
    assert [f["type"] for f in found] == ["token_overrun"] and found[0]["wasted_steps"] == []
    assert wasted_total(events, found) == found[0]["wasted_tokens"]
    assert types(events_of(user("x"), asst(big))) == []
    cfg = copy.deepcopy(DEFAULTS)
    cfg["detectors"]["dead_end"]["min_steps"] = 3
    tail = events_of(user("x"), asst(sh("a"), sh("b"), sh("c")))
    assert types(tail, cfg) == ["dead_end"]
    short_interrupt = events_of(user("x"), asst(sh("a"), sh("b")), user("try again"), asst(sh("c"), sh("touch f")))
    assert types(short_interrupt, cfg) == []
    redirected = events_of(user("x"), asst(sh("a"), sh("b"), sh("c")), user("try again"), asst(sh("touch f")))
    assert types(redirected, cfg) == ["dead_end"] and len(detect(redirected, cfg)[0]["step_refs"]) == 2
    answered = events_of(user("x"), asst(sh("a"), sh("b"), sh("c")), asst(text="done"))
    assert types(answered, cfg) == []
    silent = events_of(user("x"), asst(sh("a"), sh("b"), sh("c")), asst(text=""))
    assert types(silent, cfg) == ["dead_end"]
    continued = events_of(user("x"), asst(sh("a"), sh("b")), user(""), asst(sh("c")))
    assert types(continued, cfg) == ["dead_end"]
    fixed = events_of(user("x"), asst(sh("a"), sh("b"), sh("c"), sh("touch f")))
    assert types(fixed, cfg) == []
    both = detect(events_of(user("x"), asst(sh("a -z", 2), sh("a -z", 2), sh("b"))), cfg)
    assert wasted_total(events_of(user("x"), asst(sh("a -z", 2), sh("a -z", 2), sh("b"))), both) > 0


def test_detect_per_child_session() -> None:
    child = raw(user("sub"), asst(sh("ls -z", 2), sh("ls -z", 2)), sid="c1")
    events = normalize(raw(user("x"), asst(sh("ls")), children=(child,)), DEFAULTS)["events"]
    assert types(events) == ["blind_retry"]


def test_metrics() -> None:
    events = events_of(
        user("x"),
        asst(sh("ls"), text=f"{SID}\n#skill-a#\n#/skill-zzz#"),
        asst(tool("skill", {"name": "imp"}), sh("todoc --help"), tool("read", {"filePath": "/w/f"}),
             tool("read", {"filePath": "/w/f"}), text="#/skill-a#"),
        asst(text="#skill-b#"),
        asst(sh("ls")),
    )
    spans = skill_spans(events)
    assert [(s["name"], s["explicit"], s["close_seq"] is not None) for s in spans] == [
        ("a", True, True), ("b", True, False)]
    session = compute(events, DEFAULTS, 5)
    assert session["wasted_tokens"] == 5 and session["repeat_reads"] == 1 and session["orientation_calls"] == 1
    assert session["abandoned_skills"] == 1 and session["steps_to_first_success"] is None
    assert marker_compliance(events) == round(2 / 3, 2)
    implicit = events_of(user("x"), asst(tool("skill", {"name": "imp"}), sh("ls")), asst(sh("touch f")))
    assert [s["name"] for s in skill_spans(implicit)] == ["imp"] and marker_compliance(implicit) == 0.0
    assert compute(implicit, DEFAULTS)["steps_to_first_success"] == 3
    levels = by_level(implicit, DEFAULTS)
    assert [t["turn"] for t in levels["turns"]] == [1] and levels["skills"][0]["skill"] == "imp"
    assert compute([], DEFAULTS)["retry_rate"] == 0.0


def test_segments() -> None:
    skill = events_of(user("go"), asst(sh("touch f"), text="#skill-a#\n#skill-b#"), asst(sh("cat f"), text="#/skill-b#"),
                      asst(text="#/skill-a#"), asst(sh("ls"), text="#skill-c#"))
    meta = {"id": "s1"}
    segs = find_segments(meta, skill)
    assert [(s["name"], s["verdict"], s["closed"]) for s in segs] == [("a", "success", True), ("c", "failure", False)]
    assert segs[0]["goal"] == "go"
    turns = events_of(user("one"), asst(sh("ls")), user("two"), asst(sh("ls -z", 2)), user("three"),
                      asst(sh("touch f")))
    assert [s["verdict"] for s in find_segments(meta, turns)] == ["unknown", "failure", "unknown"]
    assert find_segments(meta, events_of(asst(text="hi"))) == []
    stray = events_of(user("x"), asst(sh("ls"), text="#/skill-q#"))
    assert [s["kind"] for s in find_segments(meta, stray)] == ["turn"]


def test_feed_budget_and_reasons() -> None:
    events = events_of(
        user("go"),
        asst(sh("ls -z", 2), sh("ls -z", 2), text="#skill-a#"),
        asst(*[sh(f"echo {i} " + "y" * 300) for i in range(30)], sh("ls -z", 0), text="#/skill-a#"),
    )
    findings = detect(events, DEFAULTS)
    meta = {"id": "s1", "driver": "file", "title": "me@example.org"}
    feed = build(meta, events, findings, {"steps": 1}, budget=600, summary_chars=200, redact=Redactor())
    assert feed["used_tokens"] <= 600 and feed["omitted"]["count"] > 0 and feed["omitted"]["tokens"] > 0
    assert feed["session"]["title"] == "[redacted:email]"
    reasons = {i["why_included"] for i in feed["items"]}
    assert {"user", "marker", "error"} <= reasons
    roomy = build(meta, events, findings, {}, budget=100000, summary_chars=50, redact=Redactor())
    assert roomy["omitted"]["count"] == 0 and "finding:dead_end" in {i["why_included"] for i in roomy["items"]}
    plain = events_of(user("x"), asst(sh("echo a"), sh("echo b"), sh("echo c"), text="#skill-a#"),
                      asst(text="#/skill-a#\n#skill-empty#\n#/skill-empty#"))
    why = [i["why_included"] for i in build(meta, plain, [], {}, budget=8000, summary_chars=200,
                                             redact=Redactor())["items"] if i["kind"].startswith("tool.")]
    assert why == ["skill-boundary", "rest", "skill-boundary"]
    retried_ok = events_of(user("x"), asst(sh("ls -z", 2), sh("ls -z", 0)))
    feed2 = build(meta, retried_ok, [], {}, budget=8000, summary_chars=200, redact=Redactor())
    assert [i["why_included"] for i in feed2["items"]][-1] == "retry"


def test_render_and_load(tmp_path: Path) -> None:
    child = raw(user("sub"), asst(sh("ls")), sid="c1")
    child["parent_id"] = "s1"
    normalized = normalize(raw(user("x"), asst(tool("compaction-tool", {}), text="#skill-a#\n#skill-b#"),
                               asst(text="#/skill-b#\n#skill-c#"), children=(child,), cwd="/home/u/p"), DEFAULTS)
    folder = tmp_path / "out" / "s1"
    assert write_outputs(folder, normalized, Redactor()) == ["session.json", "session.md", "steps.jsonl"]
    text = (folder / "session.md").read_text(encoding="utf-8")
    assert "## Session t" in text and "- parent: s1" in text and "[redacted:home]" in text
    for ref in ("s1", str(folder), str(folder / "session.json")):
        assert load(tmp_path / "out", ref)[1]["id"] == "s1"
    (folder / "steps.jsonl").unlink()
    with pytest.raises(MiningError) as exc:
        load(tmp_path / "out", "s1")
    assert exc.value.code == "session.not_parsed"
