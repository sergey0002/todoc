"""Standalone CLI: JSON envelope, preview/apply with ``--if-hash``, exit codes."""

import json
from pathlib import Path

from click.testing import CliRunner

from skill_manager import __version__
from skill_manager.cli import main


def _skill(root: Path, rel: str, name: str, desc: str, body: str = "") -> Path:
    folder = root / rel
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "SKILL.md").write_text(f"---\nname: {name}\ndescription: {desc}\n---\n{body}", encoding="utf-8")
    return folder


def run(*args: str, code: int = 0) -> dict:
    result = CliRunner().invoke(main, list(args))
    assert result.exit_code == code, result.output
    return json.loads(result.stdout)


def test_version_option():
    assert CliRunner().invoke(main, ["--version"]).output.strip().endswith(__version__)


def test_end_to_end_install_tree_router_read_index_validate(tmp_path):
    vault = tmp_path / "vault"
    _skill(vault, "process/release-flow", "release-flow", "Release without conflicts.")
    (vault / "process" / ".config.json").write_text(json.dumps({"title": "Process"}), encoding="utf-8")
    src = tmp_path / "upstream"
    _skill(src, "skills/incident-review", "incident-review", "Review an incident.", "# Steps\n\nTimeline.\n")
    (src / "hooks").mkdir()
    (src / "hooks" / "pre.sh").write_text("echo\n", encoding="utf-8")
    v = ("--vault", str(vault))

    preview = run("install", *v, "--src", str(src), "--into", "process")
    assert preview["ok"] is True and preview["command"] == "install" and preview["result"]["applied"] is False
    assert preview["result"]["imported"] == [{"name": "incident-review", "path": "process/incident-review"}]
    assert not (vault / "process" / "incident-review").exists()
    stale = run("install", *v, "--src", str(src), "--into", "process", "--apply", "--if-hash", "0" * 64, code=5)
    assert stale["ok"] is False and stale["error"]["code"] == "write.hash_mismatch"
    applied = run("install", *v, "--src", str(src), "--into", "process", "--apply",
                  "--if-hash", preview["result"]["plan_hash"])
    assert applied["result"]["applied"] is True and applied["diagnostics"] == []
    assert (vault / "process" / "incident-review" / "SKILL.md").is_file() and not (vault / "hooks").exists()
    assert (vault / ".skill-manager" / "lock.json").is_file()

    tree = run("tree", *v)
    assert "process/incident-review" in [s["path"] for s in tree["result"]["skills"]]
    assert tree["result"]["counts"] == {"skills": 2, "sections": 1, "muted": 0}
    routed = run("router", *v, "--parent", "process")
    assert {"kind": "skill", "path": "process/incident-review", "name": "incident-review",
            "description": "Review an incident.", "muted": False} in routed["result"]
    read = run("read", *v, "--path", "process/incident-review")
    assert read["result"]["content"].endswith("# Steps\n\nTimeline.\n") and read["result"]["truncated"] is False

    index = tmp_path / "INDEX.md"
    planned = run("index", *v, "--write", str(index))
    assert planned["result"]["applied"] is False and not index.exists()
    run("index", *v, "--write", str(index), "--apply", "--if-hash", planned["result"]["plan_hash"])
    assert "(process/incident-review)" in index.read_text(encoding="utf-8")
    ok = run("validate", *v, "--index", str(index))
    assert ok["ok"] is True and ok["diagnostics"] == []

    _skill(vault, "process/incident-review", "incident-review", "Review an incident in depth.")
    failed = run("validate", *v, "--index", str(index), code=3)
    assert failed["ok"] is False and [d["code"] for d in failed["diagnostics"]] == ["skills.index_stale"]


def _vault(tmp_path: Path) -> Path:
    vault = tmp_path / "vault"
    _skill(vault, "coding/code-review", "code-review", "Review code.", "line1\nline2\nline3\n")
    _skill(vault, "coding/!legacy", "legacy", "Old flow.")
    (vault / "coding" / ".config.json").write_text(json.dumps({"title": "Coding", "aliases": ["code"]}),
                                                   encoding="utf-8")
    return vault


