# SPDX-FileCopyrightText: Copyright (c) 2026 Yukihiko Shinoda
# SPDX-License-Identifier: MIT
"""Config module for Zaim API."""

from abc import ABC
from abc import abstractmethod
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


class ConfigSource(ABC):
    """Source of the config, loaded into the same shape as config.yml."""

    def __init__(self, path: Path) -> None:
        self.path = path

    @abstractmethod
    def exists(self) -> bool:
        """Return whether this source holds every value required by the API."""

    @abstractmethod
    def load(self) -> dict[str, Any]:
        """Return the config in the same shape as config.yml."""


class DockerSecrets(ConfigSource):
    """Docker secrets mounted as files under the given directory.

    They exist only when every secret required by the API exists, so that a partially provisioned container doesn't
    silently mix values from two sources.
    """

    def exists(self) -> bool:
        return all((self.path / name).is_file() for _, name in FILE_NAMES_API)

    def load(self) -> dict[str, Any]:
        return {
            "api": {key: self._read(name) for key, name in FILE_NAMES_API},
            "account_id_manually_input": self._read_account_id(FILE_NAME_ACCOUNT_ID_MANUALLY_INPUT),
            "account_id_api_connection": self._read_account_id(FILE_NAME_ACCOUNT_ID_API_CONNECTION),
        }

    def _read(self, name: str) -> str:
        return (self.path / name).read_text(encoding="utf-8").strip()

    def _read_account_id(self, name: str) -> int | None:
        if not (self.path / name).is_file():
            return None
        return int(self._read(name))


class ConfigYml(ConfigSource):
    def exists(self) -> bool:
        return self.path.is_file()

    def load(self) -> dict[str, Any]:
        config: dict[str, Any] = safe_load(self.path.read_text(encoding="utf-8"))
        return config


# Reason: Actually dataclass. pylint: disable-next=too-few-public-methods
class Config:
    """Load the Zaim API config from Docker secrets, falling back to config.yml."""

    def __init__(
        self,
        *,
        path_secrets: Path = PATH_SECRETS,
        path_config_yml: Path = PATH_CONFIG_YML,
    ) -> None:
        config = self._select_source(DockerSecrets(path_secrets), ConfigYml(path_config_yml)).load()
        self.api = config["api"]
        self.account_id_manually_input = config.get("account_id_manually_input")
        self.account_id_api_connection = config.get("account_id_api_connection")

    @staticmethod
    def _select_source(*sources: ConfigSource) -> ConfigSource:
        for source in sources:
            if source.exists():
                return source
        paths = ", ".join(str(source.path) for source in sources)
        msg = f"No config found in: {paths}"
        raise FileNotFoundError(msg)
