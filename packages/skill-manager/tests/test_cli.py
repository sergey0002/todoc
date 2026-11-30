"""CLI stubs fail with ``usage.not_implemented`` until their task replaces them."""

import pytest
from click.testing import CliRunner

from skill_manager import __version__
from skill_manager.cli import COMMANDS, main


@pytest.mark.parametrize("command", sorted(COMMANDS))
def test_stub_reports_not_implemented(command):
    result = CliRunner().invoke(main, [command])
    assert result.exit_code == 2
    assert "usage.not_implemented" in result.output


def test_version_option():
    assert CliRunner().invoke(main, ["--version"]).output.strip().endswith(__version__)
