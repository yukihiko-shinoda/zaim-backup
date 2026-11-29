# SPDX-FileCopyrightText: Copyright (c) 2026 Yukihiko Shinoda
# SPDX-License-Identifier: MIT
"""The money records in the `/money/details` JSON of the Zaim website."""

from typing import TypedDict


class Item(TypedDict):
    """A money record in the `/money/details` JSON, without the keys for display such as colors and CSS classes."""

    id: int
    mode: str
    # The genre name, matched against the API's genre master.
    label: str
    amount: int
    category_name: str
    calc_flag: int
    calc_desc: str
    child_ids: list[int]
    parsed_date: str
    from_account_name: str | None
    to_account_name: str | None
    place: str
    name: str
    comment: str
