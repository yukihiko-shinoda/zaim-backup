# SPDX-FileCopyrightText: Copyright (c) 2026 Yukihiko Shinoda
# SPDX-License-Identifier: MIT
"""Tests for zaimbackup.zaim.website.backup."""

from __future__ import annotations

import csv
from typing import TYPE_CHECKING

from zaimbackup.zaim.website.backup import WebsiteBackup
from zaimbackup.zaim.website.config import WebsiteConfig
from zaimbackup.zaim.website.zaim_csv import HEADER

if TYPE_CHECKING:
    from pathlib import Path


class TestWebsiteBackup:
    """WebsiteBackup saves the raw JSON and derives the Zaim CSV from it."""

    def test_write_csv(self, directory_website: Path) -> None:
        """The CSV is derived from the saved JSON alone, with the split receipt as one row per item."""
        backup = WebsiteBackup(WebsiteConfig("user", "password", "secret"), directory_website)

        path = backup.write_csv()

        with path.open(encoding="utf-8", newline="") as file:
            rows = list(csv.reader(file))
        assert rows[0] == list(HEADER)
        assert [row[6] for row in rows[1:]] == ["", "牛乳", "ランチ"]
