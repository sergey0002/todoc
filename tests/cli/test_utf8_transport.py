"""Stage 2 — UTF-8 transport at the entry point.

The CLI must not depend on the host locale: in a non-UTF-8 environment
(Windows consoles, ``PYTHONIOENCODING=cp1251``) output must still be valid
UTF-8 with Cyrillic intact, for every ``--output`` format.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

from todoc.cli import _configure_utf8_stdio, cli

REPO_ROOT = Path(__file__).resolve().parents[2]
DEMO_ROOT = REPO_ROOT / "demo"


def _run_cp1251(args: list[str]) -> subprocess.CompletedProcess:
    """Run the real CLI process with a non-UTF-8 stdout encoding forced."""
    env = {
        "PYTHONPATH": str(REPO_ROOT / "src"),
        "PYTHONIOENCODING": "cp1251",
        "PATH": __import__("os").environ.get("PATH", ""),
    }
    return subprocess.run(
        [sys.executable, "-m", "todoc", *args],
        cwd=str(REPO_ROOT),
        env=env,
        capture_output=True,
    )


def _has_cyrillic(text: str) -> bool:
    return any("а" <= ch <= "я" or "А" <= ch <= "Я" for ch in text)


@pytest.mark.parametrize("output_format", ["json", "table", "markdown"])
def test_output_is_utf8_with_cyrillic_in_non_utf8_env(output_format: str) -> None:
    """A non-UTF-8 locale must not crash or mangle output in any format."""
    proc = _run_cp1251(["--output", output_format, "--root", str(DEMO_ROOT), "types", "list"])
    assert proc.returncode == 0, proc.stderr.decode("utf-8", "replace")
    text = proc.stdout.decode("utf-8")  # must not raise UnicodeDecodeError
    assert _has_cyrillic(text), f"expected Cyrillic in {output_format} output"


def test_configure_utf8_stdio_reconfigures_streams() -> None:
    """The helper reconfigures streams that expose ``reconfigure``."""

    class _Stream:
        def __init__(self) -> None:
            self.encoding = "cp1251"
            self.reconfigured: tuple[str, str] | None = None

        def reconfigure(self, encoding: str, errors: str) -> None:
            self.reconfigured = (encoding, errors)
            self.encoding = encoding

    stdout, stderr = _Stream(), _Stream()
    original = (sys.stdout, sys.stderr)
    sys.stdout, sys.stderr = stdout, stderr  # type: ignore[assignment]
    try:
        _configure_utf8_stdio()
    finally:
        sys.stdout, sys.stderr = original  # type: ignore[assignment]

    assert stdout.reconfigured == ("utf-8", "replace")
    assert stderr.reconfigured == ("utf-8", "replace")


def test_configure_utf8_stdio_ignores_unreconfigurable_streams() -> None:
    """Streams without ``reconfigure`` are left untouched without raising."""

    class _NoReconfigure:
        encoding = "cp1251"

    stdout = _NoReconfigure()
    original = sys.stdout
    sys.stdout = stdout  # type: ignore[assignment]
    try:
        _configure_utf8_stdio()  # must not raise
    finally:
        sys.stdout = original  # type: ignore[assignment]

    assert stdout.encoding == "cp1251"


def test_configure_utf8_stdio_swallows_reconfigure_errors() -> None:
    """A stream whose ``reconfigure`` raises is skipped, not propagated."""

    class _BrokenStream:
        encoding = "cp1251"

        def reconfigure(self, encoding: str, errors: str) -> None:
            raise ValueError("stream closed")

    stdout = _BrokenStream()
    original = sys.stdout
    sys.stdout = stdout  # type: ignore[assignment]
    try:
        _configure_utf8_stdio()  # must not raise
    finally:
        sys.stdout = original  # type: ignore[assignment]

    assert stdout.encoding == "cp1251"


def test_cli_still_works_via_runner_after_transport() -> None:
    """The transport change must not affect the normal Click contract."""
    from click.testing import CliRunner

    result = CliRunner().invoke(cli, ["--root", str(DEMO_ROOT), "--output", "json", "status"])
    assert result.exit_code == 0
    assert "data" in result.output
