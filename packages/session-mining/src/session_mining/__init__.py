"""session-mining: mining of AI agent sessions.

Harness drivers read transcripts, the normalizer turns them into one event
model, detectors find dead ends, the feed packs a bounded summary for an
analysing model and successful segments become draft skills. The package is
self-contained: it never imports its host application; skill mechanics come
from the ``skill-manager`` package.
"""

__version__ = "0.1.0.dev0"
