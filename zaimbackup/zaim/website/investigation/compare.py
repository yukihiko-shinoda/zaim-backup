# SPDX-FileCopyrightText: Copyright (c) 2026 Yukihiko Shinoda
# SPDX-License-Identifier: MIT
"""Compare the raw `/money/details` JSON with the API backup of the same date range, printing only counts.

Run as `uv run python -m zaimbackup.zaim.website.investigation.compare <start_date> <end_date>` after `backup` saved
the years of that range. The output holds no values, so it can be shared. Delete this module with the API code by
2027-01-07, since it reads the API backup.
"""

from __future__ import annotations

import csv
import json
import sys
from collections import Counter
from dataclasses import dataclass
from datetime import date
from typing import TYPE_CHECKING
from typing import Any

import yaml

from zaimbackup.paths import DIRECTORY_BACKUP
from zaimbackup.paths import DIRECTORY_WEBSITE
from zaimbackup.zaim.website.cli import parse_query

if TYPE_CHECKING:
    from collections.abc import Callable
    from collections.abc import Sequence
    from pathlib import Path

    from zaimbackup.zaim.website.money import MoneyDetailsQuery

Row = dict[str, str]
Item = dict[str, Any]


@dataclass(frozen=True)
class Masters:
    """Names of the master data in the API backup, by ID."""

    categories: dict[str, str]
    genres: dict[str, str]
    accounts: dict[str, str]

    @classmethod
    def load(cls, directory: Path) -> Masters:
        return cls(
            categories=cls._load_names(directory / "categories.yml"),
            genres=cls._load_names(directory / "genres.yml"),
            accounts=cls._load_names(directory / "accounts.yml"),
        )

    @staticmethod
    def _load_names(path: Path) -> dict[str, str]:
        rows: list[dict[str, Any]] = yaml.safe_load(path.read_text(encoding="utf-8"))
        return {str(row["id"]): str(row["name"]) for row in rows}


@dataclass(frozen=True)
class FieldPair:
    """A key of the website JSON and the value that the API backup expects for it."""

    website_key: str
    expected: Callable[[Row, Masters], str | None]


FIELD_PAIRS = (
    FieldPair("mode", lambda row, _: row["mode"]),
    FieldPair("amount", lambda row, _: row["amount"]),
    FieldPair("parsed_date", lambda row, _: row["date"]),
    FieldPair("place", lambda row, _: row["place"]),
    FieldPair("name", lambda row, _: row["name"]),
    FieldPair("comment", lambda row, _: row["comment"]),
    FieldPair("category_name", lambda row, masters: masters.categories.get(row["category_id"])),
    # Guessed from the position of the key, which this comparison checks.
    FieldPair("label", lambda row, masters: masters.genres.get(row["genre_id"])),
    # The API uses the account ID 0 for no account, which no master holds, so it expects null like the website.
    FieldPair("from_account_name", lambda row, masters: masters.accounts.get(row["from_account_id"])),
    FieldPair("to_account_name", lambda row, masters: masters.accounts.get(row["to_account_id"])),
)


class MoneyComparison:
    """Match website records with API records by ID and count how many fields agree."""

    def __init__(self, items: list[Item], rows: list[Row], masters: Masters, api_last_date: str = "") -> None:
        self.items = {str(item["id"]): item for item in items}
        self.rows = {row["id"]: row for row in rows}
        self.masters = masters
        # The date of the newest record in the whole API backup, to tell records added after the backup.
        self.api_last_date = api_last_date

    def lines(self) -> list[str]:
        return [*self._id_lines(), *(self._field_line(pair) for pair in FIELD_PAIRS)]

    def _id_lines(self) -> list[str]:
        website = set(self.items)
        api = set(self.rows)
        only_api = api - website
        children = {str(child) for item in self.items.values() for child in item["child_ids"]}
        inactive = {id_ for id_ in only_api if self.rows[id_]["active"] != "1"}
        return [
            f"records: website {len(website)}, API {len(api)}, both {len(website & api)}",
            self._only_website_line(website - api),
            f"only in the API: {len(only_api)} (in child_ids: {len(only_api & children)}, inactive: {len(inactive)})",
        ]

    def _only_website_line(self, ids: set[str]) -> str:
        """Describe the records missing from the API by mode and by whether their accounts are in the API masters."""
        modes = Counter(self.items[id_]["mode"] for id_ in ids)
        names_known = set(self.masters.accounts.values())
        known = sum(1 for id_ in ids if self._account_names(id_) & names_known)
        by_mode = ", ".join(f"{mode} {count}" for mode, count in sorted(modes.items()))
        after = sum(1 for id_ in ids if self.items[id_]["parsed_date"] > self.api_last_date)
        detail = f"by mode: {by_mode or '-'}; with an account in the API masters: {known}; after the backup: {after}"
        return f"only on the website: {len(ids)} ({detail})"

    def _account_names(self, id_: str) -> set[str]:
        item = self.items[id_]
        return {name for name in (item.get("from_account_name"), item.get("to_account_name")) if name is not None}

    def _field_line(self, pair: FieldPair) -> str:
        ids = self.items.keys() & self.rows.keys()
        mismatched = [
            id_ for id_ in ids if self._value(id_, pair.website_key) != pair.expected(self.rows[id_], self.masters)
        ]
        line = f"{pair.website_key}: {len(ids) - len(mismatched)} / {len(ids)} match"
        if not mismatched:
            return line
        with_children = sum(1 for id_ in mismatched if self.items[id_]["child_ids"])
        unresolved = sum(1 for id_ in mismatched if pair.expected(self.rows[id_], self.masters) is None)
        return (
            f"{line} (of the mismatches: {with_children} have child_ids, {unresolved} unresolved in the API masters)"
        )

    def _value(self, id_: str, key: str) -> str | None:
        value = self.items[id_].get(key)
        return None if value is None else str(value)


