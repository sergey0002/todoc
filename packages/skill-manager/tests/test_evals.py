"""Task 18: evaluation layer — checks, export to external runners, report import with recommendations."""

import json
from pathlib import Path

import pytest
from click.testing import CliRunner

from skill_manager.cli import main
from skill_manager.errors import SkillError
from skill_manager.evals import (
    apply_export,
    apply_import,
    check_evals,
    load_evals,
    plan_export,
    plan_import,
    recommend,
    to_yaml,
)
from skill_manager.install import apply_install, plan_install
from skill_manager.lock import read_lock
from skill_manager.profile import Profile, parse_profile
from skill_manager.scan import scan_vault
from skill_manager.validate import validate_vault
from skill_manager.variants import apply_variant_add, plan_variant_add

GOOD_EVALS = {"skill_name": "csv", "evals": [
    {"id": 1, "prompt": "Top 3 months by revenue", "expected_output": "A bar chart.",
     "files": ["evals/files/sales.csv"], "expectations": ["Shows 3 bars"]},
    {"id": 2, "prompt": "Clean missing emails", "expected_output": "A cleaned CSV.", "assertions": ["Counts rows"]},
]}
TRIGGERS = {"should": ["analyse this csv", "chart my spreadsheet"], "should_not": ["convert json to yaml"],
            "near_miss": [{"query": "fetch the JIRA ticket as csv", "skill": "jira"}]}


def _skill(vault: Path, rel: str, name: str) -> Path:
    folder = vault / rel
    folder.mkdir(parents=True)
    text = f"---\nname: {name}\ndescription: {name}. Use when needed.\n---\nBody of {name}.\n"
    (folder / "SKILL.md").write_text(text, encoding="utf-8")
    return folder


def _vault(tmp_path: Path, evals=GOOD_EVALS, triggers=TRIGGERS) -> Path:
    vault = tmp_path / "vault"
    csv = _skill(vault, "data/csv", "csv")
    _skill(vault, "kb/jira", "jira")
    (csv / "evals/files").mkdir(parents=True)
    (csv / "evals/files/sales.csv").write_text("month,revenue\n", encoding="utf-8")
    if evals is not None:
        (csv / "evals/evals.json").write_text(json.dumps(evals), encoding="utf-8")
    if triggers is not None:
        (csv / "evals/triggers.json").write_text(json.dumps(triggers), encoding="utf-8")
    return vault


def _csv(vault: Path):
    skills, _ = scan_vault(vault)
    return next(s for s in skills if s.name == "csv")


def run(*args: str, code: int = 0) -> dict:
    result = CliRunner().invoke(main, list(args))
    assert result.exit_code == code, result.output
    return json.loads(result.stdout)


def test_valid_evals_give_no_diagnostics(tmp_path):
    vault = _vault(tmp_path)
    evals, diags = load_evals(vault, _csv(vault), known_skills=["csv", "jira"])
    assert diags == [] and validate_vault(vault) == []
    assert [c.id for c in evals.cases] == [1, 2] and evals.cases[1].expectations == ("Counts rows",)
    assert [(t.kind, t.should_trigger) for t in evals.triggers] == [
        ("should", True), ("should", True), ("should_not", False), ("near_miss", False)]
    assert evals.triggers[-1].neighbour == "jira"
    (vault / "data/csv/evals/triggers.json").write_text(json.dumps(
        [{"query": "q1", "should_trigger": True}, {"query": "q2", "should_trigger": False}]), encoding="utf-8")
    evals, diags = load_evals(vault, _csv(vault))
    assert diags == [] and [t.kind for t in evals.triggers] == ["should", "should_not"]
    skills, _ = scan_vault(vault)
    jira = next(s for s in skills if s.name == "jira")
    assert load_evals(vault, jira)[0].cases == ()


