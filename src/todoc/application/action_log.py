"""Operational CLI action and call logging outside DATA_ROOT.

Pure application module: no ``click`` imports and no writes to ``stdout``.
Logs live in ``{XDG_STATE_HOME|~/.local/state}/todoc/logs/<dataset_id>.jsonl``
(or ``global.jsonl`` before a dataset is resolved) with automatic rotation
and strict fail-open behavior on filesystem errors.
"""

from __future__ import annotations

import contextvars
from datetime import datetime, timezone
import json
import logging
from logging.handlers import RotatingFileHandler
import os
import re
import sys
import time
import uuid
from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from todoc.adapters.filesystem.scanner import file_hash, is_within_root
from todoc.application.state import get_var
from todoc.errors import AccessError, TodocError, ValidationError

LOG_LEVELS: tuple[str, ...] = ("off", "error", "warning", "notice", "all")
LEVEL_ORDER: dict[str, int] = {
    "off": 0,
    "error": 10,
    "warning": 20,
    "notice": 30,
    "all": 40,
}
TRACE_ENTRY_FIELDS: tuple[str, ...] = (
    "ts",
    "call_id",
    "session_id",
    "level",
    "dataset_id",
    "command",
    "ok",
    "exit_code",
    "duration_ms",
    "rev",
    "change_id",
    "argv",
    "metrics",
    "diagnostics",
    "input_files",
)
_DATE_ONLY_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")

DEFAULT_MAX_BYTES: int = 10_485_760
DEFAULT_BACKUP_COUNT: int = 3
_MIN_MAX_BYTES: int = 1024
_MAX_BACKUP_COUNT: int = 100
_MAX_SESSION_ID_CHARS: int = 128
_ALLOWED_LOGGING_KEYS: frozenset[str] = frozenset({"level", "max_bytes", "backup_count"})


@dataclass(frozen=True)
class LoggingConfig:
    level: str
    log_file: Path | None
    log_stderr: bool
    session_id: str | None
    max_bytes: int = DEFAULT_MAX_BYTES
    backup_count: int = DEFAULT_BACKUP_COUNT
    source: str = "default"


def logs_dir() -> Path:
    """Return ``{XDG_STATE_HOME|~/.local/state}/todoc/logs``."""
    xdg = os.environ.get("XDG_STATE_HOME")
    base = Path(xdg) if xdg else Path.home() / ".local" / "state"
    return base / "todoc" / "logs"


def log_file_for(dataset_id: str | None, explicit_file: Path | None = None) -> Path:
    """Resolve the target JSONL path for ``dataset_id`` (or ``global.jsonl``)."""
    if explicit_file is not None:
        return explicit_file.resolve()
    filename = f"{dataset_id}.jsonl" if dataset_id else "global.jsonl"
    return logs_dir() / filename


def _validate_level_name(value: Any, source_label: str) -> str:
    if not isinstance(value, str) or value not in LEVEL_ORDER:
        allowed = ", ".join(LOG_LEVELS)
        raise ValidationError(
            f"Invalid log level in {source_label}: {value!r} (expected one of: {allowed})",
            "config.invalid_logging",
        )
    return value


def validate_logging_section(raw: Any, source_label: str = "dataset.json") -> dict[str, Any]:
    """Validate optional ``dataset.json['logging']`` block."""
    if not isinstance(raw, dict):
        raise ValidationError(
            f"{source_label}: 'logging' must be a JSON object",
            "config.invalid_logging",
        )
    unknown = sorted(set(raw) - _ALLOWED_LOGGING_KEYS)
    if unknown:
        raise ValidationError(
            f"{source_label}: unknown logging keys: {', '.join(unknown)}",
            "config.invalid_logging",
        )
    normalized: dict[str, Any] = {}
    if "level" in raw:
        normalized["level"] = _validate_level_name(raw["level"], f"{source_label}:logging.level")
    if "max_bytes" in raw:
        max_bytes = raw["max_bytes"]
        if isinstance(max_bytes, bool) or not isinstance(max_bytes, int) or max_bytes < _MIN_MAX_BYTES:
            raise ValidationError(
                f"{source_label}: logging.max_bytes must be an integer >= {_MIN_MAX_BYTES}",
                "config.invalid_logging",
            )
        normalized["max_bytes"] = max_bytes
    if "backup_count" in raw:
        backup_count = raw["backup_count"]
        if (
            isinstance(backup_count, bool)
            or not isinstance(backup_count, int)
            or not (0 <= backup_count <= _MAX_BACKUP_COUNT)
        ):
            raise ValidationError(
                f"{source_label}: logging.backup_count must be an integer between 0 and {_MAX_BACKUP_COUNT}",
                "config.invalid_logging",
            )
        normalized["backup_count"] = backup_count
    return normalized


