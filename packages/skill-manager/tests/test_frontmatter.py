"""Front matter parsers: the host YAML-lite copy and the multiline default parser."""

from skill_manager.frontmatter import parse_front_matter, parse_yaml_lite

CLAUDE = "---\nname: deploy\ndescription: >\n  Deploy the app.\n  Use when releasing.\npaths:\n  - src/**\nmetadata:\n  version: \"2\"\n---\n"


def test_multiline_only_in_default_parser():
    fm = parse_front_matter(CLAUDE)
    assert fm["description"] == "Deploy the app. Use when releasing.\n"
    assert fm["paths"] == ["src/**"] and fm["metadata"] == {"version": "2"}
    assert parse_yaml_lite(CLAUDE)["description"] != fm["description"]   # host semantics do not change


def test_no_front_matter_and_unterminated():
    for text in ("", "# body only\nkey: value\n", "---\nname: x\n", "\ufeff# no fence\n"):
        assert parse_yaml_lite(text) == {} and parse_front_matter(text) == {}
    assert parse_yaml_lite("\ufeff---\nname: x\n---\n") == {"name": "x"}


def test_yaml_lite_scalars_match_host_semantics():
    text = ("---\nplain: 12\nquoted: \"a\\u00e9\"\nbadjson: \"a\\q\"\nsingle: 'b'\nflag: true\nnone: null\n"
            "list: [\"x\", 1]\nloose: [a, 'b' , ]\nempty: []\nobj: {\"k\": 1}\nbadobj: {k: 1}\nnolist: [NaN]\n"
            "skipped line\nplain: last\n---\nbody: ignored\n")
    assert parse_yaml_lite(text) == {
        "plain": "last", "quoted": "aé", "badjson": "a\\q", "single": "b", "flag": True, "none": None,
        "list": ["x", 1], "loose": ["a", "b"], "empty": [], "obj": {"k": 1}, "badobj": "{k: 1}",
        "nolist": ["NaN"],
    }


def test_block_scalars_and_chomping():
    text = ("---\nlit: |\n  one\n    two\n\nfold: >\n  a\n  b\n\n  c\n\n\nstrip: >-\n  x\n  y\nkeep: |+\n  k\n\n\n"
            "emptyblock: >\nafter: ok\n---\n")
    fm = parse_front_matter(text)
    assert fm["lit"] == "one\n  two\n"
    assert fm["fold"] == "a b\nc\n"
    assert fm["strip"] == "x y"
    assert fm["keep"] == "k\n\n\n"
    assert fm["emptyblock"] == ""
    assert fm["after"] == "ok"


def test_lists_maps_and_stray_lines():
    text = ("---\npaths:\n  - src/**\n  - \"tests/**\"\n  not-an-item\nhooks:\n  pre: run\n  stray\nblank:\n\n"
            "  # indented comment without colon\nx: y\n  indented: orphan\nnocolon\n---\n")
    fm = parse_front_matter(text)
    assert fm["paths"] == ["src/**", "tests/**"]
    assert fm["hooks"] == {"pre": "run"}
    assert fm["blank"] == {}
    assert fm["x"] == "y"
    assert "indented" not in fm and "nocolon" not in fm
