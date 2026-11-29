# SPDX-FileCopyrightText: Copyright (c) 2026 Yukihiko Shinoda
# SPDX-License-Identifier: MIT
"""The directories that hold the backups."""

from pathlib import Path

# Kept outside the repository so that confidential data never shows up in Git or in the working tree,
# and so that the deny rule on ~/datasets in Claude Code's managed settings covers it:
# - Claude Codeに見せない技術: AIに入力できないデータを分析する
#   https://zenn.dev/green_tea/articles/a994964786cb4f
DIRECTORY_BACKUP = Path.home() / "datasets" / "zaim-backup"
DIRECTORY_WEBSITE = DIRECTORY_BACKUP / "website"
