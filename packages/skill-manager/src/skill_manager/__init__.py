"""skill-manager: management of an Agent Skills vault.

The package is self-contained: it never imports its consumers. A host
application plugs its own front matter parser, ignore rules and section
metadata in through the ports declared in :mod:`skill_manager.model`.
"""

from skill_manager.errors import EXIT_CODES, Kind, SkillError
from skill_manager.model import Diagnostic, FrontMatterParser, IgnorePredicate, SectionMeta, SkillInfo

__version__ = "0.1.0.dev0"

__all__ = [
    "EXIT_CODES",
    "Diagnostic",
    "FrontMatterParser",
    "IgnorePredicate",
    "Kind",
    "SectionMeta",
    "SkillError",
    "SkillInfo",
    "__version__",
]
