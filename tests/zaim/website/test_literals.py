# SPDX-FileCopyrightText: Copyright (c) 2026 Yukihiko Shinoda
# SPDX-License-Identifier: MIT
"""Tests for zaimbackup.zaim.website.literals."""

import pytest

from tests.zaim.website.conftest import GENRES
from tests.zaim.website.conftest import HTML_EDIT
from tests.zaim.website.conftest import RECEIPT
from zaimbackup.zaim.website.literals import JsonLiterals


class TestJsonLiterals:
    """JsonLiterals parses the JSON literals of inline scripts."""

    def test_find(self) -> None:
        """The literals are found by their keys, past code whose strings hold brackets."""
        literals = JsonLiterals(HTML_EDIT)

        assert literals.find("items", "from_account_id") == RECEIPT
        assert literals.find("genres", "categoryMap") == GENRES

    def test_find_raises_without_match(self) -> None:
        """A missing literal raises LookupError naming the keys."""
        with pytest.raises(LookupError, match="No JSON literal with the keys: missing"):
            JsonLiterals(HTML_EDIT).find("missing")

    def test_ignores_scripts_with_src(self) -> None:
        """An external script holds no literal, even when it has inline text."""
        assert JsonLiterals('<script src="a.js">var a = {"b": 1};</script>').values == []
