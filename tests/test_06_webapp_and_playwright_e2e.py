"""Test Suite 06: Live FastAPI Web Command Center + Headless Playwright Browser E2E Verification."""

from __future__ import annotations

import shutil
import socket
import threading
import time
from pathlib import Path

import pytest
import uvicorn

pytest.importorskip("playwright")
from browser_launch import launch_chromium
from playwright.sync_api import sync_playwright

from ai_office.webapp.server import create_app

REPO_ROOT = Path(__file__).resolve().parents[1]


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def test_webapp_live_playwright_browser_e2e(tmp_path: Path) -> None:
    # Prepare isolated workspace copy with real fonts & ops files so we don't mutate repo ops/ during test
    ws = tmp_path / "office_ws"
    (ws / "ops").mkdir(parents=True)
    shutil.copy2(REPO_ROOT / "ops" / "DECISIONS.md", ws / "ops" / "DECISIONS.md")
    shutil.copy2(REPO_ROOT / "ops" / "STATE.md", ws / "ops" / "STATE.md")
    shutil.copytree(REPO_ROOT / "departments" / "creative" / "fonts", ws / "departments" / "creative" / "fonts")

    app = create_app(office_root=ws, db_path=ws / ".memory" / "e2e.db", seed_if_empty=True)
    port = _free_port()
    cfg = uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning")
    server = uvicorn.Server(cfg)
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()

    # Wait for server socket readiness
    deadline = time.time() + 10.0
    while time.time() < deadline:
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=0.5):
                break
        except OSError:
            time.sleep(0.1)

    screenshots_dir = REPO_ROOT / "verification" / "screenshots"
    screenshots_dir.mkdir(parents=True, exist_ok=True)

    console_errors: list[str] = []
    page_errors: list[str] = []

    try:
        with sync_playwright() as p:
            browser = launch_chromium(p, headless=True)
            page = browser.new_page(viewport={"width": 1360, "height": 900})
            page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
            page.on("pageerror", lambda exc: page_errors.append(str(exc)))

            page.goto(f"http://127.0.0.1:{port}/", wait_until="networkidle")
            page.evaluate("() => document.fonts.ready")

            # 1. Verify single <h1> & active Neural telemetry
            assert page.locator("h1").count() == 1
            assert "E5-Small INT8 + FTS5" in page.locator("#stat-neural-mode").inner_text()

            # 2. Enqueue a Red-Lane decision (`RED-909`) & click Duyệt in real browser!
            page.fill("#input-dec-id", "RED-909")
            page.fill("#input-dec-proposal", "Xuất bản bài Pillar GEO và lịch 5 kênh Postiz Q4")
            page.click("#btn-submit-decision")
            page.locator("tr[data-decision-id='RED-909']").wait_for(timeout=5000)

            page.fill("#input-ceo-note", "Duyệt cho lên lịch 09:00 sáng")
            page.click("tr[data-decision-id='RED-909'] button[data-action='approve']")
            page.wait_for_function(
                "() => document.querySelector(\"tr[data-decision-id='RED-909']\")?.innerText.includes('DUYỆT')"
            )

            # Verify disk persistence in `ops/DECISIONS.md`!
            disk_decisions = (ws / "ops" / "DECISIONS.md").read_text(encoding="utf-8")
            assert "RED-909" in disk_decisions and "**DUYỆT**" in disk_decisions
            page.screenshot(path=str(screenshots_dir / "e2e_01_red_lane_approved.png"), full_page=True)

            # 3. Switch to Bi-Temporal Memory tab: test unaccented `đ` & historical `as_of` time travel!
            page.click("#tab-btn-memory")
            page.click("#btn-preset-unaccented")
            page.wait_for_function(
                "() => document.getElementById('memory-results-container')?.innerText.includes('Đà Nẵng')"
            )

            page.click("#btn-preset-timetravel")
            page.wait_for_function(
                "() => document.getElementById('memory-results-container')?.innerText.includes('5.900.000đ')"
            )
            page.screenshot(path=str(screenshots_dir / "e2e_02_bitemporal_memory.png"), full_page=True)

            # 4. Switch to Copy QA & Diff-Coaching tab: test QA gate & N>=2 promotion!
            page.click("#tab-btn-qa-coaching")
            page.click("#btn-run-qa")
            page.wait_for_function(
                "() => document.getElementById('qa-results-container')?.innerText.includes('CHẶN LẠI')"
            )
            page.click("#btn-load-clean-copy")
            page.wait_for_function(
                "() => document.getElementById('qa-results-container')?.innerText.includes('100/100')"
            )

            # Submit coaching twice -> 1/2 staged -> 2/2 promoted!
            page.click("#btn-submit-coaching")
            page.wait_for_function(
                "() => document.getElementById('coaching-results-container')?.innerText.includes('LƯU KHO TẠM (1/2)')"
            )
            page.click("#btn-submit-coaching")
            page.wait_for_function(
                "() => document.getElementById('coaching-results-container')?.innerText.includes('ĐÃ THĂNG CẤP LUẬT CỨNG')"
            )
            page.screenshot(path=str(screenshots_dir / "e2e_03_qa_and_coaching.png"), full_page=True)

            browser.close()
    finally:
        server.should_exit = True
        thread.join(timeout=5.0)
        app.state.store.close()

    assert console_errors == [], f"Unexpected browser console errors: {console_errors}"
    assert page_errors == [], f"Unexpected uncaught page errors: {page_errors}"
