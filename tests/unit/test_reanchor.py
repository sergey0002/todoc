# tests/unit/test_reanchor.py — сводный план «обзор статусов, каталог тегов,
# перепривязка якорей», Задачи 8–9 (bug-derived-from-drift-reanchoring): anchors_for, plan_reanchor, drifted_dependents.
import json
from pathlib import Path

import pytest

from todoc.application.staleness import (anchors_for, collect_owners, drifted_dependents, fragment_hash,
                                         plan_reanchor)
from todoc.errors import ValidationError

IDEA = "---\ntitle: \"Идея\"\nstatus: captured\n---\n\n# Идея\n\n## Суть\n\nТекст.\n\n## Риски\n\nНет.\n"


def _dataset(root: Path) -> dict[str, str]:
    (root / "ideas").mkdir()
    (root / "ideas" / "x.md").write_text(IDEA, encoding="utf-8")
    (root / "data.json").write_text(json.dumps({"meta": {"v": 1}, "other": 2}) + "\n", encoding="utf-8")
    return {
        "whole": anchors_for(root, "ideas/x.md"),
        "section": anchors_for(root, "ideas/x.md", "Суть"),
        "pointer": anchors_for(root, "data.json#/meta"),
    }


def _owner(root: Path, anchors: list[str], *, newline: str = "\n", extra: str = "") -> dict:
    (root / "plan").mkdir(exist_ok=True)
    body = (f'---{newline}title: "План"{newline}updated: 2020-01-01{newline}'
            f"derived_from: {json.dumps(anchors, ensure_ascii=False)}{newline}{extra}---{newline}{newline}"
            f"# План{newline}{newline}Тело без изменений.{newline}")
    (root / "plan" / "x.md").write_bytes(body.encode("utf-8"))
    return next(o for o in collect_owners(root, {"documents": [{"path": "plan/x.md", "format": "markdown"}]}))


def _change_idea(root: Path, old: str, new: str) -> None:
    path = root / "ideas" / "x.md"
    path.write_text(path.read_text(encoding="utf-8").replace(old, new), encoding="utf-8")


def test_anchors_for_forms_and_errors(root):
    anchors = _dataset(root)
    assert anchors["whole"].startswith("ideas/x.md@sha256:")
    assert anchors["section"].startswith("ideas/x.md#section:Суть@sha256:")
    assert anchors["pointer"].startswith("data.json#/meta@sha256:")
    assert anchors_for(root, "ideas/x.md#section:Суть") == anchors["section"]
    for target, section in (("missing.md", None), ("ideas/x.md", "Нет такого"), ("ideas/x.md#bad", None),
                            ("data.json#/meta", "Суть"), ("", None)):
        with pytest.raises(ValidationError) as exc:
            anchors_for(root, target, section)
        assert exc.value.code == "staleness.anchor_unresolved"


def test_reanchor_rewrites_only_drifted(root):
    anchors = _dataset(root)
    owner = _owner(root, [anchors["whole"], anchors["section"], anchors["pointer"]])
    _change_idea(root, "Нет.", "Есть один.")          # меняется файл целиком и «Риски», но не «Суть»
    plan = plan_reanchor(root, owner)
    assert [change["old"] for change in plan["changes"]] == [anchors["whole"]]
    assert plan["changes"][0]["new"] == anchors_for(root, "ideas/x.md")
    assert plan["unresolved"] == []
    assert "updated: 2020-01-01" not in plan["new_text"]
    assert plan["new_text"].endswith("# План\n\nТело без изменений.\n")
    (root / "data.json").write_text(json.dumps({"meta": {"v": 2}}) + "\n", encoding="utf-8")
    only = plan_reanchor(root, owner, only="data.json")
    assert [change["old"] for change in only["changes"]] == [anchors["pointer"]]


