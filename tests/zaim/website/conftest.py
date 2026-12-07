# SPDX-FileCopyrightText: Copyright (c) 2026 Yukihiko Shinoda
# SPDX-License-Identifier: MIT
"""Fixtures for tests of zaimbackup.zaim.website."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING
from typing import cast

import pytest

from zaimbackup.zaim.website.config import FILE_NAMES_WEBSITE

if TYPE_CHECKING:
    from pathlib import Path

    from zaimbackup.zaim.website.models import Item


def make_item(**values: object) -> Item:
    """Return a payment record of the `/money/details` JSON, overriding `values`."""
    item: dict[str, object] = {
        "id": 1,
        "mode": "payment",
        "label": "食料品",
        "amount": 500,
        "category_name": "食費",
        "calc_flag": 10,
        "calc_desc": "常に含める",
        "child_ids": [],
        "parsed_date": "2026-11-01",
        "from_account_name": "財布",
        "to_account_name": None,
        "place": "スーパー",
        "name": "",
        "comment": "",
    }
    item.update(values)
    return cast("Item", item)


# A split receipt of two items: the parent record 11, carrying the total, and its child 12.
ITEM_SPLIT = make_item(id=11, amount=800, child_ids=[12], name="牛乳")
RECEIPT = {
    "id": 5,
    "from_account_id": 1,
    "date": "2026-11-01",
    "place": "スーパー",
    "calc_flag": 10,
    "items": [
        {"id": 11, "name": "牛乳", "genre_id": 10101, "amount": 500, "comment": ""},
        {"id": 12, "name": "ランチ", "genre_id": 10102, "amount": 300, "comment": "同僚と"},
    ],
}
GENRES = {
    "genres": [
        {"id": 10101, "label": "食料品", "code": "10101", "category_id": 101},
        {"id": 10102, "label": "外食", "code": "10102", "category_id": 101},
    ],
    "categoryMap": {"101": {"name": "食費", "image_path": None, "color": "#000000"}},
}
# The edit page as the website serves it: jQuery code with brackets in strings, then the literals for the form.
HTML_EDIT = f"""\
<div class="edit-receipt wrap">
  <form id="edit-receipt-form"><input type="hidden" name="receipt[receipt_id]" value="5"></form>
  <script>
    var form = $("#edit-receipt-form");
    form.on("ajax:error", function(event, xhr){{ errs.push({{name: "base", message: "[失敗] {{再試行}}"}}) }})
    var PaymentInputVariables = {json.dumps(GENRES, ensure_ascii=False)};
    var receipt = {json.dumps(RECEIPT, ensure_ascii=False)};
  </script>
  <script src="/assets/payment_form.js"></script>
</div>
"""


@pytest.fixture
def directory_website(tmp_path: Path) -> Path:
    """Directory holding the raw JSON of a year with a split receipt, as WebsiteBackup saves it."""
    years = tmp_path / "years"
    years.mkdir()
    details = {"account_enabled": True, "items": [make_item(), ITEM_SPLIT]}
    (years / "2026.json").write_text(json.dumps(details, ensure_ascii=False), encoding="utf-8")
    receipts = tmp_path / "receipts"
    receipts.mkdir()
    saved = {"receipt": RECEIPT, "genres": GENRES}
    (receipts / "11.json").write_text(json.dumps(saved, ensure_ascii=False), encoding="utf-8")
    return tmp_path


@pytest.fixture
def path_secrets_website(tmp_path: Path) -> Path:
    """Directory standing in for /run/secrets, holding only the website credentials and no API secret."""
    path = tmp_path / "secrets"
    path.mkdir()
    for key, name in FILE_NAMES_WEBSITE:
        (path / name).write_text(f"secret_{key}\n", encoding="utf-8")
    return path
