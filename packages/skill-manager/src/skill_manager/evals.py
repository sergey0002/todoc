"""Evaluation layer without an agent runner: check test sets, export them to external runners, import reports.

Files of a skill (never mounted into harnesses, recorded in the lock like any other file):

- ``evals/evals.json`` — quality tests in the Agent Skills / skill-creator format:
  ``{"skill_name", "evals": [{"id", "prompt", "expected_output", "files"?, "expectations"? | "assertions"?}]}``.
- ``evals/triggers.json`` — trigger sets: ``{"should": [...], "should_not": [...],
  "near_miss": [{"query", "skill"}]}`` (a near miss belongs to a neighbouring skill) or the
  skill-creator list ``[{"query", "should_trigger"}]``.

``plan_export`` writes a runner workspace (``agentskills`` — skill-creator layout, ``skillgrade`` —
one ``eval.yaml`` per variant, ``promptfoo`` — one provider per variant and one test per trigger
phrase). ``plan_import`` reads a skill-creator ``benchmark.json``, a promptfoo results file or
skillgrade reports into ``.skill-manager/evals/<skill>/`` and recommends what to do with each
variant by the profile thresholds; the decision stays with a human.
"""

from __future__ import annotations

import json
import shutil
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any, Literal, cast

from skill_manager.errors import SkillError
from skill_manager.fsio import atomic_write
from skill_manager.hashing import canonical_hash
from skill_manager.install import _source_files
from skill_manager.model import Diagnostic, FrontMatterParser, SkillInfo
from skill_manager.paths import within
from skill_manager.profile import Profile
from skill_manager.scan import SERVICE_DIR
from skill_manager.variants import MAIN, variant_info

EVALS_FILE = "evals/evals.json"
TRIGGERS_FILE = "evals/triggers.json"
REPORTS_DIR = f"{SERVICE_DIR}/evals"
FORMATS = ("agentskills", "skillgrade", "promptfoo")
Format = Literal["agentskills", "skillgrade", "promptfoo"]
TriggerKind = Literal["should", "should_not", "near_miss"]


@dataclass(frozen=True)
class EvalCase:
    id: int
    prompt: str
    expected_output: str
    files: tuple[str, ...] = ()
    expectations: tuple[str, ...] = ()


@dataclass(frozen=True)
class TriggerCase:
    query: str
    should_trigger: bool
    kind: TriggerKind
    neighbour: str | None = None


@dataclass(frozen=True)
class EvalSet:
    skill: str
    cases: tuple[EvalCase, ...] = ()
    triggers: tuple[TriggerCase, ...] = ()


def _diag(path: str, field: str, code: str, message: str, severity: str = "error") -> Diagnostic:
    return {"code": code, "severity": severity, "path": path, "message": f"{field}: {message}" if field else message,
            "location": {"field": field} if field else {}, "evidence": "", "suggested_fixes": []}


def _read_json(folder: Path, rel: str, where: str, diags: list[Diagnostic]) -> Any:
    try:
        return json.loads((folder / rel).read_bytes().decode("utf-8"))
    except (UnicodeError, ValueError) as exc:
        diags.append(_diag(where, "", "skills.evals_invalid", f"Not readable JSON: {exc}"))
        return None


def _strings(raw: Any) -> bool:
    return isinstance(raw, list) and all(isinstance(item, str) and item.strip() for item in raw)


def _case(raw: Any, field: str, where: str, folder: Path, seen: set[int], diags: list[Diagnostic]
          ) -> EvalCase | None:
    def bad(name: str, message: str, code: str = "skills.evals_invalid") -> None:
        diags.append(_diag(where, f"{field}.{name}" if name else field, code, message))

    if not isinstance(raw, dict):
        bad("", "must be an object")
        return None
    before = len(diags)
    case_id, prompt, expected = raw.get("id"), raw.get("prompt"), raw.get("expected_output")
    if not isinstance(case_id, int) or isinstance(case_id, bool):
        bad("id", "must be an integer")
    elif case_id in seen:
        bad("id", f"duplicate id {case_id}", "skills.evals_duplicate")
    else:
        seen.add(case_id)
    if not isinstance(prompt, str) or not prompt.strip():
        bad("prompt", "must be a non-empty string")
    if not isinstance(expected, str) or not expected.strip():
        bad("expected_output", "must be a non-empty string")
    files = raw.get("files", [])
    if not _strings(files):
        bad("files", "must be a list of paths relative to the skill folder")
        files = []
    for index, rel in enumerate(files):
        target = folder / rel
        if not within(folder, target) or not target.is_file():
            bad(f"files[{index}]", f"no file {rel!r} inside the skill folder", "skills.evals_file_missing")
    key = "assertions" if "assertions" in raw else "expectations"
    expectations = raw.get(key, [])
    if not _strings(expectations):
        bad(key, "must be a list of non-empty strings")
    if len(diags) > before:
        return None
    return EvalCase(cast(int, case_id), str(prompt), str(expected), tuple(files), tuple(expectations))


