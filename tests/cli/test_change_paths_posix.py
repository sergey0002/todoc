"""Regression: change commands emit POSIX paths on every platform (bug-cli-returns-windows-paths-with-backslash).

``tests/`` is not a package, so the CLI helpers are duplicated locally instead of
imported from ``tests.cli.test_cli_changes``.
"""

import json

from click.testing import CliRunner

from todoc.cli import cli
from todoc.config import init_dataset
from todoc.errors import TodocError


def _run(runner, args):
    result = runner.invoke(cli, args)
    if isinstance(result.exception, TodocError):
        result.exit_code = result.exception.exit_code
    return result


def _json(result):
    return json.loads(result.stdout)


def test_change_paths_are_posix(tmp_path):
    init_dataset(tmp_path)
    runner = CliRunner()
    opened = _json(_run(runner, ["change", "open", "--apply", "--root", str(tmp_path),
                                 "--title", "Пути"]))["data"]["result"]
    assert "\\" not in opened["path"], opened["path"]
    change_id = opened["change_id"]

    archived = _json(_run(runner, ["change", "archive", "--apply", "--root", str(tmp_path),
                                   change_id]))["data"]["result"]
    assert "\\" not in (archived.get("path") or ""), archived