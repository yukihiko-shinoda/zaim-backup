# SPDX-FileCopyrightText: Copyright (c) 2026 Yukihiko Shinoda
# SPDX-License-Identifier: MIT
"""Tests for zaimbackup.zaim.website.money."""

from datetime import date

from zaimbackup.zaim.website.money import MoneyDetailsQuery


class TestMoneyDetailsQuery:
    def test_url_page(self) -> None:
        query = MoneyDetailsQuery(date(2026, 11, 1), date(2026, 11, 30))

        assert query.url_page == "https://zaim.net/money?start_date=2026-11-01&end_date=2026-11-30"
