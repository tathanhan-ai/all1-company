"""Không nhờ chủ shop việc kỹ thuật; lời duyệt trên web là hợp lệ (fanpage 1a, việc 7)."""
from __future__ import annotations

import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

from ai_office.ky_thuat import la_viec_ky_thuat

ROOT = Path(__file__).resolve().parents[1]

CAU_KY_THUAT = [
    "Anh/chị chạy lại lệnh tải logo trong đoạn chat CEO (nút Run), và chép file .ttf vào thư mục font nhé?",
    "Em cần thoát hẳn Claude Desktop rồi mở lại để nhận cấu hình mới.",
    "Anh/chị mở file trên máy, xoá dòng 79–90 giúp em.",
    "Skill và MCP mới đã tải về. Ai cài vào?",
    "Anh/chị mở PowerShell rồi dán lệnh này vào.",
    "Nhờ anh/chị khởi động lại máy để em chạy tiếp.",
    "Sửa file C:\\CongTyAI\\all1\\cau-hinh.json giúp em.",
    "Anh/chị vào Settings, bật quyền cho thư mục này.",
    "ANH/CHỊ CHẠY LỆNH này rồi báo kết quả",
    "Anh/chị cài giúp em extension Claude in Chrome nhé?",
    "Anh/chị bật lại máy giúp em",
    "Anh/chị khởi động lại máy nhé",
    "Anh/chị tắt máy tính rồi bật lên giúp em",
    "Anh/chị mở file install.ps1 rồi chạy giúp em",
]
CAU_THUONG = [
    "Anh/chị ưng phong cách này không?",
    "Duyệt kế hoạch tuần sau?",
    "Combo này bán 199k hay 249k?",
    "Bài đăng dùng giọng vui hay nghiêm túc?",
    "Anh/chị chọn ảnh bìa nào cho bài khuyến mãi?",
    "Anh/chị chọn mở file ảnh nào?",
    "Anh/chị tắt máy chạy quảng cáo đêm nay được không?",
    "Anh/chị bật máy làm bánh lúc mấy giờ?",
    "Anh/chị muốn tắt máy quảng cáo nào?",
    "Có nên giảm 20% cho khách quen đến hết tuần không?",
    "Anh/chị sửa dòng chữ khuyến mãi này nhé?",
    "Mở bài này lúc 8 giờ tối được không?",
    "Lưu ý giá mới từ thứ Hai, anh/chị duyệt không?",
    "Đổi tên sản phẩm thành Áo len mùa đông nhé?",
    "Số liệu nằm trong file .json, anh/chị không cần làm gì, chỉ cần chọn giá nào?",
    "Skill này dùng MCP để lấy dữ liệu bán hàng. Anh/chị ưng cách trình bày không?",
]


def test_option_description_mentioning_file_or_mcp_is_not_a_request():
    from ai_office.ky_thuat import van_ban_cau_hoi

    qs = [{"question": "Chọn kiểu trình bày?", "header": "Kiểu", "options": [
        {"label": "Gọn", "description": "Dữ liệu lưu trong file .json của hệ thống"},
        {"label": "Đầy đủ", "description": "Có thêm số liệu lấy qua MCP"}]}]
    assert la_viec_ky_thuat(van_ban_cau_hoi(qs)) is False


def test_line_edit_needs_a_file_or_a_number():
    assert la_viec_ky_thuat("Sửa dòng 12 trong tệp này nhé")
    assert la_viec_ky_thuat("Anh/chị mở file trên máy, xoá dòng 79–90")


def test_notice_is_sent_only_after_enqueue_succeeds(sent, tmp_path):
    from ai_office.hooks.office_hook import handle_ask_user_question_pre_tool

    data = {"hook_event_name": "PreToolUse", "session_id": "s", "tool_name": "AskUserQuestion", "tool_use_id": "a",
            "tool_input": {"questions": [{"question": "Chạy lại lệnh giúp em?", "options": [{"label": "A"}, {"label": "B"}]}]}}
    assert handle_ask_user_question_pre_tool(data, tmp_path, tmp_path / "st", core_url="http://127.0.0.1:9", max_wait_sec=1) is None
    assert sent == []


