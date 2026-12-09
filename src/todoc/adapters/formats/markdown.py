"""Markdown adapter: headings/links/front matter from tokens, never regex for links.

Uses markdown-it-py (CommonMark) token stream as the authority for headings
and links (so code fences, inline code, reference links and autolinks are
handled by the parser, not by ad-hoc patterns). Regex is used only to locate
the column of an already-confirmed inline link on its raw line, and for
Obsidian wikilinks (which CommonMark does not parse) outside code regions.
Front matter is a separate YAML-lite layer (simple ``key: value`` pairs)
validated independently.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import PurePosixPath
from typing import Any
from urllib.parse import unquote

from markdown_it import MarkdownIt

# Shared projection/cache version; bump when parsing semantics change.
PARSER_VERSION = "todoc-0.2.3-explicit-anchors"

_MD = MarkdownIt("commonmark")  # shared parser instance (parse is stateless per call)
_MD_OUTLINE = MarkdownIt("commonmark").disable("inline")

# Only for column location of token-confirmed inline links, never for discovery.
_INLINE_LINK_RE = re.compile(r"\[([^\]]*)\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
#: ``[[target#fragment|alias]]``; in a table cell the alias bar is escaped as ``\|`` (Obsidian).
_WIKILINK_RE = re.compile(r"\[\[([^\]|#\\]+)(?:#([^\]|\\]*))?(?:\\?\|[^\]]*)?\]\]")
_EXTERNAL_PREFIXES = ("http://", "https://", "mailto:")
#: Bare identifier-like word of prose: three or more lowercase ASCII words joined by hyphens, not part of
#: a path, an anchor, a file name or a longer word (plan slug-ids-instead-of-numbers, задача 2).
_MENTION_RE = re.compile(r"(?<![\w/.#-])[a-z0-9]+(?:-[a-z0-9]+){2,}(?![\w/-]|\.\w)")
#: Markup a mention never sits in: inline-link destinations ``](…)`` and autolinks ``<…>``.
_LINK_MARKUP_RE = re.compile(r"\]\([^)]*\)|<[^>\s]+>")


@dataclass
class Heading:
    title: str
    level: int
    line: int
    anchor: str
    parent_index: int | None = None
    children: list[Heading] = field(default_factory=list)


@dataclass
class Link:
    text: str
    target: str
    line: int
    column: int
    is_wikilink: bool = False
    end_column: int = 0  # 1-based column of the last char of the markdown span
    fragment: str = ""  # план entity-catalog З1: то, что после "#" (якорь или JSON Pointer)


@dataclass
class MarkdownDoc:
    title: str
    front_matter: dict[str, Any]
    headings: list[Heading]
    links: list[Link]
    text: str
    errors: list[str] = field(default_factory=list)
    warnings: list[tuple[int, str, str]] = field(default_factory=list)  # (строка, текст, код)
    #: Bare identifier-like words of prose ``(word, line, column)``: input of ``identity.mention_unresolved``.
    mentions: list[tuple[str, int, int]] = field(default_factory=list)


#: Explicit anchor at the end of a heading: ``### AD-28. Тонкий транспорт {#ad-thin-transport}``
#: (plan slug-ids-instead-of-numbers, задача 9). A reference to an item of another document goes by
#: this anchor, so the number inside the document can change.
_EXPLICIT_ANCHOR_RE = re.compile(r"\s*\{#([a-z0-9]+(?:-[a-z0-9]+)*)\}\s*$")


def _heading_anchor(title: str, raw: str) -> tuple[str, str | None]:
    """``(title without the attribute, explicit anchor)``; ``None`` when the heading carries none.

    ``raw`` is the heading source: an attribute inside a code span is text, not an anchor.
    """
    match = _EXPLICIT_ANCHOR_RE.search(title)
    if match is None or _EXPLICIT_ANCHOR_RE.search(raw) is None:
        return title, None
    return title[:match.start()].rstrip(), match.group(1)


def _slugify(title: str) -> str:
    slug = re.sub(r"[^a-z0-9\u0400-\u04ff]+", "-", title.lower()).strip("-")
    return slug or "section"


def _yaml_unsafe(value: str) -> bool:
    """True when a bare scalar would break a real YAML parser.

    ``title: Constitution: product`` is rejected by PyYAML/Obsidian with
    "mapping values are not allowed in this context", while our YAML-lite
    reader accepts it. Portability requires quoting such values.
    """
    if not value or value[0] in ("\"", "'", "[", "{", "|", ">"):
        return False
    return ": " in value or value.endswith(":")


def _reject_json_constant(name: str) -> None:
    raise ValueError(f'Unsupported JSON constant: {name}')


#: Diagnostic codes of front matter warnings (``MarkdownDoc.warnings``).
YAML_UNSAFE = "markdown.front_matter.yaml_unsafe"
DUPLICATE_KEY = "markdown.front_matter.duplicate_key"


def _parse_front_matter(text: str) -> tuple[dict[str, Any], str, int, list[tuple[int, str, str]]]:
    """Return (front_matter, body, body_start_line_1based, warnings).

    YAML-lite subset: ``key: value`` pairs, ``true``/``false`` booleans and
    inline ``[a, b]`` lists and inline JSON objects. Bare numbers stay strings
    for compatibility. Multiline YAML blocks remain unsupported.
    Duplicate keys: last wins, with a ``duplicate_key`` warning (bug-duplicate-front-matter-key-silent). Warnings
    carry (1-based line, message, code) for input a real YAML parser would reject.
    """
    lines = text.splitlines()
    warnings: list[tuple[int, str, str]] = []
    if not lines or lines[0].strip() != "---":
        return {}, text, 1, warnings
    end = None
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            end = i
            break
    if end is None:
        return {}, text, 1, warnings
    fm: dict[str, Any] = {}
    first_line: dict[str, int] = {}
    for lineno, raw in enumerate(lines[1:end], start=2):
        if ":" not in raw:
            continue
        key, _, value = raw.partition(":")
        key = key.strip()
        value = value.strip()
        quoted = len(value) >= 2 and value[0] == value[-1] and value[0] in ("\"", "'")
        if key in first_line:
            warnings.append((lineno, f"Ключ {key!r} уже задан в строке {first_line[key]}: действует последнее "
                                     f"значение, первое теряется — оставьте одну строку.", DUPLICATE_KEY))
        first_line.setdefault(key, lineno)
        if _yaml_unsafe(value):
            warnings.append((lineno, f"Значение ключа {key!r} нужно взять в кавычки: "
                                     f"YAML-парсер отклонит незакавыченное {value!r}.", YAML_UNSAFE))
        if quoted and value.startswith('"'):
            try:
                fm[key] = json.loads(value, parse_constant=_reject_json_constant)
                continue
            except ValueError:
                pass
        if quoted:
            fm[key] = value[1:-1]
        elif value in ("true", "false", "null"):
            fm[key] = {"true": True, "false": False, "null": None}[value]
        elif value.startswith("[") and value.endswith("]"):
            try:
                fm[key] = json.loads(value, parse_constant=_reject_json_constant)
            except (ValueError, RecursionError):
                inner = value[1:-1].strip()
                fm[key] = [v.strip().strip('"').strip("'") for v in inner.split(",") if v.strip()] if inner else []
        elif value.startswith("{") and value.endswith("}"):
            try:
                fm[key] = json.loads(value, parse_constant=_reject_json_constant)
            except (ValueError, RecursionError):
                fm[key] = value
        else:
            fm[key] = value
    body = "\n".join(lines[end + 1 :])
    return fm, body, end + 2, warnings


def _inline_text(children: list[Any]) -> str:
    """Plain text of inline children (markup stripped, code kept)."""
    parts: list[str] = []
    for child in children:
        if child.type in ("text", "code_inline"):
            parts.append(child.content or "")
        elif child.type in ("softbreak", "hardbreak"):
            parts.append(" ")
    return "".join(parts)


def _code_regions(tokens: list[Any], body_start: int) -> list[tuple[int, int]]:
    """1-based inclusive line ranges of fenced/indented code and HTML blocks."""
    regions: list[tuple[int, int]] = []
    for tok in tokens:
        if tok.type in ("fence", "code_block", "html_block") and tok.map:
            regions.append((tok.map[0] + body_start, tok.map[1] - 1 + body_start))
    return regions


def _in_regions(line: int, regions: list[tuple[int, int]]) -> bool:
    return any(start <= line <= end for start, end in regions)


def _inline_code_spans(line_text: str) -> list[tuple[int, int]]:
    """0-based [start, end) spans of backtick code spans on one line."""
    spans: list[tuple[int, int]] = []
    i = 0
    n = len(line_text)
    while i < n:
        if line_text[i] == "`":
            j = i
            while j < n and line_text[j] == "`":
                j += 1
            ticks = j - i
            close = line_text.find("`" * ticks, j)
            if close == -1:
                break
            spans.append((i, close + ticks))
            i = close + ticks
        else:
            i += 1
    return spans


def _code_span_newlines(source: str) -> list[int]:
    """Newlines inside each backtick code span of an inline source, in order (CommonMark runs).

    markdown-it turns such newlines into spaces and emits no ``softbreak`` for them (bug-link-line-drift-after-multiline-code-span).
    """
    found: list[int] = []
    i, n = 0, len(source)
    while i < n:
        if source[i] == "\\":
            i += 2
            continue
        if source[i] != "`":
            i += 1
            continue
        j = i
        while j < n and source[j] == "`":
            j += 1
        ticks, k = j - i, j
        while k < n:
            if source[k] != "`":
                k += 1
                continue
            end = k
            while end < n and source[end] == "`":
                end += 1
            if end - k == ticks:
                found.append(source.count("\n", j, k))
                break
            k = end
        i = end if k < n else j
    return found


def _token_links(tokens: list[Any], body_start: int) -> list[tuple[str, str, int]]:
    """Authoritative (text, href, line_1based) links/images from inline tokens."""
    found: list[tuple[str, str, int]] = []
    for tok in tokens:
        if tok.type != "inline" or not tok.children:
            continue
        line = (tok.map[0] + body_start) if tok.map else body_start
        current_href: str | None = None
        current_text: list[str] = []
        current_line = line
        spans = _code_span_newlines(tok.content or "")
        if len(spans) != sum(child.type == "code_inline" for child in tok.children):
            spans = []  # backticks inside HTML/autolinks: no guessed correction
        spans.reverse()
        for child in tok.children:
            if child.type == "code_inline" and spans:
                line += spans.pop()
            if child.type in ("softbreak", "hardbreak"):
                line += 1
                if current_href is not None:
                    current_text.append(" ")
            elif child.type == "link_open":
                current_href = str((child.attrs or {}).get("href", ""))
                current_text = []
                current_line = line
            elif child.type == "image":
                href = str((child.attrs or {}).get("src", ""))
                found.append(((child.content or "").strip(), href, line))
            elif child.type == "link_close":
                # markdown-it always pairs link_close with a preceding link_open.
                found.append(("".join(current_text).strip(), current_href or "", current_line))
                current_href = None
                current_text = []
            elif current_href is not None and child.type in ("text", "code_inline"):
                current_text.append(child.content or "")
    return found


def _locate_columns(
    raw_links: list[tuple[str, str, int]], body_lines: list[str], body_start: int
) -> list[Link]:
    """Attach columns to token links via per-line regex correlation.

    Inline links get exact columns from the raw line; reference links and
    autolinks (no regex match) fall back to searching for ``[``/``<``.
    """
    by_line: dict[int, list[int]] = {}
    for idx, (_text, _href, line) in enumerate(raw_links):
        by_line.setdefault(line, []).append(idx)
    columns: dict[int, tuple[int, int]] = {}
    for line, idxs in by_line.items():
        raw_line = body_lines[line - body_start] if 0 <= line - body_start < len(body_lines) else ""
        matches = list(_INLINE_LINK_RE.finditer(raw_line))
        used: set[int] = set()
        for idx in idxs:
            text, href, _line = raw_links[idx]
            match = None
            for mi, m in enumerate(matches):
                if mi not in used and m.group(2) == href:
                    match = m
                    used.add(mi)
                    break
            if match is None:
                for mi, m in enumerate(matches):
                    if mi not in used:
                        match = m
                        used.add(mi)
                        break
            if match is not None:
                columns[idx] = (match.start() + 1, match.end())
            elif href.startswith(_EXTERNAL_PREFIXES) or text == href:
                pos = raw_line.find("<")
                columns[idx] = (pos + 1, pos + 1 + len(text) + 1) if pos >= 0 else (1, 1)
            else:
                pos = raw_line.find("[" + text)
                columns[idx] = (pos + 1, pos + 1 + len(text) + 2) if pos >= 0 else (1, 1)
    links: list[Link] = []
    for idx, (text, href, line) in enumerate(raw_links):
        column, end_column = columns.get(idx, (1, 1))
        if href.startswith(_EXTERNAL_PREFIXES):
            links.append(Link(text=text, target=href, line=line, column=column, end_column=end_column))
            continue
        target, _, fragment = href.partition("#")
        target, fragment = unquote(target), unquote(fragment)
        links.append(Link(text=text, target=target, line=line, column=column,
                          end_column=end_column, fragment=fragment))
    return links


def _mentions(body_lines: list[str], body_start: int, regions: list[tuple[int, int]]) -> list[tuple[str, int, int]]:
    """Bare identifier-like words outside code blocks, code spans, wikilinks and link destinations."""
    found: list[tuple[str, int, int]] = []
    for offset, raw_line in enumerate(body_lines):
        lineno = body_start + offset
        if _in_regions(lineno, regions):
            continue
        masked = list(raw_line)
        spans = [*_inline_code_spans(raw_line),
                 *((m.start(), m.end()) for m in _WIKILINK_RE.finditer(raw_line)),
                 *((m.start(), m.end()) for m in _LINK_MARKUP_RE.finditer(raw_line))]
        for start, end in spans:
            masked[start:end] = " " * (end - start)
        found.extend((m.group(0), lineno, m.start() + 1) for m in _MENTION_RE.finditer("".join(masked)))
    return found


def _wikilinks(body_lines: list[str], body_start: int, regions: list[tuple[int, int]]) -> list[Link]:
    links: list[Link] = []
    for offset, raw_line in enumerate(body_lines):
        lineno = body_start + offset
        if _in_regions(lineno, regions):
            continue
        code_spans = _inline_code_spans(raw_line)
        for m in _WIKILINK_RE.finditer(raw_line):
            if any(start <= m.start() < end for start, end in code_spans):
                continue
            links.append(Link(text=m.group(1).strip(), target=m.group(1).strip(),
                              line=lineno, column=m.start() + 1, is_wikilink=True, end_column=m.end(),
                              fragment=(m.group(2) or "").strip()))
    return links


def body_text(text: str) -> str:
    """Document text without its front matter (a leading BOM is dropped)."""
    return _parse_front_matter(text.lstrip("\ufeff"))[1]


def parse_markdown(text: str, *, include_links: bool = True) -> MarkdownDoc:
    if text.startswith("\ufeff"):
        text = text[1:]
    front_matter, body, body_start, fm_warnings = _parse_front_matter(text)
    env: dict[str, Any] = {}
    tokens = (_MD if include_links else _MD_OUTLINE).parse(body, env)
    headings: list[Heading] = []
    stack: list[tuple[int, int]] = []  # (level, index)
    seen_anchors: dict[str, int] = {}
    i = 0
    while i < len(tokens):
        tok = tokens[i]
        if tok.type == "heading_open":
            level = int(tok.tag[1])
            line = (tok.map[0] + body_start) if tok.map else body_start
            # markdown-it always emits an inline token after heading_open;
            # `children or []` keeps this safe if a plugin changes that.
            inline = tokens[i + 1] if i + 1 < len(tokens) else None
            if inline is not None and not include_links:
                children = _MD.parseInline(inline.content, env)[0].children
            else:
                children = inline.children if inline is not None else None
            title, explicit = _heading_anchor(_inline_text(children or []).strip(),
                                              inline.content if inline is not None else "")
            base = explicit or _slugify(title)
            count = seen_anchors.get(base, 0)
            anchor = base if count == 0 else f"{base}-{count}"
            seen_anchors[base] = count + 1
            while stack and stack[-1][0] >= level:
                stack.pop()
            parent = stack[-1][1] if stack else None
            headings.append(Heading(title=title, level=level, line=line, anchor=anchor, parent_index=parent))
            stack.append((level, len(headings) - 1))
        i += 1
    # Build tree children.
    for idx, h in enumerate(headings):
        if h.parent_index is not None:
            headings[h.parent_index].children.append(h)

    links = []
    mentions: list[tuple[str, int, int]] = []
    if include_links:
        body_lines = body.splitlines()
        raw_links = _token_links(tokens, body_start)
        links = _locate_columns(raw_links, body_lines, body_start)
        regions = _code_regions(tokens, body_start)
        links.extend(_wikilinks(body_lines, body_start, regions))
        links.sort(key=lambda link: (link.line, link.column))
        mentions = _mentions(body_lines, body_start, regions)

    title = ""
    if front_matter.get("title"):
        title = str(front_matter["title"])
    elif headings:
        title = headings[0].title
    return MarkdownDoc(title=title, front_matter=front_matter, headings=headings, links=links,
                       text=text, warnings=fm_warnings, mentions=mentions)


def resolve_link_target(source_path: str, target: str, *, parsed: bool = False) -> str | None:
    """Normalize a link target to a root-relative path (pure, no filesystem).

    Returns None for external URLs, mailto, anchor-only and empty targets.
    Set ``parsed=True`` for a decoded Link.target (fragment already separate).
    Otherwise fragments (``#section``) are stripped; ``.``/``..`` are resolved lexically.
    """
    if target.startswith(_EXTERNAL_PREFIXES) or (not parsed and target.startswith("#")):
        return None
    target_path = target if parsed else target.split("#")[0]
    if not target_path:
        return None
    parent_dir = PurePosixPath(source_path).parent
    resolved = (parent_dir / target_path).as_posix()
    parts: list[str] = []
    for part in resolved.split("/"):
        if part in ("", "."):
            continue
        if part == "..":
            if parts:
                parts.pop()
        else:
            parts.append(part)
    return "/".join(parts)


def build_backlink_index(documents: dict[str, MarkdownDoc]) -> dict[str, list[str]]:
    """Map normalized target path -> sorted source paths linking to it."""
    index: dict[str, set[str]] = {}
    for source_path, doc in documents.items():
        for link in doc.links:
            target = resolve_link_target(source_path, link.target, parsed=True)
            if target:
                index.setdefault(target, set()).add(source_path)
    return {target: sorted(sources) for target, sources in sorted(index.items())}


def heading_path_for(headings: list[Heading], index: int) -> list[str]:
    path: list[str] = []
    cur: Heading | None = headings[index]
    while cur is not None:
        path.append(cur.title)
        cur = headings[cur.parent_index] if cur.parent_index is not None else None
    path.reverse()
    return path


def section_bounds(text: str, selector: str) -> tuple[int, int] | None:
    """Границы раздела в тексте: ``(start, end)``, 1-based, включительно.

    Селектор — ``## Заголовок`` (уровень + текст). Совпадение префиксное, поэтому
    ``## MODIFIED:`` находит ``## MODIFIED: ## Цель``. Раздел заканчивается перед
    следующим заголовком того же или более высокого уровня, иначе — концом файла.
    Возвращает None, когда раздел не найден: вызывающий решает, ошибка это или нет.
    """
    doc = parse_markdown(text)
    wanted = selector.strip()
    total = len(text.splitlines())
    for index, heading in enumerate(doc.headings):
        title = f"{'#' * heading.level} {heading.title}".strip()
        if not (title == wanted or heading.title == wanted
                or (wanted.endswith(":") and title.startswith(wanted))):
            continue
        end = total
        for later in doc.headings[index + 1:]:
            if later.level <= heading.level:
                end = later.line - 1
                break
        return heading.line, end
    return None


# ---------------------------------------------------------------------------
# Сериализация разбора для кэша парсинга (P1-3)
# ---------------------------------------------------------------------------

#: Версия формы кэша. Любое изменение состава полей обязано её поднять: кэш
#: производный и пересобираемый, а молча прочитанная запись старой формы дала бы
#: диагностику не по тому разбору.
DOC_PAYLOAD_VERSION = 4  # 2: Link.fragment (план entity-catalog З1); 3: код предупреждения (bug-duplicate-front-matter-key-silent); 4: mentions


def doc_to_payload(doc: MarkdownDoc) -> dict[str, Any]:
    """Разобранный документ как JSON-совместимый словарь.

    Заголовки кладутся плоским списком с ``parent_index`` — дерево ``children``
    восстанавливается из него тем же проходом, что и в ``parse_markdown``, поэтому
    прочитанный из кэша документ неотличим от разобранного заново. ``text`` не
    сохраняется: потребителям разбора нужны заголовки, ссылки и front matter, а
    текст при попадании в кэш всё равно не читается.
    """
    return {
        "version": DOC_PAYLOAD_VERSION,
        "title": doc.title,
        "front_matter": doc.front_matter,
        "headings": [[h.title, h.level, h.line, h.anchor, h.parent_index] for h in doc.headings],
        "links": [[link.text, link.target, link.line, link.column, link.is_wikilink,
                   link.end_column, link.fragment] for link in doc.links],
        "warnings": [[lineno, message, code] for lineno, message, code in doc.warnings],
        "errors": list(doc.errors),
        "mentions": [list(item) for item in doc.mentions],
    }


def doc_from_payload(payload: dict[str, Any]) -> MarkdownDoc:
    """Обратное к :func:`doc_to_payload`. Бросает исключение на записи чужой формы.

    Исключение намеренно не глотается здесь: решает вызывающий — кэш считает
    такую запись промахом и разбирает файл заново.
    """
    if payload.get("version") != DOC_PAYLOAD_VERSION:
        raise ValueError(f"unsupported markdown cache version: {payload.get('version')!r}")
    headings = [Heading(title=row[0], level=int(row[1]), line=int(row[2]), anchor=row[3],
                        parent_index=None if row[4] is None else int(row[4]))
                for row in payload["headings"]]
    for index, heading in enumerate(headings):
        if heading.parent_index is not None:
            headings[heading.parent_index].children.append(heading)
    links = [Link(text=row[0], target=row[1], line=int(row[2]), column=int(row[3]),
                  is_wikilink=bool(row[4]), end_column=int(row[5]),
                  fragment=row[6] if len(row) > 6 else "")
             for row in payload["links"]]
    return MarkdownDoc(title=payload["title"], front_matter=payload["front_matter"],
                       headings=headings, links=links, text="",
                       errors=list(payload["errors"]),
                       warnings=[(int(row[0]), str(row[1]), str(row[2])) for row in payload["warnings"]],
                       mentions=[(str(row[0]), int(row[1]), int(row[2])) for row in payload["mentions"]])


@dataclass(frozen=True)
class LinkEditSpan:
    """Proven destination offsets in the original text, never display columns."""

    link: Link
    destination_start: int | None
    destination_end: int | None
    syntax: str


def editable_link_spans(text: str) -> list[LinkEditSpan]:
    """Locate a deliberately small, verified subset; ambiguous forms fail closed.

    Candidate spans are accepted only when their semantic multiset exactly matches
    the parser's links on that line. In particular a reference cannot steal the
    span of an inline link, and code examples never participate in correlation.
    """
    doc = parse_markdown(text)
    _, body, start, _ = _parse_front_matter(text.lstrip('\ufeff'))
    regions = _code_regions(_MD.parse(body), start)
    candidates: dict[tuple, list[tuple[int, int]]] = {}
    offset = 0
    for lineno, line in enumerate(text.splitlines(keepends=True), 1):
        if lineno >= start and not _in_regions(lineno, regions):
            code = _inline_code_spans(line)
            # Angle brackets and backslashes inside code spans are literal text: only
            # those outside code (autolinks, HTML, escapes) make the line ambiguous.
            plain = ''.join(ch for i, ch in enumerate(line) if not any(a <= i < b for a, b in code))
            unsafe = '<' in plain or '\\' in plain
            for pattern, wiki in ((_INLINE_LINK_RE, False), (_WIKILINK_RE, True)):
                for match in pattern.finditer(line):
                    if (any(a <= match.start() < b for a, b in code) or unsafe
                            or '<' in match.group() or '\\' in match.group()):
                        continue
                    parsed = parse_markdown(match.group()).links
                    if len(parsed) != 1:
                        continue
                    link = parsed[0]
                    key = (lineno, link.text, link.target, link.fragment, wiki)
                    group = 1 if wiki else 2
                    candidates.setdefault(key, []).append((offset + match.start(group), offset + match.end(group)))
        offset += len(line)
    groups: dict[tuple, list[Link]] = {}
    for link in doc.links:
        key = (link.line, link.text, link.target, link.fragment, link.is_wikilink)
        groups.setdefault(key, []).append(link)
    result = []
    for key, links in groups.items():
        spans = candidates.get(key, [])
        proven = len(spans) == len(links)
        for index, link in enumerate(links):
            a, b = spans[index] if proven else (None, None)
            result.append(LinkEditSpan(link, a, b, 'wiki' if link.is_wikilink else 'inline'))
    return result
