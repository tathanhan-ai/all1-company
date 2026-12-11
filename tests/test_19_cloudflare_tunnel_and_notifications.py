"""Test Suite 09: Cloudflare Tunnel (`quick` & `named` modes), Token Sync, CLI & Telegram/Lark Notifications."""

from __future__ import annotations

import json
import os
import shutil
import stat
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

from ai_office.tunnel import (
    build_cloudflared_command,
    build_lark_webhook_sign,
    ensure_standalone_token,
    extract_trycloudflare_url,
    get_tunnel_status,
    read_tunnel_state,
    resolve_tunnel_mode,
    run_tunnel_supervisor,
    write_tunnel_state,
)

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_extract_trycloudflare_url_ignores_api_endpoint() -> None:
    assert (
        extract_trycloudflare_url(
            "2026-12-03T04:00:00Z INF Requesting new quick Tunnel on https://api.trycloudflare.com..."
        )
        is None
    )
    assert (
        extract_trycloudflare_url(
            "2026-12-03T04:00:01Z INF |  https://Cozy-Saigon-Office-2026.trycloudflare.com  |"
        )
        == "https://cozy-saigon-office-2026.trycloudflare.com"
    )


def test_named_tunnel_keeps_token_out_of_process_argv(tmp_path: Path) -> None:
    env = {
        "CLOUDFLARE_TUNNEL_TOKEN": "eyJhSuperSecretCloudflareConnectorToken",
        "CLOUDFLARE_TUNNEL_HOSTNAME": "https://Office.CongTy.vn/",
        "CLOUDFLARE_WEBHOOK_HOSTNAME": "webhook.congty.vn",
    }
    assert resolve_tunnel_mode("auto", env) == "named"

    cmd, child_env = build_cloudflared_command(mode="named", env=env)
    assert "eyJhSuperSecretCloudflareConnectorToken" not in " ".join(cmd)
    assert cmd == ["cloudflared", "tunnel", "--no-autoupdate", "--protocol", "http2", "run"]
    assert child_env["TUNNEL_TOKEN"] == "eyJhSuperSecretCloudflareConnectorToken"

    tok = ensure_standalone_token(tmp_path)
    st = get_tunnel_status(home_dir=tmp_path, env=env, env_file=None)
    assert st["ok"] is True
    assert st["mode"] == "named"
    assert st["hostname"] == "office.congty.vn"
    assert st["privileged_url"] == f"https://office.congty.vn/?token={tok}"
    assert st["sepay_webhook_url"] == "https://webhook.congty.vn/api/v4/sepay/webhook"

    with pytest.raises(ValueError, match="CLOUDFLARE_TUNNEL_TOKEN"):
        build_cloudflared_command(mode="named", env={})


def _find_working_bash() -> str | None:
    candidates: list[str] = []
    if os.name == "nt":
        for env_key in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA"):
            base = os.environ.get(env_key)
            if not base:
                continue
            for rel in (r"Git\bin\bash.exe", r"Git\usr\bin\bash.exe"):
                cand = Path(base) / rel
                if cand.is_file():
                    candidates.append(str(cand))
    which_bash = shutil.which("bash")
    if which_bash and "system32" not in which_bash.lower() and "windowsapps" not in which_bash.lower():
        candidates.append(which_bash)
    for exe in candidates:
        try:
            probe = subprocess.run([exe, "-c", "true"], capture_output=True, timeout=10, check=False)
            if probe.returncode == 0:
                return exe
        except OSError:
            continue
    return None


def _write_mock_cloudflared(tmp_path: Path) -> Path:
    py_script = tmp_path / "mock_cf_emit.py"
    py_script.write_text(
        "import sys\n"
        "lines = [\n"
        "    'INF Requesting new quick Tunnel on https://api.trycloudflare.com...',\n"
        "    'INF +--------------------------------------------------------------------------------------------+',\n"
        "    'INF |  https://lotus-breeze-saigon-2026.trycloudflare.com                                        |',\n"
        "    'INF +--------------------------------------------------------------------------------------------+',\n"
        "    'INF Registered tunnel connection connIndex=0 ip=198.41.200.13 location=sin08',\n"
        "]\n"
        "for ln in lines:\n"
        "    sys.stdout.write(ln + '\\n')\n"
        "    sys.stdout.flush()\n",
        encoding="utf-8",
    )
    if os.name == "nt":
        wrapper = tmp_path / "mock-cloudflared.cmd"
        wrapper.write_text(
            f'@echo off\r\n"{sys.executable}" "{py_script}" %*\r\n',
            encoding="utf-8",
        )
        return wrapper
    wrapper = tmp_path / "mock-cloudflared"
    wrapper.write_text(
        f'#!/usr/bin/env bash\nexec "{sys.executable}" "{py_script}" "$@"\n',
        encoding="utf-8",
    )
    wrapper.chmod(0o755)
    return wrapper