def test_reanchor_nothing_and_unresolved(root):
    anchors = _dataset(root)
    owner = _owner(root, [anchors["section"], "gone.md@sha256:aa", "ideas/x.md#section:Удалено@sha256:bb"])
    original = (root / "plan" / "x.md").read_text(encoding="utf-8")
    plan = plan_reanchor(root, owner)
    assert plan["changes"] == [] and plan["new_text"] == original
    assert plan["unresolved"] == ["gone.md@sha256:aa", "ideas/x.md#section:Удалено@sha256:bb"]


def test_reanchor_keeps_crlf_and_ack_fields(root):
    anchors = _dataset(root)
    ack = 'stale_acknowledged_at: "2026-01-01T00:00:00Z"\r\nstale_ack_hashes: ["sha256:zz"]\r\n'
    owner = _owner(root, [anchors["whole"]], newline="\r\n", extra=ack)
    _change_idea(root, "Текст.", "Новый текст.")
    plan = plan_reanchor(root, owner)
    assert len(plan["changes"]) == 1
    assert "\r\n" in plan["new_text"] and plan["new_text"].count("\n") == plan["new_text"].count("\r\n")
    assert ack in plan["new_text"]


def test_reanchor_ambiguous_and_unsupported(root):
    anchors = _dataset(root)
    owner = _owner(root, [anchors["whole"]], extra=f"note: \"{anchors['whole']}\"\n")
    _change_idea(root, "Текст.", "Другой.")
    with pytest.raises(ValidationError) as exc:
        plan_reanchor(root, owner)
    assert exc.value.code == "staleness.reanchor_ambiguous"
    with pytest.raises(ValidationError) as exc:
        plan_reanchor(root, {"kind": "record", "path": "records/x.json", "source": {}})
    assert exc.value.code == "staleness.reanchor_unsupported"
    (root / "plan" / "bare.md").write_text("# Без front matter\n", encoding="utf-8")
    with pytest.raises(ValidationError) as exc:
        plan_reanchor(root, {"kind": "document", "path": "plan/bare.md", "source": {}})
    assert exc.value.code == "staleness.reanchor_unsupported"
    (root / "plan" / "empty.md").write_text("", encoding="utf-8")
    with pytest.raises(ValidationError):
        plan_reanchor(root, {"kind": "document", "path": "plan/empty.md", "source": {}})
    # нестроковые элементы и чужие формы derived_from пропускаются
    (root / "plan" / "odd.md").write_text('---\nderived_from: "x"\n---\n', encoding="utf-8")
    odd = plan_reanchor(root, {"kind": "document", "path": "plan/odd.md",
                               "source": {"derived_from": [{"path": "a"}, "no-anchor"]}})
    assert odd["changes"] == [] and odd["unresolved"] == []


def test_drifted_dependents(root):
    anchors = _dataset(root)
    _owner(root, [anchors["whole"]])
    (root / "plan" / "y.md").write_text(
        f'---\nderived_from: ["{anchors["section"]}"]\n---\n', encoding="utf-8")
    (root / "plan" / "z.md").write_text(
        f'---\nderived_from: ["{anchors["pointer"]}"]\n---\n', encoding="utf-8")
    payload = {"documents": [{"path": f"plan/{name}.md", "format": "markdown"} for name in "xyz"]}
    assert drifted_dependents(root, payload, "ideas/x.md") == []
    _change_idea(root, "Текст.", "Иначе.")
    assert drifted_dependents(root, payload, "ideas/x.md") == ["plan/x.md", "plan/y.md"]
    digest, _ = fragment_hash(root, {"path": "ideas/x.md"})
    (root / "plan" / "y.md").write_text(
        f'---\nderived_from: ["{anchors["section"]}"]\nstale_acknowledged_at: "t"\n'
        f'stale_ack_hashes: ["{fragment_hash(root, {"path": "ideas/x.md", "section": "Суть"})[0]}"]\n---\n',
        encoding="utf-8")
    assert digest and drifted_dependents(root, payload, "ideas/x.md") == ["plan/x.md"]
