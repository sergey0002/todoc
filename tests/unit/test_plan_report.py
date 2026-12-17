# tests/unit/test_plan_report.py — план plan-report-command, задача 1:
# чистые функции прогресса и отчёта по планам и идеям.
import json
from pathlib import Path

from todoc.application.portfolio import (
    REPORT_PHASES,
    build_plan_report,
    plan_report_candidates,
    progress_of,
)

DEMO_TYPES = Path(__file__).resolve().parents[2] / "demo" / ".todoc" / "doc_types"
DESCRIPTORS = {name: json.loads((DEMO_TYPES / name / "type.json").read_text(encoding="utf-8"))
               for name in ("plan", "idea", "after_plan")}


def _doc(path, doc_type, status, updated="2026-12-16", covers=None, fmt="markdown"):
    attributes = {} if covers is None else {"covers": covers}
    return {"document_id": f"doc:{path}", "path": path, "title": path, "doc_type": doc_type,
            "lifecycle_status": status, "attributes": attributes, "updated": updated,
            "format": fmt}


def test_progress_of_counts_only_real_checkbox_lines():
    text = ("## 5. Задачи\n- [x] Шаг 1\n- [ ] **Шаг 2: сделать**\n```\n- [ ] не считается\n```\n"
            "### Задача 2\n* [X] сделано\n+ [ ] осталось\n")
    assert progress_of(text) == {
        "steps_done": 2, "steps_total": 4, "progress_percent": 50,
        "next_step": "5. Задачи: **Шаг 2: сделать**",
    }
    assert progress_of("## 5. Задачи\nТекст без чекбоксов\n") == {
        "steps_done": 0, "steps_total": 0, "progress_percent": None, "next_step": None,
    }


def test_progress_of_without_heading_and_empty_checkbox():
    assert progress_of("- [ ] без заголовка\n") == {
        "steps_done": 0, "steps_total": 1, "progress_percent": 0, "next_step": "без заголовка",
    }
    assert progress_of("## Раздел\n- [ ]\n") == {
        "steps_done": 0, "steps_total": 1, "progress_percent": 0, "next_step": "Раздел: ",
    }


def test_plan_report_candidates_filters_types_phases_projects_and_mirrors():
    documents = [
        _doc("projects/p2/ideas/i.md", "idea", "captured"),
        _doc("projects/p1/plan/a.md", "plan", "active"),
        _doc("projects/p1/plan/done.md", "plan", "done"),
        _doc("projects/p1/notes/n.md", "note", None),
        _doc("projects/p1/plan/mirror.json", "plan", "active", fmt="json"),
    ]
    default = plan_report_candidates(documents, DESCRIPTORS)
    assert [doc["path"] for doc in default] == [
        "projects/p1/plan/a.md", "projects/p2/ideas/i.md",
    ]
    narrowed = plan_report_candidates(documents, DESCRIPTORS, phases=("open", "done"), projects={"p1"})
    assert [doc["path"] for doc in narrowed] == ["projects/p1/plan/a.md", "projects/p1/plan/done.md"]
    done = plan_report_candidates(documents, DESCRIPTORS, phases=("done",), projects={"p1"})
    assert [doc["path"] for doc in done] == ["projects/p1/plan/done.md"]
    only_ideas = plan_report_candidates(documents, DESCRIPTORS, types=("idea",))
    assert [doc["path"] for doc in only_ideas] == ["projects/p2/ideas/i.md"]


def test_build_plan_report_fields_phases_projects_and_stripped_coverage():
    documents = [
        _doc("projects/p1/plan/a.md", "plan", "active", covers=["doc:projects/p1/ideas/i.md"]),
        _doc("projects/p1/ideas/i.md", "idea", "captured", updated="2026-12-15"),
        _doc("projects/p2/plan/done.md", "plan", "done"),
        _doc("projects/p1/plan/no-text.md", "plan", "active"),
        _doc("projects/p1/plan/empty.md", "plan", "active"),
        _doc("projects/p1/plan/odd.md", "plan", "draft"),
    ]
    texts = {
        "projects/p1/plan/a.md": "## Задача 1: сделать\n- [x] Шаг 1\n- [ ] Шаг 2\n",
        "projects/p1/ideas/i.md": "## Суть\nБез чекбоксов\n",
        "projects/p1/plan/empty.md": "## Задача 1\nТекст без чекбоксов\n",
        "projects/p1/plan/odd.md": "## Задача 1\n- [ ] Шаг 1\n",
    }
    result = build_plan_report(documents, DESCRIPTORS, texts, projects={"p1"})
    assert result["types"] == list(("plan", "idea", "after_plan"))
    assert result["phases"] == list(REPORT_PHASES)
    assert result["counts"] == {"total": 5, "by_phase": {
        "open": 4, "deferred": 0, "done": 0, "dropped": 0, "unknown": 1}}
    assert [item["path"] for item in result["items"]] == [
        "projects/p1/ideas/i.md", "projects/p1/plan/a.md", "projects/p1/plan/empty.md",
        "projects/p1/plan/no-text.md", "projects/p1/plan/odd.md",
    ]
    plan = result["items"][1]
    assert plan["project"] == "p1" and plan["updated"] == "2026-12-16"
    assert plan["steps_done"] == 1 and plan["steps_total"] == 2 and plan["progress_percent"] == 50
    assert plan["next_step"] == "Задача 1: сделать: Шаг 2"
    assert "covers" not in plan and "covered_by" not in plan
    idea = result["items"][0]
    assert idea["updated"] == "2026-12-15" and idea["steps_done"] is None
    assert idea["steps_total"] is None and idea["progress_percent"] is None and idea["next_step"] is None
    empty = result["items"][2]
    assert empty["steps_done"] is None and empty["steps_total"] is None
    no_text = result["items"][3]
    assert no_text["steps_done"] is None and no_text["steps_total"] is None and no_text["next_step"] is None
    warnings = result["warnings"]
    assert [w["code"] for w in warnings] == ["portfolio.unmapped_status"]
    assert warnings[0]["evidence"] == "doc:projects/p1/plan/odd.md"
    # projects=None: все проекты; явные фазы включают done.
    done = build_plan_report(documents, DESCRIPTORS, texts, phases=("done",))
    assert [item["path"] for item in done["items"]] == ["projects/p2/plan/done.md"]
    assert done["items"][0]["steps_done"] is None
