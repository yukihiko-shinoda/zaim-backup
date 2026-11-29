# SPDX-FileCopyrightText: Copyright (c) 2026 Yukihiko Shinoda
# SPDX-License-Identifier: MIT
"""Command line parts shared by the scripts that scrape a date range of the website."""

from __future__ import annotations

import argparse
from datetime import date
from typing import TYPE_CHECKING

from zaimbackup.config import Config
from zaimbackup.zaim.website.money import MoneyDetailsQuery

if TYPE_CHECKING:
    from collections.abc import Sequence

    from zaimbackup.config import WebsiteConfig


def parse_query(argv: Sequence[str] | None, description: str | None) -> MoneyDetailsQuery:
    """Return the date range given as `<start_date> <end_date>` in ISO format."""
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument("start_date", type=date.fromisoformat)
    parser.add_argument("end_date", type=date.fromisoformat)
    args = parser.parse_args(argv)
    return MoneyDetailsQuery(args.start_date, args.end_date)


def load_website_config() -> WebsiteConfig:
    """Return the website credentials, exiting with a hint when the Docker secrets are missing."""
    config = Config.load().website
    if config is None:
        msg = "The website credentials are missing: set the zaim_website_* Docker secrets."
        raise SystemExit(msg)
    return config
