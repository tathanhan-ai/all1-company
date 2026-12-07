"""Launch Chromium for the Playwright end-to-end tests.

Playwright's own browser build needs `playwright install chromium` (a download into
%LOCALAPPDATA%\\ms-playwright). When it is missing, use a Chrome or Edge already installed
on the machine; with neither, skip the test and say how to get a browser.
"""

from __future__ import annotations

from typing import Any

import pytest


def launch_chromium(p: Any, **kwargs: Any) -> Any:
    from playwright.sync_api import Error

    try:
        return p.chromium.launch(**kwargs)
    except Error as exc:
        if "Executable doesn't exist" not in str(exc):
            raise
    for channel in ("chrome", "msedge"):
        try:
            return p.chromium.launch(channel=channel, **kwargs)
        except Error:
            continue
    pytest.skip("No Chromium for Playwright: run `playwright install chromium` or install Chrome/Edge")
