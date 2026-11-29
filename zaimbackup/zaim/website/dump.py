# SPDX-FileCopyrightText: Copyright (c) 2026 Yukihiko Shinoda
# SPDX-License-Identifier: MIT
"""Save the raw `/money/details` JSON of a date range and print its structure without its values.

Run as `uv run python -m zaimbackup.zaim.website.dump <start_date> <end_date>`, with ISO dates. The structure is for
designing the website model: it can be shared without leaking amounts or comments, unlike the saved JSON.
"""

from __future__ import annotations

import asyncio
import json
import sys
from typing import TYPE_CHECKING
from typing import Any

from zaimbackup.backup import DIRECTORY_BACKUP
from zaimbackup.zaim.website.cli import load_website_config
from zaimbackup.zaim.website.cli import parse_query
from zaimbackup.zaim.website.login import ZaimSession
from zaimbackup.zaim.website.money import MoneyDetailsQuery
from zaimbackup.zaim.website.money import ZaimMoneyPage
from zaimbackup.zaim.website.skeleton import JsonSkeleton

if TYPE_CHECKING:
    from collections.abc import Sequence
    from pathlib import Path

    from zaimbackup.config import WebsiteConfig

DIRECTORY_WEBSITE = DIRECTORY_BACKUP / "website"


class MoneyDetailsDump:
    """Fetch the raw `/money/details` JSON and save it under `directory`."""

    def __init__(self, config: WebsiteConfig, directory: Path = DIRECTORY_WEBSITE) -> None:
        self.config = config
        self.directory = directory

    def run(self, query: MoneyDetailsQuery) -> dict[str, Any]:
        details = asyncio.run(self._fetch(query))
        self.save(query, details)
        return details

    def save(self, query: MoneyDetailsQuery, details: dict[str, Any]) -> Path:
        self.directory.mkdir(parents=True, exist_ok=True)
        path = self.directory / query.file_name
        path.write_text(json.dumps(details, ensure_ascii=False, indent=2), encoding="utf-8")
        return path

    async def _fetch(self, query: MoneyDetailsQuery) -> dict[str, Any]:
        async with ZaimSession(self.config).open() as browser:
            return await ZaimMoneyPage(browser).fetch_details(query)


def main(argv: Sequence[str] | None = None) -> None:
    """Save the raw JSON of the date range given in `argv` and print its structure."""
    query = parse_query(argv, __doc__)
    config = load_website_config()
    details = MoneyDetailsDump(config).run(query)
    skeleton = JsonSkeleton()
    skeleton.add(details)
    sys.stdout.write("\n".join(skeleton.lines()) + "\n")


if __name__ == "__main__":
    main()
