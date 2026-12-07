# SPDX-FileCopyrightText: Copyright (c) 2026 Yukihiko Shinoda
# SPDX-License-Identifier: MIT
"""Back up every money record from the Zaim website, which replaces the discontinued Zaim API.

Run as `uv run python -m zaimbackup.zaim.website.backup <start_year>`. The raw JSON is the backup itself, since it
keeps every key, including the IDs that the Zaim CSV leaves out. The Zaim CSV is derived from it, so that the records
can return to Zaim or be converted, and any other format can be derived from the raw JSON later:
- `website/years/<year>.json`: the `/money/details` JSON of each year
- `website/receipts/<id>.json`: the receipt with its items, and the genre master, of each split receipt
- `website/money.csv`: every record in the Zaim CSV, one row per item for split receipts
"""

from __future__ import annotations

import argparse
import asyncio
import json
import logging
from datetime import date
from datetime import datetime
from typing import TYPE_CHECKING
from typing import Any

from zaimbackup.paths import DIRECTORY_WEBSITE
from zaimbackup.zaim import JST
from zaimbackup.zaim.website.cli import load_website_config
from zaimbackup.zaim.website.login import ZaimSession
from zaimbackup.zaim.website.money import MoneyDetailsQuery
from zaimbackup.zaim.website.money import ZaimMoneyPage
from zaimbackup.zaim.website.receipt import Receipt
from zaimbackup.zaim.website.receipt import ZaimReceiptPage
from zaimbackup.zaim.website.zaim_csv import ZaimCsvRows
from zaimbackup.zaim.website.zaim_csv import write_zaim_csv

if TYPE_CHECKING:
    from collections.abc import Sequence
    from pathlib import Path

    from playwrightscraping.async_api import ScrapingBrowser

    from zaimbackup.zaim.website.config import WebsiteConfig
    from zaimbackup.zaim.website.models import Item


class WebsiteBackup:
    """Save the raw JSON of every year and every split receipt under `directory`, then derive the Zaim CSV."""

    def __init__(self, config: WebsiteConfig, directory: Path = DIRECTORY_WEBSITE, today: date | None = None) -> None:
        self.config = config
        self.directory_years = directory / "years"
        self.directory_receipts = directory / "receipts"
        self.path_csv = directory / "money.csv"
        self.today = datetime.now(tz=JST).date() if today is None else today
        self.logger = logging.getLogger(__name__)

    def run(self, start_year: int) -> Path:
        asyncio.run(self._fetch(start_year))
        return self.write_csv()

    def write_csv(self) -> Path:
        """Derive the Zaim CSV from the saved raw JSON alone, without the website."""
        items = [item for path in sorted(self.directory_years.glob("*.json")) for item in self._load(path)["items"]]
        receipts = {item["id"]: self._load_receipt(item) for item in items if item["child_ids"]}
        write_zaim_csv(self.path_csv, ZaimCsvRows(receipts).rows(items))
        self.logger.info("Wrote %d records to %s", len(items), self.path_csv)
        return self.path_csv

    async def _fetch(self, start_year: int) -> None:
        async with ZaimSession(self.config).open() as browser:
            for year in range(start_year, self.today.year + 1):
                query = MoneyDetailsQuery(date(year, 1, 1), min(date(year, 12, 31), self.today))
                details = await ZaimMoneyPage(browser).fetch_details(query)
                self._save(self.directory_years / f"{year}.json", details)
                self.logger.info("%d: %d records", year, len(details["items"]))
                await self._fetch_receipts(browser, details["items"])

    async def _fetch_receipts(self, browser: ScrapingBrowser, items: list[Item]) -> None:
        """Fetch the split receipts not saved yet, since a receipt rarely changes once its day has passed.

        A receipt edited after being saved fails the validation in `write_csv`, which names it, so deleting its file
        lets the next run fetch it again.
        """
        page = ZaimReceiptPage(browser)
        for item in items:
            path = self.directory_receipts / f"{item['id']}.json"
            if item["child_ids"] and not path.exists():
                self._save(path, (await page.fetch(item)).to_json())

    def _load_receipt(self, item: Item) -> Receipt:
        saved = self._load(self.directory_receipts / f"{item['id']}.json")
        return Receipt(item, saved["receipt"], saved["genres"])

    @staticmethod
    def _save(path: Path, value: object) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")

    @staticmethod
    def _load(path: Path) -> dict[str, Any]:
        loaded: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
        return loaded


def main(argv: Sequence[str] | None = None) -> None:
    """Back up every year from the year given in `argv` to this year."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("start_year", type=int, help="the year of the oldest record")
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    WebsiteBackup(load_website_config()).run(args.start_year)


if __name__ == "__main__":
    main()
