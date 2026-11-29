# SPDX-FileCopyrightText: Copyright (c) 2026 Yukihiko Shinoda
# SPDX-License-Identifier: MIT
"""Credentials to log in to the Zaim website, independent of the API's config so that it outlives the API."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

PATH_SECRETS = Path("/run/secrets")
# Maps each field of WebsiteConfig to the Docker secret defined in .devcontainer/compose.yaml.
FILE_NAMES_WEBSITE = (
    ("user_id", "zaim_website_user_id"),
    ("password", "zaim_website_password"),
    ("totp_secret", "zaim_website_totp_secret"),
)


@dataclass(frozen=True)
class WebsiteConfig:
    """Credentials to log in to the Zaim website, including the TOTP secret of two-factor authentication."""

    user_id: str
    password: str
    totp_secret: str

    @classmethod
    def load(cls, path_secrets: Path = PATH_SECRETS) -> WebsiteConfig | None:
        """Return the credentials from Docker secrets, or None unless all three secrets exist.

        They are read only from Docker secrets, so that the TOTP secret never sits in a plain file such as config.yml.
        """
        paths = {key: path_secrets / name for key, name in FILE_NAMES_WEBSITE}
        if not all(path.is_file() for path in paths.values()):
            return None
        return cls(**{key: path.read_text(encoding="utf-8").strip() for key, path in paths.items()})
