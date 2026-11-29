# SPDX-FileCopyrightText: Copyright (c) 2026 Yukihiko Shinoda
# SPDX-License-Identifier: MIT
"""Tests for zaimbackup.zaim.website.investigation.probe."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from zaimbackup.zaim.website.investigation.probe import SCRIPT_DESCRIBE_RECEIPT
from zaimbackup.zaim.website.investigation.probe import describe_url

if TYPE_CHECKING:
    from playwright.sync_api import Page

# A receipt form in a modal, with an item in an embedded JSON and in a form control, as the probe may find it.
HTML_RECEIPT = """\
<div class="modal" data-props='{"items": [{"id": 222, "amount": 300}]}'>
  <form action="/money/111">
    <input type="hidden" name="receipt[receipt_id]" value="9">
    <input name="money[222][amount]" value="300">
    <span>lunch</span>
  </form>
  <script>render("EditReceipt", JSON.parse("{\\"items\\": [{\\"id\\": 222}]}"), {"total": 300});</script>
</div>
"""


class TestDescribeUrl:
    """describe_url hides the values in a URL."""

    def test_hides_digits_and_query_values(self) -> None:
        """Digits in the path become placeholders, and only the query keys remain."""
        url = "https://zaim.net/money/12345/edit?start_date=2026-11-01&mode=payment"

        assert describe_url(url) == "/money/{n}/edit?mode,start_date"

    def test_other_host(self) -> None:
        """A host other than zaim.net is kept, so that requests to subdomains stand out."""
        assert describe_url("https://api.zaim.net/v2/receipts/12") == "api.zaim.net/v{n}/receipts/{n}"

    def test_without_query(self) -> None:
        """A URL without a query keeps only its path."""
        assert describe_url("https://zaim.net/money/12345") == "/money/{n}"


class TestScriptDescribeReceipt:
    """SCRIPT_DESCRIBE_RECEIPT is passed to Playwright's evaluate()."""

    def test_starts_like_a_function(self) -> None:
        """The license and description comments are dropped, so the script starts with its parameters."""
        assert SCRIPT_DESCRIBE_RECEIPT.startswith("([parentId, childIds]) => {")

    @pytest.mark.slow
    def test_describes_receipt_without_values(self, page: Page) -> None:
        """The script finds the modal, the controls, and the embedded JSON, and its lines hold no value."""
        page.set_content(HTML_RECEIPT)

        result = page.evaluate(SCRIPT_DESCRIBE_RECEIPT, [111, [222]])

        assert result["lines"] == [
            "root: div",
            "child IDs: page 1 / 1, root 1 / 1",
            "control input name=receipt[receipt_id] type=hidden (filled) x1",
            "control input name=money[{n}][amount] type=text (filled) x1",
            "outline div.modal [data-props]",
            "outline   form [action]",
            "outline     input [type name value]",
            "outline     input [name value]",
            "outline     span (text)",
            "outline   script (text)",
        ]
        assert result["scripts"] == [
            'script (child IDs: 1 / 1) render("S", JSON.parse("S"), {"S": N});',
        ]
        assert result["jsons"] == [
            ["div.modal [data-props]", {"items": [{"id": 222, "amount": 300}]}],
            ["script (string)", {"items": [{"id": 222}]}],
            ["script (literal)", {"total": 300}],
        ]
