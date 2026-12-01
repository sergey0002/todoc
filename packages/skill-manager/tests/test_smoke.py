"""Smoke tests: version, error kinds and the standalone CLI surface."""

import subprocess
import sys


def test_version_and_no_todoc_import():
    code = "import skill_manager, sys; print(skill_manager.__version__); print('todoc' in sys.modules)"
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True).stdout.split()
    assert out == ["0.1.0.dev0", "False"]

def test_error_exit_codes():
    from skill_manager.errors import SkillError
    assert SkillError("x", "skills.path_exists", "conflict").exit_code == 5

def test_cli_help_lists_commands():
    from click.testing import CliRunner

    from skill_manager.cli import main
    out = CliRunner().invoke(main, ["--help"]).output
    for cmd in ("tree", "router", "read", "install", "check", "attach", "place", "index", "validate"):
        assert cmd in out
