"""``todoc plan bind``: attach ideas to a wave plan (plan bmad-wave-planning-skills, task 3).

One call does what an agent otherwise does by hand in three places: the idea ids go
into the plan's ``covers``, a current fragment anchor of each idea (whole file or one
section) goes into ``derived_from`` — replacing an older anchor on the same fragment —
and, optionally, each idea gets a new status. The front matter is rewritten through
``rewrite_markdown_attributes``: only the changed keys are re-serialised, the body and
every other line stay byte-for-byte.

Planning only: the CLI turns the result into write plans, hashes them for CAS and
applies them. Nothing here writes.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from todoc.adapters.formats.markdown import parse_markdown
from todoc.application.metadata_patch import rewrite_markdown_attributes
from todoc.application.staleness import anchors_for
from todoc.application.write import bump_front_matter_updated
from todoc.errors import ValidationError

#: Plan types a binding can target.
BIND_TARGETS: tuple[str, ...] = ("plan", "roadmap")


def _as_list(value: Any) -> list[str]:
    if isinstance(value, str):
        return [value] if value.strip() else []
    return [str(item) for item in value] if isinstance(value, list) else []


def plan_binding(root: Path, plan: dict[str, Any], ideas: list[dict[str, Any]],
                 section: str | None) -> dict[str, Any]:
    """New plan text plus what changed: ``covers_added``, ``anchors_added``, ``anchors_replaced``.

    ``plan`` and ``ideas`` are index entries. ``new_text`` is None when the plan already
    carries every id and every current anchor.
    """
    if plan.get("format") != "markdown" or plan["doc_type"].replace("-", "_") not in BIND_TARGETS:
        raise ValidationError(f"--plan must be a markdown plan or roadmap: {plan['document_id']}",
                              "plan.bind_not_plan")
    for idea in ideas:
        if idea.get("format") != "markdown" or idea["doc_type"] != "idea":
            raise ValidationError(f"--idea must be a markdown idea: {idea['document_id']}", "plan.bind_not_idea")
    text = (root / plan["path"]).read_bytes().decode("utf-8")
    original = dict(parse_markdown(text).front_matter)
    covers = _as_list(original.get("covers"))
    derived = _as_list(original.get("derived_from"))
    covers_added = [idea["document_id"] for idea in ideas if idea["document_id"] not in covers]
    anchors_added: list[str] = []
    replaced: list[dict[str, str]] = []
    for idea in ideas:
        anchor = anchors_for(root, idea["path"], section)
        fragment = anchor.rpartition("@")[0]
        if anchor in derived:
            continue
        old = next((item for item in derived if item.rpartition("@")[0] == fragment), None)
        if old is None:
            derived.append(anchor)
            anchors_added.append(anchor)
        else:
            derived[derived.index(old)] = anchor
            replaced.append({"old": old, "new": anchor})
    result: dict[str, Any] = {"covers_added": covers_added, "anchors_added": anchors_added,
                              "anchors_replaced": replaced, "new_text": None}
    if covers_added or anchors_added or replaced:
        proposed = dict(original, covers=covers + covers_added, derived_from=derived)
        result["new_text"], _bumped = bump_front_matter_updated(rewrite_markdown_attributes(text, original, proposed))
    return result
