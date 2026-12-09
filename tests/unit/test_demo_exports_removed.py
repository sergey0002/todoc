"""Wave 1 of plan ``agent-friendly-product-spec``: the demo keeps no export copies.

Exports are printed in the command response (``interop export``); ``--write`` writes only
outside the dataset. So the demo has no ``exports`` folders, no ``export`` doc type and no
front-matter rule assigning it; archived documents are history and are not checked.
"""
import json
import re
from pathlib import Path

DEMO = Path(__file__).resolve().parents[2] / "demo"
DOC_TYPE_EXPORT = re.compile(r"^doc_type:\s*[\"']?export[\"']?\s*$", re.M)


def front_matter(text: str) -> str:
    if not text.startswith("---\n"):
        return ""
    end = text.find("\n---", 4)
    return text[4:end] if end != -1 else ""


def test_no_exports_folders():
    assert not [p for p in DEMO.rglob("exports") if p.is_dir()]


def test_no_export_doc_type_and_rule():
    assert not (DEMO / ".todoc" / "doc_types" / "export").exists()
    rules = json.loads((DEMO / ".todoc" / "rules" / "document-rules.json").read_text(encoding="utf-8"))
    assert not [r for r in rules["rules"] if (r.get("assign") or {}).get("doc_type") == "export"]


def test_no_live_document_declares_export_type():
    offenders = []
    for md in (DEMO / "projects").rglob("*.md"):
        rel = md.relative_to(DEMO).as_posix()
        if "/archive/" in rel:
            continue
        if DOC_TYPE_EXPORT.search(front_matter(md.read_text(encoding="utf-8"))):
            offenders.append(rel)
    assert offenders == []
