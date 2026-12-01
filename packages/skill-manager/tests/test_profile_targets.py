"""Profile, JSONC reader and harness targets on sample config files."""

import json
from pathlib import Path

import pytest

from skill_manager.errors import SkillError
from skill_manager.jsonc import loads_jsonc, strip_comments
from skill_manager.profile import DEFAULT_READ_COMMAND, Profile, TargetProfile, load_profile, parse_profile
from skill_manager.targets import claude, get_target, opencode, target_names

SAMPLES = Path(__file__).parent / "fixtures" / "targets"


def _profile_file(vault: Path, data) -> None:
    folder = vault / ".skill-manager"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "profile.json").write_text(data if isinstance(data, str) else json.dumps(data), encoding="utf-8")


def test_missing_profile_is_empty(tmp_path):
    profile = load_profile(tmp_path)
    assert profile == Profile()
    assert profile.read_command == DEFAULT_READ_COMMAND
    assert profile.visibility_of("any") == "on" and profile.target("claude") == TargetProfile()


def test_profile_round_trip(tmp_path):
    _profile_file(tmp_path, {"schema_version": 1, "read_command": "todoc skills read --path {path}",
                             "visibility": {"a": "off", "b": "name-only"},
                             "targets": {"claude": {"dir": "agents/skills", "config": "cfg.json",
                                                    "context_tokens": 1000000, "read_command": "x {path}",
                                                    "mount": {"a": "copy", "b": "shim", "c": "dispatch"}},
                                         "codex": {}}})
    profile = load_profile(tmp_path)
    assert profile.read_command == "todoc skills read --path {path}"
    assert profile.visibility_of("a") == "off" and profile.visibility_of("b") == "name-only"
    claude_profile = profile.target("claude")
    assert claude_profile.dir == "agents/skills" and claude_profile.config == "cfg.json"
    assert claude_profile.context_tokens == 1000000 and claude_profile.read_command == "x {path}"
    assert claude_profile.mount == {"a": "copy", "b": "shim", "c": "dispatch"}
    assert profile.target("codex") == TargetProfile()


@pytest.mark.parametrize("data, why", [
    ("{", "not readable JSON"),
    ([], "schema_version"),
    ({"schema_version": 2}, "schema_version"),
    ({"targets": []}, "targets must be an object"),
    ({"visibility": []}, "visibility must be an object"),
    ({"visibility": {"a": "hidden"}}, "visibility.a must be one of"),
    ({"targets": {"claude": []}}, "targets.claude must be an object"),
    ({"targets": {"claude": {"mount": {"a": "link"}}}}, "targets.claude.mount.a"),
    ({"targets": {"claude": {"dir": ""}}}, "targets.claude.dir must be a non-empty string"),
    ({"targets": {"claude": {"context_tokens": 0}}}, "context_tokens must be a positive integer"),
    ({"targets": {"claude": {"context_tokens": True}}}, "context_tokens"),
    ({"read_command": 5}, "read_command must be a non-empty string"),
])
def test_invalid_profile(tmp_path, data, why):
    _profile_file(tmp_path, data if isinstance(data, str) else json.dumps(data))
    with pytest.raises(SkillError) as err:
        load_profile(tmp_path)
    assert err.value.code == "skills.profile_invalid" and err.value.exit_code == 3
    assert why in err.value.message


def test_parse_profile_defaults():
    assert parse_profile({}) == Profile()


def test_jsonc_strips_comments_and_trailing_commas():
    data, comments = loads_jsonc((SAMPLES / "kilo.jsonc").read_text(encoding="utf-8"))
    assert comments is True
    assert data == {"$schema": "https://app.kilo.ai/config.json", "snapshot": False,
                    "permission": {"edit": "ask", "skill": {"*": "allow"}}}
    assert loads_jsonc('{"url": "http://x//y", "s": "a /* b */ c", "q": "say \\"hi\\" ,}"}') == (
        {"url": "http://x//y", "s": "a /* b */ c", "q": 'say "hi" ,}'}, False)
    assert strip_comments("1 // tail") == ("1 ", True)
    assert strip_comments("1 /* open") == ("1 ", True)
    with pytest.raises(ValueError):
        loads_jsonc("{")


def test_registry_and_unknown_target():
    assert target_names() == ("claude", "kilo", "opencode")
    assert get_target("kilo").default_config == ".kilo/kilo.jsonc"
    with pytest.raises(SkillError) as err:
        get_target("cursor")
    assert err.value.code == "skills.unknown_target" and err.value.exit_code == 2


def test_claude_projection_and_section():
    target = get_target("claude")
    assert [target.project(s).config for s in ("on", "name-only", "user-only", "off")] == [
        None, "name-only", "user-invocable-only", "off"]
    assert all(target.project(s).supported and not target.project(s).front_matter
               for s in ("on", "name-only", "user-only", "off"))
    assert [target.listing(s) for s in ("on", "name-only", "user-only", "off")] == ["full", "name", "none", "none"]
    assert target.budget(200_000) == 8000 and target.entry_max == claude.ENTRY_MAX == 1536
    settings = json.loads((SAMPLES / "claude-settings.json").read_text(encoding="utf-8"))
    section = target.read_section(settings)
    assert section == {"personal-notes": "off"}
    section["b"] = "off"
    merged = target.write_section(settings, section)
    assert merged["skillOverrides"] == {"b": "off", "personal-notes": "off"} and merged["model"] == "opus"
    assert "skillOverrides" not in target.write_section(settings, {})
    assert target.read_section({"skillOverrides": "off"}) is None


def test_opencode_and_kilo_projection_and_section():
    for name in ("opencode", "kilo"):
        target = get_target(name)
        assert target.project("off").config == "deny"
        assert target.project("user-only").front_matter == {"disable-model-invocation": "true"}
        assert target.project("on").supported and not target.project("name-only").supported
        assert target.budget(200_000) is None and target.entry_max is None
        assert [target.listing(s) for s in ("on", "name-only", "user-only", "off")] == ["full", "full", "none",
                                                                                         "none"]
    data, _ = loads_jsonc((SAMPLES / "kilo.jsonc").read_text(encoding="utf-8"))
    section = opencode.read_section(data)
    assert section == {"*": "allow"}
    merged = opencode.write_section(data, {**section, "x": "deny"})
    assert merged["permission"] == {"edit": "ask", "skill": {"*": "allow", "x": "deny"}}
    assert opencode.write_section({"permission": {"skill": {"x": "deny"}}}, {}) == {}
    assert opencode.write_section(data, {})["permission"] == {"edit": "ask"}
    assert opencode.read_section({}) == {}
    v2 = json.loads((SAMPLES / "opencode-v2.json").read_text(encoding="utf-8"))
    assert opencode.read_section(v2) is None
    assert opencode.read_section({"permission": "allow"}) is None
    assert opencode.read_section({"permission": {"skill": "deny"}}) is None
