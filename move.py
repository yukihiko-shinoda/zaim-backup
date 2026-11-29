# SPDX-FileCopyrightText: Copyright (c) 2026 Yukihiko Shinoda
# SPDX-License-Identifier: MIT
"""Moves money entries from one account to another in Zaim."""

from logging import DEBUG
from logging import WARNING
from logging import basicConfig
from logging import getLogger

from zaimbackup.config import Config
from zaimbackup.move import Move

basicConfig(level=DEBUG)
getLogger().setLevel(WARNING)


def main() -> None:
    Move(Config.load())()


if __name__ == "__main__":
    main()
