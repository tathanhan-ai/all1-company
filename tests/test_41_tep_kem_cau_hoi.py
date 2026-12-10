"""Tệp kèm câu hỏi trên web (2026-12-07: "cần hiển thị rõ trên web để người dùng có thể quan sát mới duyệt được").

CEO gửi 3 hình cho chủ bằng `SendUserFile` rồi hỏi "Anh/chị ưng phong cách này không?"; Claude Desktop hiện hình,
thẻ trên web chỉ có chữ. Hook gom tệp đã gửi trong lượt và gắn vào câu hỏi; web chỉ phát lại đúng các tệp đó.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from ai_office.question_files import attachment_path, clean_attachments, files_shown_this_turn

PNG = b"\x89PNG\r\n\x1a\n" + b"x" * 64


def _write_transcript(path: Path, records: list[dict]) -> Path:
    path.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in records) + "\n", encoding="utf-8")
    return path


def _prompt(text: str) -> dict:
    return {"type": "user", "message": {"role": "user", "content": text}}


def _tool(tool_id: str, name: str, tool_input: dict) -> dict:
    return {"type": "assistant", "message": {"content": [{"type": "tool_use", "id": tool_id, "name": name, "input": tool_input}]}}


def _result(tool_id: str) -> dict:
    return {"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": tool_id, "content": "ok"}]}}


@pytest.fixture()
def company(tmp_path: Path) -> Path:
    root = tmp_path / "all1"
    pics = root / "thanh-pham" / "261207-14i" / "hinh"
    pics.mkdir(parents=True)
    for i in (1, 2, 3):
        (pics / f"hinh-{i}.png").write_bytes(PNG)
    (root / "thanh-pham" / "261207-14i" / "giong.mp3").write_bytes(b"ID3")
    (root / "ghi-chu.md").write_text("x", encoding="utf-8")
    (tmp_path / "ngoai.png").write_bytes(PNG)  # outside the company folder
    return root


def test_gathers_the_pictures_sent_before_the_question(company: Path, tmp_path: Path) -> None:
    pics = company / "thanh-pham" / "261207-14i" / "hinh"
    transcript = _write_transcript(
        tmp_path / "t.jsonl",
        [
            _prompt("làm tiếp"),
            _tool("t1", "Read", {"file_path": str(pics / "hinh-1.png")}),  # reading for itself: not shown to the owner
            _result("t1"),
            _tool("t2", "SendUserFile", {"files": [str(p) for p in sorted(pics.glob("*.png"))] + [str(tmp_path / "ngoai.png")], "caption": "Hình 1–3 bản v4"}),
            _result("t2"),
            _tool("t3", "SendUserFile", {"files": ["thanh-pham/261207-14i/giong.mp3", str(pics / "hinh-1.png")]}),
            _result("t3"),
            _tool("ask", "AskUserQuestion", {"questions": []}),
        ],
    )
    shown = files_shown_this_turn(str(transcript), company, current_tool_use_id="ask")
    assert [f["duong_dan"] for f in shown["tep"]] == [
        "thanh-pham/261207-14i/hinh/hinh-1.png",
        "thanh-pham/261207-14i/hinh/hinh-2.png",
        "thanh-pham/261207-14i/hinh/hinh-3.png",
        "thanh-pham/261207-14i/giong.mp3",
    ]
    assert [f["loai"] for f in shown["tep"]] == ["hinh", "hinh", "hinh", "am_thanh"]
    assert shown["loi"] == "Hình 1–3 bản v4"


def test_stops_at_the_owner_message_and_at_an_earlier_question(company: Path, tmp_path: Path) -> None:
    pic = str(company / "thanh-pham" / "261207-14i" / "hinh" / "hinh-1.png")
    later = str(company / "thanh-pham" / "261207-14i" / "hinh" / "hinh-2.png")
    before_prompt = _write_transcript(
        tmp_path / "a.jsonl",
        [_tool("s", "SendUserFile", {"files": [pic]}), _result("s"), _prompt("ok"), _tool("ask", "AskUserQuestion", {})],
    )
    assert files_shown_this_turn(str(before_prompt), company, current_tool_use_id="ask")["tep"] == []
    two_questions = _write_transcript(
        tmp_path / "b.jsonl",
        [
            _prompt("làm tiếp"),
            _tool("s1", "SendUserFile", {"files": [pic]}),
            _result("s1"),
            _tool("q1", "mcp__ccd_turn__wrap_up", {}),
            _result("q1"),
            _tool("s2", "SendUserFile", {"files": [later]}),
            _result("s2"),
            _tool("ask", "AskUserQuestion", {}),
        ],
    )
    names = [f["ten"] for f in files_shown_this_turn(str(two_questions), company, current_tool_use_id="ask")["tep"]]
    assert names == ["hinh-2.png"]
    assert files_shown_this_turn("", company)["tep"] == []


def test_only_files_inside_the_company_are_kept_and_served(company: Path, tmp_path: Path) -> None:
    kept = clean_attachments(
        company,
        ["thanh-pham/261207-14i/hinh/hinh-1.png", "thanh-pham/../../ngoai.png", str(tmp_path / "ngoai.png"), "khong-co.png", "ghi-chu.md"],
    )
    assert [f["duong_dan"] for f in kept["tep"]] == ["thanh-pham/261207-14i/hinh/hinh-1.png", "ghi-chu.md"]
    assert attachment_path(company, kept, 0) is not None
    assert attachment_path(company, kept, 1) is None  # listed by name only: not a file the web shows
    assert attachment_path(company, kept, 7) is None
    assert attachment_path(company, {"tep": [{"duong_dan": "../ngoai.png"}]}, 0) is None
    assert attachment_path(company, {"tep": [{"duong_dan": str(tmp_path / "ngoai.png")}]}, 0) is None


def test_hook_sends_the_files_with_the_question(company: Path, tmp_path: Path) -> None:
    import threading
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

    from ai_office.hooks.office_hook import handle_ask_user_question_pre_tool

    posted: list[dict] = []

    class _Handler(BaseHTTPRequestHandler):
        def log_message(self, *args: object) -> None:
            return

        def do_POST(self) -> None:  # noqa: N802
            body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", "0"))).decode("utf-8"))
            posted.append(body)
            raw = json.dumps({"ok": True, "question": {"question_id": "q-aaaaaaaaaaaa"}}).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def do_GET(self) -> None:  # noqa: N802
            self.send_response(404)  # the question is gone: the hook stops waiting at once
            self.send_header("Content-Length", "0")
            self.end_headers()

    srv = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    pic = company / "thanh-pham" / "261207-14i" / "hinh" / "hinh-1.png"
    transcript = _write_transcript(
        tmp_path / "t.jsonl",
        [_prompt("làm tiếp"), _tool("s", "SendUserFile", {"files": [str(pic)], "caption": "Hình 1"}), _result("s"), _tool("ask", "AskUserQuestion", {})],
    )
    data = {
        "hook_event_name": "PreToolUse",
        "session_id": "sid-ceo",
        "tool_name": "AskUserQuestion",
        "tool_use_id": "ask",
        "transcript_path": str(transcript),
        "tool_input": {"questions": [{"question": "Ưng không?", "options": [{"label": "Ưng"}, {"label": "Chưa"}]}]},
    }
    try:
        handle_ask_user_question_pre_tool(
            data, company, company / ".claude" / "state", core_url=f"http://127.0.0.1:{srv.server_address[1]}",
            poll_interval_sec=0.05, max_wait_sec=1,
        )
    finally:
        srv.shutdown()
    enqueue = next(b for b in posted if "questions" in b)
    assert enqueue["tep_kem"] == [{"duong_dan": "thanh-pham/261207-14i/hinh/hinh-1.png", "ten": "hinh-1.png", "loai": "hinh"}]
    assert enqueue["loi_kem"] == "Hình 1"


def test_api_stores_the_files_and_streams_them(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from ai_office.webapp.server import create_app
    from ai_office.workspace_manager import init_company_workspace

    monkeypatch.setenv("AI_OFFICE_HOME", str(tmp_path / "home"))
    monkeypatch.setenv("AI_OFFICE_DISABLE_HTTP_PUSH", "1")
    eng = tmp_path / "engine"
    (eng / "templates").mkdir(parents=True)
    ws = Path(init_company_workspace(
        slug="tk", display_name="TK", workspace_path=tmp_path / "tk", industry_template="b2b-dich-vu", engine_root=eng
    )["workspace_path"])
    (ws / "thanh-pham" / "261207-14i").mkdir(parents=True)
    (ws / "thanh-pham" / "261207-14i" / "hinh-1.png").write_bytes(PNG)
    (tmp_path / "bi-mat.png").write_bytes(b"secret")
    app = create_app(office_root=ws, enable_neural=False, roster_preset="modular_v5")
    question = {"question": "Anh/chị ưng phong cách này không?", "header": "Hình", "options": [{"label": "Ưng"}, {"label": "Chưa"}]}
    with TestClient(app) as client:
        q = client.post(
            "/api/v4/questions/enqueue",
            json={
                "session_id": "s1",
                "questions": [question],
                "tep_kem": ["thanh-pham/261207-14i/hinh-1.png", str(tmp_path / "bi-mat.png"), "../bi-mat.png"],
                "loi_kem": "Hình 1 bản v4",
            },
        ).json()["question"]
        assert q["loi_kem"] == "Hình 1 bản v4"
        assert q["tep_kem"] == [
            {"ten": "hinh-1.png", "loai": "hinh", "duong_dan": "thanh-pham/261207-14i/hinh-1.png", "url": f"/api/v4/questions/{q['question_id']}/tep/0"}
        ]
        pending = client.get("/api/v4/questions/pending").json()["questions"]
        assert pending[0]["tep_kem"][0]["url"] == q["tep_kem"][0]["url"]
        got = client.get(q["tep_kem"][0]["url"])
        assert got.status_code == 200 and got.headers["content-type"] == "image/png" and got.content == PNG
        assert client.get(f"/api/v4/questions/{q['question_id']}/tep/1").status_code == 404
        plain = client.post("/api/v4/questions/enqueue", json={"session_id": "s2", "questions": [question]}).json()["question"]
        assert plain["tep_kem"] == [] and plain["loi_kem"] == ""
        assert client.get(f"/api/v4/questions/{plain['question_id']}/tep/0").status_code == 404


def test_video_xuat_ngoai_cong_ty_duoc_chep_vao_va_gan(company: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """ALL1 WorkFlow xuất clip ra `Desktop/All1 VideoFlow/<dự án>/xuat/` (ngoài thư mục công ty): AI gửi clip đó cho chủ
    rồi hỏi thì hệ thống chép clip vào `thanh-pham/tep-gui-chu/` và gắn vào câu hỏi (all1, phiếu 261210-03c)."""
    import ai_office.question_files as qf

    home = tmp_path / "nha"
    xuat = home / "Desktop" / "All1 VideoFlow" / "ND-04 Flow" / "xuat"
    xuat.mkdir(parents=True)
    clip = xuat / "c01-thu.mp4"
    clip.write_bytes(b"\x00\x00\x00\x18ftypmp42" + b"v" * 64)
    (home / ".ai-office").mkdir()
    (home / ".ai-office" / "bi-mat.png").write_bytes(PNG)  # thư mục chấm: không bao giờ chép
    (home / "Desktop" / "ghi-chu.txt").write_text("x", encoding="utf-8")  # không phải hình/video/tiếng
    monkeypatch.setattr(qf, "_home", lambda: home)
    transcript = _write_transcript(
        tmp_path / "v.jsonl",
        [
            _prompt("làm tiếp"),
            _tool("s1", "SendUserFile", {"files": [str(clip), str(home / ".ai-office" / "bi-mat.png"), str(home / "Desktop" / "ghi-chu.txt")], "caption": "C01"}),
            _result("s1"),
            _tool("ask", "AskUserQuestion", {"questions": []}),
        ],
    )
    shown = files_shown_this_turn(str(transcript), company, current_tool_use_id="ask")
    assert len(shown["tep"]) == 1
    tep = shown["tep"][0]
    assert tep["loai"] == "video"
    assert tep["duong_dan"].startswith("thanh-pham/tep-gui-chu/") and tep["duong_dan"].endswith("-c01-thu.mp4")
    chep = company / tep["duong_dan"]
    assert chep.read_bytes() == clip.read_bytes()
    assert attachment_path(company, shown, 0) is not None
    # Gửi lại đúng tệp đó: dùng lại bản đã chép, không chép thêm.
    again = files_shown_this_turn(str(transcript), company, current_tool_use_id="ask")
    assert again["tep"][0]["duong_dan"] == tep["duong_dan"]
    assert len(list((company / "thanh-pham" / "tep-gui-chu").iterdir())) == 1


def test_duong_http_van_chi_nhan_tep_trong_cong_ty(company: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Câu hỏi tạo qua API (không phải tệp AI vừa gửi trong lượt): tệp ngoài công ty không được chép vào."""
    import ai_office.question_files as qf

    home = tmp_path / "nha"
    (home / "Desktop").mkdir(parents=True)
    (home / "Desktop" / "a.mp4").write_bytes(b"v" * 32)
    monkeypatch.setattr(qf, "_home", lambda: home)
    assert clean_attachments(company, [str(home / "Desktop" / "a.mp4")]) == {"tep": [], "loi": ""}
    assert not (company / "thanh-pham" / "tep-gui-chu").exists()
