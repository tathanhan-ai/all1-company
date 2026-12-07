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
