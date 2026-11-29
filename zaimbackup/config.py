# SPDX-FileCopyrightText: Copyright (c) 2026 Yukihiko Shinoda
# SPDX-License-Identifier: MIT
"""Config module for Zaim API."""

from abc import ABC
from abc import abstractmethod
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from yaml import safe_load

PATH_SECRETS = Path("/run/secrets")
PATH_CONFIG_YML = Path("config.yml")
# Maps each keyword argument of ZaimApi to the Docker secret defined in .devcontainer/compose.yaml.
FILE_NAMES_API = (
    ("consumer_id", "zaim_api_customer_id"),
    ("consumer_secret", "zaim_api_customer_secret"),
    ("access_token", "zaim_api_access_token"),
    ("access_token_secret", "zaim_api_access_token_secret"),
    ("oauth_verifier", "zaim_api_oauth_verifier"),
)
FILE_NAME_ACCOUNT_ID_MANUALLY_INPUT = "zaim_account_move_account_id_manually_input"
FILE_NAME_ACCOUNT_ID_API_CONNECTION = "zaim_account_move_account_id_api_connection"
# Maps each field of WebsiteConfig to the Docker secret defined in .devcontainer/compose.yaml.
FILE_NAMES_WEBSITE = (
    ("user_id", "zaim_website_user_id"),
    ("password", "zaim_website_password"),
    ("totp_secret", "zaim_website_totp_secret"),
)


@dataclass(frozen=True)
class ApiConfig:
    """Keyword arguments of ZaimApi, expanded by `ZaimApi(**asdict(api_config))`."""

    consumer_id: str
    consumer_secret: str
    access_token: str
    access_token_secret: str
    oauth_verifier: str


@dataclass(frozen=True)
class WebsiteConfig:
    """Credentials to log in to the Zaim website, including the TOTP secret of two-factor authentication."""

    user_id: str
    password: str
    totp_secret: str


@dataclass(frozen=True)
class Config:
    """Config for the Zaim API, move.py, and scraping the Zaim website."""

    api: ApiConfig
    account_id_manually_input: int | None = None
    account_id_api_connection: int | None = None
    # Read only from Docker secrets, so that the TOTP secret never sits in a plain file such as config.yml.
    website: WebsiteConfig | None = None

    @classmethod
    def load(cls, *, path_secrets: Path = PATH_SECRETS, path_config_yml: Path = PATH_CONFIG_YML) -> Config:
        """Load the config from Docker secrets, falling back to config.yml."""
        sources: tuple[ConfigSource, ...] = (DockerSecrets(path_secrets), ConfigYml(path_config_yml))
        for source in sources:
            if source.exists():
                return source.load()
        paths = ", ".join(str(source.path) for source in sources)
        msg = f"No config found in: {paths}"
        raise FileNotFoundError(msg)


class ConfigSource(ABC):
    """Source of the config."""

    def __init__(self, path: Path) -> None:
        self.path = path

    @abstractmethod
    def exists(self) -> bool:
        """Return whether this source holds every value required by the API."""

    @abstractmethod
    def load(self) -> Config:
        """Load the config from this source."""


class DockerSecrets(ConfigSource):
    """Docker secrets mounted as files under the given directory.

    They exist only when every secret required by the API exists, so that a partially provisioned container doesn't
    silently mix values from two sources.
    """

    def exists(self) -> bool:
        return all((self.path / name).is_file() for _, name in FILE_NAMES_API)

    def load(self) -> Config:
        return Config(
            api=ApiConfig(**{key: self._read(name) for key, name in FILE_NAMES_API}),
            account_id_manually_input=self._read_account_id(FILE_NAME_ACCOUNT_ID_MANUALLY_INPUT),
            account_id_api_connection=self._read_account_id(FILE_NAME_ACCOUNT_ID_API_CONNECTION),
            website=self._read_website(),
        )

    def _read(self, name: str) -> str:
        return (self.path / name).read_text(encoding="utf-8").strip()

    def _read_account_id(self, name: str) -> int | None:
        if not (self.path / name).is_file():
            return None
        return int(self._read(name))

    def _read_website(self) -> WebsiteConfig | None:
        if not all((self.path / name).is_file() for _, name in FILE_NAMES_WEBSITE):
            return None
        return WebsiteConfig(**{key: self._read(name) for key, name in FILE_NAMES_WEBSITE})


class ConfigYml(ConfigSource):
    def exists(self) -> bool:
        return self.path.is_file()

    def load(self) -> Config:
        config: dict[str, Any] = safe_load(self.path.read_text(encoding="utf-8"))
        return Config(
            api=ApiConfig(**config["api"]),
            account_id_manually_input=config.get("account_id_manually_input"),
            account_id_api_connection=config.get("account_id_api_connection"),
        )
