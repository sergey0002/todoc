from __future__ import annotations

import json
from pathlib import Path

import pytest

from session_mining.config import DEFAULTS, load_config
from session_mining.errors import MiningError
from session_mining.jsonio import digest, dumps, dumps_lines, load_json, load_lines
from session_mining.redact import Redactor
from session_mining.tokens import cost, estimate, estimated, harness, waste_cost
from session_mining.workspace import (
    PROTOCOL,
    apply_init,
    check_hash,
    check_workspace,
    plan_init,
    require_workspace,
    resolve_workspace,
    write_index,
)


def test_error_diagnostic_and_exit_codes() -> None:
    bare = MiningError("x.y", "msg")
    assert bare.exit_code == 1 and bare.diagnostic() == {"code": "x.y", "severity": "error", "message": "msg"}
    full = MiningError("x.y", "msg", kind="conflict", hint="h", details={"a": 1})
    assert full.exit_code == 5 and full.diagnostic()["hint"] == "h" and full.diagnostic()["details"] == {"a": 1}


def test_jsonio_round_trip(tmp_path: Path) -> None:
    (tmp_path / "a.json").write_text(dumps({"b": 1, "a": "ж"}), encoding="utf-8")
    assert load_json(tmp_path / "a.json") == {"a": "ж", "b": 1}
    (tmp_path / "a.jsonl").write_text(dumps_lines([{"x": 1}, {"x": 2}]) + "\n", encoding="utf-8")
    assert load_lines(tmp_path / "a.jsonl") == [{"x": 1}, {"x": 2}]
    assert len(digest("abc")) == 16 and len(digest("abc", 8)) == 8


def test_config_defaults_and_overlay(tmp_path: Path) -> None:
    assert load_config(None) == DEFAULTS and load_config(tmp_path) == DEFAULTS
    (tmp_path / "config.json").write_text(json.dumps({"detectors": {"dead_end": {"min_steps": 3}}, "x": 1}),
                                          encoding="utf-8")
    config = load_config(tmp_path)
    assert config["detectors"]["dead_end"]["min_steps"] == 3 and config["x"] == 1
    assert config["detectors"]["blind_retry"] == DEFAULTS["detectors"]["blind_retry"]
    assert DEFAULTS["detectors"]["dead_end"]["min_steps"] == 8
    for text in ("{oops", "[1]"):
        (tmp_path / "config.json").write_text(text, encoding="utf-8")
        with pytest.raises(MiningError) as exc:
            load_config(tmp_path)
        assert exc.value.code == "config.invalid" and exc.value.exit_code == 3


def test_template_config_matches_defaults() -> None:
    from importlib import resources

    shipped = json.loads((resources.files("session_mining") / "data/workspace/config.json").read_text("utf-8"))
    for key, value in shipped.items():
        assert DEFAULTS[key] == value, key


def test_tokens() -> None:
    assert estimate("") == 0 and estimate("abcde") == 2
    assert estimated("abcd", "") == {"in": 1, "out": 0, "counter": "chars4", "estimate": True}
    event = {"tokens": harness(10, 5), "step_tokens": 7}
    assert cost(event) == 15 and waste_cost(event) == 22 and cost({}) == 0 and waste_cost({}) == 0


def test_redactor() -> None:
    redact = Redactor(["ACME-\\d+", {"name": "ticket", "pattern": "T#\\d+"}, {"pattern": "XQZ"}])
    text = ("sk-abcdefghijklmnopqrstu ghp_abcdefghijklmnopqrstuvwx AKIAABCDEFGHIJKLMNOP Bearer abc.def.ghi "
            "password=hunter2 me@example.org /home/alice/x C:\\Users\\bob\\y ACME-42 T#7")
    out = redact(text)
    for name in ("api-key", "github-token", "aws-key", "bearer", "password", "email", "home", "custom-0", "ticket"):
        assert f"[redacted:{name}]" in out, name
    assert redact.deep({"k": ["me@example.org", 1, None]}) == {"k": ["[redacted:email]", 1, None]}
    assert "[redacted:custom-2]" in redact("XQZ")
    for bad in (["("], [{}], [""]):
        with pytest.raises(MiningError) as exc:
            Redactor(bad)
        assert exc.value.code == "config.invalid"


def test_workspace_lifecycle(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    assert resolve_workspace("x") == Path("x") and resolve_workspace(None) == Path("session-mining")
    monkeypatch.setenv("SESSION_MINING_HOME", str(tmp_path / "env"))
    assert resolve_workspace(None) == tmp_path / "env"
    with pytest.raises(MiningError) as exc:
        require_workspace(tmp_path / "none")
    assert exc.value.code == "workspace.missing"
    plan = plan_init(tmp_path / "ws")
    assert plan.as_dict()["plan_hash"] == plan.plan_hash and "index.md" in plan.files
    with pytest.raises(MiningError) as exc:
        check_hash(plan.plan_hash, None)
    assert exc.value.code == "usage.if_hash_required"
    with pytest.raises(MiningError) as exc:
        check_hash(plan.plan_hash, "0" * 64)
    assert exc.value.code == "plan.hash_mismatch" and exc.value.exit_code == 5
    check_hash(plan.plan_hash, plan.plan_hash)
    apply_init(plan)
    ws = require_workspace(tmp_path / "ws")
    assert check_workspace(ws) == [] and write_index(ws) is False
    for target in (ws, ws / "config.json"):
        with pytest.raises(MiningError) as exc:
            plan_init(target)
        assert exc.value.code == "workspace.exists"
    empty = tmp_path / "empty"
    empty.mkdir()
    assert plan_init(empty).target == empty
    (ws / PROTOCOL).unlink()
    (ws / ".gitignore").write_text("*.tmp\n", encoding="utf-8")
    (ws / "index.md").unlink()
    codes = {d["code"] for d in check_workspace(ws)}
    assert {"workspace.protocol_missing", "workspace.out_not_ignored"} <= codes
    (ws / ".gitignore").unlink()
    assert "workspace.out_not_ignored" in {d["code"] for d in check_workspace(ws)}
    assert write_index(ws) is True


def test_protocol_is_short() -> None:
    from importlib import resources

    text = (resources.files("session_mining") / "data/workspace" / PROTOCOL).read_text("utf-8")
    assert len(text.splitlines()) <= 40
