# tests/cli/test_skills_characterization.py — эталоны контракта `skills *`
# (план skill-manager, Задача 1). Против них сверяются вынос use-cases (Задача 3)
# и переход на пакет skill-manager (Задача 12): эталоны после этой задачи не
# перегенерируются. Генерация: TODOC_UPDATE_GOLDEN=1.
import json
import os
import re
from pathlib import Path

from click.testing import CliRunner

from todoc.application.paging import selection_key
from todoc.cli import cli
from todoc.errors import TodocError

GOLDEN = Path(__file__).parent / "golden" / "skills"
UPDATE = os.environ.get("TODOC_UPDATE_GOLDEN") == "1"
VOLATILE = ("plan_hash", "dataset_id", "next_cursor", "hash", "source_hash", "expected_hash")
DATASET_ID = re.compile(r"dataset-[0-9a-f]{8}")


def normalize(payload, root: Path):
    text = json.dumps(payload, ensure_ascii=False, sort_keys=True)
    text = text.replace(str(root.resolve()), "<ROOT>").replace(str(root), "<ROOT>")

    def scrub(node):
        if isinstance(node, dict):
            return {k: ("<V>" if k in VOLATILE and v else scrub(v)) for k, v in node.items()}
        if isinstance(node, list):
            return [scrub(v) for v in node]
        return node

    return scrub(json.loads(text))


def run(args):
    result = CliRunner().invoke(cli, args)
    if isinstance(result.exception, TodocError):
        # Под CliRunner конверт ошибки не печатается (его собирает main()):
        # эталон фиксирует машинный контракт — exit, code и message.
        exc = result.exception
        return exc.exit_code, {"error": {"code": exc.code, "message": exc.message}}
    out = result.stdout.strip()
    return result.exit_code, (json.loads(out) if out.startswith("{") else out)


