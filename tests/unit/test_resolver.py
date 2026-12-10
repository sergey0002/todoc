from todoc.typing_system.resolver import RESERVED_DIR_TYPES, glob_match, glob_to_regex, literal_segments, resolve_type


def test_glob_star_does_not_cross_slash():
    assert glob_match("*.md", "a.md")
    assert not glob_match("*.md", "sub/a.md")


def test_glob_double_star_zero_or_more():
    assert glob_match("**/plan", "plan")
    assert glob_match("**/plan", "a/b/plan")
    assert glob_match("**/*.md", "a.md")
    assert glob_match("**/*.md", "x/y/a.md")


def test_glob_question_and_leading_slash():
    assert glob_match("/a?.md", "ab.md")
    assert not glob_match("/a?.md", "a/b.md")


def test_glob_to_regex_compiles():
    assert glob_to_regex("a/b").match("a/b")
    assert not glob_to_regex("a/b").match("a/c")


def test_literal_segments():
    assert literal_segments("**/adr/*.md") == 1
    assert literal_segments("a/b/c") == 3


def test_resolve_by_glob_rule():
    rules = [{"id": "r1", "match": {"kind": "file", "glob": "**/adr/*.md"}, "assign": {"doc_type": "adr"}, "priority": 50}]
    doc_type, source, conflicts = resolve_type(rules, "x/adr/a.md", "a.md", None, "doc_type", {}, "unknown")
    assert doc_type == "adr"
    assert source == "rule:r1"
    assert conflicts == []


def test_resolve_by_front_matter():
    rules = [{"id": "g", "match": {"kind": "file", "front_matter": {"doc_type": "glossary-entry"}}, "assign": {"doc_type": "glossary-entry"}, "priority": 200}]
    doc_type, source, _ = resolve_type(rules, "x.md", "x.md", {"doc_type": "glossary-entry"}, "doc_type", {}, "unknown")
    assert doc_type == "glossary-entry"
    assert source == "rule:g"


def test_resolve_front_matter_miss():
    """bug-fm-doc-type-unknown: явный doc_type в front matter выше правил датасета — «other» резолвится как объявлено."""
    rules = [{"id": "g", "match": {"kind": "file", "front_matter": {"doc_type": "glossary-entry"}}, "assign": {"doc_type": "glossary-entry"}, "priority": 200}]
    doc_type, source, _ = resolve_type(rules, "x.md", "x.md", {"doc_type": "other"}, "doc_type", {}, "unknown")
    assert doc_type == "other"
    assert source == "front-matter"


def test_resolve_rule_agreeing_with_explicit_keeps_rule_source():
    """Явное объявление совпало с fm-правилом — значение то же, источник остаётся правилом."""
    rules = [{"id": "g", "match": {"kind": "file", "front_matter": {"doc_type": "note"}}, "assign": {"doc_type": "note"}, "priority": 200}]
    doc_type, source, _ = resolve_type(rules, "x.md", "x.md", {"doc_type": "note"}, "doc_type", {}, "unknown")
    assert (doc_type, source) == ("note", "rule:g")


def test_resolve_reserved():
    doc_type, source, _ = resolve_type([], "a/plan", "plan", None, "dir_type", RESERVED_DIR_TYPES, "unknown")
    assert doc_type == "plan"
    assert source == "reserved"


def test_resolve_default():
    doc_type, source, _ = resolve_type([], "a/b.md", "b.md", None, "doc_type", {}, "unknown")
    assert doc_type == "unknown"
    assert source == "default"


def test_resolve_priority_wins():
    rules = [
        {"id": "low", "match": {"kind": "file", "glob": "**/*.md"}, "assign": {"doc_type": "note"}, "priority": 10},
        {"id": "high", "match": {"kind": "file", "glob": "**/adr/*.md"}, "assign": {"doc_type": "adr"}, "priority": 50},
    ]
    doc_type, source, _ = resolve_type(rules, "x/adr/a.md", "a.md", None, "doc_type", {}, "unknown")
    assert doc_type == "adr"
    assert source == "rule:high"


def test_resolve_tie_ambiguous():
    rules = [
        {"id": "a", "match": {"kind": "file", "glob": "**/*.md"}, "assign": {"doc_type": "note"}, "priority": 10},
        {"id": "b", "match": {"kind": "file", "glob": "**/*.md"}, "assign": {"doc_type": "adr"}, "priority": 10},
    ]
    doc_type, source, conflicts = resolve_type(rules, "x.md", "x.md", None, "doc_type", {}, "unknown")
    assert doc_type == "unknown"
    assert source == "ambiguous"
    assert sorted(conflicts) == ["a", "b"]


def test_resolve_tie_same_assign_ok():
    rules = [
        {"id": "a", "match": {"kind": "file", "glob": "**/*.md"}, "assign": {"doc_type": "note"}, "priority": 10},
        {"id": "b", "match": {"kind": "file", "glob": "**/*.md"}, "assign": {"doc_type": "note"}, "priority": 10},
    ]
    doc_type, source, conflicts = resolve_type(rules, "x.md", "x.md", None, "doc_type", {}, "unknown")
    assert doc_type == "note"
    assert conflicts == []


def test_resolve_directory_basename():
    rules = [{"id": "d", "match": {"kind": "directory", "basename": ".research"}, "assign": {"dir_type": "research"}, "priority": 100}]
    dir_type, source, _ = resolve_type(rules, "a/.research", ".research", None, "dir_type", {}, "unknown")
    assert dir_type == "research"
    assert source == "rule:d"


