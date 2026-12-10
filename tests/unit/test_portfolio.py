# tests/unit/test_portfolio.py — сводный план «обзор статусов, каталог тегов,
# перепривязка якорей», Задача 3 (bug-no-plans-ideas-implementation-overview): build_portfolio — фазы и покрытие.
import json
from pathlib import Path

from todoc.application.portfolio import build_portfolio, coverage_is_empty

DEMO_TYPES = Path(__file__).resolve().parents[2] / "demo" / ".todoc" / "doc_types"
DESCRIPTORS = {name: json.loads((DEMO_TYPES / name / "type.json").read_text(encoding="utf-8"))
               for name in ("plan", "idea", "after_plan")}


def _doc(path, doc_type, status, covers=None, *, fmt="markdown"):
    attributes = {} if covers is None else {"covers": covers}
    return {"document_id": f"doc:{path}", "path": path, "title": path, "doc_type": doc_type,
            "lifecycle_status": status, "attributes": attributes, "format": fmt}


def _synthetic():
    return [
        _doc("plan/a.md", "plan", "active", ["doc:ideas/x.md"]),
        _doc("plan/c.md", "plan", "in_progress", "doc:ideas/x.md"),
        _doc("plan/b.md", "plan", "done", ["doc:ideas/y.md", "doc:notes/n.md"]),
        _doc("plan/d.md", "plan", "active", ["doc:ideas/missing.md", "", 7]),
        _doc("plan/e.md", "plan", "superseded", ["doc:ideas/v.md"]),
        _doc("ideas/x.md", "idea", "planned"),
        _doc("ideas/y.md", "idea", "captured"),
        _doc("ideas/z.md", "idea", "captured"),
        _doc("ideas/w.md", "idea", "planned"),
        _doc("ideas/v.md", "idea", "captured"),
        _doc("ideas/u.md", "idea", "done"),
        _doc("ideas/odd.md", "idea", "wishful"),
        _doc("ideas/bare.md", "idea", None),
        _doc("plan/after/m.after.md", "after_plan", "deferred"),
        _doc("notes/n.md", "note", None),
        _doc("records/documents/plan-a.json", "plan", None, fmt="json"),
    ]


def test_items_phases_and_mirrors():
    result = build_portfolio(_synthetic(), DESCRIPTORS)
    items = {item["id"]: item for item in result["items"]}
    assert "doc:records/documents/plan-a.json" not in items       # зеркало — не отдельная сущность
    assert "doc:notes/n.md" not in items                          # тип вне набора
    assert items["doc:plan/after/m.after.md"]["phase"] == "deferred"
    assert items["doc:plan/e.md"]["phase"] == "dropped"
    assert items["doc:ideas/u.md"]["phase"] == "done"
    assert items["doc:ideas/odd.md"]["phase"] == "unknown"
    assert items["doc:ideas/bare.md"]["phase"] == "unknown"
    assert items["doc:plan/c.md"]["covers"] == ["doc:ideas/x.md"]  # строка → список
    assert items["doc:plan/d.md"]["covers"] == ["doc:ideas/missing.md"]
    assert "covers" not in items["doc:ideas/x.md"]
    assert items["doc:ideas/x.md"]["covered_by"] == ["doc:plan/a.md", "doc:plan/c.md"]
    assert "covered_by" not in items["doc:ideas/z.md"]
    assert [item["path"] for item in result["items"]] == sorted(item["path"] for item in result["items"])
    assert result["types"] == ["plan", "idea", "after_plan"]
    assert result["counts"] == {"total": 14, "by_phase": {
        "open": 8, "deferred": 1, "done": 2, "dropped": 1, "unknown": 2}}


def test_coverage_findings():
    coverage = build_portfolio(_synthetic(), DESCRIPTORS)["coverage"]
    assert coverage["duplicate_assignments"] == [
        {"idea": "doc:ideas/x.md", "plans": ["doc:plan/a.md", "doc:plan/c.md"]}]
    assert coverage["done_plan_open_ideas"] == [{"plan": "doc:plan/b.md", "ideas": ["doc:ideas/y.md"]}]
    # y покрыта сделанным планом — не сирота; v покрыта только снятым планом — сирота.
    assert coverage["orphan_ideas"] == ["doc:ideas/v.md", "doc:ideas/w.md", "doc:ideas/z.md"]
    assert coverage["planned_without_plan"] == ["doc:ideas/w.md"]
    assert coverage["dangling_covers"] == [{"plan": "doc:plan/d.md", "target": "doc:ideas/missing.md"}]
    assert not coverage_is_empty(coverage)


def test_unmapped_status_warnings_are_grouped():
    docs = _synthetic() + [_doc(f"ideas/odd-{n}.md", "idea", "wishful") for n in range(6)]
    warnings = build_portfolio(docs, DESCRIPTORS)["warnings"]
    assert [w["code"] for w in warnings] == ["portfolio.unmapped_status"] * 2
    assert all(w["severity"] == "warning" for w in warnings)
    none_warning, odd_warning = warnings
    assert "None" in none_warning["message"] and none_warning["evidence"] == "doc:ideas/bare.md"
    assert odd_warning["message"].startswith("7 idea document(s) with status 'wishful'")
    assert odd_warning["evidence"].endswith(" …") and odd_warning["evidence"].count("doc:") == 5


def test_type_without_phases_and_empty_coverage():
    docs = [_doc("notes/n.md", "note", "draft"), _doc("ideas/u.md", "idea", "done")]
    result = build_portfolio(docs, DESCRIPTORS, types=("note", "idea"))
    assert [item["phase"] for item in result["items"]] == ["done", "unknown"]
    assert coverage_is_empty(result["coverage"])
    assert [w["evidence"] for w in result["warnings"]] == ["doc:notes/n.md"]
    assert build_portfolio([], DESCRIPTORS)["counts"]["total"] == 0


def test_legacy_kebab_type_matches_default_snake_case():
    """A dataset that still names the type ``after-plan`` keeps it in the default overview."""
    descriptors = {**DESCRIPTORS, "after-plan": DESCRIPTORS["after_plan"]}
    result = build_portfolio([_doc("plan/after/old.after.md", "after-plan", "deferred")], descriptors)
    assert [item["id"] for item in result["items"]] == ["doc:plan/after/old.after.md"]
    assert result["items"][0]["phase"] == "deferred"
    narrowed = build_portfolio([_doc("plan/after/new.after.md", "after_plan", "deferred")], DESCRIPTORS,
                               types=("after-plan",))
    assert narrowed["counts"]["total"] == 1