def test_tree_text_slice_and_errors(tmp_path):
    vault = _vault(tmp_path)
    result = CliRunner().invoke(main, ["tree", "--vault", str(vault), "--text", "--all"])
    assert result.exit_code == 0
    assert result.stdout.splitlines()[0] == "vault/  (2 skills, 1 sections, 1 muted)"
    assert "    [!] legacy  Old flow." in result.stdout.splitlines()
    folded = run("tree", "--vault", str(vault), "--max-depth", "1", "--query", "code")
    assert folded["result"]["skills"] == []
    assert {f["path"]: f["collapsed"] for f in folded["result"]["sections"]} == {".": False, "coding": True}
    missing = run("read", "--vault", str(vault), "--path", "nope", code=1)
    assert missing == {"ok": False, "command": "read", "diagnostics": [],
                       "error": {"code": "skills.not_found", "message": missing["error"]["message"],
                                 "kind": "operation"}}
    part = run("read", "--vault", str(vault), "--path", "coding/code-review", "--line-range", "6-", "--budget", "3")
    assert part["result"]["content"] == "lin" and part["result"]["truncated"] is True


def test_install_rejects_section_outside_vault_and_check_filters(tmp_path):
    vault = _vault(tmp_path)
    src = tmp_path / "src"
    _skill(src, "alpha", "alpha", "A.")
    _skill(src, "beta", "beta", "B.")
    outside = run("install", "--vault", str(vault), "--src", str(src), "--into", "../out", code=4)
    assert outside["error"]["code"] == "access.outside_data_root"
    run("install", "--vault", str(vault), "--src", str(src), "--into", "ext", "--apply")
    (src / "alpha" / "SKILL.md").write_text("---\nname: alpha\ndescription: A2.\n---\n", encoding="utf-8")
    rows = run("check", "--vault", str(vault), "--skill", "alpha")["result"]
    assert rows == [{"skill": "alpha", "path": "ext/alpha", "version": None, "rev": None, "status": "update_available",
                     "files": ["SKILL.md"]}]
    assert len(run("check", "--vault", str(vault))["result"]) == 2
    update = run("install", "--vault", str(vault), "--src", str(src), "--into", "ext", "--update")
    assert update["result"]["updates"]["alpha"][0]["op"] == "modify"
    run("install", "--vault", str(vault), "--src", str(src), "--into", "ext", "--update", "--apply",
        "--force-conflicts")
    assert "A2." in (vault / "ext" / "alpha" / "SKILL.md").read_text(encoding="utf-8")


def test_attach_and_place(tmp_path):
    pkg = _skill(tmp_path, "pkg", "dispatcher", "Entry at {ROOT}.")
    platform = tmp_path / "platform"
    args = ("attach", "--package", str(pkg), "--to", str(platform), "--name", "dispatcher", "--set", "{ROOT}=/data")
    plan = run(*args)
    assert plan["result"]["applied"] is False and plan["result"]["files"] == 1
    run(*args, "--apply", "--if-hash", plan["result"]["plan_hash"])
    assert "Entry at /data." in (platform / "dispatcher" / "SKILL.md").read_text(encoding="utf-8")
    assert run(*args, code=5)["error"]["code"] == "attach.exists"
    assert run(*args, "--force", "--set", "broken", code=2)["error"]["code"] == "usage.error"
    vault = _vault(tmp_path)
    placed = run("place", "--vault", str(vault), "--name", "code-style", "--description", "Code style rules.")
    assert placed["result"]["candidates"][0]["section"] == "coding" and placed["result"]["ambiguous"] is False
    assert run("place", "--vault", str(vault), "--name", "code-review")["result"]["duplicate_of"] \
        == "coding/code-review"


