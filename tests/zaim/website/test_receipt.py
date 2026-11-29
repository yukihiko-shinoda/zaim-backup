# SPDX-FileCopyrightText: Copyright (c) 2026 Yukihiko Shinoda
# SPDX-License-Identifier: MIT
"""Tests for zaimbackup.zaim.website.receipt."""

import pytest

from tests.zaim.website.conftest import GENRES
from tests.zaim.website.conftest import ITEM_SPLIT
from tests.zaim.website.conftest import RECEIPT
from tests.zaim.website.conftest import make_item
from zaimbackup.zaim.website.receipt import Receipt


class TestReceipt:
    """Receipt holds the items of a split receipt, checked against its parent record."""

    def test_name_genre(self) -> None:
        """A genre ID resolves to the names of its category and itself."""
        receipt = Receipt(ITEM_SPLIT, RECEIPT, GENRES)

        assert receipt.name_genre(10102) == ("食費", "外食")

    def test_validate_ids(self) -> None:
        """Items other than the parent and its children fail the validation."""
        parent = make_item(id=11, amount=800, child_ids=[13])

        with pytest.raises(ValueError, match=r"has the items \[11, 12\], expected \[11, 13\]"):
            Receipt(parent, RECEIPT, GENRES)

    def test_validate_total(self) -> None:
        """Items not adding up to the parent's amount fail the validation, as after an edit."""
        parent = make_item(id=11, amount=900, child_ids=[12])

        with pytest.raises(ValueError, match="total 800, expected 900"):
            Receipt(parent, RECEIPT, GENRES)
