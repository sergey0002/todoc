# tests/cli/test_cli_interop.py — план «Интероп-экспорты» Задача 2 и волна 1 плана
# `agent-friendly-product-spec`: CLI `interop export --kind dmn|asl|rasa --id [--write PATH]` —
# артефакт в ответе; `--write` — сырой артефакт в файл только вне базы знаний
# (review-first: предпросмотр с plan_hash → --apply --if-hash), внутри базы —
# `interop.write_inside_dataset`.
import json
import xml.etree.ElementTree as ET

from click.testing import CliRunner

from todoc.cli import cli
from todoc.errors import TodocError

FLOW_REC = {
    "schema_version": 1, "record_id": "flow:checkout", "entity_type": "flow",
    "title": "Оформление заказа", "actor": "Покупатель",
    "states": ["created", "paid"], "outcomes": ["paid", "X_OUT"],
    "tree": {
        "nodes": [
            {"id": "start", "type": "action", "prompt": "Старт", "props": {"mode": "auto"}},
            {"id": "q-ok", "type": "question", "prompt": "Ок?", "props": {"mode": "auto"}},
            {"id": "out-bad", "type": "terminal", "prompt": "Отказ",
             "props": {"mode": "auto", "error_code": "X_OUT"}},
            {"id": "out-paid", "type": "terminal", "prompt": "Оплачено", "props": {"mode": "auto"}},
        ],
        "edges": [
            {"from": "start", "to": "q-ok", "priority": 1},
            {"from": "q-ok", "when": "нет", "to": "out-bad", "priority": 1},
            {"from": "q-ok", "when": "да", "to": "out-paid", "priority": 2},
        ],
    },
}

RULE_REC = {
    "schema_version": 1, "record_id": "rule:no-funds-v1", "entity_type": "rule",
    "title": "Недостаток средств даёт отказ оплаты",
    "statement": "Покупатель с недостаточным балансом SHALL получать отказ с кодом X_OUT.",
    "status": "active",
    "examples": [{"given": "баланс покупателя меньше суммы заказа",
                  "when": "покупатель подтверждает оплату",
                  "then": "отказ X_OUT"}],
    "relations": [{"type_id": "belongs_to", "target": {"kind": "record", "id": "flow:checkout"}}],
}

TERM_REC = {
    "schema_version": 1, "record_id": "term:cart", "entity_type": "term",
    "title": "CART", "term_type": "concept",
    "definition": "Корзина хранит товары до оплаты. Корзина очищается после оплаты.",
    "aliases": ["корзина"], "relations": [],
}


def _run(runner, args):
    result = runner.invoke(cli, args)
    if isinstance(result.exception, TodocError):
        result.exit_code = result.exception.exit_code
    return result


def _json(result):
    return json.loads(result.stdout)


def _entity_type(tmp_path, type_id, path_dir):
    d = tmp_path / ".todoc" / "entity_types" / type_id
    d.mkdir(parents=True)
    (d / "type.json").write_text(json.dumps(
        {"schema_version": 1, "type_id": type_id, "version": "0.1", "kind": "entity_type",
         "description": type_id, "format": "json",
         "required_fields": ["record_id", "entity_type", "title"],
         "path_template": f"records/{path_dir}/{{slug}}.json"},
        ensure_ascii=False) + "\n", encoding="utf-8")


def _init_interop(tmp_path):
    runner = CliRunner()
    assert _run(runner, ["init", "--apply", "--root", str(tmp_path), "--no-input"]).exit_code == 0
    rel = tmp_path / ".todoc" / "relation_types" / "belongs_to"
    rel.mkdir(parents=True)
    (rel / "type.json").write_text(json.dumps(
        {"schema_version": 1, "type_id": "belongs_to", "version": "0.1", "kind": "relation_type",
         "description": "Правило принадлежит флоу.",
         "endpoints": [{"from": "rule", "to": "flow", "cardinality": "many"}]},
        ensure_ascii=False) + "\n", encoding="utf-8")
    for type_id, path_dir in (("flow", "flows"), ("rule", "rules"), ("term", "terms")):
        _entity_type(tmp_path, type_id, path_dir)
    for rec, sub in ((FLOW_REC, "flows"), (RULE_REC, "rules"), (TERM_REC, "terms")):
        path = tmp_path / "records" / sub / f"{rec['record_id'].split(':', 1)[1]}.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(rec, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    assert _run(runner, ["index", "rebuild", "--apply", "--root", str(tmp_path)]).exit_code == 0
    return runner


