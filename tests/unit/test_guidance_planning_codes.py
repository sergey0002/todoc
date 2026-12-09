"""Every ``planning.*`` and flow role code has its own guidance (wave 18, tasks 3 and 5)."""
from todoc.application import planning
from todoc.output.guidance import _catalog, guidance_for

FALLBACK = _catalog()["usage.error"]


FLOW_ROLE_CODES = ("agent_flow.agent_unknown", "agent_flow.ask_user_subagent")


def test_every_planning_code_has_own_guidance():
    catalog = _catalog()
    for code in (*planning.CODES, *planning.SYNONYMS, *FLOW_ROLE_CODES):
        assert code in catalog, code
        item = guidance_for([{"code": code, "severity": "warning"}], codes=[code])["items"][0]
        assert item["hint"] != FALLBACK and item["hint"].strip(), code


def test_planning_guidance_names_the_fix():
    catalog = _catalog()
    assert "suggested_fixes" in catalog["planning.task_misplaced"]["hint"]
    assert "location.field" in catalog["planning.task_ref_unresolved"]["hint"]


def test_context_guidance_names_the_fix():
    catalog = _catalog()
    assert "todoc context --for" in catalog["context.subject_unresolved"]["hint"]
    assert "ЗАПОЛНИ" in catalog["context.placeholder"]["hint"]
    assert "stale --anchor" in catalog["context.anchor_unhashed"]["hint"]
    assert "context.too_long" in catalog["planning.context_too_long"]["hint"]
    for code in ("context.subject_unresolved", "context.placeholder", "context.too_long", "context.anchor_unhashed"):
        assert "process/context/context-verify" in catalog[code]["skills"], code
