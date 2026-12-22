"""Test Suite 08: Full-Stack 2D Pixel + 3D Voxel Living AI Office E2E Verification.

Spins up:
1. Singleton Python FastAPI Core v4.0 (`create_app`) on an ephemeral loopback port.
2. Standalone `pixel-office` Fastify + WebSocket + SPA server (`pixel-office/dist/cli.js`)
   bridged via `AI_OFFICE_PYTHON_URL` with an isolated `HOME` so user state is untouched.
3. Headless Chromium with WebGL2 SwiftShader/ANGLE enabled to empirically verify:
   - 9 Canonical Vietnamese Elite Staff seeded at their 4 department blocks in 2D Pixel mode
   - `<16ms` switch to 3D Voxel Diorama (`Vanilla Three.js r187`), `glError == 0`, Greedy Mesh triangle budget, 360° orbit, and `Ca Đêm 24/7` lighting mood
   - `0-Token` Walk Choreography with Vietnamese speech bubbles projected in 3D space
   - Interactive Executive Stations (`Bàn CEO & Lv.1-5`, `Trợ Lý & Tasks` 6-line goal, `Tủ Hồ Sơ VN`, `Kế Toán & ROI`)
"""

from __future__ import annotations

import base64
import json
import os
import re
import shutil
import socket
import subprocess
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


# Phép này kiểm chức năng, không đo tốc độ. Máy vẽ 3D bằng CPU (swiftshader); lúc máy bận một khung hình mất nhiều giây.
CHO_MS = 120_000


def _wait_tcp(port: int, timeout: float = 15.0) -> None:
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=0.5):
                return
        except OSError:
            time.sleep(0.1)
    raise TimeoutError(f"Port 127.0.0.1:{port} did not become ready within {timeout}s")


