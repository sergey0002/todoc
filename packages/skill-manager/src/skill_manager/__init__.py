"""skill-manager: management of an Agent Skills vault.

The package is self-contained: it never imports its consumers. A host
application plugs its own front matter parser, ignore rules and section
metadata in through the ports declared in :mod:`skill_manager.model`.
"""

from skill_manager.errors import EXIT_CODES, Kind, SkillError
from skill_manager.frontmatter import parse_front_matter, parse_yaml_lite
from skill_manager.model import Diagnostic, FrontMatterParser, IgnorePredicate, SectionMeta, SkillInfo
from skill_manager.scan import DESC_MAX, NAME_MAX, NAME_RE, check_duplicates, effective_name, scan_vault
from skill_manager.sections import load_section_meta
from skill_manager.tree import (
    filter_skills,
    fold_sections,
    match_skills,
    render_tree_text,
    router,
    section_dicts,
    section_sort_key,
    skills_fold,
    vault_counts,
    within_depth,
)

__version__ = "0.1.0.dev0"

__all__ = [
    "DESC_MAX",
    "EXIT_CODES",
    "NAME_MAX",
    "NAME_RE",
    "Diagnostic",
    "FrontMatterParser",
    "IgnorePredicate",
    "Kind",
    "SectionMeta",
    "SkillError",
    "SkillInfo",
    "check_duplicates",
    "effective_name",
    "filter_skills",
    "fold_sections",
    "load_section_meta",
    "match_skills",
    "parse_front_matter",
    "parse_yaml_lite",
    "render_tree_text",
    "router",
    "scan_vault",
    "section_dicts",
    "section_sort_key",
    "skills_fold",
    "vault_counts",
    "within_depth",
    "__version__",
]
