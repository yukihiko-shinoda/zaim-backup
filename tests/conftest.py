# SPDX-FileCopyrightText: Copyright (c) 2026 Yukihiko Shinoda
# SPDX-License-Identifier: MIT
"""Shared fixtures and fake data for zaimbackup tests."""

from __future__ import annotations

from typing import TYPE_CHECKING
from unittest.mock import MagicMock

import pytest

from zaimbackup.config import FILE_NAME_ACCOUNT_ID_API_CONNECTION
from zaimbackup.config import FILE_NAME_ACCOUNT_ID_MANUALLY_INPUT
from zaimbackup.config import FILE_NAMES_API
from zaimbackup.config import FILE_NAMES_WEBSITE
from zaimbackup.config import ApiConfig

if TYPE_CHECKING:
    from pathlib import Path

    from zaimbackup.zaim.api.models.account import Account
    from zaimbackup.zaim.api.models.category import Category
    from zaimbackup.zaim.api.models.genre import Genre
    from zaimbackup.zaim.api.models.money import MoneyTypeDef

FAKE_CATEGORY: Category = {
    "id": 1,
    "name": "食費",
    "mode": "payment",
    "sort": 1,
    "parent_category_id": 0,
    "active": 1,
    "modified": "2024-01-01",
}
FAKE_GENRE: Genre = {"id": 10, "category_id": 1, "name": "外食"}
FAKE_ACCOUNT: Account = {
    "id": 100,
    "name": "現金",
    "modified": "2024-01-01",
    "sort": 1,
    "active": 1,
    "local_id": 0,
    "website_id": 0,
    "parent_account_id": 0,
}
FAKE_MONEY: MoneyTypeDef = {
    "id": 1,
    "user_id": 99,
    "date": "2024-01-15",
    "mode": "payment",
    "category_id": 1,
    "genre_id": 10,
    "from_account_id": 100,
    "to_account_id": 0,
    "amount": 500,
    "comment": "",
    "active": 1,
    "created": "2024-01-15 00:00:00",
    "currency_code": "JPY",
    "name": "",
    "receipt_id": 0,
    "place_uid": "",
    "place": "",
    "original_money_ids": "",
}


@pytest.fixture
def mock_zaim_api() -> MagicMock:
    """MagicMock standing in for ZaimApi; returns one row of fake data."""
    mock = MagicMock()
    mock.get_categories.return_value = [FAKE_CATEGORY]
    mock.get_genres.return_value = [FAKE_GENRE]
    mock.get_accounts.return_value = [FAKE_ACCOUNT]
    mock.get_data.return_value = [dict(FAKE_MONEY)]
    return mock


FAKE_CREDENTIAL = "fake"


@pytest.fixture
def fake_config() -> MagicMock:
    """MagicMock standing in for Config; carries the expected .api shape."""
    cfg = MagicMock()
    cfg.api = ApiConfig(
        consumer_id=FAKE_CREDENTIAL,
        consumer_secret=FAKE_CREDENTIAL,
        access_token=FAKE_CREDENTIAL,
        access_token_secret=FAKE_CREDENTIAL,
        oauth_verifier=FAKE_CREDENTIAL,
    )
    cfg.account_id_manually_input = 100
    cfg.account_id_api_connection = 200
    return cfg


ACCOUNT_ID_MANUALLY_INPUT_SECRET = 11
ACCOUNT_ID_API_CONNECTION_SECRET = 12
ACCOUNT_ID_MANUALLY_INPUT_YML = 1
ACCOUNT_ID_API_CONNECTION_YML = 2
CONFIG_YML = f"""\
api:
  consumer_id: yml_consumer_id
  consumer_secret: yml_consumer_secret
  access_token: yml_access_token
  access_token_secret: yml_access_token_secret
  oauth_verifier: yml_oauth_verifier
account_id_manually_input: {ACCOUNT_ID_MANUALLY_INPUT_YML}
account_id_api_connection: {ACCOUNT_ID_API_CONNECTION_YML}
"""


@pytest.fixture(name="path_secrets")
def fixture_path_secrets(tmp_path: Path) -> Path:
    """Empty directory standing in for /run/secrets."""
    path = tmp_path / "secrets"
    path.mkdir()
    return path


@pytest.fixture(name="path_secrets_api")
def fixture_path_secrets_api(path_secrets: Path) -> Path:
    """Secrets directory holding every secret required by the Zaim API, but no account IDs."""
    for key, name in FILE_NAMES_API:
        (path_secrets / name).write_text(f"secret_{key}\n", encoding="utf-8")
    return path_secrets


@pytest.fixture
def path_secrets_all(path_secrets_api: Path) -> Path:
    """Secrets directory holding the Zaim API secrets and both account IDs."""
    (path_secrets_api / FILE_NAME_ACCOUNT_ID_MANUALLY_INPUT).write_text(
        f"{ACCOUNT_ID_MANUALLY_INPUT_SECRET}\n",
        encoding="utf-8",
    )
    (path_secrets_api / FILE_NAME_ACCOUNT_ID_API_CONNECTION).write_text(
        f"{ACCOUNT_ID_API_CONNECTION_SECRET}\n",
        encoding="utf-8",
    )
    return path_secrets_api


@pytest.fixture
def path_secrets_website(path_secrets_api: Path) -> Path:
    """Secrets directory holding the Zaim API secrets and the website credentials."""
    for key, name in FILE_NAMES_WEBSITE:
        (path_secrets_api / name).write_text(f"secret_{key}\n", encoding="utf-8")
    return path_secrets_api


@pytest.fixture
def path_secrets_partial(path_secrets: Path) -> Path:
    """Secrets directory holding only one of the secrets required by the Zaim API."""
    _, name = FILE_NAMES_API[0]
    (path_secrets / name).write_text("secret", encoding="utf-8")
    return path_secrets


@pytest.fixture
def path_config_yml(tmp_path: Path) -> Path:
    path = tmp_path / "config.yml"
    path.write_text(CONFIG_YML, encoding="utf-8")
    return path
