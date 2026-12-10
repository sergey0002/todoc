"""Plan slug-ids-instead-of-numbers, задача 14: duplicate candidates of bug reports (read-only)."""
from __future__ import annotations

from pathlib import Path

import pytest

from todoc.adapters.formats.markdown import parse_markdown
from todoc.application import dedupe

REPO = Path(__file__).resolve().parents[2]
FIXTURES = REPO / "tests" / "fixtures" / "dedupe"
#: Twenty reports about different defects (archived, stable text): no pair among them may pass the threshold.
DIFFERENT = (
    "change-apply-target-outside-root", "change-open-archive-schema-violating-files", "config-location-unicode-escape",
    "cyrillic-slug-docs-new", "docs-edit-line-ops", "docs-move-wikilink-ambiguous-record-twin",
    "docs-new-omits-initial-status", "docs-read-full-ignores-budget", "docs-search-budget-not-honest",
    "docs-tree-depth-counts-from-dataset-root", "doctor-environment-checks-hardcoded-pass",
    "fix-applies-wrong-occurrence", "history-path-outside-root", "idea-plan-deferral-unlinked",
    "interop-export-write-ignores-project-exports", "link-line-drift-after-multiline-code-span",
    "linkcheck-command-missing", "migrate-flat-term-schema-glossary-path", "missing-root-exit-code",
    "move-provenance-reanchoring",
)

REPORT = """---
title: "{title}"
component: {component}
---

# {title}

| Поле | Значение |
|---|---|
| Компонент | engine |

## Шаги воспроизведения

1. `todoc docs move --root R --from a.md --to b.md --keep-id` → exit 5.
2. `todoc validate --root R --all`.

## Фактическое поведение

Ответ `move.target_exists`, файл `notes/a.md`, модуль `todoc.application.move`.

### Подробности

Вложенный раздел остаётся частью фактического поведения: `write.hash_mismatch`.

## Доказательства

- `inspect.signature` и `report.json` — не коды.

## Заметки

`todoc tags set` здесь не шаг воспроизведения.
"""


def _fixture(path: Path) -> dedupe.Fingerprint:
    text = path.read_text(encoding="utf-8")
    return dedupe.fingerprint(f"doc:{path.name}", path.as_posix(), text, parse_markdown(text).front_matter)


def test_fingerprint_features():
    text = REPORT.format(title="DUPLICATE of bug-x: Перенос отказывает при занятой цели", component="cli")
    fp = dedupe.fingerprint("doc:a", "projects/p/bugs/bug-move-refuses-taken-target.md", text,
                            {"title": "DUPLICATE of bug-x: Перенос отказывает при занятой цели", "component": "CLI"},
                            identifier="bug-move-refuses-taken-target", duplicate_of="bug-x")
    assert fp.title == "Перенос отказывает при занятой цели"
    assert fp.features["commands"] == {"docs move", "validate"}
    assert fp.features["flags"] == {"from", "to", "keep-id", "all"}  # --root is on every command
    assert fp.features["codes"] == {"move.target_exists", "write.hash_mismatch"}
    assert fp.features["component"] == {"cli"}
    assert {"перен", "отказ", "занят", "taken", "targe", "move"} <= fp.features["tokens"]
    assert "при" not in fp.features["tokens"] and "bug" not in fp.features["tokens"]
    assert fp.duplicate_of == "bug-x" and fp.identifier == "bug-move-refuses-taken-target"


def test_component_from_table_and_defaults():
    text = REPORT.format(title="t", component='""')
    fp = dedupe.fingerprint("doc:a", "bugs/bug-a.md", text, {})
    assert fp.features["component"] == {"engine"} and fp.identifier == "bug-a"
    bare = dedupe.fingerprint("doc:b", "bugs/b.md", "# b\n\nтекст\n", {})
    assert bare.features["component"] == frozenset() and bare.features["commands"] == frozenset()
    last = dedupe.fingerprint("doc:c", "bugs/c.md", "# c\n\n## Шаги воспроизведения\n\n1. `todoc validate --all`\n", {})
    assert last.features["commands"] == {"validate"}  # the last section runs to the end of the file


def test_score_weights_and_shared():
    a = dedupe.Fingerprint("doc:a", "a.md", "a", {"commands": frozenset({"docs move"}), "tokens": frozenset({"x", "y"})})
    b = dedupe.Fingerprint("doc:b", "b.md", "b", {"commands": frozenset({"docs move"}), "tokens": frozenset({"y", "z"})})
    value, shared = dedupe.score(a, b)
    assert value == round((3 * 1 + 2 * (1 / 3)) / 5, 4)
    assert shared == {"commands": ["docs move"], "tokens": ["y"]}
    empty = dedupe.Fingerprint("doc:c", "c.md", "c", {})
    assert dedupe.score(empty, empty) == (0.0, {})