@pytest.mark.parametrize(("evals", "field", "code"), [
    ({"skill_name": "other", "evals": GOOD_EVALS["evals"]}, "skill_name", "skills.evals_skill_name"),
    ({"skill_name": "csv", "evals": []}, "evals", "skills.evals_invalid"),
    ({"skill_name": "csv", "evals": ["x"]}, "evals[0]", "skills.evals_invalid"),
    ({"skill_name": "csv", "evals": [{"id": "1", "prompt": "p", "expected_output": "e"}]}, "evals[0].id",
     "skills.evals_invalid"),
    ({"skill_name": "csv", "evals": [{"id": True, "prompt": "p", "expected_output": "e"}]}, "evals[0].id",
     "skills.evals_invalid"),
    ({"skill_name": "csv", "evals": [{"id": 1, "prompt": "p", "expected_output": "e"},
                                     {"id": 1, "prompt": "q", "expected_output": "e"}]}, "evals[1].id",
     "skills.evals_duplicate"),
    ({"skill_name": "csv", "evals": [{"id": 1, "prompt": " ", "expected_output": "e"}]}, "evals[0].prompt",
     "skills.evals_invalid"),
    ({"skill_name": "csv", "evals": [{"id": 1, "prompt": "p"}]}, "evals[0].expected_output",
     "skills.evals_invalid"),
    ({"skill_name": "csv", "evals": [{"id": 1, "prompt": "p", "expected_output": "e", "files": "a"}]},
     "evals[0].files", "skills.evals_invalid"),
    ({"skill_name": "csv", "evals": [{"id": 1, "prompt": "p", "expected_output": "e", "files": ["evals/no.csv"]}]},
     "evals[0].files[0]", "skills.evals_file_missing"),
    ({"skill_name": "csv", "evals": [{"id": 1, "prompt": "p", "expected_output": "e", "files": ["../x.csv"]}]},
     "evals[0].files[0]", "skills.evals_file_missing"),
    ({"skill_name": "csv", "evals": [{"id": 1, "prompt": "p", "expected_output": "e", "assertions": [1]}]},
     "evals[0].assertions", "skills.evals_invalid"),
    ({"skill_name": "csv", "evals": [{"id": 1, "prompt": "p", "expected_output": "e", "expectations": "x"}]},
     "evals[0].expectations", "skills.evals_invalid"),
    (["not", "an", "object"], "", "skills.evals_invalid"),
])
def test_broken_evals_point_at_path_and_field(tmp_path, evals, field, code):
    """Acceptance: a broken evals.json gives a diagnostic with the path and the field."""
    vault = _vault(tmp_path, evals=evals, triggers=None)
    diags = check_evals(vault, scan_vault(vault)[0])
    assert any(d["code"] == code and d["path"] == "data/csv/evals/evals.json"
               and d["location"].get("field", "") == field for d in diags), diags
    assert any(d["code"] == code for d in validate_vault(vault))


@pytest.mark.parametrize(("triggers", "field", "code", "severity"), [
    ({"should": "x"}, "should", "skills.evals_invalid", "error"),
    ({"should_not": [""]}, "should_not", "skills.evals_invalid", "error"),
    ({"near_miss": [{"query": "q"}]}, "near_miss[0]", "skills.evals_invalid", "error"),
    ({"near_miss": "q"}, "near_miss", "skills.evals_invalid", "error"),
    ({"near_miss": [{"query": "q", "skill": "ghost"}]}, "near_miss[0].skill", "skills.evals_neighbour", "warning"),
    ({"near_miss": [{"query": "q", "skill": "csv"}]}, "near_miss[0].skill", "skills.evals_neighbour", "warning"),
    ({"should": ["a"], "should_not": ["a"]}, "", "skills.evals_duplicate", "error"),
    ([{"query": "q"}], "[0]", "skills.evals_invalid", "error"),
    ("text", "", "skills.evals_invalid", "error"),
])
def test_broken_triggers(tmp_path, triggers, field, code, severity):
    vault = _vault(tmp_path, evals=None, triggers=triggers)
    diags = check_evals(vault, scan_vault(vault)[0])
    assert [(d["code"], d["location"].get("field", ""), d["severity"]) for d in diags] == [(code, field, severity)]


def test_unreadable_json(tmp_path):
    vault = _vault(tmp_path)
    (vault / "data/csv/evals/evals.json").write_text("{", encoding="utf-8")
    (vault / "data/csv/evals/triggers.json").write_bytes(b"\xff")
    diags = check_evals(vault, scan_vault(vault)[0])
    assert [d["path"] for d in diags] == ["data/csv/evals/evals.json", "data/csv/evals/triggers.json"]
    assert {d["code"] for d in diags} == {"skills.evals_invalid"}


def test_evals_are_locked_but_not_mounted(tmp_path):
    src = _vault(tmp_path)
    vault = tmp_path / "other"
    apply_install(plan_install(src / "data", vault / "data", vault_root=vault))
    assert "evals/evals.json" in read_lock(vault)["data/csv"].files


