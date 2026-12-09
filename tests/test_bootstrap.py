"""Structural checks for the cross-platform ``todoc`` launchers (bug-cli-not-reachable-from-harness).

They assert the provisioning contract without executing a network install:
``bootstrap.sh`` / ``bootstrap.ps1`` must create a venv and install the project
deps so a clean clone works, and ``todoc.ps1`` must delegate to ``bootstrap.ps1``.
"""

import pathlib
import re

REPO = pathlib.Path(__file__).resolve().parents[1]


def test_bootstrap_sh_provisions_venv_and_deps():
    text = (REPO / "tools" / "bootstrap.sh").read_text(encoding="utf-8")
    assert "-m venv" in text, "bootstrap.sh must create a venv"
    assert re.search(r"pip\s+install|pip --python|-m pip", text), "bootstrap.sh must install deps"
    assert "packages/skill-manager" in text
    assert 'exec "$PYTHON" -m todoc "$@"' in text


def test_bootstrap_sh_has_pip_fallback():
    """Ubuntu без python3-venv создаёт venv без pip — нужен системный pip --python."""
    text = (REPO / "tools" / "bootstrap.sh").read_text(encoding="utf-8")
    assert "pip --python" in text, "bootstrap.sh must fall back to system pip --python"


def test_bootstrap_ps1_provisions_venv_and_deps():
    text = (REPO / "tools" / "bootstrap.ps1").read_text(encoding="utf-8")
    assert "-m venv" in text
    assert re.search(r"pip\s+install", text)
    assert "packages\\skill-manager" in text or "packages/skill-manager" in text


def test_todoc_ps1_delegates_to_bootstrap():
    text = (REPO / "tools" / "todoc.ps1").read_text(encoding="utf-8")
    assert "bootstrap.ps1" in text
    assert "-m todoc" not in text  # запуск только через bootstrap