def _normalize_session_id(raw: str | None) -> str | None:
    if raw is None:
        return None
    cleaned = raw.strip()
    if not cleaned:
        return None
    return cleaned[:_MAX_SESSION_ID_CHARS]


def _read_state_level_fail_open(dataset_id: str | None) -> str | None:
    if not dataset_id:
        return None
    try:
        val = get_var(dataset_id, "log.level")
    except ValidationError:
        return None
    return val if val in LEVEL_ORDER else None


def resolve_logging_config(
    *,
    cli_level: str | None = None,
    cli_file: str | None = None,
    log_stderr: bool = False,
    cli_session_id: str | None = None,
    dataset_id: str | None = None,
    dataset_logging: dict[str, Any] | None = None,
    default_level: str = "off",
    active_roots: Sequence[Path] = (),
) -> LoggingConfig:
    """Resolve effective logging config across CLI -> ENV -> state.json -> dataset.json -> default."""
    validated_default = _validate_level_name(default_level, "default")
    ds_cfg = validate_logging_section(dataset_logging, "dataset.json") if dataset_logging is not None else {}
    max_bytes = int(ds_cfg.get("max_bytes", DEFAULT_MAX_BYTES))
    backup_count = int(ds_cfg.get("backup_count", DEFAULT_BACKUP_COUNT))

    env_level = os.environ.get("TODOC_LOG_LEVEL")
    if cli_level is not None:
        level = _validate_level_name(cli_level, "--log-level")
        source = "cli"
    elif env_level is not None and env_level.strip():
        level = _validate_level_name(env_level.strip(), "TODOC_LOG_LEVEL")
        source = "env"
    else:
        state_level = _read_state_level_fail_open(dataset_id)
        if state_level is not None:
            level = state_level
            source = "state"
        elif "level" in ds_cfg:
            level = str(ds_cfg["level"])
            source = "dataset"
        else:
            level = validated_default
            source = "default"

    env_file = os.environ.get("TODOC_LOG_FILE")
    raw_file = cli_file if cli_file is not None else (env_file.strip() if env_file and env_file.strip() else None)
    explicit_path = Path(raw_file).resolve() if raw_file is not None else None
    if explicit_path is not None:
        for root in active_roots:
            if is_within_root(root, explicit_path):
                raise AccessError(
                    f"Operational log file cannot reside inside DATA_ROOT ({root.resolve()}): {explicit_path}",
                    "trace.log_inside_data_root",
                )

    raw_session = cli_session_id if cli_session_id is not None else os.environ.get("TODOC_SESSION_ID")
    session_id = _normalize_session_id(raw_session)
    return LoggingConfig(
        level=level,
        log_file=log_file_for(dataset_id, explicit_path),
        log_stderr=bool(log_stderr),
        session_id=session_id,
        max_bytes=max_bytes,
        backup_count=backup_count,
        source=source,
    )


MAX_ARG_CHARS: int = 256
MAX_LOGGED_DIAGNOSTICS: int = 20
FILE_PAYLOAD_FLAGS: frozenset[str] = frozenset({
    "--patch-file",
    "--input-file",
    "--query-file",
    "--attributes-file",
    "--filter-file",
})

_UNCONDITIONAL_NOTICE_COMMANDS: frozenset[str] = frozenset({
    "init",
    "sync",
    "fix",
    "revert",
    "tag",
    "index rebuild",
    "docs new",
    "docs edit",
    "docs move",
    "docs mv",
    "folderize",
    "records create",
    "records edit",
    "records undo-relation",
    "skills attach",
    "skills import",
    "state set",
    "state unset",
    "change open",
    "change apply",
    "change archive",
    "change revert",
    "history gc",
    "history adopt",
    "history export",
    "trace clear",
})

_HYBRID_NOTICE_FLAGS: dict[str, str] = {
    "docs status": "--set",
    "records status": "--set",
    "stale": "--ack",
    "interop export": "--write",
    "docs flow render": "--write",
    "types guide": "--out",
    "doctor": "--fix",
}


