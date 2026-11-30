"""Declarative filters shared by document and record collections."""

from __future__ import annotations

from collections.abc import Collection, Iterable, Mapping
from dataclasses import dataclass
from datetime import date
import json
from pathlib import Path, PurePosixPath
import re
from typing import Any

from todoc.adapters.formats.jsonfmt import parse_json
from todoc.errors import EXIT_USAGE, TodocError

MISSING = object()
OPERATORS = ("eq", "in", "has_any", "has_all", "exists", "gte", "lte")
DATE_FIELDS = frozenset({"created", "updated", "date"})
SCOPES: tuple[str, ...] = ("active", "archive", "all")


def _invalid(message: str) -> TodocError:
    return TodocError(message, EXIT_USAGE, "filter.invalid")


def parse_pipe_filter(
    values: Iterable[str],
    *,
    allowed: Collection[str] | None = None,
    unknown_code: str = "usage.unknown_value",
) -> tuple[str, ...]:
    """Split ``|``-separated CLI filter values, validating non-empty items and optional ``allowed`` set."""
    items = [part.strip() for raw in values for part in raw.split("|")]
    if any(part == "" for part in items):
        raise TodocError("A filter list contains an empty value.", EXIT_USAGE, "usage.empty_filter")
    unique = tuple(sorted(set(items)))
    if allowed is not None:
        unknown = [item for item in unique if item not in allowed]
        if unknown:
            raise TodocError(
                f"Unknown filter value(s): {', '.join(unknown)}.",
                EXIT_USAGE,
                unknown_code,
            )
    return unique


def _path_in_archive(rel_path: str, folder_types: Mapping[str, str] | None) -> bool:
    if not folder_types or rel_path in ("", "."):
        return False
    cur = PurePosixPath(rel_path)
    while str(cur) not in ("", "."):
        if folder_types.get(cur.as_posix()) == "archive":
            return True
        cur = cur.parent
    return False


def resolve_archive_scope(
    scope: str | None,
    *,
    explicit_scope: bool,
    dir_types: tuple[str, ...] = (),
    within_paths: tuple[str, ...] = (),
    folder_types: Mapping[str, str] | None = None,
) -> str:
    """Resolve effective archive visibility scope and reject conflicting ``--scope`` combinations."""
    within_archived = any(_path_in_archive(p, folder_types) for p in within_paths)
    if not explicit_scope:
        if within_archived:
            raise TodocError(
                "Target --within path is inside an archive folder; pass --scope archive or --scope all explicitly.",
                EXIT_USAGE,
                "usage.scope_conflict",
            )
        if "archive" in dir_types:
            return "archive" if dir_types == ("archive",) else "all"
        return "active"
    effective = scope or "active"
    if effective not in SCOPES:
        raise TodocError(f"Unknown scope {effective!r}. Expected one of {', '.join(SCOPES)}.", EXIT_USAGE, "usage.unknown_value")
    if effective == "active" and ("archive" in dir_types or within_archived):
        raise TodocError(
            "Conflicting --scope active with archive target; use --scope archive or --scope all.",
            EXIT_USAGE,
            "usage.scope_conflict",
        )
    return effective


def matches_scope(is_archived: bool, scope: str) -> bool:
    """Return True when ``is_archived`` matches ``scope`` (``active`` | ``archive`` | ``all``)."""
    if scope == "all":
        return True
    if scope == "archive":
        return bool(is_archived)
    return not bool(is_archived)


def matches_dir_types(dir_type: str, is_archived: bool, dir_types: tuple[str, ...]) -> bool:
    """Match effective ``dir_type`` (plus ``archive`` ancestor flag) against ``--dir-type`` filter."""
    if not dir_types:
        return True
    return dir_type in dir_types or ("archive" in dir_types and bool(is_archived))


def split_values(arguments: Iterable[str]) -> tuple[str, ...]:
    values = {part.strip() for arg in arguments for part in arg.split("|")}
    if "" in values:
        raise _invalid("A filter list contains an empty value.")
    return tuple(sorted(values))


def _field_tokens(field: str) -> list[str]:
    if field.startswith("/"):
        parts = field[1:].split("/")
        if any(re.search(r"~(?![01])", token) for token in parts):
            raise _invalid(f"Invalid JSON Pointer: {field!r}.")
        return [token.replace("~1", "/").replace("~0", "~") for token in parts]
    parts = field.split(".")
    if not all(parts):
        raise _invalid(f"Invalid attribute path: {field!r}.")
    return parts


