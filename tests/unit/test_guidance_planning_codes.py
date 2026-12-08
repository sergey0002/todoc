"""Every ``planning.*`` and flow role code has its own guidance (wave 18, tasks 3 and 5)."""
from todoc.application import planning
from todoc.output.guidance import _catalog, guidance_for

FALLBACK = _catalog()["usage.error"]


FLOW_ROLE_CODES = ("agent_flow.agent_unknown", "agent_flow.ask_user_subagent")


def test_every_planning_code_has_own_guidance():
    catalog = _catalog()
    for code in (*planning.CODES, *FLOW_ROLE_CODES):
        assert code in catalog, code
        item = guidance_for([{"code": code, "severity": "warning"}], codes=[code])["items"][0]
        assert item["hint"] != FALLBACK and item["hint"].strip(), code


def test_planning_guidance_names_the_fix():
    catalog = _catalog()
    assert "suggested_fixes" in catalog["planning.task_misplaced"]["hint"]
    assert "location.field" in catalog["planning.task_ref_unresolved"]["hint"]
