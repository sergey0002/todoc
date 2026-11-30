"""skill-manager: management of an Agent Skills vault.

The package is self-contained: it never imports its consumers. A host
application plugs its own front matter parser, ignore rules and section
metadata in through the ports declared in :mod:`skill_manager.model`.
"""

from skill_manager.errors import EXIT_CODES, Kind, SkillError
from skill_manager.frontmatter import parse_front_matter, parse_yaml_lite
from skill_manager.model import Diagnostic, FrontMatterParser, IgnorePredicate, SectionMeta, SkillInfo
from skill_manager.scan import DESC_MAX, NAME_MAX, NAME_RE, check_duplicates, effective_name, scan_vault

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
    "__version__",
    "check_duplicates",
    "effective_name",
    "parse_front_matter",
    "parse_yaml_lite",
    "scan_vault",
]