def test_yaml_emitter():
    assert to_yaml({"a": [], "b": {}, "c": [{"x": 1, "y": [True, None]}, "s"], "d": {"e": "q\""}}) == (
        'a: []\nb: {}\nc:\n  - x: 1\n    y:\n      - true\n      - null\n  - "s"\nd:\n  e: "q\\""')


def test_promptfoo_export_one_test_per_phrase(tmp_path):
    """Acceptance: promptfoo export gives one test per trigger phrase with skill-used / not-skill-used."""
    vault = _vault(tmp_path)
    csv = _csv(vault)
    apply_variant_add(plan_variant_add(vault, csv, "b"))
    out = tmp_path / "ws"
    plan = plan_export(vault, csv, fmt="promptfoo", out=out, labels=["main", "b", "main"], known_skills=["jira"])
    assert plan.labels == ("main", "b") and not out.exists()
    apply_export(plan)
    config = (out / "promptfooconfig.yaml").read_text(encoding="utf-8")
    tests = config.split("\ntests:\n", 1)[1]
    phrases = [*TRIGGERS["should"], *TRIGGERS["should_not"], TRIGGERS["near_miss"][0]["query"]]
    for phrase in phrases:
        assert tests.count(f'request: "{phrase}"') == 1
    assert tests.count('type: "skill-used"') == 2 + 2  # two should phrases + one per quality eval
    assert tests.count('type: "not-skill-used"') == 2
    assert 'label: "csv@b"' in config and 'working_dir: "./variants/b"' in config
    assert tests.count('type: "llm-rubric"') == 2
    assert (out / "variants/b/.claude/skills/csv/SKILL.md").is_file()
    assert not (out / "variants/b/.claude/skills/csv/evals").exists()
    assert (out / "variants/main/evals/files/sales.csv").is_file()
    queries = json.loads((out / "evals/eval_queries.json").read_text(encoding="utf-8"))
    assert [q["should_trigger"] for q in queries] == [True, True, False, False]
    assert json.loads((out / "manifest.json").read_text(encoding="utf-8"))["variants"] == ["main", "b"]
    with pytest.raises(SkillError) as err:
        apply_export(plan)
    assert err.value.code == "skills.path_exists"


def test_other_formats_and_export_errors(tmp_path):
    vault = _vault(tmp_path)
    csv = _csv(vault)
    plan = plan_export(vault, csv, fmt="skillgrade", out=tmp_path / "sg", known_skills=["csv", "jira"])
    assert [d["code"] for d in plan.diagnostics] == ["skills.evals_format_gap"]
    apply_export(plan)
    yaml = (tmp_path / "sg/variants/main/eval.yaml").read_text(encoding="utf-8")
    assert 'skill: "csv"' in yaml and 'src: "evals/files/sales.csv"' in yaml and 'type: "llm_rubric"' in yaml
    assert (tmp_path / "sg/variants/main/evals/files/sales.csv").is_file()
    plan = plan_export(vault, csv, fmt="agentskills", out=tmp_path / "as", labels=[], known_skills=["jira"])
    assert plan.diagnostics == () and "variants/main/csv/SKILL.md" in plan.manifest
    assert "evals/evals.json" in plan.manifest and "promptfooconfig.yaml" not in plan.manifest
    (tmp_path / "file").write_text("x", encoding="utf-8")
    for kwargs, code in (({"fmt": "nope", "out": tmp_path / "x"}, "usage.error"),
                         ({"fmt": "agentskills", "out": tmp_path / "file"}, "skills.path_exists"),
                         ({"fmt": "agentskills", "out": tmp_path / "x", "labels": ["zz"]},
                          "skills.variant_not_found")):
        with pytest.raises(SkillError) as err:
            plan_export(vault, csv, known_skills=["jira"], **kwargs)
        assert err.value.code == code
    no_triggers = _vault(tmp_path / "t", triggers=None)
    plan = plan_export(no_triggers, _csv(no_triggers), fmt="skillgrade", out=tmp_path / "t/ws")
    assert plan.diagnostics == () and "evals/eval_queries.json" not in plan.manifest
    empty = _vault(tmp_path / "e", evals=None, triggers=None)
    with pytest.raises(SkillError) as err:
        plan_export(empty, _csv(empty), fmt="agentskills", out=tmp_path / "e/ws")
    assert err.value.code == "skills.evals_missing"
    (empty / "data/csv/evals/evals.json").write_text("[]", encoding="utf-8")
    with pytest.raises(SkillError) as err:
        plan_export(empty, _csv(empty), fmt="agentskills", out=tmp_path / "e/ws")
    assert err.value.code == "skills.evals_invalid"