def test_asl_export_to_stdout(tmp_path):
    runner = _init_interop(tmp_path)
    r = _run(runner, ["interop", "export", "--root", str(tmp_path), "--kind", "asl",
                      "--id", "flow:checkout"])
    assert r.exit_code == 0, r.output
    data = _json(r)["data"]["result"]
    assert data["kind"] == "asl" and data["record_id"] == "flow:checkout"
    asl = json.loads(data["artifact"])
    assert asl["StartAt"] == "start" and asl["States"]["q-ok"]["Type"] == "Choice"


def test_dmn_export_to_stdout(tmp_path):
    runner = _init_interop(tmp_path)
    r = _run(runner, ["interop", "export", "--root", str(tmp_path), "--kind", "dmn",
                      "--id", "rule:no-funds-v1"])
    assert r.exit_code == 0, r.output
    data = _json(r)["data"]["result"]
    assert data["kind"] == "dmn"
    table = ET.fromstring(data["artifact"])\
        .find("{https://www.omg.org/spec/DMN/20191111/MODEL/}decision/"
              "{https://www.omg.org/spec/DMN/20191111/MODEL/}decisionTable")
    assert table is not None


def test_rasa_glossary_export_without_id(tmp_path):
    runner = _init_interop(tmp_path)
    r = _run(runner, ["interop", "export", "--root", str(tmp_path), "--kind", "rasa"])
    assert r.exit_code == 0, r.output
    data = _json(r)["data"]["result"]
    assert data["record_id"] is None and "- intent: term_cart" in data["artifact"]


def test_rasa_single_term_export(tmp_path):
    runner = _init_interop(tmp_path)
    r = _run(runner, ["interop", "export", "--root", str(tmp_path), "--kind", "rasa",
                      "--id", "term:cart"])
    assert r.exit_code == 0, r.output
    assert _json(r)["data"]["result"]["artifact"].count("- intent: ") == 1


def test_export_requires_id_for_asl_and_dmn(tmp_path):
    runner = _init_interop(tmp_path)
    for kind in ("asl", "dmn"):
        r = _run(runner, ["interop", "export", "--root", str(tmp_path), "--kind", kind])
        assert r.exit_code != 0
        assert getattr(r.exception, "code", "") == "usage.error"


def test_export_rejects_unknown_record(tmp_path):
    runner = _init_interop(tmp_path)
    r = _run(runner, ["interop", "export", "--root", str(tmp_path), "--kind", "asl",
                      "--id", "flow:missing"])
    assert r.exit_code != 0
    assert getattr(r.exception, "code", "") == "records.not_found"


def test_export_rejects_wrong_entity_type(tmp_path):
    runner = _init_interop(tmp_path)
    r = _run(runner, ["interop", "export", "--root", str(tmp_path), "--kind", "asl",
                      "--id", "rule:no-funds-v1"])
    assert r.exit_code != 0
    assert getattr(r.exception, "code", "") == "interop.wrong_entity_type"


