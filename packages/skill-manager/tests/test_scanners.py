"""Task 19: external scanners in the install plan, deterministic lint, agnix-shaped report."""

import json
import subprocess
import sys
from pathlib import Path

import pytest
from click.testing import CliRunner

from skill_manager.cli import main
from skill_manager.errors import SkillError
from skill_manager.lint import lint_skills
from skill_manager.lock import read_lock
from skill_manager.profile import parse_profile
from skill_manager.scan import scan_vault
from skill_manager.scanners import (
    ScanResult,
    Scanner,
    at_least,
    parse_sarif,
    parse_scanners,
    run_scanner,
)
from skill_manager.validate import to_agnix, validate_vault

GOOD_DESC = "Review pull requests for correctness and style. Use when the user asks for a code review of a diff."


def _sarif(results, version="2.3.0"):
    return {"version": "2.1.0", "runs": [{"tool": {"driver": {"name": "fake", "version": version}},
                                          "results": results}]}


ONE_ERROR = _sarif([{"ruleId": "PROMPT_INJECTION", "level": "error", "message": {"text": "Hidden instruction."},
                     "locations": [{"physicalLocation": {"artifactLocation": {"uri": "SKILL.md"}}}]}])


def _scanner_script(tmp_path: Path, payload, *, exit_code: int = 0, to_file: bool = False) -> list[str]:
    """A fake scanner: prints (or writes to {output}) ``payload``; records the scanned folder."""
    script = tmp_path / "fake_scanner.py"
    out = json.dumps(payload) if not isinstance(payload, str) else payload
    script.write_text(
        "import sys, pathlib\n"
        f"pathlib.Path({str(tmp_path / 'scanned.txt')!r}).open('a').write(sys.argv[1] + '\\n')\n"
        + (f"pathlib.Path(sys.argv[2]).write_text({out!r})\n" if to_file else f"sys.stdout.write({out!r})\n")
        + f"sys.exit({exit_code})\n", encoding="utf-8")
    return [sys.executable, str(script), "{path}", *(["{output}"] if to_file else [])]


def _source(tmp_path: Path, body: str = "Body.\n") -> Path:
    src = tmp_path / "up"
    (src / "review").mkdir(parents=True)
    (src / "review/SKILL.md").write_text(f"---\nname: review\ndescription: {GOOD_DESC}\n---\n{body}",
                                         encoding="utf-8")
    return src


def _vault(tmp_path: Path, cmd: list[str] | None) -> Path:
    vault = tmp_path / "vault"
    (vault / ".skill-manager").mkdir(parents=True)
    profile = {"scanners": [{"name": "fake", "cmd": cmd, "timeout": 60}]} if cmd else {}
    (vault / ".skill-manager/profile.json").write_text(json.dumps(profile), encoding="utf-8")
    return vault


def run(*args: str, code: int = 0) -> dict:
    result = CliRunner().invoke(main, list(args))
    assert result.exit_code == code, result.output
    return json.loads(result.stdout)


def test_no_scanners_no_process(tmp_path, monkeypatch):
    """Acceptance: without configured scanners ``install`` behaves as in 0.1.0 — no external process."""
    def forbidden(*args, **kwargs):
        raise AssertionError("an external process was started")

    monkeypatch.setattr(subprocess, "run", forbidden)
    vault = _vault(tmp_path, None)
    args = ("install", "--vault", str(vault), "--src", str(_source(tmp_path)), "--into", "coding")
    preview = run(*args)["result"]
    assert set(preview) == {"imported", "adopted", "skipped", "manifest", "updates", "conflicts", "plan_hash",
                            "applied"}
    run(*args, "--apply", "--fail-on", "high")
    assert read_lock(vault)["coding/review"].scans == ()
    assert "scans" not in json.loads((vault / ".skill-manager/lock.json").read_text(encoding="utf-8"))[
        "skills"]["coding/review"]
    assert "scans" not in run("check", "--vault", str(vault))["result"][0]


def test_fake_scanner_error_finding(tmp_path):
    """Acceptance: a SARIF ``error`` shows in preview, blocks ``--apply --fail-on high``, else lands in the lock."""
    vault = _vault(tmp_path, _scanner_script(tmp_path, ONE_ERROR, exit_code=1))
    args = ("install", "--vault", str(vault), "--src", str(_source(tmp_path)), "--into", "coding")
    preview = run(*args)["result"]
    assert preview["findings"] == [{"skill": "coding/review", "scanner": "fake", "version": "2.3.0",
                                    "severity": "high", "rule": "PROMPT_INJECTION", "file": "SKILL.md",
                                    "message": "Hidden instruction."}]
    assert preview["scans"] == {"coding/review": [{"scanner": "fake", "version": "2.3.0", "verdict": "findings",
                                                   "max_severity": "high", "findings": 1}]}
    assert (tmp_path / "scanned.txt").read_text(encoding="utf-8").strip() == str(tmp_path / "up/review")
    blocked = run(*args, "--apply", "--fail-on", "high", code=5)
    assert blocked["error"]["code"] == "skills.scan_blocked" and not (vault / "coding/review").exists()
    assert run(*args, "--fail-on", "critical")["result"]["blocked"] == []
    done = run(*args, "--apply")["result"]
    assert done["applied"] is True and (vault / "coding/review/SKILL.md").is_file()
    assert read_lock(vault)["coding/review"].scans == ({"scanner": "fake", "version": "2.3.0",
                                                        "verdict": "findings", "max_severity": "high",
                                                        "findings": 1},)


