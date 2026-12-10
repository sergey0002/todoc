"""bug-prompts-teach-deprecated-options: blanks, skills and entry pages teach canonical options, not deprecated synonyms (adr-deprecated-synonyms)."""
import re
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
TEACHING = ("demo/.todoc/doc_types", "demo/.todoc/entity_types", "demo/projects/core/harness",
            "src/todoc/data", "SKILL.md", "AGENTS.md", "README.md")
# `trace clear` has only --if-plan-hash (bug-cas-token-differs-docs-status-tags-set) — the one allowed spelling.
DEPRECATED = re.compile(r"--type [a-z_<\"]|--expected-hash|--if-plan-hash")


def _files():
    for rel in TEACHING:
        path = REPO / rel
        yield from ([path] if path.is_file() else sorted(p for p in path.rglob("*") if p.suffix in {".md", ".json"}))


def test_no_deprecated_option_spellings_in_teaching_texts():
    hits = [f"{p.relative_to(REPO)}:{n}" for p in _files()
            for n, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1)
            if DEPRECATED.search(line) and "trace clear" not in line]
    assert hits == []
