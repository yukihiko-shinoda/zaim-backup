# SPDX-FileCopyrightText: Copyright (c) 2026 Yukihiko Shinoda
# SPDX-License-Identifier: MIT
"""Tests for zaimbackup.zaim.website.investigation.skeleton."""

from zaimbackup.zaim.website.investigation.skeleton import JsonSkeleton


class TestJsonSkeleton:
    """JsonSkeleton describes the structure of a JSON document without its values."""

    def test_lines_merges_array_items(self) -> None:
        """Every item of an array shares one path, whose types are the union over the items."""
        skeleton = JsonSkeleton()
        skeleton.add(
            {
                "items": [
                    {"id": 1, "date": "2026-11-01", "comment": "lunch", "place": None},
                    {"id": 2, "date": "2026-11-02", "comment": "", "child_ids": [3, 4]},
                ],
                "has_next": False,
            },
        )

        assert skeleton.lines() == [
            "$: object",
            "$.items: array (length 2..2)",
            "$.items[]: object",
            "$.items[].id: int",
            "$.items[].date: str(date)",
            "$.items[].comment: str | str(empty)",
            "$.items[].place: null",
            "$.items[].child_ids: array (length 2..2)",
            "$.items[].child_ids[]: int",
            "$.has_next: bool",
        ]

    def test_lines_never_contains_values(self) -> None:
        """The lines name only the types and formats of the values, never the values themselves."""
        skeleton = JsonSkeleton()
        skeleton.add({"amount": 12345, "comment": "secret note", "created": "2026-11-01 12:34:56"})

        output = "\n".join(skeleton.lines())

        assert "12345" not in output
        assert "secret note" not in output
        assert "$.created: str(datetime)" in output