def test_check_scans_incoming_updates(tmp_path):
    src = _source(tmp_path)
    vault = _vault(tmp_path, _scanner_script(tmp_path, _sarif([])))
    run("install", "--vault", str(vault), "--src", str(src), "--into", "coding", "--apply")
    rows = run("check", "--vault", str(vault))["result"]
    assert rows[0]["status"] == "up_to_date" and rows[0]["scans"] == [] and rows[0]["findings"] == []
    (src / "review/SKILL.md").write_text((src / "review/SKILL.md").read_text(encoding="utf-8") + "More.\n",
                                         encoding="utf-8")
    rows = run("check", "--vault", str(vault), "--skill", "review")["result"]
    assert rows[0]["status"] == "update_available"
    assert rows[0]["scans"] == [{"scanner": "fake", "version": "2.3.0", "verdict": "clean", "max_severity": None,
                                 "findings": 0}]
    update = run("install", "--vault", str(vault), "--src", str(src), "--into", "coding", "--update", "--apply")
    assert update["result"]["scans"]["coding/review"][0]["verdict"] == "clean"


def test_scanner_output_file_and_failures(tmp_path):
    folder = tmp_path / "skill"
    folder.mkdir()
    ok = run_scanner(Scanner("f", tuple(_scanner_script(tmp_path, ONE_ERROR, to_file=True))), folder)
    assert ok.verdict == "findings" and ok.max_severity == "high"
    (tmp_path / "sub").mkdir()
    bad = run_scanner(Scanner("f", tuple(_scanner_script(tmp_path / "sub", "not json", exit_code=2))), folder)
    assert bad.verdict == "failed" and bad.error.startswith("exit 2, no SARIF output")
    missing = run_scanner(Scanner("f", ("definitely-not-a-scanner-xyz", "{path}")), folder)
    assert missing.verdict == "failed" and "cannot start" in missing.error

    def slow(*args, **kwargs):
        raise subprocess.TimeoutExpired(args[0], 1)

    assert run_scanner(Scanner("f", ("x",), 1), folder, run=slow).error == "timed out after 1 s"

    def noisy(*args, **kwargs):
        return subprocess.CompletedProcess(args[0], 3, b"", b"boom")

    assert run_scanner(Scanner("f", ("x",)), folder, run=noisy).error == "exit 3, no SARIF output: boom"
    assert run_scanner(Scanner("f", ("x",)), folder,
                       run=lambda *a, **k: subprocess.CompletedProcess(a[0], 0, b"{}", b"")).verdict == "failed"


def test_install_reports_failed_scanner(tmp_path):
    vault = _vault(tmp_path, ["definitely-not-a-scanner-xyz", "{path}"])
    out = run("install", "--vault", str(vault), "--src", str(_source(tmp_path)), "--into", "coding", "--apply")
    assert out["diagnostics"][0]["code"] == "skills.scan_failed" and out["result"]["applied"] is True
    assert read_lock(vault)["coding/review"].scans[0]["verdict"] == "failed"


@pytest.mark.parametrize(("result", "severity"), [
    ({"properties": {"severity": "CRITICAL"}, "level": "note"}, "critical"),
    ({"properties": {"severity": "SAFE"}}, "info"),
    ({"properties": {"security-severity": "9.1"}}, "critical"),
    ({"properties": {"security-severity": 7.0}}, "high"),
    ({"properties": {"security-severity": "4"}}, "medium"),
    ({"properties": {"security-severity": 0.5}}, "low"),
    ({"properties": {"security-severity": 0}}, "info"),
    ({"properties": {"security-severity": "n/a"}, "level": "note"}, "low"),
    ({"properties": [], "level": "none"}, "info"),
    ({}, "medium"),
])
def test_severity_mapping(tmp_path, result, severity):
    parsed = parse_sarif(_sarif([result]), "s", tmp_path)
    assert parsed.findings[0].severity == severity