def test_resolve_directory_glob():
    rules = [{"id": "d", "match": {"kind": "directory", "glob": "**/plan"}, "assign": {"dir_type": "plan"}, "priority": 100}]
    dir_type, source, _ = resolve_type(rules, "a/plan", "plan", None, "dir_type", {}, "unknown")
    assert dir_type == "plan"
    assert source == "rule:d"


def test_resolve_unknown_kind_no_match():
    rules = [{"id": "x", "match": {"kind": "other"}, "assign": {"doc_type": "note"}, "priority": 1}]
    doc_type, source, _ = resolve_type(rules, "x.md", "x.md", None, "doc_type", {}, "unknown")
    assert doc_type == "unknown"
    assert source == "default"


# --- wave 18: folder type by its same-named main document (match.main_doc_type) ---

_PLAN_FOLDER_RULE = {"id": "plan-folder", "match": {"kind": "directory", "main_doc_type": "plan"},
                     "assign": {"dir_type": "plan_folder"}, "priority": 100}
_PLAN_GLOB_RULE = {"id": "reserved-plan", "match": {"kind": "directory", "glob": "**/plan"},
                   "assign": {"dir_type": "plan"}, "priority": 100}
_X_BASENAME_RULE = {"id": "x-name", "match": {"kind": "directory", "basename": "x"},
                    "assign": {"dir_type": "other"}, "priority": 100}


def test_main_doc_type_rule_matches():
    assert resolve_type([_PLAN_FOLDER_RULE], "plan/x", "x", None, "dir_type", RESERVED_DIR_TYPES,
                        main_doc_type="plan") == ("plan_folder", "rule:plan-folder", [])


def test_main_doc_type_other_type_no_match():
    assert resolve_type([_PLAN_FOLDER_RULE], "ideas/x", "x", None, "dir_type", {},
                        main_doc_type="idea")[0] == "unknown"


def test_main_doc_type_missing_main_no_match():
    assert resolve_type([_PLAN_FOLDER_RULE], "plan/x", "x", None, "dir_type", {})[0] == "unknown"
    assert resolve_type([_PLAN_FOLDER_RULE, _PLAN_GLOB_RULE], "plan", "plan", None, "dir_type", {},
                        main_doc_type=None)[0] == "plan"


def test_main_doc_type_beats_basename_same_priority():
    assert resolve_type([_X_BASENAME_RULE, _PLAN_FOLDER_RULE], "plan/x", "x", None, "dir_type", {},
                        main_doc_type="plan")[0] == "plan_folder"


def test_main_doc_type_non_string_no_match():
    rule = {**_PLAN_FOLDER_RULE, "match": {"kind": "directory", "main_doc_type": ["plan"]}}
    assert resolve_type([rule], "plan/x", "x", None, "dir_type", {}, main_doc_type="plan")[0] == "unknown"


# --- Wave 18: close the remaining branches of resolver.py (100% lines and branches) ---

def _rule(match, value="x", rid="r"):
    return {"id": rid, "match": match, "assign": {"dir_type": value}, "priority": 100}


def test_glob_double_star_without_slash():
    assert glob_match("a**", "a/b/c")
    assert glob_match("**", "anything/at/all")


def test_glob_project_relative_match():
    rules = [_rule({"kind": "directory", "glob": "notes/deep"}, "deep")]
    assert resolve_type(rules, "projects/p/notes/deep", "deep", None, "dir_type", {}, "u")[0] == "deep"


def test_directory_rule_without_known_key_no_match():
    rules = [_rule({"kind": "directory", "unknown": 1}, "nope")]
    assert resolve_type(rules, "a", "a", None, "dir_type", {}, "u")[0] == "u"


def test_file_front_matter_rule_edge_cases():
    fm_rule = {"id": "f", "match": {"kind": "file", "front_matter": {"kind": "x"}},
               "assign": {"doc_type": "y"}, "priority": 100}
    bad_rule = {"id": "b", "match": {"kind": "file", "front_matter": "kind"},
                "assign": {"doc_type": "z"}, "priority": 100}
    assert resolve_type([fm_rule], "a.md", "a.md", None, "doc_type", {}, "u")[0] == "u"
    assert resolve_type([bad_rule], "a.md", "a.md", {"kind": "x"}, "doc_type", {}, "u")[0] == "u"
    assert resolve_type([fm_rule], "a.md", "a.md", {"kind": "x"}, "doc_type", {}, "u")[0] == "y"


def test_front_matter_blank_assign_is_not_explicit():
    rules = [_rule({"kind": "directory", "basename": "a"}, "ruled")]
    assert resolve_type(rules, "a", "a", {"dir_type": "  "}, "dir_type", {}, "u")[0] == "ruled"
    assert resolve_type(rules, "a", "a", {"dir_type": 5}, "dir_type", {}, "u")[0] == "ruled"


def test_rules_that_never_match():
    rules = [_rule({"kind": "directory", "glob": "nowhere/**"}, "g"),
             {"id": "f", "match": {"kind": "file", "basename": "a.md"}, "assign": {"dir_type": "f"}, "priority": 100},
             {"id": "k", "match": {"kind": "other"}, "assign": {"dir_type": "k"}, "priority": 100}]
    assert resolve_type(rules, "projects/p/a", "a", None, "dir_type", {}, "u")[0] == "u"
    assert resolve_type(rules, "a.md", "a.md", None, "dir_type", {}, "u")[0] == "u"
