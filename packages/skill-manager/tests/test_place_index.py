"""Deterministic placement candidates and the derived index."""

import json
from pathlib import Path

import pytest

from skill_manager.errors import SkillError
from skill_manager.index import BEGIN, DERIVED, END, render_index, splice_block
from skill_manager.model import SectionMeta, SkillInfo
from skill_manager.place import Placement, PlacementResult, suggest_sections
from skill_manager.scan import scan_vault
from skill_manager.sections import load_section_meta


def _info(path: str, name: str, description: str = "Описание.", muted: bool = False) -> SkillInfo:
    section = path.rsplit("/", 1)[0] if "/" in path else ""
    return SkillInfo(name=name, path=path, skill_md=f"{path}/SKILL.md", section=section, description=description,
                     muted=muted, refs=0, scripts=0, assets=0)


SECTIONS = {
    "coding": SectionMeta("coding", title="Coding", description="Writing and reviewing code."),
    "coding/git": SectionMeta("coding/git", title="Version control", aliases=("git",), tags=("vcs",)),
    "writing": SectionMeta("writing", title="Writing", description="Docs and reviewing prose."),
}
SKILLS = [_info("coding/git/git-commit", "git-commit", "Commit messages."),
          _info("coding/code-review", "code-review", "Review code."),
          _info("writing/release-notes", "release-notes", "Release notes.")]


def test_alias_wins_and_is_not_ambiguous():
    result = suggest_sections("git-rebase", "rebase в git", SECTIONS, SKILLS)
    assert isinstance(result, PlacementResult) and result.duplicate_of is None
    assert result.candidates[0] == Placement("coding/git", 4, ("alias:git", "sibling:git"))
    assert result.ambiguous is False
    assert [c.section for c in result.candidates] == ["coding/git"]


def test_scores_title_description_tags_and_order():
    result = suggest_sections("prose-review", "reviewing vcs writing", SECTIONS, SKILLS)
    assert result.candidates == [
        Placement("writing", 4, ("title:writing", "description:prose", "description:reviewing")),
        Placement("coding", 3, ("description:reviewing", "description:writing", "sibling:review")),
        Placement("coding/git", 3, ("tag:vcs",)),
    ]
    assert result.ambiguous is False


def test_equal_top_scores_are_ambiguous_and_sorted_by_section():
    result = suggest_sections("reviewing", "", SECTIONS, SKILLS)
    assert [(c.section, c.score) for c in result.candidates] == [("coding", 1), ("writing", 1)]
    assert result.ambiguous is True


def test_no_candidates_is_ambiguous_and_sections_without_meta_count_siblings():
    assert suggest_sections("zzz", "qqq", SECTIONS, SKILLS) == PlacementResult([], True, None)
    skills = [*SKILLS, _info("misc/deploy-app", "deploy-app")]
    result = suggest_sections("deploy-docs", "", {}, skills)
    assert result.candidates == [Placement("misc", 1, ("sibling:deploy",))] and result.ambiguous is False


def test_duplicate_name():
    result = suggest_sections("code-review", "Review code.", SECTIONS, SKILLS)
    assert result == PlacementResult([], True, "coding/code-review")


def _vault(tmp_path: Path) -> Path:
    vault = tmp_path / "vault"
    for rel, name, desc in [("coding/git/git-commit", "git-commit", "Commit messages."),
                            ("coding/code-review", "code-review", "Review code."),
                            ("coding/!legacy", "legacy", "Old flow."),
                            ("root-skill", "root-skill", "At the top.")]:
        (vault / rel).mkdir(parents=True)
        (vault / rel / "SKILL.md").write_text(f"---\nname: {name}\ndescription: {desc}\n---\n", encoding="utf-8")
    (vault / "coding" / ".config.json").write_text(
        json.dumps({"title": "Coding", "description": "Code work."}), encoding="utf-8")
    return vault


def _render(vault: Path, **kwargs) -> str:
    skills, _ = scan_vault(vault)
    return render_index(skills, load_section_meta(vault), **kwargs)


def test_render_index_markdown_is_idempotent_and_follows_the_vault(tmp_path):
    vault = _vault(tmp_path)
    first = _render(vault)
    assert first == _render(vault)
    assert first == (f"{DERIVED}\n"
                     "# Skills\n\n"
                     "- `root-skill` — At the top. (root-skill)\n\n"
                     "## coding — Coding\n\n"
                     "Code work.\n\n"
                     "- `code-review` — Review code. (coding/code-review)\n\n"
                     "## coding/git\n\n"
                     "- `git-commit` — Commit messages. (coding/git/git-commit)\n")
    assert "- `legacy` — Old flow. (coding/!legacy) [muted]" in _render(vault, show_all=True)
    (vault / "coding" / "git" / "git-rebase").mkdir()
    (vault / "coding" / "git" / "git-rebase" / "SKILL.md").write_text(
        "---\nname: git-rebase\ndescription: Rebase.\n---\n", encoding="utf-8")
    assert "- `git-rebase` — Rebase. (coding/git/git-rebase)" in _render(vault)


def test_render_index_agents_md(tmp_path):
    vault = _vault(tmp_path)
    block = _render(vault, fmt="agents-md", command="todoc skills")
    lines = block.splitlines()
    assert lines[0] == BEGIN and lines[1] == DERIVED and lines[-1] == END
    assert "`todoc skills tree --within <section>`" in block and "`todoc skills read <path>`" in block
    assert "- `coding/` — Coding: Code work. (2 skills)" in lines
    assert "  - `git-commit` — Commit messages. (coding/git/git-commit)" in lines
    assert "- `root-skill` — At the top. (root-skill)" in lines
    many = [_info(f"big/s{i:02d}", f"s{i:02d}") for i in range(31)]
    cascade = render_index(many, {}, fmt="agents-md")
    assert "- `big/` (31 skills)" in cascade and "`s00`" not in cascade
    assert "`skill-manager tree --within <section>`" in cascade


def test_splice_block_is_idempotent_and_keeps_outside_text(tmp_path):
    block = _render(_vault(tmp_path), fmt="agents-md")
    doc = "# Agents\n\nRules stay.\n"
    once = splice_block(doc, block)
    assert once.startswith(doc) and once.endswith(END + "\n")
    assert splice_block(once, block) == once
    framed = f"intro\n{BEGIN}\nold\n{END}\noutro\n"
    replaced = splice_block(framed, block)
    assert replaced.startswith("intro\n") and replaced.endswith(f"{END}\noutro\n") and "old" not in replaced
    assert splice_block("", block) == block
    for broken in (f"{BEGIN}\nno end\n", f"{END}\n{BEGIN}\n", f"{END}\nonly end\n"):
        with pytest.raises(SkillError) as err:
            splice_block(broken, block)
        assert err.value.code == "skills.index_markers"
    with pytest.raises(SkillError) as err:
        splice_block(doc, "no markers\n")
    assert err.value.code == "skills.index_markers"


def test_index_without_root_skills_and_untitled_sections():
    skills = [_info("ops/deploy", "deploy", "Ship it."), _info("top", "top")]
    sections = {"ops": SectionMeta("ops", description="Operations.")}
    text = render_index(skills[:1], sections)
    assert text == f"{DERIVED}\n# Skills\n\n## ops\n\nOperations.\n\n- `deploy` — Ship it. (ops/deploy)\n"
    assert "- `ops/` — Operations. (1 skill)" in render_index(skills[:1], sections, fmt="agents-md")
    # a root-level skill has no section and never becomes a candidate on its own
    assert suggest_sections("top-deploy", "", sections, skills).candidates == [
        Placement("ops", 1, ("sibling:deploy",))]