def check(name: str, code: int, payload, root: Path) -> None:
    if isinstance(payload, dict):
        body = normalize(payload, root)
    else:
        text = payload.replace(str(root.resolve()), "<ROOT>").replace(str(root), "<ROOT>")
        body = DATASET_ID.sub("<V>", text)
    got = {"exit": code, "body": body}
    path = GOLDEN / f"{name}.json"
    if UPDATE:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(got, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    assert path.exists(), f"нет эталона {path}: запусти с TODOC_UPDATE_GOLDEN=1"
    assert got == json.loads(path.read_text(encoding="utf-8"))


def _skill(root: Path, rel: str, name: str, desc: str) -> None:
    d = root / "skills" / rel
    d.mkdir(parents=True)
    (d / "SKILL.md").write_text(f"---\nname: {name}\ndescription: {desc}\n---\n\n# {name}\n", encoding="utf-8")


def _vault(root: Path) -> None:
    assert run(["init", "--apply", "--root", str(root)])[0] == 0
    _skill(root, "coding/git/commit-message", "commit-message", "Пишет commit message.")
    _skill(root, "coding/review/adr", "adr", "Пишет ADR: контекст, решение, последствия.")
    _skill(root, "docs/jira-fetch", "jira-fetch", "Тянет задачу Jira в снимок.")
    _skill(root, "coding/git/!legacy-deploy", "legacy-deploy", "Мьютнутый: деплой legacy.")
    _skill(root, "docs/note-search", "note-search", "Ищет заметки по кириллическому запросу.")
    (root / "skills/coding/.config.json").write_text(json.dumps(
        {"schema_version": 1, "title": "Кодинг", "description": "Разработка", "order": 1,
         "aliases": "programming"}, ensure_ascii=False), encoding="utf-8")


def _repo(base: Path) -> Path:
    src = base / "src-repo"
    for name in ("alpha", "beta"):
        d = src / "skills" / name
        d.mkdir(parents=True)
        (d / "SKILL.md").write_text(f"---\nname: {name}\ndescription: Скил {name}.\n---\n\n# {name}\n",
                                    encoding="utf-8")
    (src / "hooks").mkdir()
    (src / "hooks" / "x.sh").write_text("echo hook\n", encoding="utf-8")
    return src


def _base(root: Path) -> list[str]:
    return ["--root", str(root)]


def test_tree_json(tmp_path):
    _vault(tmp_path)
    check("tree_json", *run(["skills", "tree", *_base(tmp_path), "--all", "--output", "json"]), tmp_path)


def test_tree_table(tmp_path):
    _vault(tmp_path)
    check("tree_table", *run(["skills", "tree", *_base(tmp_path), "--within", "coding", "--max-depth", "2",
                              "--output", "table"]), tmp_path)


def test_tree_sections(tmp_path):
    _vault(tmp_path)
    check("tree_sections", *run(["skills", "tree", *_base(tmp_path), "--depth", "1"]), tmp_path)


def test_tree_query_alias(tmp_path):
    _vault(tmp_path)
    check("tree_query_alias", *run(["skills", "tree", *_base(tmp_path), "--query", "programming"]), tmp_path)


def test_tree_page2(tmp_path):
    _vault(tmp_path)
    args = ["skills", "tree", *_base(tmp_path), "--limit", "2"]
    code, first = run(args)
    assert code == 0 and first["data"]["meta"]["next_cursor"]
    check("tree_page2", *run(args + ["--cursor", first["data"]["meta"]["next_cursor"]]), tmp_path)


def test_tree_lost_source(tmp_path):
    _vault(tmp_path)
    broken = tmp_path / "skills/broken/x"
    broken.mkdir(parents=True)
    (broken / "SKILL.md").write_text("# без front matter\n", encoding="utf-8")
    check("tree_lost_source", *run(["skills", "tree", *_base(tmp_path)]), tmp_path)


def test_read_budget(tmp_path):
    _vault(tmp_path)
    check("read_budget", *run(["skills", "read", *_base(tmp_path), "--path", "coding/git/commit-message",
                               "--budget", "20"]), tmp_path)


def test_read_range(tmp_path):
    _vault(tmp_path)
    check("read_range", *run(["skills", "read", *_base(tmp_path),
                              "--path", "skills/coding/git/commit-message/SKILL.md", "--line-range", "1-3"]),
          tmp_path)


def test_read_missing(tmp_path):
    _vault(tmp_path)
    check("read_missing", *run(["skills", "read", *_base(tmp_path), "--path", "nope"]), tmp_path)


def test_attach_preview(tmp_path):
    _vault(tmp_path)
    check("attach_preview", *run(["skills", "attach", *_base(tmp_path), "--to", str(tmp_path / "agent")]),
          tmp_path)


def test_attach_exists(tmp_path):
    _vault(tmp_path)
    args = ["skills", "attach", *_base(tmp_path), "--to", str(tmp_path / "agent"), "--apply"]
    assert run(args)[0] == 0
    check("attach_exists", *run(args), tmp_path)


def test_import_preview(tmp_path):
    _vault(tmp_path)
    src = _repo(tmp_path)
    check("import_preview", *run(["skills", "import", *_base(tmp_path), "--src", str(src), "--into", "process"]),
          tmp_path)


def _import_apply(root: Path) -> tuple[list[str], tuple[int, object]]:
    src = _repo(root)
    args = ["skills", "import", *_base(root), "--src", str(src), "--into", "process"]
    code, preview = run(args)
    assert code == 0
    apply_args = args + ["--apply", "--if-hash", preview["data"]["result"]["plan_hash"]]
    return apply_args, run(apply_args)


def test_import_apply(tmp_path):
    _vault(tmp_path)
    _, result = _import_apply(tmp_path)
    check("import_apply", *result, tmp_path)


def test_import_all_exist(tmp_path):
    _vault(tmp_path)
    apply_args, result = _import_apply(tmp_path)
    assert result[0] == 0
    check("import_all_exist", *run(apply_args), tmp_path)


def test_import_plan_hash_formula(tmp_path):
    _vault(tmp_path)
    src = _repo(tmp_path)
    _, env = run(["skills", "import", "--root", str(tmp_path), "--src", str(src), "--into", "process"])
    res, scope = env["data"]["result"], env["data"]["meta"]["scope"]
    expected = selection_key([scope["dataset_id"], str(src.resolve()), "skills", "process",
                              res["manifest"], res["adopted"], res["skipped"]])
    assert res["plan_hash"] == expected


def test_attach_plan_hash_formula(tmp_path):
    _vault(tmp_path)
    _, env = run(["skills", "attach", "--root", str(tmp_path), "--to", str(tmp_path / "agent")])
    res = env["data"]["result"]
    assert res["plan_hash"] == selection_key([res["root_embedded"], res["path"], res["manifest"]])
