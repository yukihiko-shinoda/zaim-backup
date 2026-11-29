# SPDX-FileCopyrightText: Copyright (c) 2026 Yukihiko Shinoda
# SPDX-License-Identifier: MIT
"""Tests for zaimbackup.zaim.website.investigation.compare."""

from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING

from tests.zaim.website.investigation.conftest import FAKE_ITEM
from tests.zaim.website.investigation.conftest import FAKE_ITEM_LINKED
from zaimbackup.zaim.website.investigation.compare import ApiBackup
from zaimbackup.zaim.website.investigation.compare import Masters
from zaimbackup.zaim.website.investigation.compare import MoneyComparison
from zaimbackup.zaim.website.investigation.compare import ReceiptItemComparison
from zaimbackup.zaim.website.investigation.compare import SavedWebsiteBackup
from zaimbackup.zaim.website.money import MoneyDetailsQuery

if TYPE_CHECKING:
    from pathlib import Path

QUERY = MoneyDetailsQuery(date(2024, 1, 1), date(2024, 1, 31))


class TestMoneyComparison:
    """MoneyComparison counts matching records and fields without printing values."""

    def test_lines(self, directory_api_backup: Path) -> None:
        """A split child missing from the website counts as in child_ids, and every field of the match agrees."""
        rows = ApiBackup(directory_api_backup / "money.csv").rows_in(QUERY)
        masters = Masters.load(directory_api_backup)
        comparison = MoneyComparison([FAKE_ITEM, FAKE_ITEM_LINKED], rows, masters, "2024-01-14")

        assert comparison.lines() == [
            "records: website 2, API 2, both 1",
            "only on the website: 1 (by mode: income 1; with an account in the API masters: 0; after the backup: 1)",
            "only in the API: 1 (in child_ids: 1, inactive: 0)",
            "mode: 1 / 1 match",
            "amount: 1 / 1 match",
            "parsed_date: 1 / 1 match",
            "place: 1 / 1 match",
            "name: 1 / 1 match",
            "comment: 1 / 1 match",
            "category_name: 1 / 1 match",
            "label: 1 / 1 match",
            "from_account_name: 1 / 1 match",
            "to_account_name: 1 / 1 match",
        ]

    def test_lines_counts_mismatch(self, directory_api_backup: Path) -> None:
        """A field that differs from the API backup is not counted as a match."""
        rows = ApiBackup(directory_api_backup / "money.csv").rows_in(QUERY)
        comparison = MoneyComparison([{**FAKE_ITEM, "amount": 800}], rows, Masters.load(directory_api_backup))

        assert "amount: 0 / 1 match (of the mismatches: 1 have child_ids, 0 unresolved in the API masters)" in (
            comparison.lines()
        )

    def test_lines_counts_unresolved(self, directory_api_backup: Path) -> None:
        """A mismatch whose API ID has no name in the masters is counted as unresolved."""
        rows = [{**row, "genre_id": "99"} for row in ApiBackup(directory_api_backup / "money.csv").rows_in(QUERY)]
        comparison = MoneyComparison([FAKE_ITEM], rows, Masters.load(directory_api_backup))

        assert "label: 0 / 1 match (of the mismatches: 1 have child_ids, 1 unresolved in the API masters)" in (
            comparison.lines()
        )


class TestApiBackup:
    """ApiBackup reads money.csv of the API backup."""

    def test_summary(self, directory_api_backup: Path) -> None:
        """The summary covers every record, including those outside any query."""
        assert ApiBackup(directory_api_backup / "money.csv").summary() == (
            "API backup: 3 records in total, dated 2024-01-15..2024-02-01"
        )


class TestReceiptItemComparison:
    """ReceiptItemComparison counts how many fields of the receipt items agree with the API."""

    def test_lines(self, directory_website: Path) -> None:
        """Items are matched by ID, and a differing field is not counted as a match."""
        website = SavedWebsiteBackup(directory_website)
        items = website.items_in(MoneyDetailsQuery(date(2026, 1, 1), date(2026, 12, 31)))
        rows = [
            {"id": "11", "amount": "500", "name": "牛乳", "genre_id": "10101", "comment": ""},
            {"id": "12", "amount": "300", "name": "ランチ", "genre_id": "10102", "comment": "別のメモ"},
        ]

        assert ReceiptItemComparison(website.receipt_items(items), rows).lines() == [
            "receipt items: saved 2, in the API 2",
            "receipt item amount: 2 / 2 match",
            "receipt item name: 2 / 2 match",
            "receipt item genre_id: 2 / 2 match",
            "receipt item comment: 1 / 2 match",
        ]


class TestSavedWebsiteBackup:
    """SavedWebsiteBackup reads the raw JSON of the website backup."""

    def test_items_in(self, directory_website: Path) -> None:
        """Only the records dated within the query are returned."""
        website = SavedWebsiteBackup(directory_website)

        assert website.items_in(MoneyDetailsQuery(date(2026, 11, 2), date(2026, 12, 31))) == []
