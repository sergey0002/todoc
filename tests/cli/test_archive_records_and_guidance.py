from __future__ import annotations

import json
from pathlib import Path
from click.testing import CliRunner

from todoc.cli import cli
from todoc.output.guidance import guidance_for


def test_archived_records_excluded_by_default_in_list_query_and_aggregate(root: Path, tmp_path: Path) -> None:
    (root / "records" / "workouts").mkdir(parents=True)
    (root / "records" / "workouts" / "w-active.json").write_text(
        json.dumps({
            "schema_version": 1,
            "record_id": "workout:active",
            "entity_type": "workout",
            "date": "2026-11-28",
            "volume": {"value": 100, "unit": "kg"},
        }) + "\n",
        encoding="utf-8",
    )
    (root / "records" / "workouts" / "archive").mkdir(parents=True)
    (root / "records" / "workouts" / "archive" / "w-done.json").write_text(
        json.dumps({
            "schema_version": 1,
            "record_id": "workout:done",
            "entity_type": "workout",
            "date": "2026-11-20",
            "volume": {"value": 250, "unit": "kg"},
        }) + "\n",
        encoding="utf-8",
    )

    runner = CliRunner()
    lst = json.loads(runner.invoke(cli, ["--root", str(root), "records", "list", "--type", "workout"]).output)
    assert [r["record_id"] for r in lst["data"]["result"]["items"]] == ["workout:active"]

    lst_arch = json.loads(
        runner.invoke(
            cli, ["--root", str(root), "records", "list", "--type", "workout", "--scope", "archive", "--fields", "record_id,path,dir_type,archived"]
        ).output
    )
    assert lst_arch["data"]["result"]["items"] == [{
        "record_id": "workout:done",
        "path": "records/workouts/archive/w-done.json",
        "dir_type": "archive",
        "archived": True,
    }]

    qfile = tmp_path / "q.json"
    qfile.write_text(json.dumps({"schema_version": 1, "entity_type": "workout", "scope": "archive"}), encoding="utf-8")
    q_spec = json.loads(runner.invoke(cli, ["--root", str(root), "records", "query", "--query-file", str(qfile)]).output)
    assert [r["record_id"] for r in q_spec["data"]["result"]["items"]] == ["workout:done"]

    # CLI --scope overrides QuerySpec scope
    q_override = json.loads(
        runner.invoke(cli, ["--root", str(root), "records", "query", "--query-file", str(qfile), "--scope", "active"]).output
    )
    assert [r["record_id"] for r in q_override["data"]["result"]["items"]] == ["workout:active"]

    bad_qfile = tmp_path / "bad_q.json"
    bad_qfile.write_text(json.dumps({"schema_version": 1, "entity_type": "workout", "scope": "invalid"}), encoding="utf-8")
    bad_q = runner.invoke(cli, ["--root", str(root), "records", "query", "--query-file", str(bad_qfile)])
    assert bad_q.exit_code != 0

    agg_active = json.loads(
        runner.invoke(cli, ["--root", str(root), "records", "aggregate", "--type", "workout", "--metric", "volume"]).output
    )
    assert agg_active["data"]["result"]["items"][0]["value"] == 100.0

    agg_all = json.loads(
        runner.invoke(
            cli, ["--root", str(root), "records", "aggregate", "--type", "workout", "--metric", "volume", "--scope", "all"]
        ).output
    )
    assert agg_all["data"]["result"]["items"][0]["value"] == 350.0

    direct = json.loads(runner.invoke(cli, ["--root", str(root), "records", "read", "--id", "workout:done"]).output)
    assert direct["ok"] is True


def test_all_new_diagnostic_codes_have_dedicated_guidance() -> None:
    codes = [
        "ignore.unreadable",
        "write.path_ignored",
        "markdown.link.target_ignored",
        "config.invalid_type_id",
        "config.legacy_type_id",
        "config.type_dir_mismatch",
        "usage.unknown_value",
        "usage.empty_filter",
        "usage.scope_conflict",
    ]
    catalog_default = guidance_for([{"code": "usage.error", "severity": "error"}])["items"][0]["hint"]
    for code in codes:
        res = guidance_for([{"code": code, "severity": "error"}])
        assert res["items"][0]["code"] == code
        assert res["items"][0]["hint"] != catalog_default, code
