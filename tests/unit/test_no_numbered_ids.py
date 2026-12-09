"""Plan slug-ids-instead-of-numbers, критерий 1: the repository carries no ordinal ids any more.

No file is named ``bug-NNN-…``, ``design-qNN-…`` or ``adr/NNNN-….md``, and no ``BUG-NNN``,
``ADR-NNNN``, ``DESIGN-Qnn`` is left outside the mapping table, the documents about the numbering
itself, the lines that cite an older numbering (``HISTORICAL`` of the migration script) and the
examples listed below (plan §8).
"""
from __future__ import annotations

import importlib.util
import re
import subprocess
import sys
from pathlib import Path, PurePosixPath

REPO = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location("migrate_numbered_ids", REPO / "tools" / "migrate_numbered_ids.py")
mig = importlib.util.module_from_spec(SPEC)
sys.modules["migrate_numbered_ids"] = mig
SPEC.loader.exec_module(mig)

NUMBERED_NAME = re.compile(r"/bugs/(?:.+/)?(?:bug-\d{3}-|design-q\d{2}-)[^/]*$|/adr/\d{4}-[^/]*\.md$")

#: Placeholders and examples of other corpora that only look like ids (plan §8).
EXAMPLES = {
    "demo/projects/core/guides/markdown-knowledge-base.md": {"ADR-0042"},
    "demo/projects/todoc/plan/after/mcp-adapter.after.md": {"ADR-0042"},
    # the reproduction steps of the report quote the probe they ran
    "demo/projects/todoc/bugs/archive/bug-template-h1-placeholder.md": {"BUG-999"},
}


def _tracked() -> list[str]:
    out = subprocess.run(["git", "-c", "core.quotepath=off", "ls-files"], cwd=REPO, check=True,
                         capture_output=True, text=True).stdout
    return [line for line in out.splitlines() if line and (REPO / line).is_file()]


def test_no_numbered_file_names():
    named = [rel for rel in _tracked() if rel.startswith("demo/projects/") and NUMBERED_NAME.search(rel)]
    assert named == []


def test_no_numbered_mentions():
    historical = [re.compile(p) for p in mig.HISTORICAL]
    left = []
    for rel in _tracked():
        if (rel.startswith(mig.SKIP_PREFIXES) or rel in mig.KEEP_NUMBERS
                or PurePosixPath(rel).suffix not in mig.TEXT_SUFFIXES):
            continue
        try:
            text = (REPO / rel).read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        for lineno, line in enumerate(text.splitlines(), 1):
            tokens = set(mig.LEGACY_ONE.findall(line)) - EXAMPLES.get(rel, set())
            if (tokens and not line.lstrip().startswith("legacy_id:")
                    and not any(p.search(line) for p in historical)):
                left.append(f"{rel}:{lineno}: {sorted(tokens)}")
    assert left == [], "\n".join(left)
