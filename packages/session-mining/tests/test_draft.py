from __future__ import annotations

from pathlib import Path

import pytest
from conftest import asst, events_of, sh, tool, user

from session_mining.config import DEFAULTS
from session_mining.detectors import detect
from session_mining.draft import apply_draft, plan_draft, render_skill
from session_mining.errors import MiningError
from session_mining.redact import Redactor
from session_mining.segments import find_segments

META = {"id": "s1", "driver": "file"}
DESC = "Fixes a failing unit test in a python project. Use when pytest reports a failure."


def session() -> tuple[list[dict], list[dict], list[dict]]:
    events = events_of(
        user("Fix the test, token sk-abcdefghijklmnopqrstuvwx"),
        asst(sh("pytest -q", 1), sh("pytest -q", 1), tool("read", {"filePath": "/w/calc.py"}),
             tool("read", {"filePath": "/w/calc.py"}), text="#skill-fix#"),
        asst(sh("cat > /w/t.py <<'EOF'\nx\nEOF"), tool("write", {"filePath": "/w/a.py"}),
             tool("edit", {"filePath": "/w/calc.py"}), tool("todowrite", {"todos": []}), sh("rg nothing", 1),
             tool("bash", {"command": " "}), sh("touch done"), sh("touch done"), sh("pytest -q"), sh("pytest -q")),
        asst(text="#/skill-fix#"),
        user("second"), asst(sh("ls -z", 2), text="#skill-other#"),
    )
    return events, find_segments(META, events), detect(events, DEFAULTS)


def test_render_skill_sections() -> None:
    events, segments, findings = session()
    skill, evidence = render_skill(META, segments[0], events, findings, "fix-failing-test", DESC, Redactor())
    assert "metadata:\n  source_session: \"s1\"" in skill and "trust: \"provisional\"" in skill
    assert "- Source task: «Fix the test, token [redacted:api-key]»" in skill
    for line in ("1. Read `calc.py`", "2. Run `cat > /w/t.py <<'EOF'` (temporary script)", "3. Write `a.py`",
                 "4. Edit `calc.py`", "5. Use `todowrite`:", "6. Run ``", "7. Run `touch done`"):
        assert line in skill, line
    assert "- `pytest -q`" in skill and skill.count("touch done") == 1
    assert "- `pytest -q` failed (exit 1) → `pytest -q` worked." in skill
    assert "- `rg nothing` failed (exit 1) → no direct fix in the session." in skill
    assert "- blind_retry: Read the error before repeating" in skill
    assert "message.assistant" not in evidence and "| 3 | marker.skill.open |" in evidence
    empty_segment = dict(segments[0], start_seq=10**6, end_seq=10**6, goal="")
    bare, _ = render_skill(META, empty_segment, events, [], "x", DESC, Redactor())
    assert "1. (no successful steps)" in bare and "- (no verification step)" in bare
    assert "- None observed in the source session." in bare and "Source task" not in bare
    failed_tool = events_of(user("x"), asst(tool("glob", {}, status="error")))
    seg = {"index": 1, "start_seq": 1, "end_seq": 99, "goal": "", "verdict": "success"}
    text, _ = render_skill(META, seg, failed_tool, [], "x", DESC, Redactor())
    assert "- Use `glob`: glob {} failed → no direct fix in the session." in text


def test_plan_errors_and_apply(workspace: Path) -> None:
    events, segments, findings = session()

    def plan(**kw: object) -> object:
        args = {"segment_index": 1, "name": "fix-failing-test", "description": DESC, "section": "python",
                "redact": Redactor()} | kw
        return plan_draft(workspace, META, events, segments, findings, **args)  # type: ignore[arg-type]

    cases = [({"name": "Bad_Name"}, "skill.invalid_name"), ({"description": " "}, "skill.invalid_description"),
             ({"description": "x" * 2000}, "skill.invalid_description"), ({"segment_index": 9}, "segment.not_found"),
             ({"segment_index": 2}, "segment.not_successful"), ({"section": "_system/x"}, "skill.section_invalid"),
             ({"section": "a/" + ".." + "/b"}, "skill.section_invalid"), ({"section": "/"}, "skill.section_invalid"),
             ({"section": "auto"}, "skill.section_ambiguous")]
    for kwargs, code in cases:
        with pytest.raises(MiningError) as exc:
            plan(**kwargs)
        assert exc.value.code == code, kwargs
    ok = plan(section="/python/testing/")
    assert ok.section == "python/testing" and ok.as_dict()["plan_hash"] == ok.plan_hash  # type: ignore[attr-defined]
    assert apply_draft(ok) is True  # type: ignore[arg-type]
    assert (workspace / "skills/python/testing/fix-failing-test/references/evidence.md").is_file()
    with pytest.raises(MiningError) as exc:
        plan()
    assert exc.value.code == "skill.exists"
    auto = plan(name="fix-python-test-again", section="auto")
    assert auto.section == "python/testing" and auto.candidates[0]["section"] == "python/testing"  # type: ignore[attr-defined]
    (workspace / "skills/other/test-failing-fix-copy").mkdir(parents=True)
    (workspace / "skills/other/test-failing-fix-copy/SKILL.md").write_text(
        "---\nname: test-failing-fix-copy\ndescription: \"Sample.\"\n---\n# S\n", encoding="utf-8")
    with pytest.raises(MiningError) as exc:
        plan(name="fix-python-test-third", section="auto")
    assert exc.value.code == "skill.section_ambiguous" and len(exc.value.details["candidates"]) == 2  # type: ignore[arg-type]
