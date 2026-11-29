# SPDX-FileCopyrightText: Copyright (c) 2026 Yukihiko Shinoda
# SPDX-License-Identifier: MIT
"""Tests for zaimbackup.zaim.website.config."""

from __future__ import annotations

from typing import TYPE_CHECKING

from zaimbackup.zaim.website.config import FILE_NAMES_WEBSITE
from zaimbackup.zaim.website.config import WebsiteConfig

if TYPE_CHECKING:
    from pathlib import Path


class TestWebsiteConfig:
    """WebsiteConfig loads the website credentials from Docker secrets alone."""

    def test_load_without_api_secrets(self, path_secrets_website: Path) -> None:
        """The credentials load without any API secret, so that they outlive the API."""
        config = WebsiteConfig.load(path_secrets_website)

        assert config == WebsiteConfig(**{key: f"secret_{key}" for key, _ in FILE_NAMES_WEBSITE})

    def test_load_returns_none_when_partial(self, path_secrets_website: Path) -> None:
        """A missing secret gives None rather than partial credentials."""
        _, name = FILE_NAMES_WEBSITE[0]
        (path_secrets_website / name).unlink()

        assert WebsiteConfig.load(path_secrets_website) is None
