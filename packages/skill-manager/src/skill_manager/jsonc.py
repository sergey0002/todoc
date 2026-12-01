"""Lenient reader of JSON with comments (``.jsonc``): harness configs such as ``kilo.jsonc``.

``//`` and ``/* */`` comments outside strings and trailing commas before
``}`` / ``]`` are dropped before :func:`json.loads`. The writer is plain
``json.dumps``: comments do not survive a rewrite, so callers report that
before they write.
"""

from __future__ import annotations

import json
import re
from typing import Any

_TRAILING_COMMA = re.compile(r",(\s*[}\]])")


def strip_comments(text: str) -> tuple[str, bool]:
    """Text without comments and whether any comment was found."""
    out: list[str] = []
    i, n, found = 0, len(text), False
    while i < n:
        char = text[i]
        if char == '"':
            j = i + 1
            while j < n and text[j] != '"':
                j += 2 if text[j] == "\\" else 1
            out.append(text[i:j + 1])
            i = j + 1
        elif text.startswith("//", i):
            found = True
            end = text.find("\n", i)
            i = n if end < 0 else end
        elif text.startswith("/*", i):
            found = True
            end = text.find("*/", i + 2)
            i = n if end < 0 else end + 2
        else:
            out.append(char)
            i += 1
    return "".join(out), found


def _drop_trailing_commas(text: str) -> str:
    """Trailing commas outside strings removed (strings are copied as they are)."""
    parts = re.split(r'("(?:\\.|[^"\\])*")', text)
    return "".join(part if index % 2 else _TRAILING_COMMA.sub(r"\1", part) for index, part in enumerate(parts))


def loads_jsonc(text: str) -> tuple[Any, bool]:
    """Parsed value and whether the text had comments; malformed JSON raises ``ValueError``."""
    bare, found = strip_comments(text)
    return json.loads(_drop_trailing_commas(bare)), found
