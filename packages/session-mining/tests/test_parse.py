from __future__ import annotations

from conftest import asst, events_of, raw, sh, tool, user

from session_mining.config import DEFAULTS
from session_mining.parse import is_mutating, main_argv, normalize, session_key


def by_kind(events: list[dict], kind: str) -> list[dict]:
    return [e for e in events if e["kind"] == kind]


def test_helpers() -> None:
    assert main_argv("cd /x && FOO=1 env pytest -q") == ["pytest", "-q"]
    assert main_argv("cd /x") == ["cd", "/x"]
    assert main_argv("") == [] and main_argv("  ;  ") == []
    assert main_argv('echo "unclosed') == ["echo", '"unclosed']
    assert session_key("ses/1 x") == "ses_1_x" and session_key("") == "session"
    patterns = DEFAULTS["mutating_patterns"]
    assert is_mutating("echo x > f.txt", patterns) and is_mutating("git commit -m x", patterns)
    assert not is_mutating("ls 2>/dev/null", patterns) and not is_mutating("pytest 2>&1", patterns)
    assert not is_mutating("echo x > f", ["rm "])
    assert not is_mutating("git merge-base --is-ancestor a b", patterns)
    assert is_mutating("git merge origin/master", patterns)
    assert is_mutating("git update-ref -d refs/tmp/x", patterns)


def test_tool_kinds_and_outcomes() -> None:
    events = events_of(
        user("go", ts=5),
        asst(sh("pytest -q", 0), sh("rg x", 1), tool("bash", {}, status="unknown"), tool("bash", {"command": "ls"}, status="error"),
             tool("bash", {"command": "ls"}, status="unknown"), text="hi", tokens=(100, 20)),
        asst(tool("read", {"filePath": "/w/a.txt"}), tool("read", {"path": "/etc/x"}), tool("read", {}),
             tool("write", {"file_path": "/w/b.txt"}), tool("edit", {"filePath": "/w/b.txt"}, status="error"),
             tool("webfetch", {"url": "https://x"}), tool("todowrite", {"todos": []}), tool("glob", "notadict")),
    )
    tools = [e for e in events if e["kind"].startswith("tool.")]
    assert [e["kind"] for e in tools] == [
        "tool.cli", "tool.shell", "tool.shell", "tool.shell", "tool.shell", "tool.file.read", "tool.file.read",
        "tool.file.read", "tool.file.write", "tool.file.edit", "tool.network", "tool.other", "tool.other"]
    assert [e["outcome"] for e in tools[:5]] == ["ok", "error", "unknown", "error", "unknown"]
    assert tools[0]["verify"] and not tools[1]["verify"]
    assert [e["step_tokens"] for e in tools[:5]] == [24] * 5 and tools[5]["step_tokens"] == 0
    assert tools[5]["files"]["read"] == ["a.txt"] and tools[6]["files"]["read"] == ["/etc/x"]
    assert tools[7]["files"]["read"] == [] and tools[8]["files"]["written"] == ["b.txt"]
    assert tools[8]["state_change"] and not tools[9]["state_change"]
    assert events[0]["ts"] == 5 and events[0]["level"] == "turn"
    assert by_kind(events, "message.assistant")[1]["tokens"]["estimate"] is True


def test_scripts_retries_and_patches() -> None:
    events = events_of(
        user("x"),
        asst(sh("cat > /w/s.py <<'EOF'\nprint(1)\nEOF"), sh("python /w/s.py"), sh("python3 -c 'print(2)'"),
             tool("write", {"filePath": "/w/run.sh"}), sh("bash run.sh"), tool("write", {"filePath": "/w/n.txt"})),
        asst(sh("ls --bad", 2), sh("ls --bad", 2), sh("ls -la")),
        asst(sh("touch a"), {"type": "patch", "files": ["/w/a", "/w/b"]}, {"type": "patch", "files": []},
             {"type": "compaction"}, {"type": "subtask", "description": "sub work"}),
        asst({"type": "patch", "files": ["/w/c"]}),
    )
    tools = [e for e in events if e["kind"].startswith("tool.")]
    assert tools[0]["kind"] == "tool.script.temp" and not tools[0]["state_change"]
    assert tools[1]["script_of"] == tools[0]["seq"] and tools[2]["kind"] == "tool.script.temp"
    assert tools[4]["script_of"] == tools[3]["seq"] and tools[5]["files"]["written"] == ["n.txt"]
    assert tools[7]["retry_of"] == tools[6]["seq"] and tools[8]["retry_of"] is None
    assert tools[9]["files"]["written"] == ["a", "b"]
    patches = by_kind(events, "patch")
    assert [p["state_change"] for p in patches] == [True, False, True]
    assert by_kind(events, "compaction") and by_kind(events, "subtask")[0]["summary"] == "sub work"


def test_markers_and_skill_stack() -> None:
    events = events_of(
        user("x"),
        asst(sh("ls"), text="#session-0123456789abcdef0123456789abcdef#\n#skill-a#\n#rules-AGENTS.md#\n#skill-b#"),
        asst(sh("ls"), text="#/skill-b#\n#/skill-zzz#"),
        asst(text="#/skill-a#"),
    )
    kinds = [e["kind"] for e in events if e["kind"].startswith("marker.")]
    assert kinds == ["marker.session", "marker.skill.open", "marker.rules", "marker.skill.open",
                     "marker.skill.close", "marker.skill.close", "marker.skill.close"]
    tools = [e for e in events if e["kind"].startswith("tool.")]
    assert tools[0]["skill_stack"] == ["a", "b"] and tools[0]["rules_ctx"] == "AGENTS.md"
    assert tools[1]["skill_stack"] == ["a"] and events[-1]["skill_stack"] == ["a"]  # a close marker is inside its skill


def test_implicit_skills() -> None:
    events = events_of(
        user("x"),
        asst(tool("skill", {"name": "todoc"}), tool("skill", {"name": "todoc"}),
             tool("read", {"filePath": "/w/skills/fix-test/SKILL.md"}), tool("read", {"filePath": "SKILL.md"}),
             tool("skill", {})),
        user("y"),
        asst(sh("ls")),
    )
    tools = [e for e in events if e["kind"].startswith("tool.")]
    assert tools[1]["skill_stack"] == ["todoc"] and tools[3]["skill_stack"] == ["todoc", "fix-test"]
    assert tools[-1]["skill_stack"] == []
    explicit = events_of(user("x"), asst(tool("skill", {"name": "todoc"}), text="#skill-a#"))
    assert explicit[-1]["skill_stack"] == ["a"]


def test_children_and_meta() -> None:
    child = raw(user("sub"), asst(sh("ls")), sid="c1")
    result = normalize(raw(user("x"), asst(sh("ls")), children=(child,), cwd=None), DEFAULTS)
    meta = result["session"]
    assert meta["children"][0]["id"] == "c1" and meta["turns"] == 1 and meta["cwd"] is None
    assert [e["session_id"] for e in result["events"]][-1] == "c1"
    assert result["events"][-1]["parent_session"] == "s1"
