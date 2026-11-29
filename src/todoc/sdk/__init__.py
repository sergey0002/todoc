"""Public Python Agent API for todoc (Stage 17, PTC standard).

Agents should import :func:`open_session` and drive a ``DatasetSession``
instead of shelling out to the CLI. Read-only sessions never write to
``.todoc/index`` or history; write operations go through deterministic
``BatchPlan`` preview + CAS apply with one index rebuild per batch.

Tier D destructive commands (``revert``, ``changes``, ``history gc/adopt``,
``init``, ``tag``, ``skills``) stay CLI-only.
"""

from todoc.sdk.types import (
    ApplyResult,
    BatchPlan,
    DocDetail,
    Page,
    PlanOperation,
    TodocSDKError,
)
from todoc.sdk.session import (
    BatchPlanBuilder,
    DatasetSession,
    open_session,
)

__all__ = [
    "ApplyResult",
    "BatchPlan",
    "BatchPlanBuilder",
    "DatasetSession",
    "DocDetail",
    "Page",
    "PlanOperation",
    "TodocSDKError",
    "open_session",
]
