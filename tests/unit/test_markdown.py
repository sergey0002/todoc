from todoc.adapters.formats.markdown import heading_path_for, parse_markdown


def test_headings_and_title():
    doc = parse_markdown("# Design\n\n## Decision\n\nText.\n\n### Detail\n\nMore.\n")
    assert doc.title == "Design"
    assert [h.title for h in doc.headings] == ["Design", "Decision", "Detail"]
    assert [h.level for h in doc.headings] == [1, 2, 3]
    assert doc.headings[0].children[0].title == "Decision"


def test_heading_path():
    doc = parse_markdown("# A\n\n## B\n\n### C\n")
    assert heading_path_for(doc.headings, 2) == ["A", "B", "C"]
    assert heading_path_for(doc.headings, 0) == ["A"]


def test_front_matter():
    doc = parse_markdown("---\ntitle: Hello\nid: doc-1\ntags: [a, b]\ndraft: true\n---\n\n# Hello\n")
    assert doc.front_matter["title"] == "Hello"
    assert doc.front_matter["id"] == "doc-1"
    assert doc.front_matter["tags"] == ["a", "b"]
    assert doc.front_matter["draft"] is True
    assert doc.title == "Hello"


def test_no_front_matter():
    doc = parse_markdown("# Only\n")
    assert doc.front_matter == {}
    assert doc.title == "Only"


def test_unclosed_front_matter():
    doc = parse_markdown("---\ntitle: X\n# Body\n")
    assert doc.front_matter == {}


def test_links_and_wikilinks():
    doc = parse_markdown("See [runbook](../ops/runbook.md) and [[Page]] and [[Page#Sec|alias]].\n")
    targets = [link.target for link in doc.links]
    assert "../ops/runbook.md" in targets
    assert "Page" in targets
    assert any(link.is_wikilink for link in doc.links)


def test_code_fence_hash_not_heading():
    doc = parse_markdown("# Real\n\n```\n# Not a heading\n```\n")
    assert [h.title for h in doc.headings] == ["Real"]


def test_duplicate_headings_anchors():
    doc = parse_markdown("# A\n\n## Same\n\n## Same\n")
    anchors = [h.anchor for h in doc.headings]
    assert anchors[1] == "same"
    assert anchors[2] == "same-1"


def test_explicit_heading_anchor():
    """Plan slug-ids-instead-of-numbers, задача 9: ``{#id}`` at the end of a heading names its anchor."""
    doc = parse_markdown("# Spec\n\n### AD-28. Тонкий транспорт {#ad-thin-transport}\n\n## Same {#same}\n\n## Same\n\n"
                         "## Code `{#not-an-anchor}`\n\n## Bad {#Не-якорь}\n")
    assert [(h.title, h.anchor) for h in doc.headings] == [
        ("Spec", "spec"),
        ("AD-28. Тонкий транспорт", "ad-thin-transport"),
        ("Same", "same"),
        ("Same", "same-1"),  # a generated anchor never takes an explicit one
        ("Code {#not-an-anchor}", "code-not-an-anchor"),  # inside a code span: text, not an attribute
        ("Bad {#Не-якорь}", "bad-не-якорь"),  # not lowercase ASCII words: stays text
    ]


def test_wikilink_alias_escaped_in_table():
    """A wikilink in a table cell escapes its alias bar as ``\\|``; target and fragment stay clean."""
    doc = parse_markdown("| Пункт | Суть |\n|---|---|\n| [[spec#p-one\\|П1]] | x |\n\n[[plain#frag|alias]]\n")
    wikis = [(link.target, link.fragment) for link in doc.links if link.is_wikilink]
    assert wikis == [("spec", "p-one"), ("plain", "frag")]


def test_empty_document():
    doc = parse_markdown("")
    assert doc.title == ""
    assert doc.headings == []
    assert doc.links == []


# --- Кэш парсинга: разбор сериализуется и восстанавливается без потерь (P1-3) ---

SRC = ('---\ntitle: "Заголовок"\n---\n\n# Один\n\n[ссылка](other.md) и [[wiki]].\n\n'
       '## Под\n\n```md\n[в-коде](nope.md)\n```\n')


def test_doc_payload_roundtrip_is_lossless():
    from todoc.adapters.formats.markdown import doc_from_payload, doc_to_payload
    original = parse_markdown(SRC)
    restored = doc_from_payload(doc_to_payload(original))
    key = lambda d: (  # noqa: E731 - короткое сравнение структур
        d.title, d.front_matter,
        [(h.title, h.level, h.line, h.anchor, h.parent_index) for h in d.headings],
        [(l.text, l.target, l.line, l.column, l.is_wikilink, l.end_column) for l in d.links],
        d.warnings, d.errors)
    assert key(restored) == key(original)
    # Дерево children восстанавливается из parent_index тем же проходом.
    assert [[c.title for c in h.children] for h in restored.headings] == \
           [[c.title for c in h.children] for h in original.headings]
    # Текст в кэш не кладётся: потребителям разбора он не нужен.
    assert restored.text == ""


def test_doc_payload_carries_front_matter_warnings():
    from todoc.adapters.formats.markdown import doc_from_payload, doc_to_payload
    doc = parse_markdown('---\nkey: A: B\n---\n\n# Заголовок\n')
    restored = doc_from_payload(doc_to_payload(doc))
    assert restored.warnings == doc.warnings
    assert restored.warnings, "небезопасный front matter обязан дать предупреждение"


def test_doc_from_payload_rejects_a_foreign_version():
    """Запись чужой версии формы — ошибка, а не тихо принятый разбор."""
    import pytest
    from todoc.adapters.formats.markdown import DOC_PAYLOAD_VERSION, doc_from_payload
    with pytest.raises(ValueError):
        doc_from_payload({"version": DOC_PAYLOAD_VERSION + 1, "title": "", "front_matter": {},
                          "headings": [], "links": [], "warnings": [], "errors": []})


def test_link_line_after_code_span_broken_across_lines():
    """bug-link-line-drift-after-multiline-code-span: a newline inside a code span still counts; links below keep their real line."""
    from todoc.adapters.formats.markdown import editable_link_spans
    text = 'a `x\ny` b\n[c](d.md)\n'
    assert [l.line for l in parse_markdown(text).links] == [3]
    assert [s.destination_start for s in editable_link_spans(text)] == [text.index('d.md')]
    # Inside link text, in a quote, with a double-backtick span and an escaped backtick.
    assert [l.line for l in parse_markdown('[`a\nb`](d.md) [e](f.md)\n').links] == [1, 2]
    assert [l.line for l in parse_markdown('> q ``a `\n` b``\n> [c](d.md)\n').links] == [3]
    assert [l.line for l in parse_markdown('a \\`x\n`y\nz` [c](d.md)\n').links] == [3]


def test_link_line_code_span_count_mismatch_keeps_softbreak_lines():
    """Backticks inside HTML are not code spans for markdown-it: no correction is guessed."""
    text = '<b title="`">x</b><i title="`">y</i>\n[c](d.md)\n'
    assert [l.line for l in parse_markdown(text).links] == [2]
    # Unclosed runs and a run of another length are literal text, not code spans.
    assert [l.line for l in parse_markdown('a `` b ` c\n[d](e.md)\n').links] == [2]