def _pointer(parts: Iterable[str]) -> str:
    return "/" + "/".join(part.replace("~", "~0").replace("/", "~1") for part in parts)


def field_value(row: dict[str, Any], field: str) -> Any:
    value: Any = row
    for key in _field_tokens(field):
        if isinstance(value, dict) and key in value:
            value = value[key]
        elif (isinstance(value, list) and key.isascii() and key.isdecimal() and len(key) <= 9
              and int(key) < len(value)):
            value = value[int(key)]
        else:
            return MISSING
    return value


def _key(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False)


def _scalar(value: Any) -> bool:
    return value is None or type(value) in (str, int, float, bool)


def _equal(left: Any, right: Any) -> bool:
    return type(left) is type(right) and left == right


def _matches(actual: Any, op: str, value: Any) -> bool:
    if op == "exists":
        return (actual is not MISSING) == value
    if actual is MISSING:
        return False
    if op == "eq":
        return _equal(actual, value)
    if op == "in":
        return any(_equal(actual, wanted) for wanted in value)
    if op in ("has_any", "has_all"):
        if not isinstance(actual, list):
            return False
        predicate = any if op == "has_any" else all
        return predicate(any(_equal(item, wanted) for item in actual) for wanted in value)
    if type(actual) is not type(value):
        return False
    return actual >= value if op == "gte" else actual <= value


def matches_conditions(row: dict[str, Any], conditions: tuple[tuple[str, str, Any], ...]) -> bool:
    return all(_matches(field_value(row, field), op, value) for field, op, value in conditions)


# --- Operator-tree (AND/OR/NOT) -------------------------------------------
# Explicit AST for filter expressions. The flat ``conditions`` tuple above
# stays an implicit AND (backward compatibility); filter files may also
# declare an explicit ``expression`` tree for AND/OR/NOT composition.


@dataclass(frozen=True)
class Condition:
    """A leaf node: one (field, operator, operand) match."""

    field: str
    op: str
    value: Any


@dataclass(frozen=True)
class And:
    """Logical conjunction of sub-expressions."""

    children: tuple[Any, ...]


@dataclass(frozen=True)
class Or:
    """Logical disjunction of sub-expressions."""

    children: tuple[Any, ...]


@dataclass(frozen=True)
class Not:
    """Logical negation of a sub-expression."""

    child: Any


def _parse_expression(data: Any, *, where: str) -> Any:
    """Parse one expression node from a filter file.

    Accepted shapes:

    * ``{"condition": {"field", "op", "value"}}`` — a leaf;
    * ``{"and": [nodes]}`` / ``{"or": [nodes]}`` — a group;
    * ``{"not": node}`` — negation.
    """
    if not isinstance(data, dict):
        raise _invalid(f"{where}: an expression node must be an object.")
    keys = set(data)
    if keys == {"condition"}:
        leaf = data["condition"]
        if not isinstance(leaf, dict) or set(leaf) != {"field", "op", "value"}:
            raise _invalid(f"{where}: a condition requires field, op and value.")
        return Condition(leaf["field"], leaf["op"], leaf["value"])
    if keys == {"and"}:
        items = data["and"]
        if not isinstance(items, list) or not items:
            raise _invalid(f"{where}: 'and' requires a nonempty array.")
        return And(tuple(_parse_expression(item, where=f"{where}.and") for item in items))
    if keys == {"or"}:
        items = data["or"]
        if not isinstance(items, list) or not items:
            raise _invalid(f"{where}: 'or' requires a nonempty array.")
        return Or(tuple(_parse_expression(item, where=f"{where}.or") for item in items))
    if keys == {"not"}:
        return Not(_parse_expression(data["not"], where=f"{where}.not"))
    raise _invalid(
        f"{where}: an expression node needs exactly one of "
        "condition/and/or/not."
    )


def _matches_expression(row: dict[str, Any], node: Any) -> bool:
    if isinstance(node, Condition):
        return _matches(field_value(row, node.field), node.op, node.value)
    if isinstance(node, And):
        return all(_matches_expression(row, child) for child in node.children)
    if isinstance(node, Or):
        return any(_matches_expression(row, child) for child in node.children)
    if isinstance(node, Not):
        return not _matches_expression(row, node.child)
    raise _invalid("Invalid filter expression node.")