def test_index_agents_md_and_usage(tmp_path):
    vault = _vault(tmp_path)
    shown = run("index", "--vault", str(vault), "--format", "agents-md", "--command", "host skills")
    assert "`host skills tree --within <section>`" in shown["result"]["text"]
    assert run("index", "--vault", str(vault), "--apply", code=2)["error"]["code"] == "usage.error"
    agents = tmp_path / "AGENTS.md"
    agents.write_text("# Agents\n", encoding="utf-8")
    base = ("index", "--vault", str(vault), "--format", "agents-md", "--write", str(agents))
    applied = run(*base, "--apply")
    assert applied["result"]["changed"] is True and agents.read_text(encoding="utf-8").startswith("# Agents\n\n")
    again = run(*base, "--apply")
    assert again["result"]["changed"] is False
    assert run("validate", "--vault", str(vault), "--index", str(agents))["ok"] is True
    assert run("validate", "--vault", str(vault), "--index", str(agents), "--command", "other",
               code=3)["diagnostics"][0]["message"] == "Derived skill index is stale: the marked block differs."
    missing = run("validate", "--vault", str(vault), "--index", str(tmp_path / "none.md"), code=3)
    assert "missing or unreadable" in missing["diagnostics"][0]["message"]
    agents.write_bytes(b"\xff")
    assert run(*base, code=6)["error"]["code"] == "file.unreadable"


def test_validate_sarif(tmp_path):
    vault = _vault(tmp_path)
    clean = CliRunner().invoke(main, ["validate", "--vault", str(vault), "--format", "sarif"])
    assert clean.exit_code == 0 and json.loads(clean.stdout)["runs"][0]["results"] == []
    _skill(vault, "coding/Bad", "Bad_Name", "x")
    (vault / "coding" / "Bad" / "SKILL.md").write_text("no front matter\n", encoding="utf-8")
    _skill(vault, "dup/code-review", "code-review", "Copy.")
    big = "x\n" * 600
    _skill(vault, "long", "long", "Long body.", big)
    result = CliRunner().invoke(main, ["validate", "--vault", str(vault), "--format", "sarif", "--strict"])
    assert result.exit_code == 3
    sarif = json.loads(result.stdout)
    assert sarif["version"] == "2.1.0"
    run_ = sarif["runs"][0]
    rules = [r["id"] for r in run_["tool"]["driver"]["rules"]]
    assert rules == sorted(rules) and "skills.duplicate_name" in rules
    levels = {r["ruleId"]: r["level"] for r in run_["results"]}
    assert levels["skills.long_body"] == "warning" and levels["skills.duplicate_name"] == "error"
    assert all(r["locations"][0]["physicalLocation"]["artifactLocation"]["uriBaseId"] == "VAULT"
               for r in run_["results"])
    assert run_["originalUriBaseIds"]["VAULT"]["uri"].startswith("file://")
    report = run("validate", "--vault", str(vault), "--strict", code=3)
    assert report["result"]["warnings"] >= 1 and report["result"]["errors"] >= 2


def test_project_preview_apply_and_repeat(tmp_path):
    root = tmp_path / "proj"
    vault = root / "skills"
    _skill(vault, "coding/review", "review", "Review code. Use before merge.")
    (vault / ".skill-manager").mkdir()
    (vault / ".skill-manager" / "profile.json").write_text(json.dumps(
        {"targets": {"claude": {"mount": {"review": "shim"}}, "kilo": {"mount": {"review": "copy"}}}}),
        encoding="utf-8")
    args = ("project", "--vault", str(vault), "--project-root", str(root), "--target", "claude", "--target", "kilo")
    preview = run(*args)
    result = preview["result"]
    assert preview["command"] == "project" and result["applied"] is False and result["empty"] is False
    assert [t["target"] for t in result["targets"]] == ["claude", "kilo"]
    assert result["targets"][0]["ops"][0]["path"] == ".claude/skills/review/SKILL.md"
    assert result["targets"][0]["config"] is None and result["lock_changed"] is True
    assert run(*args, "--apply", "--if-hash", "stale", code=5)["error"]["code"] == "write.hash_mismatch"
    applied = run(*args, "--apply", "--if-hash", result["plan_hash"])
    assert applied["result"]["applied"] is True
    assert (root / ".kilo/skills/review/SKILL.md").is_file()
    assert run(*args)["result"]["empty"] is True
    assert CliRunner().invoke(main, ["project", "--vault", str(vault), "--target", "cursor"]).exit_code == 2