def test_candidates_order_focus_threshold_and_joined_pairs():
    def fp(doc_id, tokens, duplicate_of=None, identifier=""):
        return dedupe.Fingerprint(doc_id, f"{doc_id}.md", doc_id, {"tokens": frozenset(tokens)}, duplicate_of,
                                  identifier or doc_id)

    prints = [fp("c", {"x", "y"}), fp("a", {"x", "y"}), fp("b", {"x"}), fp("d", {"x", "y"}, duplicate_of="a"),
              fp("e", {"q"})]
    rows = dedupe.candidates(prints, min_score=0.5)
    assert [(r["a"], r["b"], r["score"]) for r in rows] == [("a", "c", 1.0), ("c", "d", 1.0), ("a", "b", 0.5),
                                                            ("b", "c", 0.5), ("b", "d", 0.5)]
    assert all(r["shared"] for r in rows)
    assert [(r["a"], r["b"]) for r in dedupe.candidates(prints, focus="b", min_score=0.5)] == [
        ("a", "b"), ("b", "c"), ("b", "d")]
    joined_by_doc_id = [fp("a", {"x"}), fp("b", {"x"}, duplicate_of="doc-a", identifier="b")]
    joined_by_doc_id[0] = dedupe.Fingerprint("doc-a", "a.md", "a", {"tokens": frozenset({"x"})}, None, "bug-a")
    assert dedupe.candidates(joined_by_doc_id, min_score=0.0) == []


def test_known_pair_is_found_and_twenty_different_reports_stay_below_threshold():
    """The old duplicate pair (snapshot before it was joined) ranks first; unrelated reports never pass."""
    pair = [_fixture(path) for path in sorted(FIXTURES.glob("bug-*.md"))]
    assert len(pair) == 2
    bugs = REPO / "demo" / "projects" / "todoc" / "bugs" / "archive"
    others = [_fixture(bugs / f"bug-{slug}.md") for slug in DIFFERENT]
    everything = dedupe.candidates(pair + others, min_score=0.0)
    names = [{Path(row["a_path"]).name, Path(row["b_path"]).name} for row in everything[:5]]
    assert {p.path.rsplit("/", 1)[1] for p in pair} in names
    above = dedupe.candidates(pair + others)
    assert [{Path(row["a_path"]).name, Path(row["b_path"]).name} for row in above] == [
        {p.path.rsplit("/", 1)[1] for p in pair}]
    assert dedupe.candidates(others) == []
    focus = dedupe.candidates(pair + others, focus=pair[0].doc_id, min_score=0.0)
    assert focus[0]["b"] == pair[1].doc_id or focus[0]["a"] == pair[1].doc_id


@pytest.mark.parametrize("text, expected", [
    ("код `docs.dedupe_focus_unknown` и файл a.md", {"docs.dedupe_focus_unknown"}),
    ("путь notes/x.md, модуль todoc.cli, `sys.argv`", set()),
])
def test_codes_of(text, expected):
    assert dedupe.codes_of(text) == expected


def test_blocks_keep_fences_whole():
    from todoc.application.dedupe import blocks
    body = "a\nb\n\n```\nx\n\ny\n```\n\n~~~\nopen fence\n"
    assert blocks(body) == ["a\nb", "```\nx\n\ny\n```", "~~~\nopen fence"]
    assert blocks("") == []


def test_merge_note_carries_only_new_blocks():
    from todoc.application.dedupe import merge_note
    keep = "# A\n\n## Шаги воспроизведения\n\n1. общий шаг\n\n## Заметки\n\nстарое\n\n\n## Хвост\n\nт\n"
    dup = ("# B\n\n## Шаги воспроизведения\n\n1.   общий   шаг\n\n2. новый шаг\n\n### Подраздел\n\n"
           "## Доказательства\n\n1. общий шаг\n")
    text, carried = merge_note(keep, dup, "bug-b", "2026-12-10")
    assert carried == {"Шаги воспроизведения": 1, "Доказательства": 0}
    assert text == ("# A\n\n## Шаги воспроизведения\n\n1. общий шаг\n\n## Заметки\n\nстарое\n\n"
                    "**Дубль [[bug-b]]** склеен сюда 2026-12-10 (`docs merge-duplicate`).\n\n"
                    "Из его «Шаги воспроизведения» — того, чего здесь не было:\n\n2. новый шаг\n\n## Хвост\n\nт\n")


def test_merge_note_adds_notes_section_and_appends_at_end():
    from todoc.application.dedupe import merge_note
    text, carried = merge_note("# A\n\nтекст\n", "# B\n", "bug-b", "2026-12-10")
    assert carried == {"Шаги воспроизведения": 0, "Доказательства": 0}
    assert text == "# A\n\nтекст\n\n## Заметки\n\n**Дубль [[bug-b]]** склеен сюда 2026-12-10 (`docs merge-duplicate`).\n"
    last, _ = merge_note("# A\n\n## Заметки\n\nx\n", "# B\n", "bug-b", "2026-12-10")
    assert last.endswith("x\n\n**Дубль [[bug-b]]** склеен сюда 2026-12-10 (`docs merge-duplicate`).\n")
