"""``todoc folderize``: a document or record becomes a same-named folder (plan folderize-implementation).

Task 2: the folder self-description. ``build_folder_config`` derives ``.config.json``
deterministically from the entity's own metadata (front matter or record fields)
and ``render_folder_config`` checks the future file with the very function
``validate`` uses (``check_config_text``), before anything is written.
"""
from __future__ import annotations

import json
import re
from typing import Any

from todoc.application.folder_config import (
    _DESCRIPTION_MAX, _LANG_MAX, _TAG_MAX, _TITLE_MAX, check_config_text,
)
from todoc.errors import ValidationError

_LINK = re.compile(r"!?\[([^\]]*)\]\([^)]*\)")
_WIKILINK = re.compile(r"\[\[([^\]|]+)(?:\|([^\]]+))?\]\]")
_HEADING = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
_SKIP_BLOCK = ("#", "- ", "* ", "> ", ">", "|", "```", "~~~", "<!--")
_SUMMARY_TITLES = ("суть", "summary")


def _shorten(text: str, limit: int) -> str:
    """Cut at a word boundary so the result with ``…`` fits ``limit``."""
    if len(text) <= limit:
        return text
    cut = text[:limit - 1]
    if " " in cut:
        cut = cut.rsplit(" ", 1)[0]
    return cut.rstrip(" ,;:.—-") + "…"


def _plain(text: str) -> str:
    text = _LINK.sub(lambda m: m.group(1), text)
    text = _WIKILINK.sub(lambda m: m.group(2) or m.group(1), text)
    text = text.replace("**", "").replace("__", "").replace("`", "")
    return " ".join(text.split())


def _strip_front_matter(text: str) -> str:
    text = text.removeprefix("\ufeff")
    if text.startswith("---\n") or text.startswith("---\r\n"):
        lines = text.splitlines(keepends=True)
        for index in range(1, len(lines)):
            if lines[index].strip() == "---":
                return "".join(lines[index + 1:])
    return text


def _paragraphs(lines: list[str]) -> list[str]:
    blocks: list[list[str]] = []
    current: list[str] = []
    fence = False
    for line in lines:
        stripped = line.strip()
        if stripped.startswith(("```", "~~~")):
            fence = not fence
            current = []
            continue
        if fence:
            continue
        if not stripped:
            if current:
                blocks.append(current)
            current = []
            continue
        current.append(stripped)
    if current:
        blocks.append(current)
    return [" ".join(block) for block in blocks if not block[0].startswith(_SKIP_BLOCK)]


def _first_heading(body: str) -> str | None:
    fence = False
    for line in body.splitlines():
        if line.strip().startswith(("```", "~~~")):
            fence = not fence
            continue
        match = None if fence else _HEADING.match(line)
        if match and len(match.group(1)) == 1:
            return _plain(match.group(2)) or None
    return None


def _summary(body: str) -> str | None:
    """First paragraph of the «Суть» section, else of the whole body."""
    lines = body.splitlines()
    for index, line in enumerate(lines):
        match = _HEADING.match(line)
        if match and _plain(match.group(2)).casefold() in _SUMMARY_TITLES:
            level = len(match.group(1))
            section = []
            for following in lines[index + 1:]:
                nested = _HEADING.match(following)
                if nested and len(nested.group(1)) <= level:
                    break
                section.append(following)
            found = _paragraphs(section)
            if found:
                return _plain(found[0]) or None
    found = _paragraphs(lines)
    return _plain(found[0]) if found else None


def _invalid(message: str) -> ValidationError:
    return ValidationError(message, "folderize.config_invalid")


def build_folder_config(meta: dict[str, Any], body: str | None, stem: str, *, title: str | None = None,
                        description: str | None = None, aliases: str | None = None,
                        order: int | None = None) -> dict[str, Any]:
    """Derive ``.config.json`` for the new folder from the entity itself (§4.2 of the plan).

    ``meta`` is the front matter of a Markdown document or the fields of a JSON
    record; ``body`` is the Markdown text (``None`` for a record). Explicit
    values win and are never shortened: an over-long one is refused.
    """
    text = _strip_front_matter(body) if body is not None else ""
    if title is not None:
        if not 1 <= len(title.strip()) <= _TITLE_MAX:
            raise _invalid(f"--title: непустая строка ≤{_TITLE_MAX} симв.")
        chosen = title.strip()
    else:
        candidates = [meta.get("title"), meta.get("name"), _first_heading(text), stem]
        chosen = next(" ".join(c.split()) for c in candidates if isinstance(c, str) and c.strip())
        chosen = _shorten(chosen, _TITLE_MAX)
    config: dict[str, Any] = {"schema_version": 1, "title": chosen}
    if description is not None:
        if len(description) > _DESCRIPTION_MAX:
            raise _invalid(f"--description: строка ≤{_DESCRIPTION_MAX} симв.")
        summary: str | None = description.strip()
    else:
        declared = next((v for v in (meta.get("description"), meta.get("summary"))
                         if isinstance(v, str) and v.strip()), None)
        summary = _plain(declared) if declared is not None else (_summary(text) if text else None)
        summary = _shorten(summary, _DESCRIPTION_MAX) if summary else None
    if summary:
        config["description"] = summary
    lang = meta.get("lang")
    if isinstance(lang, str) and 1 <= len(lang) <= _LANG_MAX:
        config["lang"] = lang
    tags = meta.get("tags")
    if isinstance(tags, list):
        kept = list(dict.fromkeys(t for t in tags if isinstance(t, str) and 1 <= len(t) <= _TAG_MAX))
        if kept:
            config["tags"] = kept
    if aliases is not None:
        config["aliases"] = aliases
    if order is not None:
        config["order"] = order
    return config


def render_folder_config(rel_cfg: str, config: dict[str, Any]) -> bytes:
    """Serialize and check the future ``.config.json`` with the ``validate`` code path."""
    text = json.dumps(config, ensure_ascii=False, indent=2) + "\n"
    _parsed, diagnostics = check_config_text(rel_cfg, text)
    errors = [d for d in diagnostics if d["severity"] == "error"]
    if errors:
        raise _invalid("; ".join(f"{d['code']}: {d['message']}" for d in errors))
    return text.encode("utf-8")
