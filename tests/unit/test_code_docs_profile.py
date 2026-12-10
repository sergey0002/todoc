"""Plan code-documentation-sdd, wave 1: the code documentation type profile of the demo."""
from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest
from click.testing import CliRunner

from todoc.cli import cli

REPO = Path(__file__).resolve().parents[2]
TYPES = REPO / "demo" / ".todoc"
ENTITIES = ("code_module", "cli_command", "diagnostic_code", "config_option", "requirement", "test_suite",
            "capability")
DOCS = ("tutorial", "howto", "troubleshooting", "design_doc", "module_doc")


def _json(*args: str) -> dict:
    out = CliRunner().invoke(cli, list(args))
    return json.loads(out.output)


@pytest.fixture()
def kb(tmp_path: Path, monkeypatch) -> Path:
    """A projects dataset that carries the demo type registry (no cache, no data)."""
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))
    monkeypatch.delenv("TODOC_PROJECT", raising=False)
    monkeypatch.delenv("TODOC_PROJECTS", raising=False)
    root = tmp_path / "kb"
    shutil.copytree(TYPES, root / ".todoc", ignore=shutil.ignore_patterns("cache", "index*", "history", "*.sqlite*"))
    for slug in ("core", "app"):
        folder = root / "projects" / slug
        folder.mkdir(parents=True)
        (folder / ".config.json").write_text(json.dumps({"schema_version": 1, "title": slug}), encoding="utf-8")
    return root


def test_registry_has_the_whole_profile() -> None:
    for type_id in ENTITIES:
        descriptor = json.loads((TYPES / "entity_types" / type_id / "type.json").read_text(encoding="utf-8"))
        assert descriptor["path_template"].startswith("records/") and "schema" in descriptor
        assert (TYPES / "entity_types" / type_id / "prompts" / "create.md").is_file()
    for type_id in DOCS:
        descriptor = json.loads((TYPES / "doc_types" / type_id / "type.json").read_text(encoding="utf-8"))
        assert descriptor["required_sections"]
        template = (TYPES / "doc_types" / type_id / "template.md").read_text(encoding="utf-8")
        assert template.startswith("# {title}") and all(section in template for section in descriptor["required_sections"])
    for type_id in ("verifies", "emits", "configures"):
        assert json.loads((TYPES / "relation_types" / type_id / "type.json").read_text(encoding="utf-8"))["endpoints"]
    for type_id in ("code", "user", "adr"):
        assert (TYPES / "dir_types" / type_id / "type.json").is_file()
    schema = json.loads((TYPES / "document-metadata.schema.json").read_text(encoding="utf-8"))
    assert {"audience", "diataxis"} <= set(schema["properties"])


@pytest.mark.parametrize(("rel", "doc_type"), [
    ("user/howto/x.md", "howto"), ("user/tutorials/x.md", "tutorial"),
    ("user/troubleshooting/x.md", "troubleshooting"), ("code/cli/x.md", "module_doc"),
    ("changes/c1/design.md", "design_doc"),
])
def test_paths_resolve_to_code_doc_types_inside_a_project(kb: Path, rel: str, doc_type: str) -> None:
    path = kb / "projects" / "app" / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text('---\ntitle: "X"\n---\n\n# X\n', encoding="utf-8")
    body = _json("explain-path", "--root", str(kb), f"projects/app/{rel}")
    assert body["ok"], body
    assert body["data"]["result"]["doc_type"] == doc_type


def test_cli_command_record_needs_facts(kb: Path, tmp_path: Path) -> None:
    good = {"schema_version": 1, "record_id": "cli_command:app-run", "entity_type": "cli_command", "title": "app run",
            "program": "todoc", "facts": {"argv": ["app", "run"], "parameters": [], "help": None,
                                           "sha256": "sha256:" + "0" * 64}}
    bad = {key: value for key, value in good.items() if key != "facts"}
    outcomes = {}
    for name, record in (("good", good), ("bad", bad)):
        spec = tmp_path / f"{name}.json"
        spec.write_text(json.dumps(record), encoding="utf-8")
        outcomes[name] = CliRunner().invoke(cli, ["records", "create", "--root", str(kb), "--project", "app",
                                                  "--entity-type", "cli_command", "--input-file", str(spec),
                                                  "--preview"])
    assert outcomes["good"].exit_code == 0, outcomes["good"].output
    assert json.loads(outcomes["good"].output)["data"]["result"]["plan"]["target_path"] == \
        "projects/app/records/cli_commands/app-run.json"
    rejected = outcomes["bad"]
    assert rejected.exit_code != 0
    assert "facts" in (rejected.output + str(rejected.exception))


SPEC_SECTIONS = ["## Пользовательские истории", "## Требования", "## Сценарии", "## Критерии успеха",
                 "## Открытые вопросы"]


@pytest.mark.parametrize(("type_id", "sections"), [
    ("spec_doc", SPEC_SECTIONS),
    ("adr", ["## Контекст и проблема", "## Варианты", "## Решение", "## Последствия"]),
    ("architecture_doc", ["## Контекст и границы", "## Связи"]),
])
def test_v2_doc_types_declare_sections_and_templates_carry_them(type_id, sections):
    """Wave 1, task 8: spec_doc (OpenSpec + Spec Kit), adr (MADR), architecture_doc (arc42)."""
    base = TYPES / "doc_types" / type_id
    descriptor = json.loads((base / "type.json").read_text(encoding="utf-8"))
    assert descriptor["version"] == {"adr": "0.4"}.get(type_id, "0.2")  # adr 0.3–0.4: slug identity, enforced
    assert descriptor["required_sections"] == sections
    template = (base / "template.md").read_text(encoding="utf-8")
    assert template.startswith("# {title}\n")
    assert all(f"\n{section}\n" in template for section in sections)


def test_spec_prompt_forbids_clarification_markers_in_active_specs():
    prompt = (TYPES / "doc_types" / "spec_doc" / "prompts" / "create.md").read_text(encoding="utf-8")
    assert "[NEEDS CLARIFICATION: …]" in prompt and "status: draft" in prompt


def test_demo_specs_trace_every_requirement_to_a_record():
    """Wave 3: every `### Requirement: req-NNN` of a todoc spec is a requirement record of its capability."""
    specs = sorted((REPO / "demo" / "projects" / "todoc" / "specs").glob("*/spec.md"))
    assert len(specs) >= 14
    records = REPO / "demo" / "projects" / "todoc" / "records"
    for spec in specs:
        text = spec.read_text(encoding="utf-8")
        slug = spec.parent.name
        assert "status: \"active\"" not in text or "[NEEDS CLARIFICATION" not in text
        capability = json.loads((records / "capabilities" / f"todoc-{slug}.json").read_text(encoding="utf-8"))
        assert capability["spec_path"] == f"projects/todoc/specs/{slug}/spec.md"
        numbers = [line.split("req-")[1][:3] for line in text.splitlines() if line.startswith("### Requirement: req-")]
        assert numbers
        for number in numbers:
            record = json.loads((records / "requirements" / f"todoc-{slug}-{number}.json").read_text(encoding="utf-8"))
            assert record["capability"] == f"capability:todoc-{slug}"
