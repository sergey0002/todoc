"""Agent entry points stay consistent (BUG-089, BUG-091, BUG-092)."""
import re
import tomllib
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]


def _body(text: str) -> str:
    return re.sub(r"^---\n.*?\n---\n", "", text, count=1, flags=re.S).lstrip("\n")


def test_every_demo_doc_template_heading_uses_title():
    """BUG-089: the H1 of a starter template comes from --title, not from literal placeholders."""
    for template in sorted((REPO / "demo/.todoc/doc_types").glob("*/template.md")):
        heading = next(line for line in template.read_text(encoding="utf-8").splitlines() if line.startswith("# "))
        assert "{title}" in heading, f"{template.relative_to(REPO)}: {heading}"


def test_pytest_addopts_keep_the_summary_line():
    """BUG-091: `pytest -q` from AGENTS.md must still print «N passed»."""
    options = tomllib.loads((REPO / "pyproject.toml").read_text(encoding="utf-8"))["tool"]["pytest"]["ini_options"]
    assert "-q" not in str(options.get("addopts", "")).split()


def test_demo_skill_copy_matches_root_skill():
    """BUG-092: demo/projects/core/harness/skill/SKILL.md is a copy of SKILL.md (same body, references/ next to it)."""
    root = _body((REPO / "SKILL.md").read_text(encoding="utf-8"))  # references/ sits next to both copies
    copy = _body((REPO / "demo/projects/core/harness/skill/SKILL.md").read_text(encoding="utf-8"))
    assert copy == root


def test_sync_instructions_always_apply():
    """BUG-088: rules tell the agent to finalize with `todoc sync --apply`, never a bare preview."""
    for rel in ("AGENTS.md", "SKILL.md", "demo/projects/core/harness/skill/SKILL.md", "README.md"):
        text = (REPO / rel).read_text(encoding="utf-8")
        assert not re.search(r"todoc sync --root", text), rel