def test_export_write_failure_cleans_up(tmp_path, monkeypatch):
    vault = _vault(tmp_path)
    plan = plan_export(vault, _csv(vault), fmt="agentskills", out=tmp_path / "ws")

    def boom(self, data):
        raise OSError("disk full")

    monkeypatch.setattr(Path, "write_bytes", boom)
    with pytest.raises(SkillError) as err:
        apply_export(plan)
    assert err.value.code == "file.write_failed" and not (tmp_path / "ws").exists()


def _benchmark(path: Path, with_skill: float, without: float | None = 0.3, name: str = "csv") -> Path:
    summary = {"with_skill": {"pass_rate": {"mean": with_skill, "stddev": 0.05}}}
    if without is not None:
        summary["without_skill"] = {"pass_rate": {"mean": without}}
    path.write_text(json.dumps({"metadata": {"skill_name": name}, "runs": [], "run_summary": summary}),
                    encoding="utf-8")
    return path


def test_recommend_thresholds():
    profile = parse_profile({"evals": {"keep": 0.8, "rework": 0.4}})
    result = recommend("csv", {"main": 0.5, "b": 0.85, "c": 0.1}, active="main", profile=profile)
    assert [(v["label"], v["action"]) for v in result["verdicts"]] == [("b", "keep"), ("main", "rework"),
                                                                       ("c", "remove")]
    assert result["suggest"] == "variant activate csv@b"
    assert recommend("csv", {"b": 0.9}, active="b", profile=Profile())["suggest"] is None
    assert recommend("csv", {"b": 0.6}, active="main", profile=Profile())["suggest"] is None
    for bad in ({"keep": 0.5, "rework": 0.7}, {"keep": True, "rework": 0}, [], {"keep": 2, "rework": 0}):
        with pytest.raises(ValueError, match="evals must be"):
            parse_profile({"evals": bad})


def test_export_then_import_benchmark_recommends(tmp_path):
    """Acceptance: export → import of a skill-creator benchmark.json → a threshold recommendation."""
    vault = _vault(tmp_path)
    csv = _csv(vault)
    apply_variant_add(plan_variant_add(vault, csv, "b"))
    v = ("--vault", str(vault))
    out = tmp_path / "ws"
    preview = run("eval", "export", *v, "--skill", "csv", "--format", "agentskills", "--variants", "main,b",
                  "--out", str(out))
    assert preview["result"]["applied"] is False and not out.exists()
    run("eval", "export", *v, "--skill", "csv", "--format", "agentskills", "--variants", "main,b", "--out", str(out),
        "--apply", "--if-hash", preview["result"]["plan_hash"])
    assert (out / "variants/b/csv/SKILL.md").is_file()
    report = _benchmark(out / "benchmark.json", 0.85)
    shown = run("eval", "import", *v, "--skill", "csv", "--report", str(report), "--variant", "b")["result"]
    assert shown["format"] == "benchmark" and shown["scores"] == {"b": 0.85} and shown["baseline"] == 0.3
    assert shown["recommendation"]["verdicts"] == [{"label": "b", "score": 0.85, "action": "keep"}]
    assert shown["recommendation"]["suggest"] == "variant activate csv@b"
    assert shown["recommendation"]["delta"] == 0.55 and shown["applied"] is False
    done = run("eval", "import", *v, "--skill", "csv", "--report", str(report), "--variant", "b", "--apply")
    stored = vault / done["result"]["path"]
    assert stored.parent == vault / ".skill-manager/evals/csv"
    assert json.loads(stored.read_text(encoding="utf-8"))["raw"]["run_summary"]["with_skill"]["pass_rate"]["mean"] \
        == 0.85
    run("eval", "import", *v, "--skill", "csv", "--report", str(report), "--variant", "b", "--apply")
    assert len(list(stored.parent.iterdir())) == 1
    weak = run("eval", "import", *v, "--skill", "csv", "--report", str(_benchmark(tmp_path / "w.json", 0.4, None)))
    assert weak["result"]["recommendation"]["verdicts"][0] == {"label": "main", "score": 0.4, "action": "remove"}
    assert "delta" not in weak["result"]["recommendation"]
    shown = run("eval", "show", *v, "--skill", "csv")["result"]
    assert len(shown["cases"]) == 2 and shown["triggers"][-1] == {"query": TRIGGERS["near_miss"][0]["query"],
                                                                 "kind": "near_miss", "skill": "jira"}