def _cases(data: Any, skill: SkillInfo, where: str, folder: Path, diags: list[Diagnostic]) -> tuple[EvalCase, ...]:
    if not isinstance(data, dict):
        diags.append(_diag(where, "", "skills.evals_invalid", "must be an object with skill_name and evals"))
        return ()
    name = data.get("skill_name")
    if name != skill.name:
        diags.append(_diag(where, "skill_name", "skills.evals_skill_name",
                           f"must equal the skill name {skill.name!r}, got {name!r}"))
    raw_cases = data.get("evals")
    if not isinstance(raw_cases, list) or not raw_cases:
        diags.append(_diag(where, "evals", "skills.evals_invalid", "must be a non-empty list"))
        return ()
    seen: set[int] = set()
    found = [_case(raw, f"evals[{i}]", where, folder, seen, diags) for i, raw in enumerate(raw_cases)]
    return tuple(case for case in found if case is not None)


def _triggers(data: Any, where: str, known: set[str], skill: str, diags: list[Diagnostic]
              ) -> tuple[TriggerCase, ...]:
    found: list[TriggerCase] = []
    if isinstance(data, list):  # skill-creator / agentskills eval queries
        for index, raw in enumerate(data):
            if not isinstance(raw, dict) or not isinstance(raw.get("query"), str) or not raw["query"].strip() \
                    or not isinstance(raw.get("should_trigger"), bool):
                diags.append(_diag(where, f"[{index}]", "skills.evals_invalid",
                                   "must be {\"query\": text, \"should_trigger\": true|false}"))
                continue
            found.append(TriggerCase(raw["query"], raw["should_trigger"],
                                     "should" if raw["should_trigger"] else "should_not"))
    elif isinstance(data, dict):
        for kind in ("should", "should_not"):
            phrases = data.get(kind, [])
            if not _strings(phrases):
                diags.append(_diag(where, kind, "skills.evals_invalid", "must be a list of non-empty strings"))
                continue
            found += [TriggerCase(phrase, kind == "should", kind) for phrase in phrases]
        misses = data.get("near_miss", [])
        for index, raw in enumerate(misses if isinstance(misses, list) else [None]):
            field = f"near_miss[{index}]" if isinstance(misses, list) else "near_miss"
            if not isinstance(raw, dict) or not isinstance(raw.get("query"), str) or not raw["query"].strip() \
                    or not isinstance(raw.get("skill"), str) or not raw["skill"]:
                diags.append(_diag(where, field, "skills.evals_invalid",
                                   "must be {\"query\": text, \"skill\": neighbouring skill}"))
                continue
            if raw["skill"] == skill or raw["skill"] not in known:
                diags.append(_diag(where, f"{field}.skill", "skills.evals_neighbour",
                                   f"{raw['skill']!r} is not another skill of the vault", "warning"))
            found.append(TriggerCase(raw["query"], False, "near_miss", raw["skill"]))
    else:
        diags.append(_diag(where, "", "skills.evals_invalid",
                           "must be an object with should / should_not / near_miss or a list of queries"))
    seen: set[str] = set()
    for case in found:
        if case.query in seen:
            diags.append(_diag(where, "", "skills.evals_duplicate", f"duplicate query {case.query!r}"))
        seen.add(case.query)
    return tuple(found)


def load_evals(vault_root: Path, skill: SkillInfo, *, known_skills: Sequence[str] = ()
               ) -> tuple[EvalSet, list[Diagnostic]]:
    """Test and trigger sets of ``skill`` (vault-relative paths in diagnostics); missing files are empty."""
    folder = vault_root / skill.path
    diags: list[Diagnostic] = []
    cases: tuple[EvalCase, ...] = ()
    triggers: tuple[TriggerCase, ...] = ()
    if (folder / EVALS_FILE).is_file():
        where = f"{skill.path}/{EVALS_FILE}"
        data = _read_json(folder, EVALS_FILE, where, diags)
        if data is not None:
            cases = _cases(data, skill, where, folder, diags)
    if (folder / TRIGGERS_FILE).is_file():
        where = f"{skill.path}/{TRIGGERS_FILE}"
        data = _read_json(folder, TRIGGERS_FILE, where, diags)
        if data is not None:
            triggers = _triggers(data, where, set(known_skills), skill.name, diags)
    return EvalSet(skill.name, cases, triggers), diags


