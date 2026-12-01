"""skill-manager: management of an Agent Skills vault.

The package is self-contained: it never imports its consumers. A host
application plugs its own front matter parser, ignore rules and section
metadata in through the ports declared in :mod:`skill_manager.model`.
"""

from skill_manager.attach import AttachPlan, apply_attach, plan_attach
from skill_manager.errors import EXIT_CODES, Kind, SkillError
from skill_manager.evals import (
    EvalCase,
    EvalSet,
    ExportPlan,
    ImportPlan,
    TriggerCase,
    apply_export,
    apply_import,
    check_evals,
    load_evals,
    plan_export,
    plan_import,
    recommend,
)
from skill_manager.frontmatter import parse_front_matter, parse_yaml_lite
from skill_manager.fsio import atomic_write, read_verified
from skill_manager.hashing import canonical_hash, file_hash
from skill_manager.index import render_index, splice_block
from skill_manager.install import FileOp, InstallPlan, apply_install, check_updates, git_rev, plan_install
from skill_manager.lint import lint_skills
from skill_manager.lock import LockEntry, read_lock, read_mounts, write_lock, write_mounts
from skill_manager.model import Diagnostic, FrontMatterParser, IgnorePredicate, SectionMeta, SkillInfo
from skill_manager.place import Placement, PlacementResult, suggest_sections
from skill_manager.profile import (
    Disabled,
    Profile,
    ProfileChange,
    TargetProfile,
    apply_profile_change,
    load_profile,
    parse_profile,
    plan_profile_change,
)
from skill_manager.project import MountOp, ProjectPlan, TargetPlan, apply_project, plan_project
from skill_manager.read import DEFAULT_BUDGET, SkillContent, parse_line_range, read_skill, resolve_skill
from skill_manager.roles import Role, ensure_allowed, filter_for_role, find_role, role_allows, role_checks, scan_roles
from skill_manager.rules import Rule, find_rule, rule_checks, rules_for_role, scan_rules
from skill_manager.scan import DESC_MAX, NAME_MAX, NAME_RE, check_duplicates, effective_name, scan_vault
from skill_manager.scanners import SEVERITIES, Finding, ScanResult, Scanner, parse_sarif, run_scanners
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
from skill_manager.targets import AgentSpec, Target, get_target, target_names
from skill_manager.validate import to_agnix, to_sarif, validate_vault
from skill_manager.variants import VariantPlan, apply_variant_add, list_variants, plan_variant_add, variant_info

__version__ = "0.1.0.dev0"

__all__ = [
    "DEFAULT_BUDGET",
    "DESC_MAX",
    "EXIT_CODES",
    "NAME_MAX",
    "NAME_RE",
    "SEVERITIES",
    "AgentSpec",
    "AttachPlan",
    "Diagnostic",
    "Disabled",
    "EvalCase",
    "EvalSet",
    "ExportPlan",
    "Finding",
    "FileOp",
    "FrontMatterParser",
    "IgnorePredicate",
    "ImportPlan",
    "InstallPlan",
    "Kind",
    "LockEntry",
    "MountOp",
    "Placement",
    "PlacementResult",
    "Profile",
    "ProfileChange",
    "ProjectPlan",
    "Role",
    "Rule",
    "ScanResult",
    "Scanner",
    "SectionMeta",
    "SkillContent",
    "SkillError",
    "SkillInfo",
    "Target",
    "TargetPlan",
    "TargetProfile",
    "TriggerCase",
    "VariantPlan",
    "apply_attach",
    "apply_export",
    "apply_import",
    "apply_install",
    "apply_profile_change",
    "apply_project",
    "apply_variant_add",
    "atomic_write",
    "canonical_hash",
    "check_duplicates",
    "check_evals",
    "check_updates",
    "effective_name",
    "ensure_allowed",
    "file_hash",
    "filter_for_role",
    "filter_skills",
    "find_role",
    "find_rule",
    "fold_sections",
    "get_target",
    "git_rev",
    "lint_skills",
    "list_variants",
    "load_evals",
    "load_profile",
    "load_section_meta",
    "match_skills",
    "parse_front_matter",
    "parse_line_range",
    "parse_profile",
    "parse_sarif",
    "parse_yaml_lite",
    "plan_attach",
    "plan_export",
    "plan_import",
    "plan_install",
    "plan_profile_change",
    "plan_project",
    "plan_variant_add",
    "read_lock",
    "read_mounts",
    "read_skill",
    "read_verified",
    "recommend",
    "render_index",
    "render_tree_text",
    "resolve_skill",
    "role_allows",
    "role_checks",
    "router",
    "rule_checks",
    "rules_for_role",
    "run_scanners",
    "scan_roles",
    "scan_rules",
    "scan_vault",
    "section_dicts",
    "section_sort_key",
    "skills_fold",
    "splice_block",
    "suggest_sections",
    "target_names",
    "to_agnix",
    "to_sarif",
    "validate_vault",
    "variant_info",
    "vault_counts",
    "within_depth",
    "write_lock",
    "write_mounts",
    "__version__",
]
