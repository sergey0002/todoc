# tests/unit/test_status_phases.py — сводный план «обзор статусов, каталог тегов,
# перепривязка якорей», Задача 1 (bug-no-plans-ideas-implementation-overview): ключ дескриптора `status_phases`
# отображает статусы типа на сравнимые фазы open|deferred|done|dropped.
import json
from pathlib import Path

import pytest

from todoc.typing_system.descriptors import PHASES, descriptor_diagnostics, status_phase

DEMO = Path(__file__).resolve().parents[2] / "demo"


def _descriptor(**extra):
    base = {"schema_version": 1, "type_id": "idea", "version": "0.1", "kind": "doc_type",
            "description": "Идея.", "allowed_statuses": ["captured", "done", "rejected"]}
    base.update(extra)
    return base


def _phase_diags(root, descriptor):
    diags = descriptor_diagnostics(root, {"dataset_id": "d"}, "doc_type", descriptor, "x/type.json")
    return [d for d in diags if "status_phases" in d["message"] or d["code"] == "config.unknown_field"]


def test_phases_constant():
    assert PHASES == ("open", "deferred", "done", "dropped")


def test_valid_mapping_passes(root):
    descriptor = _descriptor(status_phases={"captured": "open", "done": "done", "rejected": "dropped"})
    assert _phase_diags(root, descriptor) == []


def test_partial_mapping_passes(root):
    # Не каждый статус обязан иметь фазу: неотображённый даёт `unknown` при чтении.
    assert _phase_diags(root, _descriptor(status_phases={"done": "done"})) == []


@pytest.mark.parametrize("bad, fragment", [
    ({"captured": "closed"}, "phase"),
    ({"wontfix": "dropped"}, "allowed_statuses"),
    ({"captured": 1}, "phase"),
])
def test_bad_mapping_is_invalid_schema(root, bad, fragment):
    diags = _phase_diags(root, _descriptor(status_phases=bad))
    assert [d["code"] for d in diags] == ["config.invalid_schema"], diags
    assert fragment in diags[0]["message"]


@pytest.mark.parametrize("bad", [[], "open", ["captured"], None, {}])
def test_non_object_or_empty_is_invalid_schema(root, bad):
    diags = _phase_diags(root, _descriptor(status_phases=bad))
    assert [d["code"] for d in diags] == ["config.invalid_schema"], diags
    assert "must be a non-empty object" in diags[0]["message"]


def test_mapping_without_allowed_statuses_is_invalid_schema(root):
    descriptor = _descriptor(status_phases={"captured": "open"})
    del descriptor["allowed_statuses"]
    diags = _phase_diags(root, descriptor)
    assert [d["code"] for d in diags] == ["config.invalid_schema"], diags
    assert "requires allowed_statuses" in diags[0]["message"]


def test_status_phase_lookup():
    descriptor = _descriptor(status_phases={"captured": "open", "done": "done"})
    assert status_phase(descriptor, "captured") == "open"
    assert status_phase(descriptor, " done ") == "done"
    assert status_phase(descriptor, "rejected") == "unknown"
    assert status_phase(descriptor, None) == "unknown"
    assert status_phase(descriptor, "") == "unknown"
    assert status_phase(_descriptor(), "done") == "unknown"
    assert status_phase(_descriptor(status_phases=["bad"]), "done") == "unknown"
    assert status_phase(_descriptor(status_phases={"done": "closed"}), "done") == "unknown"


@pytest.mark.parametrize("type_id, expected", [
    ("plan", {"active": "open", "in_progress": "open", "done": "done", "superseded": "dropped"}),
    ("idea", {"captured": "open", "planned": "open", "in_progress": "open", "done": "done",
              "rejected": "dropped", "superseded": "dropped"}),
    ("after_plan", {"deferred": "deferred", "active": "open", "in_progress": "open",
                    "done": "done", "superseded": "dropped"}),
])
def test_demo_descriptors_follow_d2(type_id, expected):
    path = DEMO / ".todoc" / "doc_types" / type_id / "type.json"
    descriptor = json.loads(path.read_text(encoding="utf-8"))
    assert descriptor["status_phases"] == expected
    assert set(descriptor["status_phases"]) == set(descriptor["allowed_statuses"])
    diags = descriptor_diagnostics(DEMO, {"dataset_id": "d"}, "doc_type", descriptor,
                                   f"{type_id}/type.json", dir_name=type_id)
    assert [d for d in diags if d["code"] != "config.legacy_type_id"] == []
