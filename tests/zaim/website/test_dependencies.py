# SPDX-FileCopyrightText: Copyright (c) 2026 Yukihiko Shinoda
# SPDX-License-Identifier: MIT
"""Tests that the website backup never depends on code that will be deleted."""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

import zaimbackup

DIRECTORY_PACKAGE = Path(zaimbackup.__file__).parent
# The code that outlives the API: the website backup, except its investigation scripts, and the backup directories.
PATHS_PERMANENT = sorted(
    [
        *(DIRECTORY_PACKAGE / "zaim" / "website").glob("*.py"),
        DIRECTORY_PACKAGE / "paths.py",
        DIRECTORY_PACKAGE / "zaim" / "__init__.py",
    ],
)
# Deleted with the API code by 2027-01-07.
MODULES_TEMPORARY = (
    "zaimbackup.backup",
    "zaimbackup.config",
    "zaimbackup.move",
    "zaimbackup.zaim.api",
    "zaimbackup.zaim.website.investigation",
)


def imported_modules(path: Path) -> set[str]:
    """Return the modules that the file at `path` imports, including the ones only for type hints."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    modules = {alias.name for node in ast.walk(tree) if isinstance(node, ast.Import) for alias in node.names}
    return modules | {node.module for node in ast.walk(tree) if isinstance(node, ast.ImportFrom) and node.module}


class TestImportedModules:
    """The permanent code imports no module that will be deleted, so that deleting them never breaks the backup."""

    @pytest.mark.parametrize("path", PATHS_PERMANENT, ids=lambda path: path.relative_to(DIRECTORY_PACKAGE).as_posix())
    def test_no_temporary_module(self, path: Path) -> None:
        """No import of the file names a temporary module or one inside it."""
        temporary = {
            module
            for module in imported_modules(path)
            for prefix in MODULES_TEMPORARY
            if module == prefix or module.startswith(f"{prefix}.")
        }

        assert temporary == set()