def check_evals(vault_root: Path, skills: Sequence[SkillInfo]) -> list[Diagnostic]:
    """Diagnostics of every ``evals/`` set in the vault (``validate``)."""
    known = [skill.name for skill in skills]
    return [d for skill in skills for d in load_evals(vault_root, skill, known_skills=known)[1]]


# --- export ---------------------------------------------------------------------------------------


def _scalar(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False)  # a JSON scalar is a valid YAML flow scalar


def to_yaml(value: Any, indent: int = 0) -> str:
    """Block YAML of JSON-like data (strings are JSON-quoted), enough for runner configs."""
    pad = " " * indent
    if isinstance(value, dict):
        lines = []
        for key, item in value.items():
            if isinstance(item, (dict, list)) and item:
                lines.append(f"{pad}{key}:\n{to_yaml(item, indent + 2)}")
            else:
                lines.append(f"{pad}{key}: {_scalar(item)}")
        return "\n".join(lines)
    lines = []
    for item in value:
        if isinstance(item, dict) and item:
            first, *rest = to_yaml(item, indent + 2).split("\n")
            lines.append(f"{pad}- {first.lstrip()}" + "".join(f"\n{line}" for line in rest))
        else:
            lines.append(f"{pad}- {_scalar(item)}")
    return "\n".join(lines)


@dataclass(frozen=True)
class ExportPlan:
    out: Path
    format: Format
    skill: str
    labels: tuple[str, ...]
    files: dict[str, bytes]
    diagnostics: tuple[Diagnostic, ...]
    plan_hash: str

    @property
    def manifest(self) -> list[str]:
        return sorted(self.files)


def _variant_files(vault_root: Path, skill: SkillInfo, label: str,
                   parse_front_matter: FrontMatterParser | None) -> dict[str, bytes]:
    folder = vault_root / (skill.path if label == MAIN
                           else variant_info(vault_root, skill, label, parse_front_matter=parse_front_matter).path)
    return {rel: path.read_bytes() for rel, path in _source_files(folder).items() if rel.split("/", 1)[0] != "evals"}


def _queries(evals: EvalSet) -> list[dict[str, Any]]:
    return [{"query": t.query, "should_trigger": t.should_trigger} for t in evals.triggers]


def _rubric(case: EvalCase) -> str:
    return "\n".join([case.expected_output, *(f"- {item}" for item in case.expectations)])


def _promptfoo(evals: EvalSet, labels: Sequence[str]) -> str:
    providers = [{"id": "anthropic:claude-agent-sdk", "label": f"{evals.skill}@{label}",
                  "config": {"working_dir": f"./variants/{label}", "setting_sources": ["project"]}}
                 for label in labels]
    tests: list[dict[str, Any]] = []
    for trigger in evals.triggers:
        note = f" (belongs to {trigger.neighbour})" if trigger.neighbour else ""
        tests.append({"description": f"trigger/{trigger.kind}: {trigger.query}{note}",
                      "vars": {"request": trigger.query},
                      "assert": [{"type": "skill-used" if trigger.should_trigger else "not-skill-used",
                                  "value": evals.skill}]})
    for case in evals.cases:
        tests.append({"description": f"eval/{case.id}", "vars": {"request": case.prompt},
                      "assert": [{"type": "skill-used", "value": evals.skill},
                                 {"type": "llm-rubric", "value": _rubric(case)}]})
    config = {"description": f"skill-manager export of {evals.skill}", "prompts": ["{{request}}"],
              "providers": providers, "tests": tests}
    return "# Generated by skill-manager eval export; re-export instead of editing.\n" + to_yaml(config) + "\n"


def _skillgrade(evals: EvalSet) -> str:
    tasks = [{"name": f"eval-{case.id}", "instruction": case.prompt,
              **({"workspace": [{"src": rel, "dest": Path(rel).name} for rel in case.files]}
                 if case.files else {}),
              "graders": [{"type": "llm_rubric", "rubric": _rubric(case)}]} for case in evals.cases]
    config = {"version": "1", "skill": evals.skill, "tasks": tasks}
    return "# Generated by skill-manager eval export; re-export instead of editing.\n" + to_yaml(config) + "\n"


def _check_out(out: Path) -> None:
    if out.exists() and (not out.is_dir() or any(out.iterdir())):
        raise SkillError(f"Export folder exists and is not empty: {out}", "skills.path_exists", "conflict")


