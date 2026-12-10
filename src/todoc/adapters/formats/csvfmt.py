"""CSV adapter: explicit dialect, header/width checks, row locations."""

from __future__ import annotations

import csv
import io
from dataclasses import dataclass, field


@dataclass
class CsvDoc:
    headers: list[str]
    rows: list[dict[str, str]]
    errors: list[str] = field(default_factory=list)
    dialect: str = "comma"


_DELIMITERS = {"comma": ",", "semicolon": ";", "tab": "\t"}


def _detect_dialect(sample: str) -> str:
    """Sniff the delimiter; when rows disagree in width, trust the header line.

    ``csv.Sniffer`` gives up on ragged rows, and a silent fallback to comma would read a
    semicolon file as one column and hide ``csv.wrong_width`` for the very short row.
    """
    try:
        delimiter = csv.Sniffer().sniff(sample, delimiters=[",", ";", "\t"]).delimiter
    except csv.Error:
        header = sample.splitlines()[0] if sample else ""
        counts = {name: header.count(char) for name, char in _DELIMITERS.items()}
        best = max(counts, key=lambda name: counts[name])
        return best if counts[best] else "comma"
    return {";": "semicolon", "\t": "tab"}.get(delimiter, "comma")


def parse_csv(text: str, max_rows: int = 1000000) -> CsvDoc:
    errors: list[str] = []
    if text.startswith("\ufeff"):
        text = text[1:]
    dialect_name = _detect_dialect(text[:4096])
    delimiter = _DELIMITERS[dialect_name]
    reader = csv.reader(io.StringIO(text), delimiter=delimiter)
    try:
        raw_rows = list(reader)
    except csv.Error as exc:
        return CsvDoc(headers=[], rows=[], errors=[f"csv.parse_error: {exc}"], dialect=dialect_name)
    if not raw_rows:
        return CsvDoc(headers=[], rows=[], errors=["csv.empty"], dialect=dialect_name)
    headers = [h.strip() for h in raw_rows[0]]
    if not headers or all(h == "" for h in headers):
        errors.append("csv.missing_header")
    seen: set[str] = set()
    for h in headers:
        if h in seen:
            errors.append(f"csv.duplicate_header: {h}")
        seen.add(h)
    rows: list[dict[str, str]] = []
    for lineno, raw in enumerate(raw_rows[1:], start=2):
        if len(raw) != len(headers):
            errors.append(f"csv.wrong_width: row {lineno} has {len(raw)} fields, expected {len(headers)}")
            continue
        if len(rows) >= max_rows:
            errors.append("csv.too_many_rows")
            break
        rows.append(dict(zip(headers, raw)))
    return CsvDoc(headers=headers, rows=rows, errors=errors, dialect=dialect_name)
