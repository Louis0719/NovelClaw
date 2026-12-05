"""Compare moshu template filenames between the repo skill and the Codex plugin.

The checker compares file names only. It does not create missing templates.
Callers pass directories, so the default test suite can exercise it with
temporary trees instead of the repository's current template gap.
"""
from __future__ import annotations

from pathlib import Path
from typing import Union


PathLike = Union[str, Path]

SKILL_TEMPLATES = Path("skills/moshu/templates")
PLUGIN_TEMPLATES = Path("codex-marketplace/plugins/moshu/skills/moshu/templates")


class TemplateSetError(ValueError):
    """Raised when a template directory cannot be read."""


def list_template_files(directory: PathLike) -> list:
    root = Path(directory)
    if not root.is_dir():
        raise TemplateSetError(f"template directory does not exist: {root}")
    names = []
    for path in root.iterdir():
        if path.is_file() and not path.name.startswith("."):
            names.append(path.name)
    return sorted(names)


def compare_template_sets(left: PathLike, right: PathLike) -> dict:
    left_names = list_template_files(left)
    right_names = list_template_files(right)
    left_only = [name for name in left_names if name not in right_names]
    right_only = [name for name in right_names if name not in left_names]
    return {
        "consistent": not left_only and not right_only,
        "left_only": left_only,
        "right_only": right_only,
        "left": left_names,
        "right": right_names,
    }


def compare_repo_template_sets(repo_root: PathLike) -> dict:
    root = Path(repo_root)
    return compare_template_sets(root / SKILL_TEMPLATES, root / PLUGIN_TEMPLATES)
