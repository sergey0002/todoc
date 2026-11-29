"""Stage 13 — composable document ranking."""

from __future__ import annotations

from todoc.application.ranker import (
    DEFAULT_RANKER_REGISTRY,
    FolderConfigBoostRanker,
    LexicalRanker,
    RankerRegistry,
    RankingContext,
    TagBoostRanker,
)


def _ctx(**overrides) -> RankingContext:
    base = dict(
        title="Design tokens",
        matched={"design", "tokens"},
        terms={"design", "tokens"},
        tags=[],
        mirrors_document=False,
        rel_path="notes/design.md",
        cfg_tokens={},
    )
    base.update(overrides)
    return RankingContext(**base)


def test_lexical_ranker_title_boost() -> None:
    ctx = _ctx(title="Design tokens", matched={"design"})
    assert LexicalRanker().score(ctx) == 1 * 10 + 1  # one title hit + one matched


def test_lexical_ranker_no_title_hit() -> None:
    ctx = _ctx(title="Unrelated", matched={"design"})
    assert LexicalRanker().score(ctx) == 0 * 10 + 1


def test_lexical_ranker_mirrors_document_skips_title_boost() -> None:
    ctx = _ctx(title="Design tokens", matched={"design"}, mirrors_document=True)
    assert LexicalRanker().score(ctx) == 0 * 10 + 1


def test_tag_boost_ranker_exact_and_partial() -> None:
    ctx = _ctx(tags=["design", "front-end"], matched={"design", "front"}, terms={"design", "front"})
    # exact: "design" in matched → 1*8; partial: "front-end" kebab part "front" in matched,
    # full tag not in matched → 1*3.
    assert TagBoostRanker().score(ctx) == 8 + 3


def test_tag_boost_ranker_no_tags() -> None:
    assert TagBoostRanker().score(_ctx(tags=[])) == 0


def test_folder_config_boost_ranker() -> None:
    ctx = _ctx(rel_path="notes/sub/design.md", cfg_tokens={"notes": {"design"}, "notes/sub": {"other"}},
               terms={"design"})
    assert FolderConfigBoostRanker().score(ctx) == 2  # one matching ancestor


def test_folder_config_boost_no_tokens() -> None:
    assert FolderConfigBoostRanker().score(_ctx(cfg_tokens={})) == 0


def test_registry_composes_rankers() -> None:
    registry = RankerRegistry([LexicalRanker(), TagBoostRanker()])
    ctx = _ctx(title="Design", matched={"design"}, tags=["design"], terms={"design"})
    assert registry.score(ctx) == LexicalRanker().score(ctx) + TagBoostRanker().score(ctx)


def test_default_registry_matches_historical_scoring() -> None:
    # title ×10 + len(matched) + tag exact ×8 + tag partial ×3 + cfg boost ×2
    ctx = _ctx(
        title="Design tokens",
        matched={"design", "tokens"},
        terms={"design", "tokens"},
        tags=["design", "tokens-x"],
        rel_path="notes/a/design.md",
        cfg_tokens={"notes": {"design"}},
    )
    # lexical: 2 title hits *10 + 2 matched = 22
    # tag: exact "design"(1)*8 + partial "tokens-x" part "tokens"(1)*3 = 11
    # cfg: notes matches "design" → +2
    expected = 22 + 11 + 2
    assert DEFAULT_RANKER_REGISTRY.score(ctx) == expected


def test_default_registry_has_three_rankers() -> None:
    names = {type(r).__name__ for r in DEFAULT_RANKER_REGISTRY.rankers}
    assert names == {"LexicalRanker", "TagBoostRanker", "FolderConfigBoostRanker"}
