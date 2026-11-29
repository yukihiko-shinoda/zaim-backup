# SPDX-FileCopyrightText: Copyright (c) 2026 Yukihiko Shinoda
# SPDX-License-Identifier: MIT
"""Login to the Zaim website, following zaim-verification-balance, which already migrated from the API."""

from __future__ import annotations

from contextlib import asynccontextmanager
from typing import TYPE_CHECKING

import pyotp

from playwrightscraping.async_api import ScrapingBrowser
from playwrightscraping.page import WebPage
from zaimbackup.paths import DIRECTORY_BACKUP

if TYPE_CHECKING:
    from collections.abc import AsyncIterator
    from pathlib import Path

    from zaimbackup.zaim.website.config import WebsiteConfig

# Holds session cookies, so it lives under ~/datasets with the backups, out of the repository and out of Claude Code's
# reach.
PATH_LOGIN_STATE = DIRECTORY_BACKUP / ".auth" / "zaim_state.json"


class ZaimLogin(WebPage):
    """The login page of Zaim."""

    URL_TOP = "https://zaim.net/"
    # Matches common OTP input attributes since the selector was not verified against Zaim's 2FA page DOM.
    SELECTOR_ONE_TIME_CODE = (
        'input[autocomplete="one-time-code"], input[name*="otp" i], input[name*="code" i], input[inputmode="numeric"]'
    )

    async def login(self, config: WebsiteConfig) -> None:
        """Log in to Zaim with the password and the TOTP of two-factor authentication."""
        page = self.browser.page
        self.logger.debug("Login to Zaim.")
        await page.goto(self.URL_TOP)
        await page.locator("a.login").click()
        form = page.locator(".kufu-form-group").first
        await form.locator('[name="email"]').fill(config.user_id)
        await form.locator('[name="password"]').fill(config.password)
        await form.locator('[name="password"]').press("Enter")
        await self.enter_one_time_code(config.totp_secret)
        await page.locator("#list-accounts").wait_for()
        self.logger.debug("Login Success.")

    async def enter_one_time_code(self, totp_secret: str) -> None:
        """Enter the one-time code generated from the TOTP secret on the two-factor authentication page."""
        one_time_code_input = self.browser.page.locator(self.SELECTOR_ONE_TIME_CODE).first
        await one_time_code_input.wait_for()
        # Remove spaces since the secret is often displayed in groups of 4 characters.
        totp = pyotp.TOTP(totp_secret.replace(" ", "").upper())
        await one_time_code_input.fill(totp.now())
        await one_time_code_input.press("Enter")


class ZaimSession:
    """A browser logged in to Zaim, reusing the saved login state while it is valid."""

    URL_HOME = "https://zaim.net/home"
    SELECTOR_LOGOUT = 'a[href="/user_session"][data-method="delete"]'

    def __init__(self, config: WebsiteConfig, path_state: Path = PATH_LOGIN_STATE) -> None:
        self.config = config
        self.path_state = path_state

    @asynccontextmanager
    async def open(self) -> AsyncIterator[ScrapingBrowser]:
        """Yield a browser logged in to Zaim."""
        storage_state = self.path_state if self.path_state.exists() else None
        async with ScrapingBrowser(is_economizing=True, storage_state=storage_state) as browser:
            await self._ensure_logged_in(browser)
            yield browser

    async def _ensure_logged_in(self, browser: ScrapingBrowser) -> None:
        """Log in only when the saved state is missing or expired, to avoid reusing a one-time code."""
        await browser.page.goto(self.URL_HOME)
        if await browser.page.locator(self.SELECTOR_LOGOUT).count() > 0:
            return
        await ZaimLogin(browser).login(self.config)
        self.path_state.parent.mkdir(parents=True, exist_ok=True)
        await browser.storage_state(self.path_state)