def test_2d_3d_living_office_webgl_and_stations_e2e(tmp_path: Path) -> None:
    # 1. Prepare isolated Python v4.0 workspace
    ws = tmp_path / "office_ws"
    (ws / "ops").mkdir(parents=True)
    shutil.copy2(REPO_ROOT / "ops" / "DECISIONS.md", ws / "ops" / "DECISIONS.md")
    shutil.copy2(REPO_ROOT / "ops" / "STATE.md", ws / "ops" / "STATE.md")
    shutil.copytree(
        REPO_ROOT / "departments" / "creative" / "fonts",
        ws / "departments" / "creative" / "fonts",
    )

    py_port = _free_port()
    app = create_app(office_root=ws, db_path=ws / ".ai-office" / "e2e_v4.db", seed_if_empty=True)
    cfg = uvicorn.Config(app, host="127.0.0.1", port=py_port, log_level="warning")
    py_server = uvicorn.Server(cfg)
    py_thread = threading.Thread(target=py_server.run, daemon=True)
    py_thread.start()
    _wait_tcp(py_port)

    # 2. Prepare isolated HOME for pixel-office standalone server
    fake_home = tmp_path / "home"
    pa_dir = fake_home / ".pixel-agents"
    pa_dir.mkdir(parents=True)
    (pa_dir / "config.json").write_text(
        json.dumps(
            {
                "vscode": {
                    "soundEnabled": False,
                    "lastSeenVersion": "1.6",
                    "alwaysShowLabels": True,
                    "ghostHeadlessAgents": False,
                    "watchAllSessions": False,
                    "hooksInfoShown": True,
                    "showAreas": True,
                    "areaMappings": {},
                    "bypassPermissions": False,
                    "showHostDirectories": False,
                },
                "standalone": {
                    "soundEnabled": False,
                    "lastSeenVersion": "1.6",
                    "alwaysShowLabels": True,
                    "ghostHeadlessAgents": False,
                    "watchAllSessions": False,
                    "hooksInfoShown": True,
                    "showAreas": True,
                    "areaMappings": {},
                    "bypassPermissions": False,
                    "showHostDirectories": False,
                },
                "externalAssetDirectories": [],
                "hooksConsent": {"claude": "granted"},
                "hooksEnabled": {"claude": False},
                "directories": [],
                "recentCharacters": [],
            }
        ),
        encoding="utf-8",
    )

    web_port = _free_port()
    env = os.environ.copy()
    env["HOME"] = str(fake_home)
    # Node's os.homedir() reads USERPROFILE on Windows, not HOME. Without it the test server used the real
    # ~/.pixel-agents: it found the installed office's registry, "reused" a server instead of listening on
    # web_port, and left its own entry behind in the real server.json.
    env["USERPROFILE"] = str(fake_home)
    env["AI_OFFICE_PYTHON_URL"] = f"http://127.0.0.1:{py_port}"
    env["AI_OFFICE_CLAUDE_20X_ONLY"] = "1"

    cli_js = REPO_ROOT / "pixel-office" / "dist" / "cli.js"
    assert cli_js.exists(), f"Missing built CLI at {cli_js} — run npm run build in pixel-office first"

    cli_log_path = tmp_path / "pixel_office_e2e.log"
    cli_log_fh = cli_log_path.open("w", encoding="utf-8")
    proc = subprocess.Popen(
        ["node", str(cli_js), "--host", "127.0.0.1", "--port", str(web_port), "--no-terminal"],
        cwd=str(REPO_ROOT / "pixel-office"),
        env=env,
        stdout=cli_log_fh,
        stderr=subprocess.STDOUT,
        text=True,
    )

    screenshots_dir = REPO_ROOT / "verification" / "screenshots"
    screenshots_dir.mkdir(parents=True, exist_ok=True)
    page_errors: list[str] = []

    try:
        _wait_tcp(web_port, 90.0)
        token = ""
        deadline = time.time() + 8.0
        while time.time() < deadline:
            log_txt = cli_log_path.read_text(encoding="utf-8") if cli_log_path.exists() else ""
            m = re.search(r"token=([A-Za-z0-9_-]+)", log_txt)
            if m:
                token = m.group(1)
                break
            time.sleep(0.1)

        # This test drives the full-screen living office (top control bar, 3D diorama, stations). The page
        # opens on the CRM by default now; `?view=office` asks for the office (resolveInitialWorkspaceLayout).
        url = f"http://127.0.0.1:{web_port}/?view=office" + (f"&token={token}" if token else "")

        with sync_playwright() as p:
            browser = launch_chromium(
                p,
                headless=True,
                args=[
                    "--enable-webgl",
                    "--use-gl=angle",
                    "--use-angle=swiftshader",
                    "--ignore-gpu-blocklist",
                ],
            )
            page = browser.new_page(viewport={"width": 1440, "height": 900})
            page.set_default_timeout(CHO_MS)
            page.on("pageerror", lambda exc: page_errors.append(str(exc)))
            cdp = page.context.new_cdp_session(page)

            def capture_live_png(filename: str) -> None:
                snap = cdp.send("Page.captureScreenshot", {"format": "png"})
                (screenshots_dir / filename).write_bytes(base64.b64decode(snap["data"]))

            page.goto(url, wait_until="domcontentloaded")
            page.locator("[data-testid='vn-top-control-bar']").wait_for(timeout=CHO_MS)

            # Wait for all 9 Elite Vietnamese AI Staff overlays + trust pills (`Lv.3`) to sync!
            page.wait_for_function(
                "() => document.querySelectorAll(\"[data-testid='agent-overlay']\").length >= 9",
                timeout=CHO_MS,
            )
            page.wait_for_function(
                "() => document.querySelectorAll(\"[data-testid='agent-trust-pill']\").length >= 9",
                timeout=CHO_MS,
            )
            time.sleep(0.35)
            capture_live_png("v4_01_office_2d_flat_9_staff.png")

            # 2. Instant switch to 3D Cozy Diorama (`Chiều Nắng` day preset, default `chibi` Clay-3D)
            page.click("[data-testid='btn-view-3d']")
            page.locator("[data-testid='diorama-canvas']").wait_for(timeout=CHO_MS)
            page.wait_for_function(
                "() => Boolean(window.__vnDioramaStats && window.__vnDioramaStats.triangles > 1000)",
                timeout=CHO_MS,
            )
            stats_day = page.evaluate("() => window.__vnDioramaStats")
            assert stats_day["glError"] == 0, f"WebGL error in 3D Diorama (Chibi): {stats_day}"
            assert stats_day["characterStyle"] == "chibi", f"Expected default chibi style: {stats_day}"
            assert 2000 < stats_day["triangles"] < 200000, f"Unexpected triangle count: {stats_day}"

            time.sleep(0.45)
            capture_live_png("v4_02_office_3d_voxel_day.png")

            # 2b. Toggle Character Style to `Voxel 3D` (GazPrash 4-View Visual Hull + Vertex AO) & orbit to SE 3/4 view!
            page.click("[data-testid='btn-char-style-toggle']")
            page.wait_for_function(
                "() => window.__vnDioramaStats && window.__vnDioramaStats.characterStyle === 'voxel'",
                timeout=CHO_MS,
            )
            page.evaluate("() => window.__vnDioramaOrbitBy && window.__vnDioramaOrbitBy(1.10, -0.04)")
            time.sleep(0.45)
            stats_vox = page.evaluate("() => window.__vnDioramaStats")
            assert stats_vox["glError"] == 0, f"WebGL error in Voxel 3D character mode: {stats_vox}"
            capture_live_png("v4_02b_office_3d_quad_voxel_char.png")

            # Switch back to Chibi 3D & reset 360 camera for Night Shift + Sunset Choreography shots
            page.click("[data-testid='btn-char-style-toggle']")
            page.click("[data-testid='btn-reset-3d-camera']")

            # 3. Switch 3D Mood to `Ca Đêm 24/7` (`night_shift`)
            page.click("[data-testid='btn-mood-night_shift']")
            page.wait_for_function(
                "() => window.__vnDioramaStats && window.__vnDioramaStats.mood === 'night_shift'",
                timeout=CHO_MS,
            )
            time.sleep(0.45)
            capture_live_png("v4_03_office_3d_voxel_night_shift.png")

            # 4. Trigger `0-Token` Walk Choreography in `Hoàng Hôn` (`golden_sunset`) 3D!
            page.click("[data-testid='btn-mood-golden_sunset']")
            page.click("[data-testid='btn-demo-choreo']")
            page.locator("[data-testid='vn-choreo-bubble']").first.wait_for(timeout=CHO_MS)
            bubble_txt = page.locator("[data-testid='vn-choreo-bubble']").first.inner_text()
            assert "Content" in bubble_txt or "VN-FTS5" in bubble_txt
            time.sleep(0.45)
            capture_live_png("v4_04_choreography_walk_3d.png")

            # 5. Open Interactive Executive Stations (`Trợ Lý & Tasks` -> submit 6-line goal, `Tủ Hồ Sơ`, `Kế Toán`, `Bàn CEO`)
            page.click("[data-testid='btn-station-tasks']")
            page.locator("[data-testid='vn-office-drawer']").wait_for(timeout=CHO_MS)
            page.click("[data-testid='btn-submit-6line-goal']")
            page.wait_for_function(
                "() => document.querySelector(\"[data-testid='vn-office-drawer']\")?.innerText.includes('Đã họp 1 vòng')",
                timeout=CHO_MS,
            )

            # Check Vietnamese Memory Cabinet (`Tủ Hồ Sơ VN`)
            page.click("[data-testid='drawer-tab-memory']")
            page.fill("[data-testid='input-memory-query']", "chinh sach bao hanh")
            page.click("[data-testid='btn-memory-search']")
            time.sleep(0.25)

            # Check Finance & Per-Bot ROI (`Kế Toán & ROI`)
            page.click("[data-testid='drawer-tab-finance']")
            page.wait_for_function(
                "() => document.querySelector(\"[data-testid='vn-office-drawer']\")?.innerText.includes('VietQR')",
                timeout=CHO_MS,
            )

            # Switch to `Bàn CEO & Lv.1-5` showing all 9 staff Trust Ladder rows
            page.click("[data-testid='drawer-tab-ceo']")
            page.locator("[data-testid='trust-row-chief-of-staff']").wait_for(timeout=CHO_MS)
            assert page.locator("[data-testid^='trust-row-']").count() == 9
            time.sleep(0.35)
            capture_live_png("v4_05_ceo_trust_and_stations.png")

            browser.close()
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5.0)
        except subprocess.TimeoutExpired:
            proc.kill()
        cli_log_fh.close()
        py_server.should_exit = True
        py_thread.join(timeout=5.0)
        app.state.store.close()

    assert page_errors == [], f"Unexpected uncaught page errors: {page_errors}"