def test_quick_tunnel_supervisor_persists_0600_state_and_notifies_telegram_and_lark(
    tmp_path: Path,
) -> None:
    mock_cf = _write_mock_cloudflared(tmp_path)

    captured_posts: list[tuple[str, dict[str, Any]]] = []

    def fake_post(url: str, payload: dict[str, Any]) -> dict[str, Any]:
        captured_posts.append((url, payload))
        return {"ok": True}

    env = {
        "CLOUDFLARE_TUNNEL_MODE": "quick",
        "TELEGRAM_BOT_TOKEN": "123456789:TEST_BOT_TOKEN",
        "TELEGRAM_ALLOWED_USER_IDS": "99887766",
        "LARK_WEBHOOK_URL": "https://open.larksuite.com/open-apis/bot/v2/hook/mock-hook",
        "LARK_WEBHOOK_SECRET": "lark-test-secret",
    }

    rc = run_tunnel_supervisor(
        mode_arg="auto",
        cloudflared_bin=str(mock_cf),
        home_dir=tmp_path,
        env=env,
        env_file=None,
        http_post=fake_post,
        print_token_url=True,
    )
    assert rc == 0

    tok_file = tmp_path / ".pixel-agents" / "standalone-token"
    state_file = tmp_path / ".pixel-agents" / "cloudflare-tunnel.json"
    assert tok_file.exists() and state_file.exists()
    if os.name != "nt":
        assert stat.S_IMODE(tok_file.stat().st_mode) == 0o600
        assert stat.S_IMODE(state_file.stat().st_mode) == 0o600

    tok = tok_file.read_text(encoding="utf-8").strip()
    expected_priv_url = f"https://lotus-breeze-saigon-2026.trycloudflare.com/?token={tok}"

    saved = read_tunnel_state(tmp_path)
    assert saved is not None
    assert saved["hostname"] == "lotus-breeze-saigon-2026.trycloudflare.com"
    assert saved["connector_registered"] is True
    assert saved["stopped"] is True

    # Stopped quick tunnel must NOT report its dead random URL as active
    stopped_status = get_tunnel_status(home_dir=tmp_path, env={}, env_file=None)
    assert stopped_status["running"] is False
    assert stopped_status["privileged_url"] is None
    assert stopped_status["stale_last_url"] == "https://lotus-breeze-saigon-2026.trycloudflare.com"

    # Active quick tunnel (current PID alive and stopped=False) reports live privileged URL
    write_tunnel_state({**saved, "pid": os.getpid(), "stopped": False}, home_dir=tmp_path)
    live_status = get_tunnel_status(home_dir=tmp_path, env={}, env_file=None)
    assert live_status["running"] is True
    assert live_status["privileged_url"] == expected_priv_url

    # Both Telegram and signed Lark notifications fired with the plain address: from 5.3.31 the tunnel asks for the
    # remote-access password and refuses tokened links, so the server token never leaves the machine.
    public_url = "https://lotus-breeze-saigon-2026.trycloudflare.com"
    assert len(captured_posts) == 2
    tg_url, tg_body = captured_posts[0]
    assert tg_url == "https://api.telegram.org/bot123456789:TEST_BOT_TOKEN/sendMessage"
    assert tg_body["chat_id"] == "99887766"
    assert tg_body["disable_web_page_preview"] is True
    assert public_url in tg_body["text"] and "token=" not in tg_body["text"] and tok not in tg_body["text"]

    lark_url, lark_body = captured_posts[1]
    assert lark_url == "https://open.larksuite.com/open-apis/bot/v2/hook/mock-hook"
    assert lark_body["sign"] == build_lark_webhook_sign(lark_body["timestamp"], "lark-test-secret")
    btn = lark_body["card"]["body"]["elements"][1]
    assert btn["url"] == public_url and tok not in json.dumps(lark_body)


def test_cli_init_tunnel_url_and_vps_scripts_syntax(tmp_path: Path) -> None:
    setup_script = REPO_ROOT / "deploy" / "vps" / "zero-trust" / "setup-cloudflare-tunnel.sh"
    install_script = REPO_ROOT / "deploy" / "vps" / "install-vps.sh"
    systemd_unit = REPO_ROOT / "deploy" / "vps" / "systemd" / "ai-office-tunnel.service"
    assert setup_script.exists() and systemd_unit.exists()

    bash_bin = _find_working_bash()
    if bash_bin:
        for script in (setup_script, install_script):
            chk = subprocess.run([bash_bin, "-n", str(script)], capture_output=True, text=True, check=False)
            assert chk.returncode == 0, f"Bash syntax error in {script}: {chk.stderr}"

    env = {
        **os.environ,
        "HOME": str(tmp_path),
        "USERPROFILE": str(tmp_path),
        "CLOUDFLARE_TUNNEL_HOSTNAME": "office.vanphongai.vn",
    }
    cli_entry = REPO_ROOT / "bin" / ("ai-office.cmd" if os.name == "nt" else "ai-office")
    url_proc = subprocess.run(
        [str(cli_entry), "tunnel-url"],
        cwd=str(REPO_ROOT),
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    assert url_proc.returncode == 0, url_proc.stderr
    printed = url_proc.stdout.strip()
    assert printed.startswith("https://office.vanphongai.vn/?token=")

    json_proc = subprocess.run(
        [str(cli_entry), "tunnel", "status"],
        cwd=str(REPO_ROOT),
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    assert json_proc.returncode == 0, json_proc.stderr
    parsed = json.loads(json_proc.stdout)
    assert parsed["privileged_url"] == printed


def test_production_create_app_defaults_to_zero_mock_data(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from fastapi.testclient import TestClient

    from ai_office.webapp.server import create_app

    monkeypatch.delenv("AI_OFFICE_SEED_DEMO", raising=False)
    app = create_app(office_root=tmp_path, enable_neural=False)
    with TestClient(app) as client:
        v4 = client.get("/api/v4/state").json()
        assert v4["ok"] is True
        assert v4["tasks"] == []
        assert v4["choreography"] == []
        assert v4["finance_roi"]["total_cost_vnd"] == 0

        ov = client.get("/api/overview").json()
        assert ov["ok"] is True
        assert ov["handoffs"] == []
        assert ov["stats"]["memories_by_status"] == {}
        assert ov["stats"]["active_handoffs"] == 0

