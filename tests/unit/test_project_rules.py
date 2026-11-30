"""dir_type project, project-relative masks and init defaults (plan task 2, §4.1 B)."""
import json
from pathlib import Path

from todoc.config import DIR_TYPE_DESCRIPTIONS, default_directory_rules, init_dataset, load_dataset, load_rules
from todoc.typing_system.resolver import RESERVED_DIR_TYPES, resolve_type

DEMO = Path(__file__).resolve().parents[2] / "demo"


def _resolve(root: Path, path: str, kind: str = "dir_type") -> str:
    dir_rules, doc_rules = load_rules(root, load_dataset(root))
    rules = dir_rules if kind == "dir_type" else doc_rules
    reserved = RESERVED_DIR_TYPES if kind == "dir_type" else {}
    resolved, _source, conflicts = resolve_type(rules, path, Path(path).name, None, kind, reserved, "unknown")
    assert conflicts == []
    return resolved


def test_demo_projects_layout_types():
    assert _resolve(DEMO, "projects") == "projects"
    assert _resolve(DEMO, "projects/billing") == "project"
    assert _resolve(DEMO, "projects/billing/harness") == "harness"
    assert _resolve(DEMO, "projects/billing/specs") == _resolve(DEMO, "specs")


def test_demo_document_masks_apply_inside_a_project():
    for flat in ("specs/a.md", "bugs/b.md", "glossary/term.md", "ops/runbooks/r.md"):
        assert _resolve(DEMO, f"projects/billing/{flat}", "doc_type") == _resolve(DEMO, flat, "doc_type") != "unknown"


def test_container_masks_stay_root_only():
    # A nested projects/ folder inside a project is not a container, its child not a project.
    assert _resolve(DEMO, "projects/a/projects") != "projects"
    assert _resolve(DEMO, "projects/a/projects/b") != "project"


def test_anchored_mask_is_root_only(tmp_path):
    from todoc.typing_system.resolver import _glob_specificity

    assert _glob_specificity("/specs/**", "specs/a.md") == 1
    assert _glob_specificity("/specs/**", "projects/x/specs/a.md") is None
    assert _glob_specificity("specs/**", "projects/x/specs/a.md") == 1
    assert _glob_specificity("specs/**", "projects/x") is None
    assert _glob_specificity("projects/*", "projects/x/projects/y") is None


def test_fresh_dataset_has_projects_types(tmp_path):
    root = tmp_path / "kb"
    root.mkdir()
    init_dataset(root, dataset_id="dataset-projects")
    assert _resolve(root, "projects") == "projects"
    assert _resolve(root, "projects/billing") == "project"
    assert _resolve(root, "projects/billing/plan") == "plan"
    for type_id in ("projects", "project"):
        stub = json.loads((root / ".todoc" / "dir_types" / type_id / "type.json").read_text(encoding="utf-8"))
        assert stub["description"] == DIR_TYPE_DESCRIPTIONS[type_id]
    ids = {rule["id"] for rule in default_directory_rules()["rules"]}
    assert {"reserved-projects", "projects-subdirs"} <= ids
