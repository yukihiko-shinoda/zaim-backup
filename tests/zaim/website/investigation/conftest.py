# SPDX-FileCopyrightText: Copyright (c) 2026 Yukihiko Shinoda
# SPDX-License-Identifier: MIT
"""Fixtures for tests of zaimbackup.zaim.website.investigation, which read the API backup."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest
import yaml
from playwright.sync_api import sync_playwright

from tests.conftest import FAKE_MONEY
from zaimbackup.backup import save_as_csv

if TYPE_CHECKING:
    from collections.abc import Iterator
    from pathlib import Path

    from playwright.sync_api import Page

    from zaimbackup.zaim.api.models.money import MoneyTypeDef

# Matches FAKE_MONEY and the masters in tests/conftest.py, as the website would show it.
FAKE_ITEM = {
    "id": 1,
    "mode": "payment",
    "amount": 500,
    "parsed_date": "2024-01-15",
    "place": "",
    "name": "",
    "comment": "",
    "category_name": "食費",
    "label": "外食",
    "from_account_name": "現金",
    "to_account_name": None,
    "child_ids": [2],
}
# A record that only the website has, into an account that the API masters lack.
FAKE_ITEM_LINKED = {
    **FAKE_ITEM,
    "id": 4,
    "mode": "income",
    "from_account_name": None,
    "to_account_name": "銀行",
    "child_ids": [],
}


@pytest.fixture
def directory_api_backup(tmp_path: Path) -> Path:
    """Directory holding an API backup: FAKE_MONEY, its split child 2, one record out of range, and the masters."""
    child: MoneyTypeDef = {**FAKE_MONEY, "id": 2, "amount": 300}
    out_of_range: MoneyTypeDef = {**FAKE_MONEY, "id": 3, "date": "2024-02-01"}
    save_as_csv(tmp_path / "money.csv", [FAKE_MONEY, child, out_of_range])
    masters = {
        "categories.yml": [{"id": 1, "name": "食費"}],
        "genres.yml": [{"id": 10, "name": "外食"}],
        "accounts.yml": [{"id": 100, "name": "現金"}],
    }
    for name, rows in masters.items():
        (tmp_path / name).write_text(yaml.safe_dump(rows, allow_unicode=True), encoding="utf-8")
    return tmp_path


@pytest.fixture
def page() -> Iterator[Page]:
    """Yield a blank page of the Playwright-bundled Chromium, to run the probe scripts without the website."""
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        yield browser.new_page()
        browser.close()
