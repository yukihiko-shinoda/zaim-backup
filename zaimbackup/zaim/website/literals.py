# SPDX-FileCopyrightText: Copyright (c) 2026 Yukihiko Shinoda
# SPDX-License-Identifier: MIT
"""The JSON literals written in the inline scripts of an HTML page."""

from __future__ import annotations

import contextlib
import json
import re
from typing import TYPE_CHECKING
from typing import Any

if TYPE_CHECKING:
    from collections.abc import Iterator

PATTERN_SCRIPT_INLINE = re.compile(r"<script(?![^>]*\bsrc=)[^>]*>(.*?)</script>", re.DOTALL | re.IGNORECASE)
QUOTES = "\"'`"
PATTERN_OPENER = re.compile(r"[\[{]")


class JsonLiterals:
    """The JSON literals in the inline scripts of an HTML page, such as `var receipt = {...}`.

    Only the outermost literals are parsed, so a literal inside one that is not JSON, such as an object holding a
    function, is skipped with it.
    """

    def __init__(self, html: str) -> None:
        self.values: list[Any] = [
            value for script in PATTERN_SCRIPT_INLINE.findall(html) for value in self._parse(script)
        ]

    def find(self, *keys: str) -> dict[str, Any]:
        """Return the first object that has every key in `keys`."""
        for value in self.values:
            if isinstance(value, dict) and all(key in value for key in keys):
                return value
        msg = f"No JSON literal with the keys: {', '.join(keys)}"
        raise LookupError(msg)

    @classmethod
    def _parse(cls, script: str) -> Iterator[Any]:
        blanked = cls._blank_strings(script)
        opener = PATTERN_OPENER.search(blanked)
        while opener is not None:
            end = cls._closing(blanked, opener.start())
            if end == -1:
                return
            with contextlib.suppress(json.JSONDecodeError):
                yield json.loads(script[opener.start() : end + 1])
            opener = PATTERN_OPENER.search(blanked, end + 1)

    @staticmethod
    def _blank_strings(script: str) -> str:
        """Return `script` with the inside of every string replaced by spaces, so that its brackets are not counted."""
        characters = list(script)
        quote: str | None = None
        escaped = False
        for index, character in enumerate(script):
            if quote is None:
                quote = character if character in QUOTES else None
                continue
            if not escaped and character == quote:
                quote = None
                continue
            escaped = not escaped and character == "\\"
            characters[index] = " "
        return "".join(characters)

    @staticmethod
    def _closing(blanked: str, start: int) -> int:
        """Return the index closing the bracket at `start`, or -1 when it is never closed."""
        depth = 0
        for index in range(start, len(blanked)):
            if blanked[index] in "[{":
                depth += 1
            elif blanked[index] in "]}":
                depth -= 1
                if depth == 0:
                    return index
        return -1