def _truncate_arg(token: str) -> str:
    if len(token) <= MAX_ARG_CHARS:
        return token
    return token[: MAX_ARG_CHARS - 3] + "..."


def _inspect_payload_file(flag: str, raw_path: str) -> dict[str, Any]:
    truncated_path = _truncate_arg(raw_path)
    candidate = Path(raw_path)
    try:
        size = candidate.stat().st_size
        digest = file_hash(candidate)
    except OSError:
        return {"flag": flag, "path": truncated_path, "exists": False}
    return {"flag": flag, "path": truncated_path, "exists": True, "size": size, "sha256": digest}


def sanitize_argv(argv: Sequence[str]) -> tuple[list[str], list[dict[str, Any]]]:
    """Truncate long argv tokens and summarize payload files by size + sha256 only."""
    sanitized: list[str] = []
    input_files: list[dict[str, Any]] = []
    idx = 0
    total = len(argv)
    while idx < total:
        token = str(argv[idx])
        flag_name, sep, attached = token.partition("=")
        if sep and flag_name in FILE_PAYLOAD_FLAGS:
            sanitized.append(_truncate_arg(token))
            input_files.append(_inspect_payload_file(flag_name, attached))
            idx += 1
            continue
        sanitized.append(_truncate_arg(token))
        if token in FILE_PAYLOAD_FLAGS and idx + 1 < total:
            val = str(argv[idx + 1])
            sanitized.append(_truncate_arg(val))
            input_files.append(_inspect_payload_file(token, val))
            idx += 2
            continue
        idx += 1
    return sanitized, input_files


def _has_flag(argv: Sequence[str], flag: str) -> bool:
    prefix = flag + "="
    return any(tok == flag or tok.startswith(prefix) for tok in argv)


def classify_event_level(
    command: str,
    argv: Sequence[str],
    ok: bool,
    exit_code: int,
    diagnostics: Sequence[dict[str, Any]],
    metrics: dict[str, Any],
) -> str:
    """Classify completed CLI invocation into error / warning / notice / all."""
    if not ok or exit_code != 0 or any(d.get("severity") == "error" for d in diagnostics):
        return "error"
    if metrics.get("executed") is False:
        return "all"
    if command not in ("trace tail", "trace stats") and (
        any(d.get("severity") == "warning" for d in diagnostics)
        or bool(metrics.get("truncated"))
        or bool(metrics.get("history_degraded"))
    ):
        return "warning"
    if command in _UNCONDITIONAL_NOTICE_COMMANDS:
        return "notice"
    hybrid_flag = _HYBRID_NOTICE_FLAGS.get(command)
    if hybrid_flag is not None and _has_flag(argv, hybrid_flag):
        return "notice"
    return "all"


def should_emit_log(event_level: str, configured_level: str) -> bool:
    """Return True when ``event_level`` should be logged at ``configured_level``."""
    cfg_order = LEVEL_ORDER[configured_level]
    if cfg_order == 0:
        return False
    return LEVEL_ORDER[event_level] <= cfg_order


def compact_diagnostics(diagnostics: Sequence[dict[str, Any]]) -> list[dict[str, str]]:
    """Keep at most MAX_LOGGED_DIAGNOSTICS compact {code, severity, path} items."""
    return [
        {
            "code": str(item.get("code", "")),
            "severity": str(item.get("severity", "error")),
            "path": str(item.get("path", "")),
        }
        for item in diagnostics[:MAX_LOGGED_DIAGNOSTICS]
    ]


def write_log_entry(
    entry: dict[str, Any],
    config: LoggingConfig,
    *,
    suppress_file: bool = False,
    stderr_stream: Any = None,
) -> bool:
    """Write one compact JSONL line to stderr (optional) and rotating file (fail-open)."""
    line = json.dumps(entry, ensure_ascii=False, separators=(",", ":"))
    if config.log_stderr:
        stream = stderr_stream if stderr_stream is not None else sys.stderr
        try:
            stream.write(line + "\n")
            stream.flush()
        except OSError:
            pass
    if suppress_file or config.log_file is None:
        return True
    handler: RotatingFileHandler | None = None
    try:
        config.log_file.parent.mkdir(parents=True, exist_ok=True)
        handler = RotatingFileHandler(
            config.log_file,
            maxBytes=config.max_bytes,
            backupCount=config.backup_count,
            encoding="utf-8",
            delay=True,
        )
        record = logging.LogRecord(
            name="todoc.action_log",
            level=logging.INFO,
            pathname="",
            lineno=0,
            msg=line,
            args=(),
            exc_info=None,
        )
        if handler.shouldRollover(record):
            handler.doRollover()
        if handler.stream is None:
            handler.stream = handler._open()
        handler.stream.write(line + "\n")
        handler.flush()
        return True
    except OSError:
        return False
    finally:
        if handler is not None:
            handler.close()


