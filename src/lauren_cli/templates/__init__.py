"""Code generation template strings for lauren-cli.

Templates use Python's :class:`string.Template` with ``${variable}``
substitutions.  Literal dollar signs that appear inside generated code
must be written as ``$$``.

Public helpers
--------------
:func:`render` — substitute variables into a template string.
:func:`minimal_project_files` — dict of files for the minimal project template.
:func:`full_project_files` — dict of files for the full project template.
:func:`generator_files` — dict mapping ``generate`` subcommand names to
    callables that produce ``{relative_path: content}`` dicts.
"""

from __future__ import annotations

from string import Template

from lauren_cli.templates.full import full_project_files
from lauren_cli.templates.generators import generator_files
from lauren_cli.templates.minimal import minimal_project_files

__all__ = ["full_project_files", "generator_files", "minimal_project_files", "render"]


def render(template: str, **kwargs: str) -> str:
    """Safely substitute *kwargs* into *template* using :class:`string.Template`.

    Unrecognised ``${variable}`` placeholders are left as-is rather than
    raising a :class:`KeyError`.

    :param template: A string containing ``${variable}`` substitutions.
    :type template: str
    :param kwargs: Variable names and their replacement values.
    :return: The rendered string.
    :rtype: str
    """
    return Template(template).safe_substitute(**kwargs)
