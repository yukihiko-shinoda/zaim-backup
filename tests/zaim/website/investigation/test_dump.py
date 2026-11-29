# SPDX-FileCopyrightText: Copyright (c) 2026 Yukihiko Shinoda
# SPDX-License-Identifier: MIT
"""Tests for zaimbackup.zaim.website.investigation.dump."""

from __future__ import annotations

import json
from datetime import date
from typing import TYPE_CHECKING

from zaimbackup.zaim.website.config import WebsiteConfig
from zaimbackup.zaim.website.investigation.dump import MoneyDetailsDump
from zaimbackup.zaim.website.money import MoneyDetailsQuery

if TYPE_CHECKING:
    from pathlib import Path


class TestMoneyDetailsDump:
    """MoneyDetailsDump saves the raw JSON under its directory."""

    def test_save(self, tmp_path: Path) -> None:
        """Save writes the JSON, keeping non-ASCII text, to a file named after the date range."""
        dump = MoneyDetailsDump(WebsiteConfig("user", "password", "secret"), tmp_path / "website")
        details = {"items": [{"id": 1, "comment": "昼食"}]}

        path = dump.save(MoneyDetailsQuery(date(2026, 11, 1), date(2026, 11, 30)), details)

        assert path == tmp_path / "website" / "money_details_2026-11-01_2026-11-30.json"
        assert json.loads(path.read_text(encoding="utf-8")) == details
