"""Composable document ranking (stage 13).

Ranking is decomposed into small, testable ranker modules that sum into a
final score. ``LexicalRanker`` is the deterministic baseline (title × 10 +
matched-term count); tag and folder-config boosts are additive modules. The
default chain reproduces the historical scoring exactly, so search results are
unchanged unless a ranker is explicitly added or removed.
"""

from __future__ import annotations

from pathlib import Path
from typing import Protocol


class RankingContext:
    """Everything a ranker needs to score one candidate document."""

    def __init__(self, *, title: str, matched: set[str], terms: set[str], tags: list[str],
                 mirrors_document: bool, rel_path: str,
                 cfg_tokens: dict[str, set[str]]) -> None:
        self.title = title
        self.matched = matched
        self.terms = terms
        self.tags = tags
        self.mirrors_document = mirrors_document
        self.rel_path = rel_path
        self.cfg_tokens = cfg_tokens


class Ranker(Protocol):
    """A single additive ranking contribution."""

    def score(self, ctx: RankingContext) -> float: ...


class LexicalRanker:
    """Baseline lexical score: title hits × 10 + number of matched terms."""

    def score(self, ctx: RankingContext) -> float:
        title_hits = 0 if ctx.mirrors_document else sum(
            1 for t in ctx.matched if t in ctx.title.lower())
        return title_hits * 10 + len(ctx.matched)


class TagBoostRanker:
    """Tag boost: exact tag × 8, kebab-part match × 3 (additive)."""

    def score(self, ctx: RankingContext) -> float:
        lowered_tags = {t.lower() for t in ctx.tags}
        matched = ctx.matched
        tag_exact = sum(1 for t in lowered_tags if t in matched)
        tag_partial = sum(
            1 for t in lowered_tags for part in t.split("-")
            if part and part in matched and t not in matched)
        return tag_exact * 8 + tag_partial * 3


class FolderConfigBoostRanker:
    """Folder-config boost: +2 per matching ancestor config token."""

    def score(self, ctx: RankingContext) -> float:
        if not ctx.cfg_tokens:
            return 0
        boost = 0
        rel_path = Path(ctx.rel_path)
        for anc in rel_path.parents:
            key = anc.as_posix()
            if key != "." and key in ctx.cfg_tokens:
                if any(term in tok for tok in ctx.cfg_tokens[key] for term in ctx.terms):
                    boost += 2
        return boost


class RankerRegistry:
    """Ordered, composable chain of rankers."""

    def __init__(self, rankers: list[Ranker] | None = None) -> None:
        self._rankers = list(rankers) if rankers is not None else [
            LexicalRanker(), TagBoostRanker(), FolderConfigBoostRanker(),
        ]

    @property
    def rankers(self) -> list[Ranker]:
        return list(self._rankers)

    def score(self, ctx: RankingContext) -> float:
        return sum(ranker.score(ctx) for ranker in self._rankers)


#: Default chain used by search: lexical baseline + tag + folder-config boosts.
DEFAULT_RANKER_REGISTRY = RankerRegistry()
