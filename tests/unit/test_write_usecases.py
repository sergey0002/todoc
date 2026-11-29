"""Stage 11 — write-side use-cases (docs new, metadata patches)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from todoc.application.write import (
    execute_metadata_patch,
    load_patch_file,
    plan_document_creation,
    rel_todoc,
    resolve_document_template,
    slugify,
    utc_date,
)
from todoc.errors import ValidationError
import todoc.application.write as _write_module

_orig_create = _write_module.create_document_plan
_orig_rewrite = _write_module.rewrite_markdown_attributes


# --- slugify / utc_date -------------------------------------------------------


def test_slugify_latin() -> None:
    assert slugify("Hello World") == "hello-world"


def test_slugify_cyrillic_translit() -> None:
    assert slugify("Привет мир") == "privet-mir"


def test_slugify_empty_falls_back() -> None:
    assert slugify("!!!") == "untitled"


def test_utc_date_format() -> None:
    date = utc_date()
    assert len(date) == 10 and date[4] == "-" and date[7] == "-"


def test_rel_todoc_inside_root(tmp_path: Path) -> None:
    inside = tmp_path / ".todoc" / "types" / "a.json"
    assert rel_todoc(tmp_path, inside) == ".todoc/types/a.json"


def test_rel_todoc_outside_root(tmp_path: Path) -> None:
    outside = tmp_path / "other.json"
    assert rel_todoc(tmp_path, outside) == str(outside)


# --- resolve_document_template ----------------------------------------------


def test_resolve_template_none(tmp_path: Path) -> None:
    result = resolve_document_template(tmp_path, {}, None, None, {})
    assert result == (None, None, "none")


def test_resolve_template_unknown_type(tmp_path: Path) -> None:
    with pytest.raises(ValidationError) as exc:
        resolve_document_template(tmp_path, {}, "ghost", None, {})
    assert exc.value.code == "types.unknown"


def test_resolve_template_file_missing(tmp_path: Path) -> None:
    with pytest.raises(ValidationError) as exc:
        resolve_document_template(tmp_path, {}, None, "ghost.md", {})
    assert exc.value.code == "types.template_missing"


def test_resolve_template_file(tmp_path: Path) -> None:
    (tmp_path / "t.md").write_text("# t\n", encoding="utf-8")
    type_id, text, source = resolve_document_template(tmp_path, {}, None, "t.md", {})
    assert type_id is None and text == "# t\n" and source == "t.md"


def test_resolve_template_by_type_id(tmp_path: Path) -> None:
    dataset = {"dataset_id": "ds"}
    (tmp_path / ".todoc" / "doc_types" / "note").mkdir(parents=True)
    (tmp_path / ".todoc" / "doc_types" / "note" / "template.md").write_text("# note\n", encoding="utf-8")
    type_id, text, source = resolve_document_template(
        tmp_path, {"note": {"type_id": "note", "template": "template.md"}}, "note", None, dataset)
    assert type_id == "note" and text == "# note\n" and source.startswith(".todoc/")


# --- load_patch_file ---------------------------------------------------------


def test_load_patch_file_valid(tmp_path: Path) -> None:
    path = tmp_path / "patch.json"
    path.write_text(json.dumps({"metadata": {"x": 1}}), encoding="utf-8")
    assert load_patch_file(str(path)) == {"metadata": {"x": 1}}


def test_load_patch_file_invalid_json(tmp_path: Path) -> None:
    path = tmp_path / "patch.json"
    path.write_text("{not json", encoding="utf-8")
    with pytest.raises(ValidationError) as exc:
        load_patch_file(str(path))
    assert exc.value.code == "edit.invalid_patch"


def test_load_patch_file_non_object(tmp_path: Path) -> None:
    path = tmp_path / "patch.json"
    path.write_text("[1,2]", encoding="utf-8")
    with pytest.raises(ValidationError):
        load_patch_file(str(path))


def test_load_patch_file_missing(tmp_path: Path) -> None:
    from todoc.errors import TodocError
    with pytest.raises(TodocError):
        load_patch_file(str(tmp_path / "missing.json"))


# --- plan_document_creation --------------------------------------------------


def _base_args(tmp_path: Path, **overrides):
    args = dict(
        dataset_id="ds", dataset={"dataset_id": "ds"}, registry_types={}, title="T",
        rel="inbox/t.md", is_json=False, type_id=None, template_text=None,
        extra={}, schemas=[], slug="t", today="2026-11-28", template_is_path=False,
    )
    args.update(overrides)
    return args


def test_plan_document_creation_markdown(tmp_path: Path) -> None:
    plan, metadata = plan_document_creation(**_base_args(tmp_path))
    assert plan.target_path == "inbox/t.md"
    assert metadata["title"] == "T"
    assert plan.expected_hash is None


def test_plan_document_creation_json(tmp_path: Path) -> None:
    plan, metadata = plan_document_creation(**_base_args(tmp_path, rel="inbox/t.json", is_json=True))
    assert metadata["id"] == "doc:inbox/t.json"
    assert plan.expected_hash is None


def test_plan_document_creation_invalid_json_template(tmp_path: Path) -> None:
    with pytest.raises(ValidationError) as exc:
        plan_document_creation(**_base_args(tmp_path, rel="inbox/t.json", is_json=True,
                                            template_text="{bad", template_is_path=True))
    assert exc.value.code == "types.template_invalid"


def test_plan_document_creation_status_not_allowed(tmp_path: Path) -> None:
    registry = {"note": {"type_id": "note", "allowed_statuses": ["active", "draft"]}}
    with pytest.raises(ValidationError) as exc:
        plan_document_creation(**_base_args(tmp_path, type_id="note", registry_types=registry,
                                            extra={"status": "archived"}))
    assert exc.value.code == "docs.status_not_allowed"


def test_plan_document_creation_schema_violation(tmp_path: Path) -> None:
    schema = {"type": "object", "properties": {"status": {"enum": ["active", "draft"]}}}
    with pytest.raises(ValidationError) as exc:
        plan_document_creation(**_base_args(tmp_path, type_id=None, extra={"status": "archived"},
                                            schemas=[(schema, "schema")]))
    assert exc.value.code == "document.schema_violation"


def test_plan_document_creation_extra_markdown_rewrite(tmp_path: Path) -> None:
    plan, metadata = plan_document_creation(**_base_args(tmp_path, extra={"tags": ["x"]}))
    assert metadata["tags"] == ["x"]
    assert "tags" in plan.new_content


def test_execute_metadata_patch_preview(tmp_path: Path) -> None:
    import hashlib
    (tmp_path / "inbox").mkdir()
    content = "---\ntitle: A\n---\n\n# A\n\nbody\n"
    (tmp_path / "inbox" / "a.md").write_text(content, encoding="utf-8")
    entry = {"path": "inbox/a.md", "hash": "sha256:" + hashlib.sha256(content.encode("utf-8")).hexdigest()}
    schemas = [({"type": "object"}, "schema")]
    execute_metadata_patch(tmp_path, "ds", entry, "markdown", [{"op": "set", "field": "title", "value": "New title"}], schemas,
                           None, None, "json", None, False, schema_path="schema",
                           check_meta_fields=lambda *a: [])


def test_execute_metadata_patch_requires_hash(tmp_path: Path) -> None:
    import hashlib
    (tmp_path / "inbox").mkdir()
    content = "---\ntitle: A\n---\n\n# A\n"
    (tmp_path / "inbox" / "a.md").write_text(content, encoding="utf-8")
    entry = {"path": "inbox/a.md", "hash": "sha256:" + hashlib.sha256(content.encode("utf-8")).hexdigest()}
    from todoc.errors import TodocError
    with pytest.raises(TodocError):
        execute_metadata_patch(tmp_path, "ds", entry, "markdown", [{"op": "set", "field": "title", "value": "T"}],
                               [({"type": "object"}, "schema")], None, None, "json", None, True,
                               schema_path="schema", check_meta_fields=lambda *a: [])


def test_execute_metadata_patch_stale_hash(tmp_path: Path) -> None:
    import hashlib
    (tmp_path / "inbox").mkdir()
    content = "---\ntitle: A\n---\n\n# A\n"
    (tmp_path / "inbox" / "a.md").write_text(content, encoding="utf-8")
    entry = {"path": "inbox/a.md", "hash": "sha256:" + hashlib.sha256(content.encode("utf-8")).hexdigest()}
    from todoc.errors import ConflictError
    with pytest.raises(ConflictError):
        execute_metadata_patch(tmp_path, "ds", entry, "markdown", [{"op": "set", "field": "title", "value": "T"}],
                               [({"type": "object"}, "schema")], None, None, "json", "wrong", False,
                               schema_path="schema", check_meta_fields=lambda *a: [])


def test_resolve_template_type_without_template(tmp_path: Path) -> None:
    result = resolve_document_template(tmp_path, {"note": {"type_id": "note"}}, "note", None,
                                       {"dataset_id": "ds"})
    assert result == ("note", None, "type-without-template")


def test_resolve_template_declared_but_missing(tmp_path: Path) -> None:
    with pytest.raises(ValidationError) as exc:
        resolve_document_template(tmp_path, {"note": {"type_id": "note", "template": "t.md"}},
                                  "note", None, {"dataset_id": "ds"})
    assert exc.value.code == "types.template_missing"


def test_plan_document_creation_json_with_type(tmp_path: Path) -> None:
    plan, metadata = plan_document_creation(**_base_args(
        tmp_path, rel="inbox/t.json", is_json=True, type_id="note"))
    assert metadata["doc_type"] == "note"


def test_execute_metadata_patch_check_meta_fields_findings(tmp_path: Path) -> None:
    import hashlib
    (tmp_path / "inbox").mkdir()
    content = "---\ntitle: A\n---\n\n# A\n"
    (tmp_path / "inbox" / "a.md").write_text(content, encoding="utf-8")
    entry = {"path": "inbox/a.md", "hash": "sha256:" + hashlib.sha256(content.encode("utf-8")).hexdigest()}

    def findings(*args):
        return [type("F", (), {"message": "bad field", "code": "metadata.unknown_field"})()]

    with pytest.raises(ValidationError) as exc:
        execute_metadata_patch(tmp_path, "ds", entry, "markdown",
                               [{"op": "set", "field": "title", "value": "B"}],
                               [({"type": "object"}, "other")], None, None, "json", None, False,
                               schema_path="schema", check_meta_fields=findings)
    assert exc.value.code == "metadata.unknown_field"


def test_execute_metadata_patch_apply(tmp_path: Path) -> None:
    import hashlib
    (tmp_path / "inbox").mkdir()
    content = "---\ntitle: A\n---\n\n# A\n"
    (tmp_path / "inbox" / "a.md").write_text(content, encoding="utf-8")
    entry = {"path": "inbox/a.md", "hash": "sha256:" + hashlib.sha256(content.encode("utf-8")).hexdigest()}
    # compute the hash that plan_metadata_patch will report as expected
    import io
    from contextlib import redirect_stdout
    from todoc.application.metadata_patch import plan_metadata_patch
    plan, _previous, _attributes = plan_metadata_patch(
        tmp_path, "ds", entry, "markdown",
        [{"op": "set", "field": "title", "value": "B"}], [({"type": "object"}, "schema")])
    expected = plan.expected_hash
    with redirect_stdout(io.StringIO()):
        execute_metadata_patch(tmp_path, "ds", entry, "markdown",
                               [{"op": "set", "field": "title", "value": "B"}],
                               [({"type": "object"}, "schema")], None, None, "json", expected, True,
                               schema_path="schema", check_meta_fields=lambda *a: [])
    updated = (tmp_path / "inbox" / "a.md").read_text(encoding="utf-8")
    assert "B" in updated


def test_execute_metadata_patch_without_checker(tmp_path: Path) -> None:
    import hashlib
    (tmp_path / "inbox").mkdir()
    content = "---\ntitle: A\n---\n\n# A\n"
    (tmp_path / "inbox" / "a.md").write_text(content, encoding="utf-8")
    entry = {"path": "inbox/a.md", "hash": "sha256:" + hashlib.sha256(content.encode("utf-8")).hexdigest()}
    execute_metadata_patch(tmp_path, "ds", entry, "markdown",
                           [{"op": "set", "field": "title", "value": "B"}],
                           [({"type": "object"}, "other")], None, None, "json", None, False,
                           schema_path="schema")


def test_resolve_template_template_is_type_id(tmp_path: Path) -> None:
    dataset = {"dataset_id": "ds"}
    type_id, text, source = resolve_document_template(tmp_path, {"note": {"type_id": "note"}}, None, "note", dataset)
    assert type_id == "note" and text is None and source == "type-without-template"


def test_plan_document_creation_json_no_template(tmp_path: Path) -> None:
    plan, metadata = plan_document_creation(**_base_args(
        tmp_path, rel="inbox/t.json", is_json=True, template_is_path=False))
    assert plan.new_content.startswith("{\n  \"meta\"")
    assert metadata["id"] == "doc:inbox/t.json"


def test_execute_metadata_patch_checker_no_findings(tmp_path: Path) -> None:
    import hashlib
    (tmp_path / "inbox").mkdir()
    content = "---\ntitle: A\n---\n\n# A\n"
    (tmp_path / "inbox" / "a.md").write_text(content, encoding="utf-8")
    entry = {"path": "inbox/a.md", "hash": "sha256:" + hashlib.sha256(content.encode("utf-8")).hexdigest()}
    execute_metadata_patch(tmp_path, "ds", entry, "markdown",
                           [{"op": "set", "field": "title", "value": "B"}],
                           [({"type": "object"}, "other")], None, None, "json", None, False,
                           schema_path="schema", check_meta_fields=lambda *a: [])


def test_plan_document_creation_json_valid_template(tmp_path: Path) -> None:
    plan, metadata = plan_document_creation(**_base_args(
        tmp_path, rel="inbox/t.json", is_json=True, template_text='{"k": 1}', template_is_path=True))
    assert metadata["id"] == "doc:inbox/t.json"
    assert '"k": 1' in plan.new_content


def test_plan_document_creation_markdown_unrepresentable(tmp_path: Path) -> None:
    # a list attribute is representable, but an attribute whose round-trip
    # changes normalization must be refused
    import copy
    import todoc.application.write as w
    from todoc.adapters.formats.markdown import parse_markdown

    class _Original:
        def __init__(self, front_matter):
            self.front_matter = front_matter

    original_fm = {"title": "T"}
    original_text = "---\ntitle: T\n---\n\nbody\n"
    fake_plan = type("P", (), {"new_content": original_text})()

    def fake_create(dataset, registry, type_id, title, rel, template_text, values):
        return fake_plan

    original_rewrite = w.rewrite_markdown_attributes
    def broken_rewrite(text, original, proposed):
        # produce content whose front matter does not round-trip to proposed
        return text.replace("title: T", "title: Changed")
    try:
        w.create_document_plan = fake_create
        w.rewrite_markdown_attributes = broken_rewrite
        with pytest.raises(ValidationError) as exc:
            plan_document_creation(**_base_args(tmp_path, extra={"title": "T"}))
        assert exc.value.code == "metadata.invalid_patch"
    finally:
        w.create_document_plan = _orig_create
        w.rewrite_markdown_attributes = original_rewrite
