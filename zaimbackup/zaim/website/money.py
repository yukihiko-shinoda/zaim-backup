# SPDX-FileCopyrightText: Copyright (c) 2026 Yukihiko Shinoda
# SPDX-License-Identifier: MIT
"""The money history page of the Zaim website."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING
from typing import Any
from urllib.parse import parse_qs
from urllib.parse import urlencode
from urllib.parse import urlparse

from playwrightscraping.page import WebPage

if TYPE_CHECKING:
    from datetime import date

    from playwright.async_api import Response


# Not frozen: Playwright's expect_response() sets a private attribute on the instance behind a bound-method predicate.
@dataclass
class MoneyDetailsQuery:
    """A search of the money history for a date range."""

    URL_PAGE = "https://zaim.net/money"
    PATH_DETAILS = "/money/details"

    start_date: date
    end_date: date

    @property
    def params(self) -> dict[str, str]:
        return {"start_date": self.start_date.isoformat(), "end_date": self.end_date.isoformat()}

    @property
    def file_name(self) -> str:
        return f"money_details_{self.start_date}_{self.end_date}.json"

    @property
    def url_page(self) -> str:
        return f"{self.URL_PAGE}?{urlencode(self.params)}"

    def is_details_of(self, response: Response) -> bool:
        """Return whether `response` is the JSON that the page fetched for this search."""
        url = urlparse(response.url)
        if url.path != self.PATH_DETAILS:
            return False
        query = parse_qs(url.query)
        return all(query.get(key) == [value] for key, value in self.params.items())


class ZaimMoneyPage(WebPage):
    """The money history page of Zaim."""

    async def fetch_details(self, query: MoneyDetailsQuery) -> dict[str, Any]:
        """Return the JSON that the page fetches from `/money/details`, unchanged.

        The page renders only the rows in view, so this reads the JSON the page fetches instead of the rows.
        """
        page = self.browser.page
        async with page.expect_response(query.is_details_of) as response_info:
            await page.goto(query.url_page)
        response = await response_info.value
        self.logger.debug("Fetched %s", response.url)
        details: dict[str, Any] = await response.json()
        return details
