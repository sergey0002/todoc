# tests/cli/test_plan_portfolio_cli.py — сводный план «обзор статусов, каталог тегов,
# перепривязка якорей», Задача 3 (bug-no-plans-ideas-implementation-overview): `todoc plan portfolio` — один вызов,
# только чтение, фазы и покрытие.
import json
from pathlib import Path
from shutil import copyfile

from click.testing import CliRunner
from jsonschema import Draft202012Validator
from importlib.resources import files
import pytest

from todoc.cli import cli

DEMO_TYPES = Path(__file__).resolve().parents[2] / "demo" / ".todoc" / "doc_types"
V2_SCHEMA = json.loads(files("todoc").joinpath("data", "output", "envelope-v2.json").read_text(encoding="utf-8"))

DOCS = {
    "plan/a.md": ("plan", "active", ["doc:ideas/x.md"]),
    "plan/c.md": ("plan", "active", ["doc:ideas/x.md"]),
    "plan/b.md": ("plan", "done", ["doc:ideas/y.md"]),
    "plan/d.md": ("plan", "active", ["doc:ideas/missing.md"]),
    "ideas/x.md": ("idea", "planned", None),
    "ideas/y.md": ("idea", "captured", None),
    "ideas/z.md": ("idea", "captured", None),
    "ideas/w.md": ("idea", "planned", None),
    "plan/after/m.after.md": ("after_plan", "deferred", None),
}


def _dataset(tmp_path: Path, docs: dict = DOCS) -> Path:
    root = tmp_path / "ds"
    assert CliRunner().invoke(cli, ["init", "--apply", "--root", str(root), "--no-input"]).exit_code == 0
    for name in ("plan", "idea", "after_plan"):
        target = root / ".todoc" / "doc_types" / name
        target.mkdir(parents=True, exist_ok=True)
        copyfile(DEMO_TYPES / name / "type.json", target / "type.json")
    for path, (doc_type, status, covers) in docs.items():
        file = root / path
        file.parent.mkdir(parents=True, exist_ok=True)
        covers_line = f"covers: {json.dumps(covers)}\n" if covers else ""
        file.write_text(f'---\nid: doc:{path}\ntitle: "{path}"\ndoc_type: {doc_type}\nlang: ru\n'
                        f"status: {status}\n{covers_line}---\n\n# {path}\n", encoding="utf-8")
    return root


def _portfolio(root: Path, *args: str):
    result = CliRunner().invoke(cli, ["plan", "portfolio", "--root", str(root), *args])
    body = json.loads(result.stdout)
    Draft202012Validator(V2_SCHEMA).validate(body)
    return result.exit_code, body


def _sources(root: Path) -> dict[str, bytes]:
    return {p.relative_to(root).as_posix(): p.read_bytes() for p in root.rglob("*")
            if p.is_file() and ".todoc" not in p.relative_to(root).parts}


def _history(root: Path) -> list[str]:
    history = root / ".todoc" / "history"
    return sorted(p.relative_to(history).as_posix() for p in history.rglob("*")) if history.exists() else []


def test_portfolio_items_coverage_and_read_only(tmp_path):
    root = _dataset(tmp_path)
    before, history = _sources(root), _history(root)
    code, body = _portfolio(root)
    assert code == 0 and body["ok"] is True
    result = body["data"]["result"]
    assert result["types"] == ["plan", "idea", "after_plan"]
    assert result["counts"]["by_phase"] == {"open": 7, "deferred": 1, "done": 1, "dropped": 0, "unknown": 0}
    phases = {item["id"]: item["phase"] for item in result["items"]}
    assert phases["doc:plan/after/m.after.md"] == "deferred" and phases["doc:plan/b.md"] == "done"
    assert all("title" not in item for item in result["items"])       # по умолчанию без заголовков
    assert result["coverage"] == {
        "orphan_ideas": ["doc:ideas/w.md", "doc:ideas/z.md"],
        "planned_without_plan": ["doc:ideas/w.md"],
        "done_plan_open_ideas": [{"plan": "doc:plan/b.md", "ideas": ["doc:ideas/y.md"]}],
        "duplicate_assignments": [{"idea": "doc:ideas/x.md", "plans": ["doc:plan/a.md", "doc:plan/c.md"]}],
        "dangling_covers": [{"plan": "doc:plan/d.md", "target": "doc:ideas/missing.md"}],
    }
    assert body["next_actions"][0]["argv"][:3] == ["todoc", "skills", "read"]
    assert body["next_actions"][0]["argv"][-1] == "process/todoc-transitions"
    assert _sources(root) == before and _history(root) == history


