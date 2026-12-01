"""External security scanners: a signal in the install plan, not a gate of trust.

Scanners run only when the profile names them::

    "scanners": [{"name": "cisco",
                  "cmd": ["skill-scanner", "scan", "{path}", "--format", "sarif"],
                  "timeout": 300}]

``{path}`` is the skill folder to scan; ``{output}`` (optional) is a file the
scanner writes, otherwise its standard output is read. The output is SARIF
2.1.0. The severity of a result is taken from ``properties.severity`` (Cisco
skill-scanner: ``CRITICAL`` … ``INFO``), then from
``properties["security-severity"]`` (GitHub code scanning score), then from
``level`` (``error`` → high, ``warning`` → medium, ``note`` → low). A scanner
that cannot start, times out or prints no SARIF is reported as ``failed``;
the install goes on.
"""

from __future__ import annotations

import json
import subprocess
import tempfile
from collections.abc import Callable, Mapping, Sequence
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urlsplit

SEVERITIES = ("info", "low", "medium", "high", "critical")
_LEVELS = {"error": "high", "warning": "medium", "note": "low", "none": "info"}
Runner = Callable[..., "subprocess.CompletedProcess[bytes]"]


@dataclass(frozen=True)
class Scanner:
    name: str
    cmd: tuple[str, ...]
    timeout: int = 300


@dataclass(frozen=True)
class Finding:
    scanner: str
    version: str | None
    severity: str
    rule: str
    #: path relative to the scanned folder when the scanner gave one inside it
    file: str
    message: str


@dataclass(frozen=True)
class ScanResult:
    scanner: str
    version: str | None
    #: ``clean`` | ``findings`` | ``failed``
    verdict: str
    findings: tuple[Finding, ...] = ()
    error: str | None = None

    @property
    def max_severity(self) -> str | None:
        return max((f.severity for f in self.findings), key=SEVERITIES.index, default=None)

    def summary(self) -> dict[str, Any]:
        """What the lock keeps: scanner, version, verdict, the worst severity and the number of findings."""
        return {"scanner": self.scanner, "version": self.version, "verdict": self.verdict,
                "max_severity": self.max_severity, "findings": len(self.findings)}


def parse_scanners(raw: Any) -> tuple[Scanner, ...]:
    """Scanners of the profile; a malformed list raises ``ValueError`` naming the entry."""
    if raw is None:
        return ()
    if not isinstance(raw, list):
        raise ValueError("scanners must be a list")
    found: list[Scanner] = []
    for index, item in enumerate(raw):
        cmd = item.get("cmd") if isinstance(item, dict) else None
        timeout = item.get("timeout", 300) if isinstance(item, dict) else None
        if not isinstance(item, dict) or not isinstance(item.get("name"), str) or not item["name"] \
                or not isinstance(cmd, list) or not cmd or not all(isinstance(a, str) and a for a in cmd) \
                or not isinstance(timeout, int) or isinstance(timeout, bool) or timeout <= 0:
            raise ValueError(f"scanners[{index}] must be {{\"name\": text, \"cmd\": [args with {{path}}], "
                             f"\"timeout\": seconds}}")
        found.append(Scanner(item["name"], tuple(cmd), timeout))
    return tuple(found)


def at_least(severity: str | None, threshold: str) -> bool:
    return severity is not None and SEVERITIES.index(severity) >= SEVERITIES.index(threshold)


def _severity(result: Mapping[str, Any]) -> str:
    raw = result.get("properties")
    props: Mapping[str, Any] = raw if isinstance(raw, dict) else {}
    named = props.get("severity")
    if isinstance(named, str) and named.lower() in (*SEVERITIES, "safe"):
        return "info" if named.lower() == "safe" else named.lower()
    score = props.get("security-severity")
    try:
        value = float(score) if score is not None else None
    except (TypeError, ValueError):
        value = None
    if value is not None:
        return "critical" if value >= 9 else "high" if value >= 7 else "medium" if value >= 4 \
            else "low" if value > 0 else "info"
    return _LEVELS.get(str(result.get("level", "warning")), "medium")


