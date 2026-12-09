"""Public type stubs for the todoc Python Agent API (stable surface)."""

from pathlib import Path
from typing import Any, Generic, TypeVar

T = TypeVar("T")

class TodocSDKError(Exception):
    code: str
    exit_code: int
    path: str | None
    fix_hint: str | None
    suggested_fixes: list[str]
    def __init__(
        self,
        code: str,
        message: str,
        *,
        exit_code: int = ...,
        path: str | None = ...,
        fix_hint: str | None = ...,
        suggested_fixes: list[str] | None = ...,
    ) -> None: ...
    def to_dict(self) -> dict[str, Any]: ...

class Page(Generic[T]):
    items: list[T]
    total: int
    truncated: bool
    next_cursor: int | None
    def __init__(self, items: list[T], total: int, truncated: bool, next_cursor: int | None) -> None: ...
    def has_more(self) -> bool: ...

class DocDetail:
    document: dict[str, Any]
    detail: dict[str, Any]
    def __init__(self, document: dict[str, Any], detail: dict[str, Any] = ...) -> None: ...
    def field(self, key: str, default: Any = ...) -> Any: ...

class PlanOperation:
    op: str
    target: str
    payload: dict[str, Any]
    def __init__(self, op: str, target: str, payload: dict[str, Any]) -> None: ...

class BatchPlan:
    operations: list[PlanOperation]
    def __init__(self, operations: list[PlanOperation]) -> None: ...
    @property
    def digest(self) -> str: ...
    @property
    def is_empty(self) -> bool: ...
    def to_dict(self) -> dict[str, Any]: ...

class ApplyResult:
    plan_digest: str
    applied: int
    skipped: list[str]
    generation_id: str | None
    corpus_digest: str | None
    def __init__(self, plan_digest: str, applied: int, skipped: list[str],
                 generation_id: str | None, corpus_digest: str | None) -> None: ...
    def to_dict(self) -> dict[str, Any]: ...

class BatchPlanBuilder:
    def create_document(
        self,
        *,
        doc_type: str,
        title: str,
        content: str,
        path: str | None = ...,
        tags: list[str] | None = ...,
        attributes: dict[str, Any] | None = ...,
    ) -> BatchPlanBuilder: ...
    def create_record(self, record: dict[str, Any]) -> BatchPlanBuilder: ...
    def build(self) -> BatchPlan: ...

class DatasetSession:
    root: Path
    mode: str
    dataset_id: str
    def docs_list(
        self,
        *,
        doc_type: str | None = ...,
        folder: str | None = ...,
        limit: int = ...,
        offset: int = ...,
        fields: tuple[str, ...] | None = ...,
    ) -> Page[dict[str, Any]]: ...
    def docs_get(self, ref: str) -> DocDetail: ...
    def docs_search(
        self,
        query: str,
        *,
        doc_type: str | None = ...,
        folder: str | None = ...,
        tag: str | None = ...,
        limit: int = ...,
        offset: int = ...,
        fields: tuple[str, ...] | None = ...,
    ) -> Page[dict[str, Any]]: ...
    def docs_collect_all(
        self,
        query: str,
        *,
        max_items: int = ...,
        **kwargs: Any,
    ) -> list[dict[str, Any]]: ...
    def records_query(
        self,
        *,
        entity_type: str | None = ...,
        filters: dict[str, Any] | None = ...,
        limit: int = ...,
        offset: int = ...,
        fields: tuple[str, ...] | None = ...,
    ) -> Page[dict[str, Any]]: ...
    # bug-query-filters-undocumented FilterOps contract for `filters` (record data fields):
    #   {"field": value}                 equality
    #   {"field": {"$in": [a, b]}}        membership
    #   {"field": {"$gte": x, "$lt": y}} comparison operators ($eq, $ne, $gt,
    #                                    $gte, $lt, $lte, $in, $nin, $exists)
    #   {"$and": [...], "$or": [...]}     boolean composition
    # `as_of` temporal slicing follows query_records(valid_from/valid_to).
    def records_get(self, record_id: str) -> dict[str, Any]: ...
    def relations_list(
        self,
        *,
        source: str | None = ...,
        target: str | None = ...,
        limit: int = ...,
        offset: int = ...,
    ) -> Page[dict[str, Any]]: ...
    def staleness_list(
        self, *, limit: int = ..., offset: int = ...
    ) -> Page[dict[str, Any]]: ...
    def staleness_inspect(self, ref: str) -> dict[str, Any]: ...
    def types_list(self) -> list[dict[str, Any]]: ...
    def resolve(self, ref: str) -> dict[str, Any]: ...
    def refresh(self) -> None: ...
    def batch_plan(self) -> BatchPlanBuilder: ...
    def apply_plan(
        self,
        plan: BatchPlan,
        *,
        expected_digest: str | None = ...,
        idempotency_key: str | None = ...,
    ) -> ApplyResult: ...

def open_session(root: str | Path = ..., mode: str = ...) -> DatasetSession: ...
