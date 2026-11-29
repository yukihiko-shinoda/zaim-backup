# SPDX-FileCopyrightText: Copyright (c) 2026 Yukihiko Shinoda
# SPDX-License-Identifier: MIT
"""Find where the website keeps the items of a split receipt, printing only URLs and JSON structures.

Run as `uv run python -m zaimbackup.zaim.website.investigation.probe <start_date> <end_date>` with a short range that
holds a split receipt. It picks the first record with `child_ids`, clicks its row on the money history page, and opens
its edit page to describe its form, while printing every response from zaim.net with digits in the path and the query
values hidden.
"""

from __future__ import annotations

import asyncio
import re
import sys
from pathlib import Path
from typing import TYPE_CHECKING
from typing import Any
from urllib.parse import parse_qs
from urllib.parse import urlparse

from zaimbackup.zaim.website.cli import load_website_config
from zaimbackup.zaim.website.cli import parse_query
from zaimbackup.zaim.website.investigation.skeleton import JsonSkeleton
from zaimbackup.zaim.website.login import ZaimSession
from zaimbackup.zaim.website.money import MoneyDetailsQuery
from zaimbackup.zaim.website.money import ZaimMoneyPage

if TYPE_CHECKING:
    from collections.abc import Sequence

    from playwright.async_api import Response

    from playwrightscraping.async_api import ScrapingBrowser
    from zaimbackup.zaim.website.config import WebsiteConfig

SUFFIXES_STATIC = (".js", ".css", ".png", ".jpg", ".gif", ".svg", ".ico", ".woff", ".woff2")
# Marks the first element whose attribute holds the record ID as a whole number, and names it without its values.
SCRIPT_MARK_ROW = """(id) => {
    const pattern = new RegExp(`(^|\\\\D)${id}(\\\\D|$)`);
    for (const element of document.querySelectorAll("body *")) {
        for (const attribute of element.attributes) {
            if (pattern.test(attribute.value)) {
                element.setAttribute("data-zaimbackup-probe", "1");
                return `${element.tagName.toLowerCase()} [${attribute.name}]`;
            }
        }
    }
    return null;
}"""

# Leading comment lines are dropped, since Playwright invokes the script only when it starts like a function.
SCRIPT_DESCRIBE_RECEIPT = "".join(
    line
    for line in (Path(__file__).parent / "js" / "describe-receipt.js")
    .read_text(encoding="utf-8")
    .splitlines(keepends=True)
    if not line.startswith("//")
)


def describe_url(url: str) -> str:
    """Return the path with digits hidden, and only the keys of the query, prefixed with the host unless zaim.net."""
    parsed = urlparse(url)
    host = "" if parsed.hostname == "zaim.net" else parsed.hostname or ""
    path = host + re.sub(r"\d+", "{n}", parsed.path)
    keys = ",".join(sorted(parse_qs(parsed.query)))
    return f"{path}?{keys}" if keys else path


class ResponseRecorder:
    """Record the responses from zaim.net under the current step, with the structure of JSON bodies."""

    def __init__(self) -> None:
        self.step = "start"
        self.lines: list[str] = []
        self._tasks: list[asyncio.Task[None]] = []

    def on_response(self, response: Response) -> None:
        hostname = urlparse(response.url).hostname or ""
        if not (hostname == "zaim.net" or hostname.endswith(".zaim.net")) or response.url.endswith(SUFFIXES_STATIC):
            return
        self._tasks.append(asyncio.create_task(self._record(self.step, response)))

    async def wait(self) -> None:
        await asyncio.gather(*self._tasks)

    async def _record(self, step: str, response: Response) -> None:
        content_type = response.headers.get("content-type", "").split(";")[0]
        self.lines.append(
            f"[{step}] {response.request.method} {response.status} {describe_url(response.url)} {content_type}",
        )
        if content_type != "application/json":
            return
        skeleton = JsonSkeleton()
        skeleton.add(await response.json())
        self.lines.extend(f"    {line}" for line in skeleton.lines())


class SplitReceiptProbe:
    """Open a split receipt in the ways the website may show its items, recording what the browser fetches."""

    URL_EDIT = "https://zaim.net/money/{id}/edit"

    def __init__(self, config: WebsiteConfig) -> None:
        self.config = config
        self.recorder = ResponseRecorder()

    async def run(self, query: MoneyDetailsQuery) -> list[str]:
        """Return the lines describing what the browser fetched for the first split receipt in `query`."""
        session = ZaimSession(self.config)
        async with session.open() as browser:
            browser.page.on("response", self.recorder.on_response)
            self.recorder.step = "list"
            details = await ZaimMoneyPage(browser).fetch_details(query)
            parent = next((item for item in details["items"] if item["child_ids"]), None)
            if parent is None:
                return ["No record with child_ids in this range."]
            await self._click_row(browser, parent)
            await self._open_edit(browser, parent)
            await self.recorder.wait()
        return [f"parent with {len(parent['child_ids'])} child_ids", *self.recorder.lines]

    async def _click_row(self, browser: ScrapingBrowser, parent: dict[str, Any]) -> None:
        self.recorder.step = "click"
        matched = await browser.page.evaluate(SCRIPT_MARK_ROW, parent["id"])
        self.recorder.lines.append(f"[click] row: {matched}")
        if matched is None:
            return
        await browser.page.locator('[data-zaimbackup-probe="1"]').first.click()
        await self._settle(browser)
        await self._describe(browser, parent)

    async def _open_edit(self, browser: ScrapingBrowser, parent: dict[str, Any]) -> None:
        self.recorder.step = "edit"
        await browser.page.goto(self.URL_EDIT.format(id=parent["id"]))
        await self._settle(browser)
        await self._describe(browser, parent)

    async def _describe(self, browser: ScrapingBrowser, parent: dict[str, Any]) -> None:
        """Record the receipt form's surroundings on the current page, reducing embedded JSON to its structure."""
        step = self.recorder.step
        result = await browser.page.evaluate(SCRIPT_DESCRIBE_RECEIPT, [parent["id"], parent["child_ids"]])
        self.recorder.lines.extend(f"[{step}:page] {line}" for line in result["lines"])
        self.recorder.lines.extend(f"[{step}:script] {line}" for line in result["scripts"])
        for label, value in result["jsons"]:
            skeleton = JsonSkeleton()
            skeleton.add(value)
            self.recorder.lines.append(f"[{step}:json] {label}")
            self.recorder.lines.extend(f"    {line}" for line in skeleton.lines())

    @staticmethod
    async def _settle(browser: ScrapingBrowser) -> None:
        """Wait until the page stops fetching, since what a click or a page fetches is unknown."""
        await browser.page.wait_for_load_state("networkidle")


def main(argv: Sequence[str] | None = None) -> None:
    """Print what the website fetches for the first split receipt in the date range given in `argv`."""
    query = parse_query(argv, __doc__)
    config = load_website_config()
    lines = asyncio.run(SplitReceiptProbe(config).run(query))
    sys.stdout.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
