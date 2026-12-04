"""Token counting: harness counts when the store has them, otherwise ``ceil(chars / 4)``."""

from __future__ import annotations

import math
from typing import Any


def estimate(text: str) -> int:
    return math.ceil(len(text) / 4)


def estimated(text_in: str, text_out: str) -> dict[str, Any]:
    return {"in": estimate(text_in), "out": estimate(text_out), "counter": "chars4", "estimate": True}


def harness(tokens_in: int, tokens_out: int) -> dict[str, Any]:
    return {"in": tokens_in, "out": tokens_out, "counter": "harness", "estimate": False}


def cost(event: dict[str, Any]) -> int:
    tokens = event.get("tokens") or {}
    return int(tokens.get("in", 0)) + int(tokens.get("out", 0))


def waste_cost(event: dict[str, Any]) -> int:
    """What an unnecessary step cost: its own tokens plus its share of the model step that issued it."""
    return cost(event) + int(event.get("step_tokens", 0))
