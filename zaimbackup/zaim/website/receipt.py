# SPDX-FileCopyrightText: Copyright (c) 2026 Yukihiko Shinoda
# SPDX-License-Identifier: MIT
"""The items of a split receipt, which the money history gives only as IDs in `child_ids`."""

from __future__ import annotations

from typing import TYPE_CHECKING
from typing import Any

from playwrightscraping.page import WebPage

from zaimbackup.zaim.website.literals import JsonLiterals

if TYPE_CHECKING:
    from zaimbackup.zaim.website.models import Item


class Receipt:
    """A split receipt with its items, and the genre master to name their genres.

    The money history gives a split receipt as its first item (the parent), carrying the receipt total, with the other
    items' IDs in `child_ids`; the receipt holds every item, including the parent.
    """

    def __init__(self, parent: Item, receipt: dict[str, Any], genres: dict[str, Any]) -> None:
        self.parent = parent
        self.receipt = receipt
        self.genres = genres
        self._validate()

    @property
    def items(self) -> list[dict[str, Any]]:
        items: list[dict[str, Any]] = self.receipt["items"]
        return items

    def name_genre(self, genre_id: int) -> tuple[str, str]:
        """Return the names of the category and the genre of `genre_id`."""
        genre = next(genre for genre in self.genres["genres"] if genre["id"] == genre_id)
        category = self.genres["categoryMap"][str(genre["category_id"])]
        return category["name"], genre["label"]

    def to_json(self) -> dict[str, Any]:
        return {"receipt": self.receipt, "genres": self.genres}

    def _validate(self) -> None:
        """Fail when the receipt does not match the parent, such as when it was edited after being saved."""
        ids = sorted(item["id"] for item in self.items)
        expected = sorted([self.parent["id"], *self.parent["child_ids"]])
        if ids != expected:
            msg = f"The receipt of record {self.parent['id']} has the items {ids}, expected {expected}"
            raise ValueError(msg)
        total = sum(item["amount"] for item in self.items)
        if total != self.parent["amount"]:
            msg = f"The items of record {self.parent['id']} total {total}, expected {self.parent['amount']}"
            raise ValueError(msg)


class ZaimReceiptPage(WebPage):
    """The edit page of a money record, whose inline script passes the receipt and its masters to the form."""

    URL = "https://zaim.net/money/{id}/edit"

    async def fetch(self, parent: Item) -> Receipt:
        """Return the receipt of `parent`, fetching the page with the browser's login, without rendering it."""
        response = await self.browser.page.request.get(self.URL.format(id=parent["id"]))
        if not response.ok:
            msg = f"The edit page of record {parent['id']} returned {response.status}"
            raise RuntimeError(msg)
        literals = JsonLiterals(await response.text())
        return Receipt(parent, literals.find("items", "from_account_id"), literals.find("genres", "categoryMap"))
