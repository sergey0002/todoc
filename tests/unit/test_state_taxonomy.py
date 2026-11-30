from __future__ import annotations

import json
from pathlib import Path
from click.testing import CliRunner

from todoc.cli import cli
from todoc.typing_system.resolver import RESERVED_DIR_TYPES

DEMO = Path(__file__).resolve().parents[2] / "demo"


def test_state_is_reserved_at_any_depth_and_state_doc_is_registered(root: Path) -> None:
    assert RESERVED_DIR_TYPES.get("state") == "state"
    (root / "state").mkdir()
    (root / "projects" / "shop" / "state").mkdir(parents=True)

    runner = CliRunner()
    top = json.loads(runner.invoke(cli, ["--root", str(root), "explain-path", "state"]).output)
    nested = json.loads(runner.invoke(cli, ["--root", str(root), "explain-path", "projects/shop/state"]).output)
    assert top["data"]["result"]["dir_type"] == "state"
    assert nested["data"]["result"]["dir_type"] == "state"

    created = runner.invoke(
        cli,
        # A projects/ folder makes the dataset a projects layout: new paths are relative to the focus project.
        ["--root", str(root), "docs", "new", "--apply", "--type", "state_doc", "--title", "Срез авторизации",
         "--path", "state/auth.md", "--project", "shop"],
    )
    assert created.exit_code == 0, created.output
    assert json.loads(created.stdout)["data"]["result"]["path"] == "projects/shop/state/auth.md"
    exp_doc = json.loads(runner.invoke(cli, ["--root", str(root), "explain-path",
                                             "projects/shop/state/auth.md"]).output)
    assert exp_doc["data"]["result"]["doc_type"] == "state_doc"

    demo_show = json.loads(runner.invoke(cli, ["--root", str(DEMO), "types", "show", "state_doc"]).output)
    assert demo_show["ok"] is True
    assert demo_show["data"]["result"]["type"]["allowed_statuses"] == ["active", "deprecated", "superseded"]