def plan_export(vault_root: Path, skill: SkillInfo, *, fmt: Format, out: Path, labels: Sequence[str] = (MAIN,),
                known_skills: Sequence[str] = (), parse_front_matter: FrontMatterParser | None = None
                ) -> ExportPlan:
    """Runner workspace for ``skill`` and its ``labels`` (``main`` — the vault folder); nothing is written."""
    if fmt not in FORMATS:
        raise SkillError(f"Unknown export format {fmt!r}; known: {', '.join(FORMATS)}", "usage.error", "usage")
    labels = tuple(dict.fromkeys(labels)) or (MAIN,)
    evals, diags = load_evals(vault_root, skill, known_skills=known_skills)
    if any(d["severity"] == "error" for d in diags):
        raise SkillError(f"The evals of {skill.name!r} are invalid; run validate.", "skills.evals_invalid",
                         "validation")
    if not evals.cases and not evals.triggers:
        raise SkillError(f"Skill {skill.name!r} has no {EVALS_FILE} or {TRIGGERS_FILE}.", "skills.evals_missing")
    _check_out(out)
    folder = vault_root / skill.path
    eval_files = {f"evals/{rel}": path.read_bytes() for rel, path in _source_files(folder / "evals").items()}
    files: dict[str, bytes] = {}
    for label in labels:
        skill_files = _variant_files(vault_root, skill, label, parse_front_matter)
        base = f"variants/{label}/" + (f".claude/skills/{skill.name}" if fmt == "promptfoo" else skill.name)
        files.update({f"{base}/{rel}": data for rel, data in skill_files.items()})
        # input files sit next to the runner config of the variant (promptfoo: the agent working directory)
        if fmt != "agentskills":
            files.update({f"variants/{label}/{rel}": eval_files[rel] for case in evals.cases for rel in case.files})
        if fmt == "skillgrade":
            files[f"variants/{label}/eval.yaml"] = _skillgrade(evals).encode("utf-8")
    files.update(eval_files)
    if evals.triggers:
        files["evals/eval_queries.json"] = (json.dumps(_queries(evals), ensure_ascii=False, indent=2) + "\n").encode()
    if fmt == "promptfoo":
        files["promptfooconfig.yaml"] = _promptfoo(evals, labels).encode("utf-8")
    if fmt == "skillgrade" and evals.triggers:
        diags.append(_diag(f"{skill.path}/{TRIGGERS_FILE}", "", "skills.evals_format_gap",
                           "skillgrade has no trigger assertions; the trigger set is exported as "
                           "evals/eval_queries.json only", "warning"))
    manifest = {"skill": skill.name, "format": fmt, "variants": list(labels), "generated_by": "skill-manager",
                "cases": len(evals.cases), "triggers": len(evals.triggers)}
    files["manifest.json"] = (json.dumps(manifest, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    plan_hash = canonical_hash({"out": str(out), "files": {rel: canonical_hash(data.hex())
                                                          for rel, data in sorted(files.items())}})
    return ExportPlan(out, fmt, skill.name, labels, files, tuple(diags), plan_hash)


def apply_export(plan: ExportPlan) -> None:
    _check_out(plan.out)
    plan.out.mkdir(parents=True, exist_ok=True)
    try:
        for rel, data in sorted(plan.files.items()):
            target = plan.out / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
    except OSError as exc:
        shutil.rmtree(plan.out, ignore_errors=True)
        raise SkillError(f"Cannot write the export: {exc}", "file.write_failed") from exc


# --- import ---------------------------------------------------------------------------------------


def _unknown(report: Path, why: str) -> SkillError:
    return SkillError(f"Unknown eval report {report.name}: {why}. Expected a skill-creator benchmark.json, a "
                      f"promptfoo results file or skillgrade reports.", "skills.evals_report_unknown", "validation")


def _rate(value: Any) -> float | None:
    if isinstance(value, (int, float)) and not isinstance(value, bool) and 0 <= value <= 1:
        return float(value)
    return None


def _mean(summary: Any, configuration: str) -> float | None:
    """``run_summary.<configuration>.pass_rate.mean`` of a benchmark when it is a rate."""
    node: Any = summary
    for key in (configuration, "pass_rate", "mean"):
        node = node.get(key) if isinstance(node, dict) else None
    return _rate(node)


def _benchmark(data: dict[str, Any], skill: str, label: str, report: Path) -> tuple[dict[str, float], float | None]:
    name = data.get("metadata", {}).get("skill_name") if isinstance(data.get("metadata"), dict) else None
    if name is not None and name != skill:
        raise SkillError(f"The report is for skill {name!r}, not {skill!r}.", "skills.evals_report_mismatch",
                         "conflict")
    with_skill = _mean(data["run_summary"], "with_skill")
    if with_skill is None:
        raise _unknown(report, "run_summary.with_skill.pass_rate.mean must be a number in 0..1")
    return {label: with_skill}, _mean(data["run_summary"], "without_skill")


def _promptfoo_scores(data: dict[str, Any], skill: str, report: Path) -> dict[str, float]:
    totals: dict[str, list[int]] = {}
    for row in data["results"]["results"]:
        provider = row.get("provider") if isinstance(row, dict) else None
        name = (provider.get("label") or provider.get("id")) if isinstance(provider, dict) else provider
        if not isinstance(name, str) or not isinstance(row.get("success"), bool):
            raise _unknown(report, "every result needs provider and success")
        prefix, sep, label = name.partition("@")
        key = label if sep and prefix == skill else name
        counts = totals.setdefault(key, [0, 0])
        counts[0] += row["success"]
        counts[1] += 1
    if not totals:
        raise _unknown(report, "results.results is empty")
    return {key: passed / total for key, (passed, total) in totals.items()}


def _skillgrade_scores(data: Any, label: str, report: Path) -> dict[str, float]:
    rows = data if isinstance(data, list) else [data]
    rates = [_rate(row.get("pass_rate")) if isinstance(row, dict) else None for row in rows]
    if not rows or any(rate is None for rate in rates):
        raise _unknown(report, "every skillgrade report needs pass_rate in 0..1")
    return {label: sum(rate for rate in rates if rate is not None) / len(rates)}


def recommend(skill: str, scores: Mapping[str, float], *, active: str, profile: Profile) -> dict[str, Any]:
    """Verdict per label by the profile thresholds plus a suggested ``variant activate``; never applied."""
    def action(score: float) -> str:
        return "keep" if score >= profile.eval_keep else "rework" if score >= profile.eval_rework else "remove"

    verdicts = [{"label": label, "score": round(score, 4), "action": action(score)}
                for label, score in sorted(scores.items(), key=lambda item: (-item[1], item[0]))]
    best = verdicts[0]
    suggest = f"variant activate {skill}@{best['label']}" \
        if best["label"] != active and best["action"] == "keep" else None
    return {"verdicts": verdicts, "active": active, "suggest": suggest,
            "thresholds": {"keep": profile.eval_keep, "rework": profile.eval_rework}}


@dataclass(frozen=True)
class ImportPlan:
    path: Path
    rel: str
    format: str
    scores: dict[str, float]
    baseline: float | None
    recommendation: dict[str, Any]
    content: bytes
    plan_hash: str


def plan_import(vault_root: Path, skill: str, report: Path, *, profile: Profile, variant: str | None = None,
                today: str | None = None) -> ImportPlan:
    """Scores of ``report`` and a recommendation; ``variant`` labels a single-configuration report."""
    try:
        data = json.loads(report.read_bytes().decode("utf-8"))
    except OSError as exc:
        raise SkillError(f"Cannot read the report: {report}", "file.not_found") from exc
    except (UnicodeError, ValueError) as exc:
        raise _unknown(report, "not readable JSON") from exc
    active = profile.variants.get(skill, MAIN)
    label = variant or active
    baseline: float | None = None
    if isinstance(data, dict) and "run_summary" in data:
        fmt = "benchmark"
        scores, baseline = _benchmark(data, skill, label, report)
    elif isinstance(data, dict) and isinstance(data.get("results"), dict) \
            and isinstance(data["results"].get("results"), list):
        fmt = "promptfoo"
        scores = _promptfoo_scores(data, skill, report)
    elif isinstance(data, list) or isinstance(data, dict) and "pass_rate" in data:
        fmt = "skillgrade"
        scores = _skillgrade_scores(data, label, report)
    else:
        raise _unknown(report, "no run_summary, results.results or pass_rate")
    recommendation = recommend(skill, scores, active=active, profile=profile)
    if baseline is not None:
        recommendation["delta"] = round(scores[label] - baseline, 4)
    day = today or date.today().isoformat()
    record = {"skill": skill, "format": fmt, "report": report.name, "date": day, "scores": scores,
              "baseline": baseline, "recommendation": recommendation, "raw": data}
    content = (json.dumps(record, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")
    digest = canonical_hash(record)
    rel = f"{REPORTS_DIR}/{skill}/{day}-{fmt}-{digest[:8]}.json"
    return ImportPlan(vault_root / rel, rel, fmt, scores, baseline, recommendation, content, digest)


def apply_import(plan: ImportPlan) -> None:
    if plan.path.exists():
        return  # the same report on the same day: the record is already there (the name carries its hash)
    plan.path.parent.mkdir(parents=True, exist_ok=True)
    atomic_write(plan.path, plan.content, exclusive=True)
