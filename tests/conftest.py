"""Shared test isolation (docs/22: keep code, install and company data apart).

The installer sets user-level AI_OFFICE_HOME / AI_OFFICE_ENGINE_ROOT on the machine it runs on.
Tests inherit those from the developer's shell, so a CLI call without --workspace could write into
the real install folder or the real active company. Every test starts instead with a private
AI_OFFICE_HOME and without the engine/root overrides; tests that need them set their own.
"""

from __future__ import annotations

import pytest


@pytest.fixture(autouse=True)
def _isolated_ai_office_env(tmp_path_factory: pytest.TempPathFactory, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("AI_OFFICE_HOME", str(tmp_path_factory.mktemp("ai-office-home")))
    monkeypatch.delenv("AI_OFFICE_ENGINE_ROOT", raising=False)
    monkeypatch.delenv("AI_OFFICE_ROOT", raising=False)
    # A test run started under `ai-office video lan-luot` inherits "lock already held": every test waits for the
    # machine-wide video lock itself, in its private AI_OFFICE_HOME, with the default number of render workers.
    monkeypatch.delenv("AI_OFFICE_DANG_GIU_KHOA_VIDEO", raising=False)
    monkeypatch.delenv("AI_OFFICE_RENDER_WORKERS", raising=False)
    # The web guard in `desktop-watch` probes 127.0.0.1:8080/:3100 and may start the real AI-Office-Startup task:
    # off for every test (also for CLI subprocesses); test_89 turns it on with fakes.
    monkeypatch.setenv("AI_OFFICE_GAC_WEB", "0")
    # The developer's machine may run a real office: a test question reached the owner's live web (all1, 15/12/2026,
    # "Bài 01/12 xử lý thế nào?"). Nothing in a test talks to :8080 / :3100; tests that need a server set their own URL.
    for ten in ("AI_OFFICE_CORE_URL", "AI_OFFICE_PIXEL_URL", "PIXEL_OFFICE_INTERNAL_URL"):
        monkeypatch.setenv(ten, "http://127.0.0.1:59998")