def test_import_promptfoo_and_skillgrade(tmp_path):
    vault = _vault(tmp_path)
    profile = parse_profile({"variants": {"csv": "b"}})
    results = {"results": {"results": [
        {"provider": {"id": "anthropic:claude-agent-sdk", "label": "csv@main"}, "success": True},
        {"provider": {"id": "anthropic:claude-agent-sdk", "label": "csv@main"}, "success": False},
        {"provider": {"id": "anthropic:claude-agent-sdk", "label": "csv@b"}, "success": True},
        {"provider": {"id": "other"}, "success": True},
        {"provider": "plain", "success": False}]}}
    report = tmp_path / "promptfoo.json"
    report.write_text(json.dumps(results), encoding="utf-8")
    plan = plan_import(vault, "csv", report, profile=profile, today="2026-12-01")
    assert plan.format == "promptfoo" and plan.scores == {"main": 0.5, "b": 1.0, "other": 1.0, "plain": 0.0}
    assert plan.rel.startswith(".skill-manager/evals/csv/2026-12-01-promptfoo-")
    assert plan.recommendation["active"] == "b" and plan.recommendation["suggest"] is None
    apply_import(plan)
    assert plan.path.read_bytes() == plan.content
    grade = tmp_path / "grade.json"
    grade.write_text(json.dumps([{"task": "eval-1", "pass_rate": 0.6, "trials": []},
                                 {"task": "eval-2", "pass_rate": 1.0, "trials": []}]), encoding="utf-8")
    plan = plan_import(vault, "csv", grade, profile=Profile(), variant="b")
    assert plan.format == "skillgrade" and plan.scores == {"b": 0.8}
    assert plan.recommendation["suggest"] == "variant activate csv@b"
    grade.write_text(json.dumps({"task": "eval-1", "pass_rate": 0.2, "trials": []}), encoding="utf-8")
    assert plan_import(vault, "csv", grade, profile=Profile()).scores == {"main": 0.2}


@pytest.mark.parametrize(("payload", "code"), [
    ({"run_summary": {"with_skill": {}}}, "skills.evals_report_unknown"),
    ({"run_summary": {"with_skill": {"pass_rate": {"mean": 3}}}}, "skills.evals_report_unknown"),
    ({"metadata": {"skill_name": "jira"}, "run_summary": {}}, "skills.evals_report_mismatch"),
    ({"results": {"results": []}}, "skills.evals_report_unknown"),
    ({"results": {"results": [{"provider": {"id": "x"}}]}}, "skills.evals_report_unknown"),
    ({"results": {"results": ["x"]}}, "skills.evals_report_unknown"),
    ([{"pass_rate": "high"}], "skills.evals_report_unknown"),
    ([], "skills.evals_report_unknown"),
    ({"something": 1}, "skills.evals_report_unknown"),
])
def test_import_errors(tmp_path, payload, code):
    vault = _vault(tmp_path)
    report = tmp_path / "r.json"
    report.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(SkillError) as err:
        plan_import(vault, "csv", report, profile=Profile())
    assert err.value.code == code


def test_import_unreadable_and_cli_errors(tmp_path):
    vault = _vault(tmp_path)
    with pytest.raises(SkillError) as err:
        plan_import(vault, "csv", tmp_path / "missing.json", profile=Profile())
    assert err.value.code == "file.not_found"
    bad = tmp_path / "bad.json"
    bad.write_text("{", encoding="utf-8")
    with pytest.raises(SkillError) as err:
        plan_import(vault, "csv", bad, profile=Profile())
    assert err.value.code == "skills.evals_report_unknown"
    v = ("--vault", str(vault))
    assert run("eval", "import", *v, "--skill", "csv", "--report", str(bad), "--variant", "B",
               code=2)["error"]["code"] == "skills.variant_label"
    assert run("eval", "export", *v, "--skill", "csv", "--format", "promptfoo", "--variants", "B",
               "--out", str(tmp_path / "o"), code=2)["error"]["code"] == "skills.variant_label"
    report = _benchmark(tmp_path / "b.json", 0.9)
    assert run("eval", "import", *v, "--skill", "csv", "--report", str(report), "--variant", "main")[
        "result"]["scores"] == {"main": 0.9}
    (vault / "data/csv/evals/evals.json").write_text("[]", encoding="utf-8")
    shown = run("eval", "show", *v, "--skill", "csv")
    assert shown["ok"] is False and shown["diagnostics"][0]["code"] == "skills.evals_invalid"