def test_dmn_rule_without_flow_relation(tmp_path):
    runner = _init_interop(tmp_path)
    rule_path = tmp_path / "records" / "rules" / "no-funds-v1.json"
    rec = json.loads(rule_path.read_text(encoding="utf-8"))
    rec["relations"] = []
    rule_path.write_text(json.dumps(rec, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    _run(runner, ["index", "rebuild", "--apply", "--root", str(tmp_path)])
    r = _run(runner, ["interop", "export", "--root", str(tmp_path), "--kind", "dmn",
                      "--id", "rule:no-funds-v1"])
    assert r.exit_code != 0
    assert getattr(r.exception, "code", "") == "interop.flow_missing"







def test_rasa_glossary_without_terms(tmp_path):
    runner = _init_interop(tmp_path)
    (tmp_path / "records" / "terms" / "cart.json").unlink()
    _run(runner, ["index", "rebuild", "--apply", "--root", str(tmp_path)])
    r = _run(runner, ["interop", "export", "--root", str(tmp_path), "--kind", "rasa"])
    assert r.exit_code != 0
    assert getattr(r.exception, "code", "") == "interop.no_terms"


def test_dmn_related_flow_record_missing(tmp_path):
    runner = _init_interop(tmp_path)
    rule_path = tmp_path / "records" / "rules" / "no-funds-v1.json"
    rec = json.loads(rule_path.read_text(encoding="utf-8"))
    rec["relations"] = [{"type_id": "belongs_to", "target": {"kind": "record", "id": "flow:ghost"}}]
    rule_path.write_text(json.dumps(rec, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    _run(runner, ["index", "rebuild", "--apply", "--root", str(tmp_path)])
    r = _run(runner, ["interop", "export", "--root", str(tmp_path), "--kind", "dmn",
                      "--id", "rule:no-funds-v1"])
    assert r.exit_code != 0
    assert getattr(r.exception, "code", "") == "interop.flow_missing"


def test_dmn_rejects_non_rule_and_rasa_rejects_non_term(tmp_path):
    runner = _init_interop(tmp_path)
    r = _run(runner, ["interop", "export", "--root", str(tmp_path), "--kind", "dmn",
                      "--id", "term:cart"])
    assert r.exit_code != 0
    assert getattr(r.exception, "code", "") == "interop.wrong_entity_type"
    r = _run(runner, ["interop", "export", "--root", str(tmp_path), "--kind", "rasa",
                      "--id", "flow:checkout"])
    assert r.exit_code != 0
    assert getattr(r.exception, "code", "") == "interop.wrong_entity_type"


def _kb(tmp_path):
    """Base root inside tmp_path, so that tmp_path itself is a place outside the base."""
    kb = tmp_path / "kb"
    kb.mkdir()
    return kb, _init_interop(kb)


def test_export_without_write_shape_unchanged(tmp_path):
    runner = _init_interop(tmp_path)
    r = _run(runner, ["interop", "export", "--root", str(tmp_path), "--kind", "asl", "--id", "flow:checkout"])
    assert r.exit_code == 0, r.output
    data = _json(r)["data"]["result"]
    assert set(data) == {"kind", "record_id", "id", "artifact", "anchors"}
    assert '"StartAt": "start"' in data["artifact"]


def test_write_inside_dataset_refused(tmp_path, monkeypatch):
    kb, runner = _kb(tmp_path)
    monkeypatch.chdir(kb)
    for bad in ("tasks/x.yml", str(kb / "exports" / "x.md"), str(kb / ".todoc" / "x"), "."):
        r = _run(runner, ["interop", "export", "--root", str(kb), "--kind", "asl", "--id", "flow:checkout",
                          "--write", bad])
        assert r.exit_code == 2, bad
        assert getattr(r.exception, "code", "") == "interop.write_inside_dataset", bad
    assert not (kb / "tasks" / "x.yml").exists() and not (kb / "exports").exists()
    assert not (kb / ".todoc" / "x").exists()


def test_write_outside_dataset_preview_then_apply(tmp_path):
    kb, runner = _kb(tmp_path)
    base = ["interop", "export", "--root", str(kb), "--kind", "asl", "--id", "flow:checkout"]
    artifact = _json(_run(runner, base))["data"]["result"]["artifact"]
    target = tmp_path / "out" / "asl-checkout.json"
    r = _run(runner, [*base, "--write", str(target)])
    assert r.exit_code == 0, r.output
    preview = _json(r)["data"]["result"]
    assert preview["preview"] is True and preview["applied"] is False
    assert preview["path"] == str(target) and preview["plan"]["expected_hash"] is None
    assert not target.exists()
    r = _run(runner, [*base, "--write", str(target), "--apply", "--if-hash", preview["plan_hash"]])
    assert r.exit_code == 0, r.output
    data = _json(r)["data"]["result"]
    assert data["applied"] is True and data["written"] == str(target) and data["derived_from"] == 1
    text = target.read_text(encoding="utf-8")
    assert text.rstrip("\n") == artifact.rstrip("\n") and not text.startswith("---")
    assert _run(runner, ["validate", "--root", str(kb), "--all"]).exit_code == 0
    docs = _json(_run(runner, ["docs", "tree", "--root", str(kb), "--view", "flat", "--output", "json"]))
    assert not any("asl-checkout" in item["path"] for item in docs["data"]["result"]["items"])


def test_write_outside_relative_to_cwd(tmp_path, monkeypatch):
    kb, runner = _kb(tmp_path)
    monkeypatch.chdir(tmp_path)
    r = _run(runner, ["interop", "export", "--root", str(kb), "--kind", "rasa", "--write", "out/rasa.yml",
                      "--apply"])
    assert r.exit_code == 0, r.output
    assert (tmp_path / "out" / "rasa.yml").read_text(encoding="utf-8").startswith("version:")


def test_write_outside_overwrites_with_cas(tmp_path):
    kb, runner = _kb(tmp_path)
    target = tmp_path / "rasa.yml"
    args = ["interop", "export", "--root", str(kb), "--kind", "rasa", "--write", str(target)]
    assert _run(runner, [*args, "--apply"]).exit_code == 0
    old_hash = _json(_run(runner, args))["data"]["result"]["plan_hash"]
    target.write_text("ручная правка\n", encoding="utf-8")
    denied = _run(runner, [*args, "--apply", "--if-hash", old_hash])
    assert getattr(denied.exception, "code", "") == "write.hash_mismatch"
    assert target.read_text(encoding="utf-8") == "ручная правка\n"
    fresh = _json(_run(runner, args))["data"]["result"]
    assert fresh["plan"]["expected_hash"].startswith("sha256:")
    r = _run(runner, [*args, "--apply", "--if-hash", fresh["plan_hash"]])
    assert r.exit_code == 0, r.output
    assert target.read_text(encoding="utf-8").startswith("version:")


def test_write_preview_stale_hash_rejected(tmp_path):
    kb, runner = _kb(tmp_path)
    target = tmp_path / "rasa.yml"
    args = ["interop", "export", "--root", str(kb), "--kind", "rasa", "--write", str(target)]
    denied = _run(runner, [*args, "--apply", "--if-plan-hash", "stale"])
    assert denied.exception.code == "write.hash_mismatch"
    assert not target.exists()


def test_write_target_changed_between_preview_and_apply(tmp_path, monkeypatch):
    """The file is re-hashed right before the atomic write (race window after the CAS check)."""
    kb, runner = _kb(tmp_path)
    target = tmp_path / "rasa.yml"
    target.write_text("old\n", encoding="utf-8")
    args = ["interop", "export", "--root", str(kb), "--kind", "rasa", "--write", str(target)]
    plan_hash = _json(_run(runner, args))["data"]["result"]["plan_hash"]
    from todoc import cli as cli_module
    real_hash = cli_module.file_hash
    calls = {"n": 0}

    def racing_hash(path):
        calls["n"] += 1
        return real_hash(path) if calls["n"] == 1 else "sha256:changed-meanwhile"
    monkeypatch.setattr(cli_module, "file_hash", racing_hash)
    denied = _run(runner, [*args, "--apply", "--if-hash", plan_hash])
    assert getattr(denied.exception, "code", "") == "write.hash_mismatch"
    assert target.read_text(encoding="utf-8") == "old\n"


def test_write_to_directory_refused(tmp_path):
    kb, runner = _kb(tmp_path)
    (tmp_path / "outdir").mkdir()
    r = _run(runner, ["interop", "export", "--root", str(kb), "--kind", "rasa", "--write",
                      str(tmp_path / "outdir")])
    assert r.exit_code == 2 and getattr(r.exception, "code", "") == "usage.error"