def _file(result: Mapping[str, Any], folder: Path) -> str:
    try:
        uri = result["locations"][0]["physicalLocation"]["artifactLocation"]["uri"]
    except (KeyError, IndexError, TypeError):
        return ""
    if not isinstance(uri, str):
        return ""
    parts = urlsplit(uri)
    path = Path(unquote(parts.path)) if parts.scheme == "file" else Path(unquote(uri))
    if path.is_absolute():
        try:
            return path.resolve().relative_to(folder.resolve()).as_posix()
        except ValueError:
            return path.as_posix()
    return path.as_posix()


def parse_sarif(data: Any, scanner: str, folder: Path) -> ScanResult:
    """Findings of every run in a SARIF log; anything else is a ``failed`` result."""
    runs = data.get("runs") if isinstance(data, dict) else None
    if not isinstance(runs, list):
        return ScanResult(scanner, None, "failed", error="output is not a SARIF log (no runs)")
    results: list[dict[str, Any]] = []
    version: str | None = None
    for run in (item for item in runs if isinstance(item, dict)):
        tool = run.get("tool")
        driver = tool.get("driver") if isinstance(tool, dict) else None
        named = driver.get("version") if isinstance(driver, dict) else None
        version = version or (named if isinstance(named, str) else None)
        found = run.get("results")
        results += [r for r in found if isinstance(r, dict)] if isinstance(found, list) else []
    findings = []
    for result in results:
        message = result.get("message")
        text = message.get("text", "") if isinstance(message, dict) else ""
        findings.append(Finding(scanner, version, _severity(result), str(result.get("ruleId", "")),
                                _file(result, folder), str(text)))
    return ScanResult(scanner, version, "findings" if findings else "clean", tuple(findings))


def run_scanner(scanner: Scanner, folder: Path, *, run: Runner = subprocess.run) -> ScanResult:
    """Run one scanner on ``folder`` and parse its SARIF; failures become a ``failed`` result."""
    with tempfile.TemporaryDirectory(prefix="skill-manager-scan-") as tmp:
        output = Path(tmp) / "result.sarif"
        args = [a.replace("{path}", str(folder)).replace("{output}", str(output)) for a in scanner.cmd]
        try:
            done = run(args, capture_output=True, timeout=scanner.timeout, check=False)
        except subprocess.TimeoutExpired:
            return ScanResult(scanner.name, None, "failed", error=f"timed out after {scanner.timeout} s")
        except OSError as exc:
            return ScanResult(scanner.name, None, "failed", error=f"cannot start {args[0]!r}: {exc}")
        raw = output.read_bytes() if any("{output}" in a for a in scanner.cmd) and output.is_file() else done.stdout
    try:
        data = json.loads(raw.decode("utf-8"))
    except (UnicodeError, ValueError):
        tail = done.stderr.decode("utf-8", "replace").strip()[-300:]
        return ScanResult(scanner.name, None, "failed",
                          error=f"exit {done.returncode}, no SARIF output" + (f": {tail}" if tail else ""))
    return parse_sarif(data, scanner.name, folder)


def run_scanners(scanners: Sequence[Scanner], folders: Mapping[str, Path], *, run: Runner = subprocess.run
                 ) -> dict[str, list[ScanResult]]:
    """Results per key of ``folders`` (lock keys of the skills to install)."""
    return {key: [run_scanner(scanner, folder, run=run) for scanner in scanners]
            for key, folder in sorted(folders.items())}


def findings_rows(results: Mapping[str, Sequence[ScanResult]]) -> list[dict[str, Any]]:
    return [{"skill": key, **asdict(finding)} for key, found in results.items() for r in found
            for finding in r.findings]


def blocking(results: Mapping[str, Sequence[ScanResult]], threshold: str) -> list[dict[str, Any]]:
    """Findings at or above ``threshold``."""
    return [row for row in findings_rows(results) if at_least(row["severity"], threshold)]
