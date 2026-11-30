import re
from pathlib import Path

from todoc.output.guidance import _catalog, guidance_for

SRC = Path(__file__).resolve().parents[2] / "src" / "todoc"
FALLBACK = _catalog()["usage.error"]


def emitted_codes() -> set[str]:
    codes: set[str] = set()
    for py in SRC.rglob("*.py"):
        codes |= set(re.findall(r'"((?:skills|attach)\.[a-z_]+)"', py.read_text(encoding="utf-8")))
    return codes


def test_every_skills_code_has_own_guidance():
    codes = emitted_codes()
    assert {"skills.not_found", "skills.path_exists", "attach.exists"} <= codes
    for code in sorted(codes):
        item = guidance_for([{"code": code, "severity": "error"}])["items"][0]
        assert item["hint"] != FALLBACK, code
        assert item["docs"] == ["doc:state-skills-vault"], code
