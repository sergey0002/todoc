"""Standalone command line interface ``skill-manager``.

Every command is a stub until its task lands; a stub fails with the usage
code ``usage.not_implemented``. A :class:`SkillError` is printed as
``<code>: <message>`` on stderr and exits with the code of its kind.
"""

from __future__ import annotations

from typing import Any

import click

from skill_manager import __version__
from skill_manager.errors import SkillError

COMMANDS: dict[str, str] = {
    "tree": "Show the vault as a tree of sections and skills.",
    "router": "Route a query to candidate skills.",
    "read": "Read the body of one skill with a bounded budget.",
    "install": "Import skills into the vault (preview first).",
    "check": "Dry-run an update of installed skills against the lock file.",
    "attach": "Install a dispatcher skill into a platform skills directory.",
    "place": "Suggest sections for a new skill.",
    "index": "Render a derived table of contents of the vault.",
    "validate": "Validate the vault against the Agent Skills specification.",
}


class _Group(click.Group):
    def invoke(self, ctx: click.Context) -> Any:
        try:
            return super().invoke(ctx)
        except SkillError as exc:
            click.echo(f"{exc.code}: {exc.message}", err=True)
            ctx.exit(exc.exit_code)


@click.group(cls=_Group)
@click.version_option(__version__, prog_name="skill-manager")
def main() -> None:
    """Manage an Agent Skills vault."""


def _stub(name: str, summary: str) -> click.Command:
    def callback() -> None:
        raise SkillError(f"`{name}` is not implemented yet", "usage.not_implemented", "usage")

    return click.Command(name, callback=callback, help=summary, short_help=summary)


for _name, _summary in COMMANDS.items():
    main.add_command(_stub(_name, _summary))