@dataclass
class CallTrace:
    raw_argv: list[str]
    default_level: str = "off"
    cli_level: str | None = None
    cli_file: str | None = None
    log_stderr: bool = False
    cli_session_id: str | None = None
    started_ts: str = field(
        default_factory=lambda: datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"
    )
    started_perf: float = field(default_factory=time.perf_counter)
    command: str = "todoc"
    dataset_id: str | None = None
    dataset_logging: dict[str, Any] | None = None
    active_roots: list[Path] = field(default_factory=list)
    scan_ms: float = 0.0
    files_scanned: int = 0
    hash_cache_hits: int = 0
    index_reused: bool | None = None
    bytes_out: int = 0
    truncated: bool = False
    executed: bool = True
    history_degraded: bool = False
    rev: str | None = None
    change_id: str | None = None
    ok: bool | None = None
    diagnostics: list[dict[str, Any]] = field(default_factory=list)
    suppress_file: bool = False


_CURRENT_CALL: contextvars.ContextVar[CallTrace | None] = contextvars.ContextVar(
    "todoc_current_call", default=None
)


def preparse_log_flags(argv: Sequence[str]) -> dict[str, Any]:
    """Best-effort early scan of global log flags from raw argv before Click runs."""
    cli_level: str | None = None
    cli_file: str | None = None
    log_stderr = False
    cli_session_id: str | None = None
    idx = 0
    total = len(argv)
    value_map = {
        "--log-level": "cli_level",
        "--log-file": "cli_file",
        "--session-id": "cli_session_id",
    }
    while idx < total:
        tok = str(argv[idx])
        if tok == "--":
            break
        if tok == "--log-stderr":
            log_stderr = True
            idx += 1
            continue
        opt, sep, attached = tok.partition("=")
        target = value_map.get(opt)
        if sep and target is not None:
            if target == "cli_level":
                cli_level = attached
            elif target == "cli_file":
                cli_file = attached
            else:
                cli_session_id = attached
            idx += 1
            continue
        if target is not None and idx + 1 < total:
            nxt = str(argv[idx + 1])
            if target == "cli_level":
                cli_level = nxt
            elif target == "cli_file":
                cli_file = nxt
            else:
                cli_session_id = nxt
            idx += 2
            continue
        idx += 1
    return {
        "cli_level": cli_level,
        "cli_file": cli_file,
        "log_stderr": log_stderr,
        "cli_session_id": cli_session_id,
    }


def begin_call(
    argv: Sequence[str],
    *,
    default_level: str = "off",
    cli_level: str | None = None,
    cli_file: str | None = None,
    log_stderr: bool = False,
    cli_session_id: str | None = None,
) -> tuple[CallTrace, contextvars.Token[CallTrace | None]]:
    """Start tracking a CLI invocation in the current contextvar scope."""
    trace = CallTrace(
        raw_argv=[str(a) for a in argv],
        default_level=default_level,
        cli_level=cli_level,
        cli_file=cli_file,
        log_stderr=log_stderr,
        cli_session_id=cli_session_id,
    )
    token = _CURRENT_CALL.set(trace)
    return trace, token


def current_call() -> CallTrace | None:
    return _CURRENT_CALL.get()


def update_call_options(
    *,
    cli_level: str | None = None,
    cli_file: str | None = None,
    log_stderr: bool | None = None,
    cli_session_id: str | None = None,
    command: str | None = None,
) -> None:
    trace = _CURRENT_CALL.get()
    if trace is None:
        return
    if cli_level is not None:
        trace.cli_level = cli_level
    if cli_file is not None:
        trace.cli_file = cli_file
    if log_stderr is not None:
        trace.log_stderr = log_stderr
    if cli_session_id is not None:
        trace.cli_session_id = cli_session_id
    if command:
        trace.command = command