class ReceiptItemComparison:
    """Match the items of the saved split receipts with API records by ID and count how many fields agree."""

    KEYS = ("amount", "name", "genre_id", "comment")

    def __init__(self, receipt_items: list[dict[str, Any]], rows: list[Row]) -> None:
        self.receipt_items = {str(item["id"]): item for item in receipt_items}
        self.rows = {row["id"]: row for row in rows}

    def lines(self) -> list[str]:
        ids = self.receipt_items.keys() & self.rows.keys()
        lines = [f"receipt items: saved {len(self.receipt_items)}, in the API {len(ids)}"]
        for key in self.KEYS:
            matched = sum(1 for id_ in ids if str(self.receipt_items[id_][key]) == self.rows[id_][key])
            lines.append(f"receipt item {key}: {matched} / {len(ids)} match")
        return lines


class SavedWebsiteBackup:
    """The raw JSON that `zaimbackup.zaim.website.backup` saved."""

    def __init__(self, directory: Path) -> None:
        self.directory = directory

    def items_in(self, query: MoneyDetailsQuery) -> list[Item]:
        items = [
            item for path in sorted((self.directory / "years").glob("*.json")) for item in self._load(path)["items"]
        ]
        return [
            item for item in items if query.start_date <= date.fromisoformat(item["parsed_date"]) <= query.end_date
        ]

    def receipt_items(self, items: list[Item]) -> list[dict[str, Any]]:
        paths = [self.directory / "receipts" / f"{item['id']}.json" for item in items if item["child_ids"]]
        return [receipt_item for path in paths for receipt_item in self._load(path)["receipt"]["items"]]

    @staticmethod
    def _load(path: Path) -> dict[str, Any]:
        loaded: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
        return loaded


class ApiBackup:
    """The money records of the API backup's money.csv."""

    def __init__(self, path: Path) -> None:
        with path.open(encoding="utf-8", newline="") as file:
            self.rows: list[Row] = list(csv.DictReader(file))

    def rows_in(self, query: MoneyDetailsQuery) -> list[Row]:
        return [row for row in self.rows if query.start_date <= date.fromisoformat(row["date"]) <= query.end_date]

    @property
    def last_date(self) -> str:
        return max((row["date"] for row in self.rows), default="")

    def summary(self) -> str:
        """Describe the size and the date range of the whole backup, to tell whether the API returned every record."""
        dates = sorted(row["date"] for row in self.rows)
        span = f"{dates[0]}..{dates[-1]}" if dates else "-"
        return f"API backup: {len(self.rows)} records in total, dated {span}"


def main(argv: Sequence[str] | None = None) -> None:
    """Print the comparison of the date range given in `argv`."""
    query = parse_query(argv, __doc__)
    website = SavedWebsiteBackup(DIRECTORY_WEBSITE)
    items = website.items_in(query)
    backup = ApiBackup(DIRECTORY_BACKUP / "money.csv")
    rows = backup.rows_in(query)
    comparison = MoneyComparison(items, rows, Masters.load(DIRECTORY_BACKUP), backup.last_date)
    receipts = ReceiptItemComparison(website.receipt_items(items), rows)
    sys.stdout.write("\n".join([backup.summary(), *comparison.lines(), *receipts.lines()]) + "\n")


if __name__ == "__main__":
    main()
