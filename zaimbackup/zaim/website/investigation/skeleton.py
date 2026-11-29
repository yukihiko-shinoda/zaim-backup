# SPDX-FileCopyrightText: Copyright (c) 2026 Yukihiko Shinoda
# SPDX-License-Identifier: MIT
"""The structure of a JSON document without its values."""

from __future__ import annotations

import re
from collections import defaultdict

NAMES_SCALAR: dict[type, str] = {type(None): "null", bool: "bool", int: "int", float: "float"}
# Checked in order, so the first matching format names the string.
FORMATS_STRING = (
    ("date", re.compile(r"\d{4}-\d{2}-\d{2}")),
    ("datetime", re.compile(r"\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}.*")),
    ("digits", re.compile(r"\d+")),
)


class JsonSkeleton:
    """Collect the paths and value types of a JSON document, so that its structure can be shared without its values.

    Every item of an array shares the path `<array>[]`, so the types at a path are the union over all items, which
    shows optional and nullable keys. Object keys are printed as they are, so review the output before sharing it in
    case the document uses data such as names as keys.
    """

    def __init__(self) -> None:
        self.types: dict[str, set[str]] = defaultdict(set)
        self.lengths: dict[str, list[int]] = defaultdict(list)

    def add(self, value: object, path: str = "$") -> None:
        """Add the types of `value` and everything inside it, under `path`."""
        if isinstance(value, dict):
            self.types[path].add("object")
            for key, child in value.items():
                self.add(child, f"{path}.{key}")
        elif isinstance(value, list):
            self.types[path].add("array")
            self.lengths[path].append(len(value))
            for child in value:
                self.add(child, f"{path}[]")
        else:
            self.types[path].add(self._name_scalar(value))

    def lines(self) -> list[str]:
        """Return one line per path, with the length range of arrays."""
        return [
            f"{path}: {' | '.join(sorted(types))}{self._describe_lengths(path)}" for path, types in self.types.items()
        ]

    @staticmethod
    def _name_scalar(value: object) -> str:
        if not isinstance(value, str):
            return NAMES_SCALAR.get(type(value), type(value).__name__)
        if not value:
            return "str(empty)"
        for name, pattern in FORMATS_STRING:
            if pattern.fullmatch(value):
                return f"str({name})"
        return "str"

    def _describe_lengths(self, path: str) -> str:
        if path not in self.lengths:
            return ""
        lengths = self.lengths[path]
        return f" (length {min(lengths)}..{max(lengths)})"