def record_dataset_opened(
    dataset_id: str, root: Path, dataset_logging: dict[str, Any] | None = None
) -> None:
    trace = _CURRENT_CALL.get()
    if trace is None:
        return
    if trace.dataset_id is None:
        trace.dataset_id = dataset_id
        trace.dataset_logging = dataset_logging
    resolved = root.resolve()
    if resolved not in trace.active_roots:
        trace.active_roots.append(resolved)


def record_scan_metrics(scan_ms: float, files_scanned: int, hash_cache_hits: int) -> None:
    trace = _CURRENT_CALL.get()
    if trace is None:
        return
    trace.scan_ms = round(trace.scan_ms + scan_ms, 2)
    trace.files_scanned += files_scanned
    trace.hash_cache_hits += hash_cache_hits


def record_index_usage(*, reused: bool) -> None:
    trace = _CURRENT_CALL.get()
    if trace is None:
        return
    trace.index_reused = reused


def record_history_event(
    *, rev: str | None = None, change_id: str | None = None, degraded: bool = False
) -> None:
    trace = _CURRENT_CALL.get()
    if trace is None:
        return
    if rev is not None:
        trace.rev = rev
    if change_id is not None:
        trace.change_id = change_id
    if degraded:
        trace.history_degraded = True


def record_emitted_envelope(envelope_dict: dict[str, Any], bytes_out: int) -> None:
    trace = _CURRENT_CALL.get()
    if trace is None:
        return
    trace.bytes_out += bytes_out
    trace.ok = bool(envelope_dict.get("ok", True))
    data = envelope_dict.get("data") or {}
    meta = data.get("meta") if isinstance(data, dict) else None
    result = data.get("result") if isinstance(data, dict) else None
    if isinstance(meta, dict) and meta.get("command"):
        trace.command = str(meta["command"])
    if isinstance(data, dict) and data.get("executed") is False:
        trace.executed = False
    if (isinstance(meta, dict) and bool(meta.get("truncated"))) or (
        isinstance(result, dict) and bool(result.get("truncated"))
    ):
        trace.truncated = True
    diags = envelope_dict.get("diagnostics")
    if isinstance(diags, list):
        trace.diagnostics = list(diags)


def suppress_current_file_log() -> None:
    trace = _CURRENT_CALL.get()
    if trace is None:
        return
    trace.suppress_file = True


def finalize_call(
    trace: CallTrace,
    token: contextvars.Token[CallTrace | None],
    *,
    exit_code: int = 0,
    stderr_stream: Any = None,
) -> dict[str, Any] | None:
    """Finalize CallTrace, reset contextvar, and emit JSONL entry if threshold matches."""
    _CURRENT_CALL.reset(token)
    try:
        config = resolve_logging_config(
            cli_level=trace.cli_level,
            cli_file=trace.cli_file,
            log_stderr=trace.log_stderr,
            cli_session_id=trace.cli_session_id,
            dataset_id=trace.dataset_id,
            dataset_logging=trace.dataset_logging,
            default_level=trace.default_level,
            active_roots=trace.active_roots,
        )
    except TodocError:
        fallback_level = trace.default_level if trace.default_level in LEVEL_ORDER else "notice"
        config = LoggingConfig(
            level=fallback_level,
            log_file=log_file_for(trace.dataset_id),
            log_stderr=trace.log_stderr,
            session_id=_normalize_session_id(trace.cli_session_id or os.environ.get("TODOC_SESSION_ID")),
            source="fallback",
        )

    effective_ok = (exit_code == 0) if trace.ok is None else (trace.ok and exit_code == 0)
    sanitized_argv, input_files = sanitize_argv(trace.raw_argv)
    metrics: dict[str, Any] = {
        "scan_ms": round(trace.scan_ms, 2),
        "files_scanned": trace.files_scanned,
        "hash_cache_hits": trace.hash_cache_hits,
        "index_reused": trace.index_reused,
        "bytes_out": trace.bytes_out,
        "truncated": trace.truncated,
        "executed": trace.executed,
        "history_degraded": trace.history_degraded,
    }
    event_level = classify_event_level(
        trace.command,
        sanitized_argv,
        effective_ok,
        exit_code,
        trace.diagnostics,
        metrics,
    )
    if not should_emit_log(event_level, config.level):
        return None

    duration_ms = round((time.perf_counter() - trace.started_perf) * 1000.0, 2)
    entry: dict[str, Any] = {
        "schema_version": 1,
        "ts": trace.started_ts,
        "call_id": f"call_{uuid.uuid4().hex[:8]}",
        "session_id": config.session_id,
        "level": event_level,
        "dataset_id": trace.dataset_id,
        "command": trace.command,
        "argv": sanitized_argv,
        "ok": effective_ok,
        "exit_code": exit_code,
        "duration_ms": duration_ms,
        "rev": trace.rev,
        "change_id": trace.change_id,
        "metrics": metrics,
        "diagnostics": compact_diagnostics(trace.diagnostics),
        "input_files": input_files,
    }
    write_log_entry(entry, config, suppress_file=trace.suppress_file, stderr_stream=stderr_stream)
    return entry


