"""Deterministic section candidates for a new skill.

The package never guesses: it ranks sections by plain token overlap and says
when the choice is ambiguous; the agent (or the user) picks the section.

Tokens are ``\\w{3,}`` words, lowercased, of the skill name (hyphens as spaces)
and description. The score of a section is

* 3 × tokens shared with its ``aliases`` / ``tags``,
* 2 × tokens shared with its ``title``,
* 1 × tokens shared with its ``description``,
* 1 × tokens shared with the names of skills already in the section.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass

from skill_manager.model import SectionMeta, SkillInfo


@dataclass(frozen=True)
class Placement:
    section: str
    score: int
    #: ``kind:token`` in the order alias/tag, title, description, sibling
    evidence: tuple[str, ...]


@dataclass(frozen=True)
class PlacementResult:
    candidates: list[Placement]
    ambiguous: bool
    duplicate_of: str | None


def tokens(*texts: str) -> set[str]:
    return set(re.findall(r"\w{3,}", " ".join(texts).replace("-", " ").lower()))


def _join(values: Iterable[str]) -> str:
    return " ".join(values)


def suggest_sections(name: str, description: str, sections: Mapping[str, SectionMeta],
                     skills: Sequence[SkillInfo]) -> PlacementResult:
    """Sections with a positive score sorted by ``(-score, section)``.

    Candidate sections are the configured ones plus every section that already
    holds a skill. A skill with the same ``name`` makes the result a duplicate
    (``duplicate_of`` set, no candidates).
    """
    duplicate = next((s.path for s in skills if s.name == name), None)
    if duplicate is not None:
        return PlacementResult([], True, duplicate)
    wanted = tokens(name, description)
    siblings: dict[str, set[str]] = {}
    for skill in skills:
        if skill.section:
            siblings.setdefault(skill.section, set()).update(tokens(skill.name))
    candidates: list[Placement] = []
    for section in sorted(set(sections) | set(siblings)):
        meta = sections.get(section, SectionMeta(section))
        aliases = tokens(_join(meta.aliases))
        tagged = tokens(_join(meta.tags)) - aliases
        evidence = [f"alias:{t}" for t in sorted(wanted & aliases)] + [f"tag:{t}" for t in sorted(wanted & tagged)]
        score = 3 * len(evidence)
        for kind, weight, words in (("title", 2, tokens(meta.title)), ("description", 1, tokens(meta.description)),
                                    ("sibling", 1, siblings.get(section, set()))):
            shared = sorted(wanted & words)
            score += weight * len(shared)
            evidence += [f"{kind}:{t}" for t in shared]
        if score:
            candidates.append(Placement(section, score, tuple(evidence)))
    candidates.sort(key=lambda c: (-c.score, c.section))
    ambiguous = not candidates or (len(candidates) > 1 and candidates[0].score == candidates[1].score)
    return PlacementResult(candidates, ambiguous, None)
