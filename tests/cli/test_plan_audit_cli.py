"""Plan plan-audit-implementation, task 5: `todoc plan audit` CLI contract."""
import json
from pathlib import Path
from shutil import copytree

from click.testing import CliRunner

from todoc.cli import cli
from todoc.config import init_dataset

DEMO_TODOC = Path(__file__).resolve().parents[2] / "demo" / ".todoc"


def _md(path, doc_type, status, body="", **fields):
    extra = "".join(f"{key}: {json.dumps(value, ensure_ascii=False)}\n" for key, value in fields.items())
    return (f'---\nid: doc:{path}\ntitle: "{path}"\ndoc_type: {doc_type}\nlang: ru\n'
            f"status: {status}\n{extra}---\n\n# {path}\n\n{body}\n")


def _record(path, record_id, entity_type, title, relations=()):
    return json.dumps({"schema_version": 1, "record_id": record_id, "entity_type": entity_type,
                       "title": title, "status": "open", "relations": list(relations)}, ensure_ascii=False)


def _fixture(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))
    root = tmp_path / "ds"
    init_dataset(root, dataset_id="dataset-plan-audit")
    for name in ("plan", "idea"):
        copytree(DEMO_TODOC / "doc_types" / name, root / ".todoc" / "doc_types" / name, dirs_exist_ok=True)
    copytree(DEMO_TODOC / "entity_types" / "task", root / ".todoc" / "entity_types" / "task", dirs_exist_ok=True)
    for name in ("implements", "supersedes"):
        copytree(DEMO_TODOC / "relation_types" / name, root / ".todoc" / "relation_types" / name, dirs_exist_ok=True)
    for folder in ("plan", "ideas", "tasks"):
        (root / folder).mkdir(parents=True, exist_ok=True)
    (root / "plan" / "p.md").write_text(
        _md("plan/p.md", "plan", "active", "## 1. Критерии успеха\n\n- [x] ok\n",
            covers=["doc:ideas/i.md"], related=["[[old]]"], files_touched=["src/x.py"]), encoding="utf-8")
    (root / "ideas" / "i.md").write_text(_md("ideas/i.md", "idea", "done"), encoding="utf-8")
    (root / "plan" / "old.md").write_text(
        _md("plan/old.md", "plan", "done", files_touched=["src/x.py"]), encoding="utf-8")
    (root / "tasks" / "t.json").write_text(
        _record("tasks/t.json", "task:t", "task", "Задача",
                [{"type_id": "implements", "target": {"kind": "document", "id": "doc:plan/p.md"}}]),
        encoding="utf-8")
    return root


def _run(root, *args):
    return CliRunner().invoke(cli, ["plan", "audit", "--root", str(root), *args])


def _body(result):
    assert result.exit_code == 0, (result.output, result.exception)
    return json.loads(result.stdout)["data"]


def _code(result):
    assert result.exit_code != 0, result.output
    return json.loads(result.stdout)["diagnostics"][0]["code"]


def test_plan_audit_cli_reports_related_collisions_and_is_read_only(tmp_path, monkeypatch):
    root = _fixture(tmp_path, monkeypatch)
    before = {p.relative_to(root).as_posix(): p.read_bytes() for p in root.rglob("*") if p.is_file()}
    result = _run(root, "--id", "doc:plan/p.md")
    envelope = json.loads(result.stdout)
    data = envelope["data"]
    assert data["meta"]["command"] == "plan audit"
    assert data["result"]["plan"]["phase"] == "open"
    related = {item["id"]: item for item in data["result"]["related"]["items"]}
    assert {"doc:ideas/i.md", "task:t", "doc:plan/old.md"} <= set(related)
    assert related["task:t"]["role"] == ["implementer"]
    assert related["doc:ideas/i.md"]["role"] == ["covered_idea"]
    assert data["result"]["collisions"]["done"] == [
        {"file": "src/x.py", "open": ["doc:plan/p.md"], "done": ["doc:plan/old.md"]}]
    assert any(a["purpose"].startswith("Сверить файловую карту") for a in envelope["next_actions"])
    after = {p.relative_to(root).as_posix(): p.read_bytes() for p in root.rglob("*") if p.is_file()}
    assert after == before


def test_plan_audit_cli_unknown_not_plan_and_paging(tmp_path, monkeypatch):
    root = _fixture(tmp_path, monkeypatch)
    assert _code(_run(root, "--id", "doc:plan/gone.md")) == "plan.audit_unknown"
    assert _code(_run(root, "--id", "doc:ideas/i.md")) == "plan.audit_not_plan"
    data = _body(_run(root, "--id", "plan/p.md", "--limit", "1"))
    assert data["meta"]["total"] == 3 and data["meta"]["returned"] == 1
    assert data["meta"]["truncated"] is True and data["meta"]["next_cursor"]
    page = _body(_run(root, "--id", "plan/p.md", "--limit", "1", "--cursor", data["meta"]["next_cursor"]))
    assert page["meta"]["returned"] == 1 and page["result"]["related"]["items"] != data["result"]["related"]["items"]


def test_plan_audit_cli_warns_unresolved_and_stale(tmp_path, monkeypatch):
    root = _fixture(tmp_path, monkeypatch)
    path = root / "plan" / "p.md"
    text = path.read_text(encoding="utf-8")
    text = text.replace('related: ["[[old]]"]', 'related: ["[[old]]", "[[ghost]]"]')
    text = text.replace("status: active\n", 'status: active\nderived_from: ["ideas/i.md@sha256:deadbeef"]\n')
    path.write_text(text, encoding="utf-8")
    result = _run(root, "--id", "doc:plan/p.md")
    envelope = json.loads(result.stdout)
    data = envelope["data"]
    codes = [d["code"] for d in envelope["diagnostics"]]
    assert "plan.audit_unresolved" in codes
    assert data["result"]["stale"] and envelope["next_actions"]
    assert any(a["purpose"].startswith("Разобрать битые") for a in envelope["next_actions"])