def parse_trace_bound(raw: str, *, is_upper: bool) -> datetime:
    """Parse an ISO-8601 date or timestamp into UTC, raising trace.invalid_filter on error."""
    text = raw.strip()
    if _DATE_ONLY_RE.match(text):
        suffix = "T23:59:59.999999+00:00" if is_upper else "T00:00:00+00:00"
        text = text + suffix
    elif text.endswith(("Z", "z")):
        text = text[:-1] + "+00:00"
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError as exc:
        raise ValidationError(
            f"Invalid ISO-8601 timestamp filter: {raw!r}.",
            "trace.invalid_filter",
        ) from exc
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def _trace_files_oldest_first(log_path: Path) -> list[Path]:
    """Return existing rotated numeric backups (.N..1) followed by the active log_path."""
    parent = log_path.parent
    if not parent.is_dir():
        return []
    numbered: list[tuple[int, Path]] = []
    prefix_len = len(log_path.name) + 1
    for candidate in parent.glob(f"{log_path.name}.*"):
        suffix = candidate.name[prefix_len:]
        if suffix.isdigit() and int(suffix) >= 1 and candidate.is_file():
            numbered.append((int(suffix), candidate))
    ordered = [path for _, path in sorted(numbered, key=lambda item: item[0], reverse=True)]
    if log_path.is_file():
        ordered.append(log_path)
    return ordered


def read_trace_entries(
    log_path: Path,
    *,
    level: str | None = None,
    commands: Sequence[str] = (),
    sessions: Sequence[str] = (),
    since: str | None = None,
    until: str | None = None,
) -> tuple[list[dict[str, Any]], int]:
    """Read and filter operational JSONL entries newest-first across active + rotated files."""
    threshold: int | None = None
    if level is not None:
        norm = level.strip().lower()
        if norm not in LEVEL_ORDER or norm == "off":
            raise ValidationError(
                f"Invalid trace filter level: {level!r} (expected error|warning|notice|all).",
                "trace.invalid_filter",
            )
        threshold = LEVEL_ORDER[norm]
    since_dt = parse_trace_bound(since, is_upper=False) if since else None
    until_dt = parse_trace_bound(until, is_upper=True) if until else None
    if since_dt is not None and until_dt is not None and since_dt > until_dt:
        raise ValidationError("--since must not be later than --until.", "trace.invalid_filter")

    cmd_set = set(commands)
    sess_set = set(sessions)
    matched: list[dict[str, Any]] = []
    corrupted = 0
    for path in _trace_files_oldest_first(log_path):
        for raw_line in path.read_text(encoding="utf-8", errors="replace").splitlines():
            if not raw_line.strip():
                continue
            try:
                obj = json.loads(raw_line)
            except ValueError:
                corrupted += 1
                continue
            if not isinstance(obj, dict):
                corrupted += 1
                continue
            if threshold is not None:
                entry_lvl = str(obj.get("level") or "all")
                if LEVEL_ORDER.get(entry_lvl, 99) > threshold:
                    continue
            if cmd_set and str(obj.get("command") or "") not in cmd_set:
                continue
            if sess_set and str(obj.get("session_id") or "") not in sess_set:
                continue
            if since_dt is not None or until_dt is not None:
                try:
                    ts_dt = parse_trace_bound(str(obj.get("ts") or ""), is_upper=False)
                except ValidationError:
                    corrupted += 1
                    continue
                if (since_dt is not None and ts_dt < since_dt) or (
                    until_dt is not None and ts_dt > until_dt
                ):
                    continue
            matched.append(obj)
    return list(reversed(matched)), corrupted


