# SPDX-FileCopyrightText: Copyright (c) 2026 Yukihiko Shinoda
# SPDX-License-Identifier: MIT
"""The CSV format of Zaim, shared by its download and its upload.

Writing this format lets the backup return to Zaim or be converted with zaim-csv-converter. The values follow the
download of a free account where it shows them: `-` for a column that does not apply to the mode. For the columns that
a free account hides, they follow the upload format of zaim-csv-converter: 0 for the amounts of the other modes, and
empty otherwise:
- zaim-csv-converter/zaimcsvconverter/inputtooutput/exporters/zaim/zaim_row.py
  https://github.com/yukihiko-shinoda/zaim-csv-converter/blob/584f79053ab92fd59ca603e6994d5070288f034f/zaimcsvconverter/inputtooutput/exporters/zaim/zaim_row.py
"""

from __future__ import annotations

import csv
from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Iterable
    from pathlib import Path

    from zaimbackup.zaim.website.models import Item
    from zaimbackup.zaim.website.receipt import Receipt

HEADER = (
    "日付",
    "方法",
    "カテゴリ",
    "カテゴリの内訳",
    "支払元",
    "入金先",
    "品目",
    "メモ",
    "お店",
    "通貨",
    "収入",
    "支出",
    "振替",
    "残高調整",
    "通貨変換前の金額",
    "集計の設定",
)
NOT_APPLICABLE = "-"
# The columns of 収入, 支出, 振替, and 残高調整, in this order.
MODES_AMOUNT = ("income", "payment", "transfer", "balance")
# Only payments and incomes have a category, and only payments have a genre.
MODES_CATEGORY = ("income", "payment")

Row = list[str | int]


@dataclass(frozen=True)
class Line:
    """The columns that differ between the items of a split receipt, which share the rest with the parent record."""

    category: str
    genre: str
    name: str
    comment: str
    amount: int


class ZaimCsvRows:
    """Convert money records to rows of the Zaim CSV, one row per item for split receipts."""

    def __init__(self, receipts: dict[int, Receipt]) -> None:
        self.receipts = receipts

    def rows(self, items: Iterable[Item]) -> list[Row]:
        rows: list[Row] = []
        for item in sorted(items, key=lambda item: (item["parsed_date"], item["id"])):
            rows.extend(self._row(item, line) for line in self._lines_of(item))
        return rows

    def _lines_of(self, item: Item) -> list[Line]:
        if not item["child_ids"]:
            return [Line(item["category_name"], item["label"], item["name"], item["comment"], item["amount"])]
        receipt = self.receipts[item["id"]]
        return [
            Line(*receipt.name_genre(child["genre_id"]), child["name"], child["comment"], child["amount"])
            for child in receipt.items
        ]

    @staticmethod
    def _row(item: Item, line: Line) -> Row:
        mode = item["mode"]
        amounts: Row = [0, 0, 0, ""]
        amounts[MODES_AMOUNT.index(mode)] = line.amount
        return [
            item["parsed_date"],
            mode,
            line.category if mode in MODES_CATEGORY else NOT_APPLICABLE,
            line.genre if mode == "payment" else NOT_APPLICABLE,
            item["from_account_name"] or NOT_APPLICABLE,
            item["to_account_name"] or NOT_APPLICABLE,
            line.name,
            line.comment,
            item["place"] or NOT_APPLICABLE,
            "",
            *amounts,
            "",
            item["calc_desc"],
        ]


def write_zaim_csv(path: Path, rows: Iterable[Row]) -> None:
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(HEADER)
        writer.writerows(rows)