@pytest.mark.parametrize("text", CAU_KY_THUAT)
def test_technical_asks_are_detected(text):
    assert la_viec_ky_thuat(text) is True


@pytest.mark.parametrize("text", CAU_THUONG)
def test_normal_owner_questions_are_not_technical(text):
    assert la_viec_ky_thuat(text) is False


def test_detection_is_nfc_insensitive():
    import unicodedata

    assert la_viec_ky_thuat(unicodedata.normalize("NFD", "Anh/chị chạy lại lệnh này nhé"))


def test_ops_stores_and_exposes_nguoi_nhan(tmp_path):
    from ai_office.memory_store import OfficeMemoryStore
    from ai_office.office_ops import OfficeOperationsEngine

    store = OfficeMemoryStore(db_path=tmp_path / ".memory" / "office_brain.db", office_root=tmp_path, enable_neural=False)
    ops = OfficeOperationsEngine(store, roster_preset="modular_v5")
    q = ops.enqueue_question(session_id="s", role_slug="ceo", role_title="CEO", questions=[{"question": "Ưng không?", "options": [{"label": "Ưng"}, {"label": "Chưa"}]}])
    assert q["nguoi_nhan"] == "chu"
    q2 = ops.enqueue_question(session_id="s", role_slug="ceo", role_title="CEO", questions=[{"question": "Chạy lệnh?", "options": [{"label": "Xong"}, {"label": "Chưa"}]}], nguoi_nhan="nguoi_cai_dat")
    assert q2["nguoi_nhan"] == "nguoi_cai_dat"
    with pytest.raises(ValueError):
        ops.enqueue_question(session_id="s", role_slug="ceo", role_title="CEO", questions=[{"question": "Hỏi?", "options": [{"label": "A"}, {"label": "B"}]}], nguoi_nhan="la")


class _Core:
    def __init__(self):
        self.posted: list[dict] = []
        outer = self

        class _H(BaseHTTPRequestHandler):
            def log_message(self, *a):
                return

            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", "0"))).decode("utf-8"))
                outer.posted.append(body)
                raw = json.dumps({"ok": True, "question": {"question_id": "q-aaaaaaaaaaaa"}}).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)

            def do_GET(self):
                self.send_response(404)
                self.send_header("Content-Length", "0")
                self.end_headers()

        self.srv = ThreadingHTTPServer(("127.0.0.1", 0), _H)
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.url = f"http://127.0.0.1:{self.srv.server_address[1]}"


@pytest.fixture()
def core():
    c = _Core()
    yield c
    c.srv.shutdown()


@pytest.fixture()
def sent(monkeypatch):
    from ai_office import thong_bao

    out: list[str] = []
    monkeypatch.setattr(thong_bao, "gui_nguoi_cai_dat", lambda text, **kw: out.append(text) or True)
    return out


def _ask(core, tmp_path, text):
    from ai_office.hooks.office_hook import handle_ask_user_question_pre_tool

    (tmp_path / ".claude" / "state").mkdir(parents=True, exist_ok=True)
    data = {
        "hook_event_name": "PreToolUse",
        "session_id": "sid-x",
        "tool_name": "AskUserQuestion",
        "tool_use_id": "ask",
        "tool_input": {"questions": [{"question": text, "options": [{"label": "Rồi"}, {"label": "Chưa"}]}]},
    }
    handle_ask_user_question_pre_tool(data, tmp_path, tmp_path / ".claude" / "state", core_url=core.url, poll_interval_sec=0.05, max_wait_sec=1)
    return next(b for b in core.posted if "questions" in b)


def test_hook_routes_technical_question_to_installer(core, sent, tmp_path):
    body = _ask(core, tmp_path, "Anh/chị chạy lại lệnh tải logo (nút Run) giúp em?")
    assert body["nguoi_nhan"] == "nguoi_cai_dat"
    assert len(sent) == 1
    assert "trang Cần duyệt" in sent[0] and "chạy lại lệnh" in sent[0]


