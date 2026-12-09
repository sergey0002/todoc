# tests/unit/test_identity.py — слаг-идентификатор документа (план slug-ids-instead-of-numbers, задача 1):
# форма слага, разбор имени файла, область уникальности, форма объявления identity.
import pytest

from todoc.adapters.formats.markdown import doc_from_payload, doc_to_payload, parse_markdown
from todoc.application.identity import (collect_identifiers, find_identifier, identifier_value, identity_issues,
                                        identity_specs)
from todoc.domain.identity import SLUG_MAX, IdentitySpec, identity_config_problems, slug_problem
from todoc.typing_system.descriptors import descriptor_diagnostics

BUG = {"prefix": ["bug-", "design-q-"], "scope": "dataset", "legacy_field": "legacy_id",
       "duplicate_status": "duplicate"}
ADR = {"prefix": "adr-", "scope": "project"}


def spec(value, type_id="bug_report"):
    return IdentitySpec.from_descriptor(type_id, {"identity": value})


def test_slug_from_archive_path_strips_prefix():
    bug = spec(BUG)
    path = "projects/todoc/bugs/archive/bug-docs-move-refuses-dot-folder.md"
    assert bug.identifier(path) == "bug-docs-move-refuses-dot-folder"
    assert bug.split(path) == ("bug-", "docs-move-refuses-dot-folder")
    assert bug.split("bugs/design-q-status-basis.md") == ("design-q-", "status-basis")
    assert bug.split("bugs/0001-old.md") == (None, "0001-old")


@pytest.mark.parametrize("slug", ["кириллица", "snake_case", "double--hyphen", "a" * (SLUG_MAX + 1),
                                  "", "-lead", "trail-", "Upper"])
def test_bad_slug_forms_refused(slug):
    assert slug_problem(slug) is not None


def test_good_slug_and_length_limit():
    assert slug_problem("docs-move-refuses-dot-folder") is None
    assert slug_problem("a" * SLUG_MAX) is None
    assert "60" in slug_problem("a" * 61)


def test_scope_dataset_and_project():
    bug, adr = spec(BUG), spec(ADR, "adr")
    assert bug.scope_key("projects/a/bugs/bug-x.md") == bug.scope_key("projects/b/bugs/bug-x.md") == ""
    assert adr.scope_key("projects/a/adr/adr-x.md") == "a"
    assert adr.scope_key("adr/adr-x.md") == ""
    docs = [("projects/a/adr/adr-x.md", "adr"), ("projects/b/adr/adr-x.md", "adr"),
            ("projects/a/bugs/bug-y.md", "bug_report"), ("projects/b/bugs/archive/bug-y.md", "bug_report"),
            ("projects/a/notes/n.md", "note")]
    groups = collect_identifiers({"adr": adr, "bug_report": bug}, docs)
    assert groups[("bug_report", "", "bug-y")] == ["projects/a/bugs/bug-y.md", "projects/b/bugs/archive/bug-y.md"]
    assert groups[("adr", "a", "adr-x")] == ["projects/a/adr/adr-x.md"]
    assert find_identifier({"adr": adr}, docs, "adr", "adr-x", "projects/b/adr/new.md") == ["projects/b/adr/adr-x.md"]
    assert find_identifier({"adr": adr}, docs, "adr", "adr-z", "projects/b/adr/new.md") == []


def test_name_for_keeps_given_prefix_or_takes_first():
    bug = spec(BUG)
    assert bug.prefixes == ("bug-", "design-q-")
    assert bug.name_for("x") == "bug-x"
    assert bug.name_for("design-q-x") == "design-q-x"
    assert bug.name_for("bug-x") == "bug-x"
    overlap = spec({"prefix": ["design-", "design-q-"]})
    assert overlap.split("design-q-x.md") == ("design-q-", "x")


def test_defaults_and_malformed_declaration():
    plain = spec({"prefix": "adr-"})
    assert (plain.scope, plain.legacy_field, plain.duplicate_status, plain.enforce) == ("project", None, None, True)
    assert spec({"prefix": "adr-", "enforce": False}).enforce is False
    assert plain.format == "markdown"
    assert IdentitySpec.from_descriptor("x", {"identity": {"prefix": "adr-"}, "format": "json"}).format == "json"
    assert spec({"scope": "dataset"}) is None
    assert IdentitySpec.from_descriptor("x", {}) is None
    assert identity_specs({"bug_report": {"identity": BUG}, "note": {}, "bad": "x", "broken": {"identity": 1}}) == {
        "bug_report": spec(BUG)}


def test_config_problems():
    assert identity_config_problems(BUG) == []
    assert identity_config_problems([]) == [
        "identity must be an object of prefix, scope, legacy_field, duplicate_status, enforce."]
    problems = identity_config_problems({"scope": "global", "extra": 1, "legacy_field": "", "enforce": "no"})
    assert any("unknown field 'extra'" in p for p in problems)
    assert any("identity.prefix" in p for p in problems)
    assert any("identity.scope" in p for p in problems)
    assert any("identity.legacy_field" in p for p in problems)
    assert any("identity.enforce" in p for p in problems)
    for bad in ("bug", "Bug-", [], ["bug-", 3], "bug_-"):
        assert any("identity.prefix" in p for p in identity_config_problems({"prefix": bad}))