def test_sarif_shapes_and_paths(tmp_path):
    inside = tmp_path / "skill"
    inside.mkdir()
    uris = [{"locations": [{"physicalLocation": {"artifactLocation": {"uri": (inside / "a b.md").as_uri()}}}]},
            {"locations": [{"physicalLocation": {"artifactLocation": {"uri": "/elsewhere/x.md"}}}]},
            {"locations": [{"physicalLocation": {"artifactLocation": {"uri": 5}}}]},
            {"locations": []}, "junk", {"message": "plain"}]
    parsed = parse_sarif({"runs": [{"tool": {"driver": {}}, "results": uris}, "junk",
                                   {"tool": {"driver": {"version": "9"}}, "results": "x"}]}, "s", inside)
    assert [f.file for f in parsed.findings] == ["a b.md", "/elsewhere/x.md", "", "", ""]
    assert parsed.version == "9" and all(f.version == "9" for f in parsed.findings)
    assert parse_sarif([], "s", inside).verdict == "failed"
    assert parse_sarif(_sarif([]), "s", inside) == ScanResult("s", "2.3.0", "clean")
    assert at_least("high", "medium") and not at_least(None, "info") and not at_least("low", "high")


def test_profile_scanners():
    assert parse_profile({}).scanners == ()
    assert parse_profile({"scanners": [{"name": "c", "cmd": ["s", "{path}"]}]}).scanners == (
        Scanner("c", ("s", "{path}"), 300),)
    for bad in ({}, [{"name": "c"}], [{"name": "", "cmd": ["s"]}], [{"name": "c", "cmd": []}],
                [{"name": "c", "cmd": [1]}], [{"name": "c", "cmd": ["s"], "timeout": 0}],
                [{"name": "c", "cmd": ["s"], "timeout": True}], ["x"]):
        with pytest.raises(ValueError, match="scanners"):
            parse_scanners(bad)


def test_lock_scans_shape(tmp_path):
    lock = tmp_path / ".skill-manager/lock.json"
    lock.parent.mkdir()
    lock.write_text(json.dumps({"schema_version": 1, "skills": {"a": {"source": {}, "files": {}, "scans": ["x"]}}}),
                    encoding="utf-8")
    with pytest.raises(SkillError) as err:
        read_lock(tmp_path)
    assert err.value.code == "skills.lock_invalid"


def _skill(vault: Path, name: str, description: str, body: str) -> None:
    folder = vault / "kb" / name
    folder.mkdir(parents=True)
    text = f"---\nname: {name.lstrip('!')}\ndescription: {description}\n---\n{body}"
    (folder / "SKILL.md").write_text(text, encoding="utf-8")


def test_lint_rules(tmp_path):
    vault = tmp_path
    _skill(vault, "good", GOOD_DESC, "## Example\n\nDo it.\n")
    _skill(vault, "ru", "Ревью изменений в коде с проверкой стиля и тестов. Используй, когда просят посмотреть "
                        "дифф перед мержем.", "```\nexample\n```\n")
    _skill(vault, "short", "Reviews code.", "Text only.\n")
    _skill(vault, "long", GOOD_DESC, "## Example\n" + "line\n" * 600)
    _skill(vault, "!muted", "Nothing.", "x\n")
    skills, _ = scan_vault(vault)
    codes = {(d["path"].split("/")[1], d["code"]) for d in lint_skills(vault, skills)}
    assert codes == {("short", "skills.lint_when"), ("short", "skills.lint_description_short"),
                     ("short", "skills.lint_no_example"), ("long", "skills.lint_body_long")}
    assert all(d["severity"] == "warning" for d in validate_vault(vault, lint=True))
    assert not any(d["code"].startswith("skills.lint_") for d in validate_vault(vault))


def test_validate_lint_and_agnix_cli(tmp_path):
    vault = tmp_path
    _skill(vault, "short", "Reviews code.", "Text only.\n")
    (vault / "roles/r").mkdir(parents=True)
    (vault / "roles/r/ROLE.md").write_text("---\nname: r\ndescription: R.\n---\n", encoding="utf-8")
    out = run("validate", "--vault", str(vault), "--lint")
    assert out["ok"] is True and out["result"] == {"errors": 0, "warnings": 3}
    report = run("validate", "--vault", str(vault), "--lint", "--format", "agnix")
    assert set(report) == {"version", "files_checked", "diagnostics", "summary"}
    assert report["files_checked"] == 2 and report["summary"] == {"errors": 0, "warnings": 3, "info": 0}
    row = next(d for d in report["diagnostics"] if d["rule"] == "skills.lint_when")
    assert row == {"level": "warning", "rule": "skills.lint_when", "file": "kb/short/SKILL.md", "line": 1,
                   "column": 1, "message": row["message"], "suggestion": row["suggestion"], "category": "skills",
                   "applies_to_tool": "skill-manager"}
    shaped = to_agnix([{"code": "x.y", "severity": "info", "path": "p", "message": "m", "location": {"line": 7}}],
                      version="1", files_checked=1)
    assert shaped["diagnostics"][0]["level"] == "info" and shaped["diagnostics"][0]["line"] == 7
    assert "suggestion" not in shaped["diagnostics"][0] and shaped["summary"]["info"] == 1