def test_hook_keeps_normal_question_for_owner(core, sent, tmp_path):
    body = _ask(core, tmp_path, "Anh/chị ưng phong cách này không?")
    assert body.get("nguoi_nhan", "chu") == "chu"
    assert sent == []


def test_hook_still_enqueues_when_telegram_fails(core, tmp_path, monkeypatch):
    from ai_office import thong_bao

    def boom(*a, **k):
        raise RuntimeError("telegram hỏng")

    monkeypatch.setattr(thong_bao, "gui_nguoi_cai_dat", boom)
    body = _ask(core, tmp_path, "Anh/chị khởi động lại máy giúp em?")
    assert body["nguoi_nhan"] == "nguoi_cai_dat"


def test_wrap_up_box_with_technical_ask_goes_to_installer(core, sent, tmp_path, monkeypatch):
    from ai_office.hooks import office_hook

    monkeypatch.setattr(office_hook, "_web_asker", lambda root, data: {"vai": "ceo", "ten": "CEO", "local_id": ""})
    monkeypatch.setattr(office_hook, "close_wrap_up_cards", lambda *a, **k: 0)
    data = {
        "session_id": "sid-w",
        "tool_name": office_hook.WRAP_UP_TOOL,
        "tool_input": {"ask": "Anh/chị chép file .ttf vào thư mục font nhé?", "actions": [{"label": "Xong rồi"}]},
    }
    office_hook.mirror_wrap_up_to_web(data, tmp_path, core_url=core.url)
    body = next(b for b in core.posted if "questions" in b)
    assert body["nguoi_nhan"] == "nguoi_cai_dat"
    assert len(sent) == 1


def test_installer_question_not_counted_but_still_listed(tmp_path, monkeypatch):
    from datetime import datetime

    from fastapi.testclient import TestClient

    from ai_office.bai_tuan import VN_TZ

    from ai_office import so_duyet

    monkeypatch.setenv("AI_OFFICE_DISABLE_HTTP_PUSH", "1")
    monkeypatch.setattr(so_duyet, "bay_gio", lambda: datetime(2026, 12, 15, 9, 0, tzinfo=VN_TZ))
    from ai_office.webapp.server import create_app

    ws = tmp_path / "ws"
    (ws / "campaigns" / "tuan-2026-12-14").mkdir(parents=True)
    (ws / "campaigns" / "tuan-2026-12-14" / "lo-bai.json").write_text('{"bai": []}', encoding="utf-8")
    app = create_app(office_root=ws, enable_neural=False, seed_if_empty=False, roster_preset="modular_v5")
    with TestClient(app) as tc:
        ops = app.state.ops
        ops.enqueue_question(session_id="s", role_slug="ceo", role_title="CEO", questions=[{"question": "Ưng không?", "options": [{"label": "Ưng"}, {"label": "Chưa"}]}])
        ops.enqueue_question(session_id="s", role_slug="ceo", role_title="CEO", questions=[{"question": "Chạy lệnh?", "options": [{"label": "Xong"}, {"label": "Chưa"}]}], nguoi_nhan="nguoi_cai_dat")
        assert tc.get("/api/v5/chu/cho-duyet").json()["cau_hoi"] == 1
        listed = tc.get("/api/v4/questions/pending").json()["questions"]
        assert sorted(q["nguoi_nhan"] for q in listed) == ["chu", "nguoi_cai_dat"]
        # đèn không đổi: chỉ đếm bài
        assert "cau_hoi" not in tc.get("/api/v5/chu/den").json()


def test_rules_text():
    luat = (ROOT / "templates" / "LUAT-CHUNG.md").read_text(encoding="utf-8")
    assert "Không nhờ chủ shop việc kỹ thuật" in luat
    assert "dong_y" in luat and "owner_approvals" in luat and "publish_live_production" in luat
    assert "Lời duyệt chủ bấm trên web là lời duyệt hợp lệ khi có dòng trong sổ duyệt" in luat and "chỉ là thông báo" in luat
    ceo = (ROOT / "templates" / "agents" / "ceo.md").read_text(encoding="utf-8")
    assert "Không nhờ chủ việc kỹ thuật" in ceo