def test_check_config_reports_identity_shape(tmp_path):
    base = {"schema_version": 1, "type_id": "bug_report", "version": "1", "kind": "doc_type",
            "description": "Баг.", "format": "markdown"}

    def messages(identity, **extra):
        return [d["message"] for d in descriptor_diagnostics(tmp_path, {}, "doc_type",
                                                             {**base, **extra, "identity": identity}, "t.json")]

    assert messages(BUG) == []
    assert any("identity.prefix" in m for m in messages({"scope": "dataset"}))
    assert any("identity.scope" in m for m in messages({"prefix": "bug-", "scope": "repo"}))
    assert messages(BUG, allowed_statuses=["open", "fixed"]) == [
        "identity.duplicate_status 'duplicate' is not in allowed_statuses."]
    assert messages(BUG, allowed_statuses=["open", "duplicate"]) == []
    entity = {**base, "kind": "entity_type", "identity": BUG}
    assert any("Unknown field 'identity'" in d["message"]
               for d in descriptor_diagnostics(tmp_path, {}, "entity_type", entity, "t.json"))


def test_identifier_value_forms():
    assert identifier_value("bug-x") == "bug-x"
    assert identifier_value("[[bug-x]]") == "bug-x"
    assert identifier_value("[[bug-x#summary|Баг]]") == "bug-x"
    assert identifier_value(" bugs/archive/bug-x.md ") == "bug-x"
    assert identifier_value("") is None
    assert identifier_value(7) is None


def _codes(issues):
    return sorted((i.code, i.path, i.severity) for i in issues)


def test_identity_issues_each_code():
    specs = {"bug_report": spec(BUG), "adr": spec(ADR, "adr")}
    docs = {
        "projects/a/bugs/bug-same-thing.md": ("bug_report", {"status": "open"}),
        "projects/b/bugs/archive/bug-same-thing.md": ("bug_report", {"status": "fixed"}),
        "projects/a/bugs/bug-Bad_Slug.md": ("bug_report", {}),
        "projects/a/adr/0001-files.md": ("adr", {}),
        "projects/a/bugs/bug-dup-missing.md": ("bug_report", {"status": "duplicate"}),
        "projects/a/bugs/bug-dup-blank.md": ("bug_report", {"status": "duplicate", "duplicate_of": " "}),
        "projects/a/bugs/bug-dup-self.md": ("bug_report", {"status": "duplicate", "duplicate_of": "bug-dup-self"}),
        "projects/a/bugs/bug-dup-ghost.md": ("bug_report", {"status": "duplicate", "duplicate_of": "[[bug-ghost]]"}),
        "projects/a/bugs/bug-dup-shape.md": ("bug_report", {"status": "duplicate", "duplicate_of": ["x"]}),
        "projects/a/bugs/bug-dup-ok.md": ("bug_report", {"status": "duplicate",
                                                         "duplicate_of": "[[bug-same-thing]]"}),
    }
    mentions = {"projects/a/notes/n.md": [("bug-no-such-report", 3, 5), ("bug-same-thing", 4, 1),
                                          ("review-first-cas", 5, 1), ("adr-has-file-elsewhere", 6, 1),
                                          ("bug-x-Y", 7, 1)]}
    issues = identity_issues(specs, docs, mentions, {"adr-has-file-elsewhere", "bug-same-thing"})
    assert _codes(issues) == sorted([
        ("identity.duplicate", "projects/a/bugs/bug-same-thing.md", "error"),
        ("identity.duplicate", "projects/b/bugs/archive/bug-same-thing.md", "error"),
        ("identity.slug_invalid", "projects/a/bugs/bug-Bad_Slug.md", "error"),
        ("identity.prefix_missing", "projects/a/adr/0001-files.md", "error"),
        ("identity.duplicate_of_missing", "projects/a/bugs/bug-dup-missing.md", "error"),
        ("identity.duplicate_of_missing", "projects/a/bugs/bug-dup-blank.md", "error"),
        ("identity.duplicate_of_unresolved", "projects/a/bugs/bug-dup-self.md", "error"),
        ("identity.duplicate_of_unresolved", "projects/a/bugs/bug-dup-ghost.md", "error"),
        ("identity.duplicate_of_unresolved", "projects/a/bugs/bug-dup-shape.md", "error"),
        ("identity.mention_unresolved", "projects/a/notes/n.md", "warning"),
    ])
    duplicate = next(i for i in issues if i.code == "identity.duplicate")
    assert "projects/b/bugs/archive/bug-same-thing.md" in duplicate.message
    mention = next(i for i in issues if i.code == "identity.mention_unresolved")
    assert mention.location == {"line": 3, "column": 5} and mention.evidence == "bug-no-such-report"


def test_enforce_false_downgrades_to_warning():
    specs = {"adr": spec({**ADR, "enforce": False}, "adr")}
    issues = identity_issues(specs, {"projects/a/adr/0001-x.md": ("adr", {})}, {}, set())
    assert _codes(issues) == [("identity.prefix_missing", "projects/a/adr/0001-x.md", "warning")]


def test_no_duplicate_status_means_no_duplicate_of_check():
    specs = {"adr": spec(ADR, "adr")}
    assert identity_issues(specs, {"adr/adr-x.md": ("adr", {"status": "duplicate"})}, {}, set()) == []


def test_markdown_mentions_skip_code_links_and_paths():
    text = ("---\ntitle: x\n---\n# T\n"
            "See bug-docs-move-refuses-dot-folder and `bug-in-code-span` and [[bug-wiki-link-x]].\n"
            "Path bugs/bug-path-like-x.md, [bug-link-text-x](../bugs/bug-dest-x.md) <https://a.b/bug-auto-x>\n"
            "review-first-cas. #bug-anchor-x-y bug-fix\n"
            "```\nbug-in-fence-x\n```\n")
    doc = parse_markdown(text)
    assert doc.mentions == [("bug-docs-move-refuses-dot-folder", 5, 5), ("bug-link-text-x", 6, 32),
                            ("review-first-cas", 7, 1)]
    assert doc_from_payload(doc_to_payload(doc)).mentions == doc.mentions
    assert parse_markdown(text, include_links=False).mentions == []
