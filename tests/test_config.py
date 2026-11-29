# SPDX-FileCopyrightText: Copyright (c) 2026 Yukihiko Shinoda
# SPDX-License-Identifier: MIT
"""Tests for zaimbackup.config."""

from typing import TYPE_CHECKING

import pytest

from tests.conftest import ACCOUNT_ID_API_CONNECTION_SECRET
from tests.conftest import ACCOUNT_ID_API_CONNECTION_YML
from tests.conftest import ACCOUNT_ID_MANUALLY_INPUT_SECRET
from tests.conftest import ACCOUNT_ID_MANUALLY_INPUT_YML
from zaimbackup.config import FILE_NAMES_API
from zaimbackup.config import FILE_NAMES_WEBSITE
from zaimbackup.config import ApiConfig
from zaimbackup.config import Config
from zaimbackup.config import WebsiteConfig

if TYPE_CHECKING:
    from pathlib import Path


class TestConfig:
    """Tests for Config.load choosing between Docker secrets and config.yml."""

    def test_load_prefers_secrets(self, path_secrets_all: Path, path_config_yml: Path) -> None:
        config = Config.load(path_secrets=path_secrets_all, path_config_yml=path_config_yml)

        assert config.api == ApiConfig(**{key: f"secret_{key}" for key, _ in FILE_NAMES_API})
        assert config.account_id_manually_input == ACCOUNT_ID_MANUALLY_INPUT_SECRET
        assert config.account_id_api_connection == ACCOUNT_ID_API_CONNECTION_SECRET

    def test_load_secrets_without_account_ids(self, path_secrets_api: Path, tmp_path: Path) -> None:
        config = Config.load(path_secrets=path_secrets_api, path_config_yml=tmp_path / "missing.yml")

        assert config.account_id_manually_input is None
        assert config.account_id_api_connection is None
        assert config.website is None

    def test_load_secrets_with_website(self, path_secrets_website: Path, tmp_path: Path) -> None:
        config = Config.load(path_secrets=path_secrets_website, path_config_yml=tmp_path / "missing.yml")

        assert config.website == WebsiteConfig(**{key: f"secret_{key}" for key, _ in FILE_NAMES_WEBSITE})

    def test_load_falls_back_to_config_yml(self, path_secrets_partial: Path, path_config_yml: Path) -> None:
        config = Config.load(path_secrets=path_secrets_partial, path_config_yml=path_config_yml)

        assert config.api.consumer_id == "yml_consumer_id"
        assert config.account_id_manually_input == ACCOUNT_ID_MANUALLY_INPUT_YML
        assert config.account_id_api_connection == ACCOUNT_ID_API_CONNECTION_YML
        assert config.website is None

    def test_load_raises_when_no_source_exists(self, path_secrets_partial: Path, tmp_path: Path) -> None:
        with pytest.raises(FileNotFoundError, match="No config found in"):
            Config.load(path_secrets=path_secrets_partial, path_config_yml=tmp_path / "missing.yml")