def test_portfolio_phase_filters_items_not_coverage(tmp_path):
    root = _dataset(tmp_path)
    full = _portfolio(root)[1]["data"]["result"]
    code, body = _portfolio(root, "--phase", "done|deferred", "--fields", "id,title,phase")
    assert code == 0
    result = body["data"]["result"]
    assert [item["id"] for item in result["items"]] == ["doc:plan/after/m.after.md", "doc:plan/b.md"]
    assert result["items"][0] == {"id": "doc:plan/after/m.after.md", "title": "plan/after/m.after.md",
                                  "phase": "deferred"}
    assert result["coverage"] == full["coverage"] and result["counts"] == full["counts"]
    assert body["data"]["meta"]["total"] == 2


def test_portfolio_paging(tmp_path):
    root = _dataset(tmp_path)
    code, first = _portfolio(root, "--limit", "2")
    assert code == 0
    meta = first["data"]["meta"]
    assert meta["total"] == 9 and meta["returned"] == 2 and meta["truncated"] is True
    seen = [item["id"] for item in first["data"]["result"]["items"]]
    cursor = meta["next_cursor"]
    while cursor:
        page = _portfolio(root, "--limit", "2", "--cursor", cursor)[1]
        seen += [item["id"] for item in page["data"]["result"]["items"]]
        cursor = page["data"]["meta"]["next_cursor"]
    assert len(seen) == len(set(seen)) == 9


def test_portfolio_doc_type_narrows_items_not_coverage(tmp_path):
    root = _dataset(tmp_path)
    full = _portfolio(root)[1]["data"]["result"]
    code, body = _portfolio(root, "--doc-type", "idea")
    assert code == 0
    result = body["data"]["result"]
    assert result["types"] == ["idea"] and result["counts"]["total"] == 4
    assert result["coverage"] == full["coverage"]          # планы учтены, хотя не в выдаче
    x = next(item for item in result["items"] if item["id"] == "doc:ideas/x.md")
    assert x["covered_by"] == ["doc:plan/a.md", "doc:plan/c.md"]


def test_portfolio_clean_dataset_has_no_next_actions(tmp_path):
    root = _dataset(tmp_path, {
        "plan/p.md": ("plan", "active", ["doc:ideas/i.md"]),
        "ideas/i.md": ("idea", "planned", None),
        "plan/after/m.after.md": ("after_plan", "deferred", None),
    })
    code, body = _portfolio(root)
    assert code == 0
    assert not any(body["data"]["result"]["coverage"].values())
    assert body["next_actions"] == [] and body["diagnostics"] == []


def test_portfolio_unmapped_status_warns(tmp_path):
    root = _dataset(tmp_path)
    (root / "notes").mkdir()
    (root / "notes" / "n.md").write_text('---\nid: doc:notes/n.md\ntitle: "n"\ndoc_type: note\n'
                                         'lang: ru\nstatus: draft\n---\n\n# n\n', encoding="utf-8")
    code, body = _portfolio(root, "--doc-type", "note")
    assert code == 0 and body["ok"] is True
    assert [d["code"] for d in body["diagnostics"]] == ["portfolio.unmapped_status"]
    assert body["data"]["result"]["counts"]["by_phase"]["unknown"] == 1


@pytest.mark.parametrize(("args", "code"), [
    (("--doc-type", "ghost"), "docs.unknown_type"),
    (("--phase", "closed"), "usage.unknown_value"),
    (("--fields", "nope"), "fields.unknown"),
])
def test_portfolio_rejects_bad_input(tmp_path, args, code):
    exit_code, body = _portfolio(_dataset(tmp_path), *args)
    assert exit_code == 2 and body["ok"] is False
    assert body["diagnostics"][0]["code"] == code
