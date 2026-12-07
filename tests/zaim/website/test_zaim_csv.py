# SPDX-FileCopyrightText: Copyright (c) 2026 Yukihiko Shinoda
# SPDX-License-Identifier: MIT
"""Tests for zaimbackup.zaim.website.zaim_csv."""

from tests.zaim.website.conftest import GENRES
from tests.zaim.website.conftest import ITEM_SPLIT
from tests.zaim.website.conftest import RECEIPT
from tests.zaim.website.conftest import make_item
from zaimbackup.zaim.website.receipt import Receipt
from zaimbackup.zaim.website.zaim_csv import ZaimCsvRows


class TestZaimCsvRows:
    """ZaimCsvRows converts records to the Zaim CSV."""

    def test_rows_by_mode(self) -> None:
        """Each mode fills its own amount column, and `-` marks the columns that do not apply to it."""
        items = [
            make_item(id=3, mode="transfer", parsed_date="2026-11-03", to_account_name="銀行", place="", amount=1000),
            make_item(id=2, mode="income", parsed_date="2026-11-02", from_account_name=None, to_account_name="銀行"),
            make_item(id=1, comment="特売"),
        ]

        assert ZaimCsvRows({}).rows(items) == [
            [
                "2026-11-01",
                "payment",
                "食費",
                "食料品",
                "財布",
                "-",
                "",
                "特売",
                "スーパー",
                "",
                0,
                500,
                0,
                "",
                "",
                "常に含める",
            ],
            [
                "2026-11-02",
                "income",
                "食費",
                "-",
                "-",
                "銀行",
                "",
                "",
                "スーパー",
                "",
                500,
                0,
                0,
                "",
                "",
                "常に含める",
            ],
            ["2026-11-03", "transfer", "-", "-", "財布", "銀行", "", "", "-", "", 0, 0, 1000, "", "", "常に含める"],
        ]

    def test_rows_split_receipt(self) -> None:
        """A split receipt becomes one row per item, with each item's genre, name, memo, and amount."""
        rows = ZaimCsvRows({11: Receipt(ITEM_SPLIT, RECEIPT, GENRES)}).rows([ITEM_SPLIT])

        assert rows == [
            [
                "2026-11-01",
                "payment",
                "食費",
                "食料品",
                "財布",
                "-",
                "牛乳",
                "",
                "スーパー",
                "",
                0,
                500,
                0,
                "",
                "",
                "常に含める",
            ],
            [
                "2026-11-01",
                "payment",
                "食費",
                "外食",
                "財布",
                "-",
                "ランチ",
                "同僚と",
                "スーパー",
                "",
                0,
                300,
                0,
                "",
                "",
                "常に含める",
            ],
        ]