def summarize_trace(
    entries: Sequence[dict[str, Any]],
    *,
    top_n: int = 10,
    corrupted_lines: int = 0,
) -> dict[str, Any]:
    """Compute bounded aggregate metrics over filtered trace entries."""
    by_level = {"error": 0, "warning": 0, "notice": 0, "all": 0}
    errors_count = 0
    truncated_count = 0
    index_reused_count = 0
    index_rebuilt_count = 0
    bytes_out_total = 0
    duration_ms_total = 0.0
    duration_ms_max = 0.0
    cmd_counts: dict[str, int] = {}
    cmd_durations: dict[str, float] = {}
    err_codes: dict[str, int] = {}
    sessions: dict[str, dict[str, Any]] = {}

    for entry in entries:
        lvl = str(entry.get("level") or "all")
        if lvl in by_level:
            by_level[lvl] += 1
        is_err = (not bool(entry.get("ok", True))) or int(entry.get("exit_code") or 0) != 0
        if is_err:
            errors_count += 1
        dur = float(entry.get("duration_ms") or 0.0)
        duration_ms_total += dur
        if dur > duration_ms_max:
            duration_ms_max = dur

        metrics = entry.get("metrics") or {}
        if isinstance(metrics, dict):
            bytes_out_total += int(metrics.get("bytes_out") or 0)
            if metrics.get("truncated"):
                truncated_count += 1
            reused = metrics.get("index_reused")
            if reused is True:
                index_reused_count += 1
            elif reused is False:
                index_rebuilt_count += 1

        cmd = str(entry.get("command") or "<unknown>")
        cmd_counts[cmd] = cmd_counts.get(cmd, 0) + 1
        cmd_durations[cmd] = cmd_durations.get(cmd, 0.0) + dur

        for diag in entry.get("diagnostics") or ():
            if isinstance(diag, dict) and diag.get("severity") == "error" and diag.get("code"):
                code = str(diag["code"])
                err_codes[code] = err_codes.get(code, 0) + 1

        sess_key = str(entry.get("session_id") or "")
        bucket = sessions.setdefault(
            sess_key,
            {
                "session_id": entry.get("session_id"),
                "calls": 0,
                "errors": 0,
                "duration_ms": 0.0,
            },
        )
        bucket["calls"] += 1
        if is_err:
            bucket["errors"] += 1
        bucket["duration_ms"] = round(bucket["duration_ms"] + dur, 2)

    top_by_count = [
        {"command": cmd, "calls": count, "duration_ms": round(cmd_durations[cmd], 2)}
        for cmd, count in sorted(cmd_counts.items(), key=lambda kv: (-kv[1], kv[0]))[:top_n]
    ]
    top_by_dur = [
        {"command": cmd, "duration_ms": round(dur, 2), "calls": cmd_counts[cmd]}
        for cmd, dur in sorted(cmd_durations.items(), key=lambda kv: (-round(kv[1], 2), kv[0]))[:top_n]
    ]
    top_errors = [
        {"code": code, "count": count}
        for code, count in sorted(err_codes.items(), key=lambda kv: (-kv[1], kv[0]))[:top_n]
    ]
    session_list = sorted(
        sessions.values(),
        key=lambda item: (-item["calls"], item["session_id"] or "~"),
    )[:top_n]
    return {
        "calls_total": len(entries),
        "corrupted_lines": corrupted_lines,
        "by_level": by_level,
        "errors_count": errors_count,
        "truncated_count": truncated_count,
        "index_reused_count": index_reused_count,
        "index_rebuilt_count": index_rebuilt_count,
        "bytes_out_total": bytes_out_total,
        "duration_ms_total": round(duration_ms_total, 2),
        "duration_ms_max": round(duration_ms_max, 2),
        "top_commands_by_count": top_by_count,
        "top_commands_by_duration": top_by_dur,
        "top_error_codes": top_errors,
        "sessions": session_list,
    }


def plan_trace_clear(log_path: Path) -> dict[str, Any]:
    """Build a review-first plan for removing a dataset/global operational log and backups."""
    files = _trace_files_oldest_first(log_path)
    names = [path.name for path in files]
    bytes_total = sum(path.stat().st_size for path in files)
    return {
        "log_file": str(log_path),
        "files": names,
        "files_count": len(names),
        "bytes_total": bytes_total,
    }


def apply_trace_clear(log_path: Path) -> dict[str, Any]:
    """Execute removal of a dataset/global operational log and its numeric backups."""
    plan = plan_trace_clear(log_path)
    parent = log_path.parent
    for name in plan["files"]:
        (parent / name).unlink(missing_ok=True)
    return {
        **plan,
        "files_removed": len(plan["files"]),
    }