def schema_field(declared: Mapping[str, Any], field: str) -> Any:
    spec: Any = {"properties": declared}
    for key in _field_tokens(field):
        if not isinstance(spec, dict):
            return MISSING
        if spec.get("type") == "array" and key.isascii() and key.isdecimal():
            spec = spec.get("items", MISSING)
        else:
            spec = spec.get("properties", {}).get(key, MISSING)
    return spec


def _field_types(rows: list[dict[str, Any]], field: str, declared: Mapping[str, Any]) -> tuple[set[type], set[type]]:
    types: set[type] = set()
    items: set[type] = set()
    for row in rows:
        value = field_value(row, field)
        if value is MISSING or value is None:
            continue
        types.add(type(value))
        if isinstance(value, list):
            items.update(type(item) for item in value if item is not None)
    aliases = {"boolean": bool, "string": str, "integer": int, "number": float, "array": list, "object": dict}
    spec = schema_field(declared, field)
    if isinstance(spec, dict):
        # A declared number includes existing integer and floating values.
        declared_type = aliases.get(spec.get("type")) if isinstance(spec.get("type"), str) else None
        if not types and declared_type is not None:
            types.add(declared_type)
        item_spec = spec.get("items")
        if not items and isinstance(item_spec, dict) and isinstance(item_spec.get("type"), str):
            item_type = aliases.get(item_spec["type"])
            if item_type is not None:
                items.add(item_type)
    return types, items


def _coerce(value: str, target: type) -> Any:
    if target is str:
        return value
    try:
        parsed = json.loads(value)
    except (ValueError, RecursionError) as exc:
        raise _invalid(f"Invalid {target.__name__} operand: {value!r}.") from exc
    if target is float and type(parsed) is int:
        try:
            parsed = float(parsed)
        except OverflowError as exc:
            raise _invalid(f"Invalid numeric operand: {value!r}.") from exc
    if type(parsed) is not target:
        raise _invalid(f"Expected a {target.__name__} operand, got {value!r}.")
    return parsed


def _load_filter_file(path: Path) -> Any:
    try:
        data, errors = parse_json(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError) as exc:
        raise _invalid(f"Cannot read filter file {path}: {exc}") from exc
    if (errors or not isinstance(data, dict) or type(data.get("schema_version")) is not int
            or data["schema_version"] != 1):
        raise _invalid("Expected a version 1 filter file with a conditions array.")
    if "expression" in data:
        if "conditions" in data:
            raise _invalid("A filter file uses either 'conditions' or 'expression', not both.")
        return _parse_expression(data["expression"], where="expression")
    if not isinstance(data.get("conditions"), list):
        raise _invalid("Expected a version 1 filter file with a conditions array.")
    rules = []
    for rule in data["conditions"]:
        if not isinstance(rule, dict) or set(rule) != {"field", "op", "value"}:
            raise _invalid("Each filter condition requires field, op and value.")
        rules.append((rule["field"], rule["op"], rule["value"]))
    return rules


def _normalize_leaf(
    field: Any, op: Any, value: Any,
    rows: list[dict[str, Any]], declared: Mapping[str, Any],
) -> tuple[str, str, Any]:
    """Validate one leaf and return its canonical (field, op, value) form."""
    if not isinstance(field, str) or op not in OPERATORS:
        raise _invalid(f"Unknown field path or operator: {field!r} {op!r}.")
    parts = _field_tokens(field)
    field = _pointer(parts)
    spec = schema_field(declared, field)
    if spec is MISSING and not any(field_value(row, field) is not MISSING for row in rows):
        raise _invalid(f"Unknown attribute {field!r} in the selected scope.")
    types, items = _field_types(rows, field, declared)
    if len(types) > 1 and op != "exists":
        raise _invalid(f"Incompatible types for field {field!r}. Narrow the selection.")
    if op == "exists":
        if type(value) is not bool:
            raise _invalid("exists requires a Boolean operand.")
    elif op in ("in", "has_any", "has_all"):
        targets = types if op == "in" else items
        if (not isinstance(value, list) or not value
                or not all(_scalar(item) and (item is None or not targets or type(item) in targets)
                           for item in value)):
            raise _invalid(f"{op} requires a nonempty array of compatible scalar operands for {field!r}.")
        if op != "in" and types and types != {list}:
            raise _invalid(f"{op} requires an array field, got {field!r}.")
    elif not _scalar(value) or (types and value is not None and type(value) not in types):
        raise _invalid(f"Incompatible operand for {field!r}.")
    if op in ("gte", "lte"):
        if type(value) not in (int, float, str):
            raise _invalid("A range endpoint must be a number or a date/string.")
        if parts[-1] in DATE_FIELDS or (
            isinstance(spec, dict) and spec.get("format") == "date"
        ):
            try:
                if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
                    raise ValueError
                date.fromisoformat(value)
            except ValueError as exc:
                raise _invalid(f"Invalid calendar date for {field!r}: {value!r}.") from exc
    try:
        if isinstance(value, list):
            value = [json.loads(item) for item in sorted({_key(item) for item in value})]
    except ValueError as exc:
        raise _invalid(f"Non-finite numeric operand for {field!r}.") from exc
    return field, op, value


