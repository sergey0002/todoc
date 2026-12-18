import inspect

from todoc import cli as cli_mod

FORBIDDEN = ("scan_skills", "shutil", "hashlib", "rglob", "file_hash", "atomic_write",
             "selection_key", "read_verified_text")


def test_skills_handlers_are_thin():
    for name in ("skills_tree", "skills_read", "skills_attach", "skills_import"):
        source = inspect.getsource(getattr(cli_mod, name).callback)
        assert not [t for t in FORBIDDEN if t in source], name


def test_build_skills_tree_counts_whole_vault(tmp_path):
    from todoc.application.skills import TreeRequest, build_skills_tree
    from todoc.config import init_dataset
    from todoc.service import DatasetContext  # тот же класс, что возвращает cli._single_context
    init_dataset(tmp_path)
    for rel in ("a/one", "a/!two", "b/three"):
        d = tmp_path / "skills" / rel; d.mkdir(parents=True)
        n = rel.split("/")[-1].lstrip("!")
        (d / "SKILL.md").write_text(f"---\nname: {n}\ndescription: d\n---\n", encoding="utf-8")
    ctx = DatasetContext(tmp_path)
    _, res = build_skills_tree(ctx, TreeRequest("skills", ".", None, False, 6))
    assert res.counts == {"skills": 3, "sections": 2, "muted": 1}
    assert [i["name"] for i in res.items] == ["one", "three"]


def test_build_skills_tree_legacy_show_all_maps_to_include(tmp_path):
    from todoc.application.skills import TreeRequest, build_skills_tree
    from todoc.config import init_dataset
    from todoc.service import DatasetContext
    init_dataset(tmp_path)
    for rel in ("a/one", "a/!two"):
        d = tmp_path / "skills" / rel; d.mkdir(parents=True)
        n = rel.split("/")[-1].lstrip("!")
        (d / "SKILL.md").write_text(f"---\nname: {n}\ndescription: d\n---\n", encoding="utf-8")
    ctx = DatasetContext(tmp_path)
    _, res = build_skills_tree(ctx, TreeRequest("skills", ".", None, True, 6))
    assert [i["name"] for i in res.items] == ["one", "two"]
    assert [i.get("disabled_by") for i in res.items] == [None, "mute"]
    assert res.hidden_disabled == 0
