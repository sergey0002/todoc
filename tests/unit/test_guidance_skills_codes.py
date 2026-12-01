import re
from pathlib import Path

from todoc.output.guidance import _catalog, guidance_for

REPO = Path(__file__).resolve().parents[2]
SRC = REPO / "src" / "todoc"
#: skill-manager modules todoc calls through its adapter: their codes reach todoc's envelope
PACKAGE = REPO / "packages" / "skill-manager" / "src" / "skill_manager"
ADAPTED = ("scan.py", "read.py", "fsio.py", "attach.py", "install.py", "lock.py")
#: specification checks of ``scan_vault(strict=True)``; todoc never runs the strict scan
STRICT_ONLY = {"skills.long_compatibility", "skills.bad_metadata", "skills.bad_allowed_tools", "skills.long_body",
               "skills.missing_reference"}
FALLBACK = _catalog()["usage.error"]


def emitted_codes() -> set[str]:
    codes: set[str] = set()
    for py in [*SRC.rglob("*.py"), *(PACKAGE / name for name in ADAPTED)]:
        codes |= set(re.findall(r'"((?:skills|attach)\.[a-z_]+)"', py.read_text(encoding="utf-8")))
    return codes - STRICT_ONLY


def test_every_skills_code_has_own_guidance():
    codes = emitted_codes()
    assert {"skills.not_found", "skills.path_exists", "attach.exists"} <= codes
    for code in sorted(codes):
        item = guidance_for([{"code": code, "severity": "error"}])["items"][0]
        assert item["hint"] != FALLBACK, code
        assert item["docs"] == ["doc:state-skills-vault"], code