def compile_conditions(
    rows: list[dict[str, Any]], declared: Mapping[str, Any],
    attributes: tuple[tuple[str, str], ...] = (), filter_file: Path | None = None,
) -> tuple[tuple[str, str, Any], ...]:
    """Resolve operands once before matching, then canonicalize for the cursor."""
    raw = _load_filter_file(filter_file) if filter_file is not None else []
    if isinstance(raw, (Condition, And, Or, Not)):
        raise _invalid(
            "The filter file uses an operator expression; "
            "use compile_expression() to match it."
        )
    groups: dict[str, list[str]] = {}
    for field, operand in attributes:
        groups.setdefault(_pointer([field]), []).append(operand)
    for field, operands in groups.items():
        types, items = _field_types(rows, field, declared)
        target_types = items if types == {list} else types
        if len(target_types) > 1 or any(kind in (dict, list) for kind in target_types):
            raise _invalid(f"Incompatible values for attribute {field!r}. Narrow the selection.")
        target = next(iter(target_types), str)
        values = [_coerce(value, target) for value in split_values(operands)]
        raw.append((field, "has_any" if types == {list} else "in", values))

    normalized = {}
    for field, op, value in raw:
        norm = _normalize_leaf(field, op, value, rows, declared)
        normalized[_key([norm[0], norm[1], norm[2]])] = norm
    return tuple(normalized[key] for key in sorted(normalized))


def filter_file_expression(filter_file: Path | None) -> Any:
    """Return the parsed operator expression from a filter file, or None.

    ``None`` means the file uses the flat ``conditions`` array (or no file
    was given), which :func:`compile_conditions` handles as implicit AND.
    """
    if filter_file is None:
        return None
    parsed = _load_filter_file(filter_file)
    if isinstance(parsed, (And, Or, Not, Condition)):
        return parsed
    return None


def compile_expression(
    rows: list[dict[str, Any]], declared: Mapping[str, Any],
    attributes: tuple[tuple[str, str], ...] = (), filter_file: Path | None = None,
) -> Any:
    """Compile an operator-tree (AND/OR/NOT) into a normalized AST.

    The expression is read from the filter file's ``expression`` key (the
    flat ``conditions`` array is not used here). Leaf conditions go through
    the same validation as flat conditions. The resulting tree can be
    evaluated with :func:`matches_expression`.
    """
    parsed = _load_filter_file(filter_file) if filter_file is not None else None
    if parsed is None:
        raise _invalid("An expression filter requires a filter file.")
    if not isinstance(parsed, (And, Or, Not, Condition)):
        raise _invalid("A filter file with 'conditions' cannot be compiled as an expression.")

    def _compile(node: Any, where: str) -> Any:
        if isinstance(node, Condition):
            norm = _normalize_leaf(node.field, node.op, node.value, rows, declared)
            return Condition(*norm)
        if isinstance(node, And):
            return And(tuple(_compile(child, where) for child in node.children))
        if isinstance(node, Or):
            return Or(tuple(_compile(child, where) for child in node.children))
        if isinstance(node, Not):
            return Not(_compile(node.child, where))
        raise _invalid(f"{where}: invalid filter expression node.")

    tree = _compile(parsed, "expression")
    attr_conditions = compile_conditions(rows, declared, attributes)
    if attr_conditions:
        attrs = And(tuple(Condition(*leaf) for leaf in attr_conditions))
        tree = And((tree, attrs))
    return tree


def matches_expression(row: dict[str, Any], expression: Any) -> bool:
    """Evaluate a compiled operator-tree (AND/OR/NOT) against one row."""
    return _matches_expression(row, expression)


def tag_matches(tags: list[str], any_tags: tuple[str, ...], all_tags: tuple[str, ...]) -> bool:
    available = {tag.casefold() for tag in tags}
    return (not any_tags or not available.isdisjoint(any_tags)) and available.issuperset(all_tags)
