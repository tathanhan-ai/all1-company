"""Lật chiều: bảng là nguồn duy nhất của phiếu, `tasks/<mã>.md` là bản sao chỉ đọc, AI đổi phiếu bằng 8 công cụ phiếu."""
from __future__ import annotations

import copy
import json
import re
import unicodedata
from pathlib import Path

import pytest
import yaml

from ai_office import thong_bao
from ai_office.chuyen_phieu import chuyen_du_lieu_phieu
from ai_office.cong_cu_phieu import CAU_CHUA_NHAN_VAI, CONG_CU_PHIEU, chay_cong_cu
from ai_office.desktop_bridge import touch_heartbeat
from ai_office.hooks import office_hook
from ai_office.memory_store import OfficeMemoryStore
from ai_office.office_ops import OfficeOperationsEngine
from ai_office.phieu_giao import doi_trang_thai_cua_chu, liet_ke_hoat_dong, tao_phieu_cua_chu, them_binh_luan
from ai_office.phieu_kho import MOC_DA_CHUYEN, doc_moc
from ai_office.phieu_tep import DAU_MUC_TEP_SAO, KHOA_TEP_SAO, la_tep_sao

REPO_ROOT = Path(__file__).resolve().parents[1]
TPL = REPO_ROOT / "templates"
SECRET = "chu-secret-0123456789abcdef"
HDR = {"X-VanPhong-Chu": SECRET}
DAU_SO = "| Đoạn chat | Nằm dưới | Vai | Địa chỉ nhắn | Mã phiên | Bộ não | Mở ngày | Trạng thái |"
DONG_SO = "| Content | Phòng Chiến lược và Nội dung | content | local_c | S2 | sonnet | 2026-12-09 | ĐANG DÙNG |"
VAI_7_BUOC = (
    "content", "facebook-ads", "google-ads", "leader", "media", "nghien-cuu", "sale-cskh", "san-pham-dao-tao",
    "san-xuat", "seeding", "so-lieu", "social", "tech", "tiktok-ads", "web-seo",
)


def _so_phien(root: Path) -> None:
    p = root / "ops" / "so-phien.md"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(
        "# Sổ phiên\n\n## Đoạn chat đang dùng\n\n" + DAU_SO + "\n|---|---|---|---|---|---|---|---|\n"
        + DONG_SO + "\n\n## Đoạn chat đã lưu trữ\n",
        encoding="utf-8",
    )


@pytest.fixture()
def bao(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """Tin gửi người cài đặt (không gửi thật)."""
    goi: list[str] = []
    monkeypatch.setattr(thong_bao, "gui_nguoi_cai_dat", lambda text, **kw: goi.append(text) or True)
    return goi


@pytest.fixture()
def ops(tmp_path: Path, bao: list[str]):
    (tmp_path / "tasks").mkdir()
    (tmp_path / "company.json").write_text(json.dumps({"roster_preset": "modular_v5"}), encoding="utf-8")
    store = OfficeMemoryStore(db_path=tmp_path / ".memory" / "office_brain.db", office_root=tmp_path, enable_neural=False)
    eng = OfficeOperationsEngine(store, roster_preset="modular_v5")
    eng.enable_role("content")
    eng.enable_role("leader")
    _so_phien(tmp_path)
    touch_heartbeat(store.db_path_str, session_id="S2", role="phien", state="cho_lenh")
    assert doc_moc(eng.conn, MOC_DA_CHUYEN)  # công ty mới: đã có mốc chuyển dữ liệu
    try:
        yield eng
    finally:
        store.close()


@pytest.fixture()
def web(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, bao: list[str]):
    from fastapi.testclient import TestClient

    from ai_office.webapp.server import create_app

    monkeypatch.setenv("AI_OFFICE_DISABLE_HTTP_PUSH", "1")
    ws = tmp_path / "ws"
    ws.mkdir()
    app = create_app(
        office_root=ws, enable_neural=False, seed_if_empty=False, roster_preset="modular_v5", chu_secret=SECRET
    )
    with TestClient(app) as tc:
        app.state.ops.enable_role("content")
        yield app.state.ops, tc, ws


def _tep(root: Path, ma: str) -> Path:
    return root / "tasks" / f"{ma}.md"


def _fm(text: str) -> dict:
    return yaml.safe_load(text.split("---\n")[1])


def _tao(ops, tieu_de: str = "Viết bài") -> str:
    return tao_phieu_cua_chu(ops, tieu_de=tieu_de, nguoi_nhan="content")["task_code"]


def _quyet(out) -> str:
    return out["hookSpecificOutput"]["permissionDecision"]


def _cam_doc_tep(monkeypatch: pytest.MonkeyPatch) -> None:
    """Sau khi lật chiều không đường nào ngoài lần chuyển dữ liệu được đọc tệp phiếu vào bảng."""

    def _khong_duoc(*a, **k):
        raise AssertionError("đọc tệp phiếu vào bảng")

    monkeypatch.setattr(OfficeOperationsEngine, "upsert_markdown_task_file", _khong_duoc)


def test_tep_sao_sinh_lai_sau_moi_thay_doi(web) -> None:
    ops, tc, ws = web
    ma = _tao(ops, "Viết bài Tết")
    tep = _tep(ws, ma)
    assert _fm(tep.read_text(encoding="utf-8"))["ban_sao"] == "có"

    them_binh_luan(ops, ma, noi_dung="Thêm ảnh")
    nk = tep.read_text(encoding="utf-8").split("## Nhật ký\n", 1)[1]
    assert "chủ: Thêm ảnh" in nk

    r = tc.patch(f"/api/v6/phieu/{ma}", json={"tieu_de": "Tiêu đề mới"}, headers=HDR)
    assert r.status_code == 200, r.text
    txt = tep.read_text(encoding="utf-8")
    assert _fm(txt)["ten"] == "Tiêu đề mới"
    assert f"\n# {ma} Tiêu đề mới\n" in txt

    doi_trang_thai_cua_chu(ops, ma, "cancelled")
    txt = tep.read_text(encoding="utf-8")
    assert "\ntrang_thai: HUỶ\n" in txt
    assert la_tep_sao(txt)


def test_sua_tep_khong_doc_vao_bang(ops, tmp_path: Path, bao: list[str], monkeypatch: pytest.MonkeyPatch) -> None:
    ma = _tao(ops)
    tep = _tep(tmp_path, ma)
    goc = tep.read_text(encoding="utf-8")
    assert "\ntrang_thai: MỚI\n" in goc and "\nten: Viết bài\n" in goc
    tep.write_text(
        goc.replace("trang_thai: MỚI", "trang_thai: XONG").replace("ten: Viết bài", "ten: Khác"), encoding="utf-8"
    )
    _cam_doc_tep(monkeypatch)
    bao.clear()

    ops.list_tasks()  # đường của /api/v4/state

    row = ops.conn.execute("SELECT status, title FROM office_tasks WHERE task_code = ?", (ma,)).fetchone()
    assert (row["status"], row["title"]) == ("not_started", "Viết bài")
    txt = tep.read_text(encoding="utf-8")
    assert la_tep_sao(txt) and "\ntrang_thai: MỚI\n" in txt and "\nten: Viết bài\n" in txt
    assert "Khác" not in txt
    assert [h["loai"] for h in liet_ke_hoat_dong(ops.conn, ma)].count("tep_bi_sua") == 1
    assert len(bao) == 1 and ma in bao[0]
    ops.list_tasks()  # tệp đã khôi phục: không báo lần hai
    assert len(bao) == 1


def test_hook_post_tool_use_khoi_phuc_tep(ops, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    ma = _tao(ops)
    tep = _tep(tmp_path, ma)
    goc = tep.read_text(encoding="utf-8")
    tep.write_text(goc.replace("trang_thai: MỚI", "trang_thai: XONG"), encoding="utf-8")
    _cam_doc_tep(monkeypatch)
    state_dir = tmp_path / ".claude" / "state"

    office_hook.handle_post_tool_use(
        {"tool_name": "Write", "tool_input": {"file_path": str(tep)}, "session_id": "S2"},
        state_dir,
        project_root=tmp_path,
    )

    txt = tep.read_text(encoding="utf-8")
    assert la_tep_sao(txt) and "\ntrang_thai: MỚI\n" in txt
    assert ops.conn.execute("SELECT status FROM office_tasks WHERE task_code = ?", (ma,)).fetchone()[0] == "not_started"
    assert any(h["loai"] == "tep_bi_sua" for h in liet_ke_hoat_dong(ops.conn, ma))


def test_cong_cu_phieu_sinh_lai_tep_sao(ops, tmp_path: Path) -> None:
    ma = _tao(ops)
    kq = chay_cong_cu(ops, "nhan_phieu", {"ma_phien": "S2", "ma": ma})
    assert kq["ok"], kq
    txt = _tep(tmp_path, ma).read_text(encoding="utf-8")
    assert "\ntrang_thai: ĐANG LÀM\n" in txt
    kq = chay_cong_cu(ops, "binh_luan", {"ma_phien": "S2", "ma": ma, "noi_dung": "Đang viết phần mở"})
    assert kq["ok"], kq
    assert "content: Đang viết phần mở" in _tep(tmp_path, ma).read_text(encoding="utf-8")


def test_settings_moi(tmp_path: Path) -> None:
    from ai_office.workspace_manager import CONG_CU_PHIEU_MATCHER, _build_claude_settings

    assert CONG_CU_PHIEU_MATCHER == (
        "mcp__ai-office-memory__(phieu_cua_toi|nhan_phieu|binh_luan|doi_trang_thai|nop_ket_qua|cham_cheo|"
        "tao_viec_con|dan_link_van_hanh)"
    )
    st = _build_claude_settings(REPO_ROOT, tmp_path)
    deny = st["permissions"]["deny"]
    assert "Write(./tasks/**)" in deny and "Edit(./tasks/**)" in deny
    allow = st["permissions"]["allow"]
    for ten in CONG_CU_PHIEU:
        assert f"mcp__ai-office-memory__{ten}" in allow, ten
    nhom = [g for g in st["hooks"]["PreToolUse"] if g.get("matcher") == CONG_CU_PHIEU_MATCHER]
    assert len(nhom) == 1
    shell = next(g for g in st["hooks"]["PreToolUse"] if g.get("matcher") == "Bash|PowerShell")
    assert nhom[0]["hooks"] == [{**shell["hooks"][0], "timeout": 30}]
    for ten in CONG_CU_PHIEU:
        assert re.fullmatch(CONG_CU_PHIEU_MATCHER, f"mcp__ai-office-memory__{ten}"), ten
    assert not re.fullmatch(CONG_CU_PHIEU_MATCHER, "mcp__ai-office-memory__office_brief")


def test_settings_cu_duoc_gop(tmp_path: Path) -> None:
    from ai_office.workspace_manager import CONG_CU_PHIEU_MATCHER, _build_claude_settings, ensure_truc_ban_settings

    ws = tmp_path / "ws"
    (ws / ".claude").mkdir(parents=True)
    cu = copy.deepcopy(_build_claude_settings(REPO_ROOT, ws))
    moi_allow = {f"mcp__ai-office-memory__{t}" for t in CONG_CU_PHIEU}
    cu["permissions"]["deny"] = [r for r in cu["permissions"]["deny"] if r not in ("Write(./tasks/**)", "Edit(./tasks/**)")]
    cu["permissions"]["allow"] = [r for r in cu["permissions"]["allow"] if r not in moi_allow]
    cu["hooks"]["PreToolUse"] = [g for g in cu["hooks"]["PreToolUse"] if g.get("matcher") != CONG_CU_PHIEU_MATCHER]
    cu["model"] = "opus"
    tep = ws / ".claude" / "settings.json"
    tep.write_text(json.dumps(cu, ensure_ascii=False, indent=2), encoding="utf-8")

    assert ensure_truc_ban_settings(ws, REPO_ROOT) is True
    sau = json.loads(tep.read_text(encoding="utf-8"))
    assert sau["model"] == "opus"
    assert "Write(./tasks/**)" in sau["permissions"]["deny"] and "Edit(./tasks/**)" in sau["permissions"]["deny"]
    assert moi_allow <= set(sau["permissions"]["allow"])
    assert [g.get("matcher") for g in sau["hooks"]["PreToolUse"]].count(CONG_CU_PHIEU_MATCHER) == 1
    assert ensure_truc_ban_settings(ws, REPO_ROOT) is False


def test_cong_cu_phieu_sai_ma_phien_bi_chan(ops, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    ma = _tao(ops)

    def goi(sid: str, ma_phien: str, ten: str = "nhan_phieu"):
        return office_hook.process_hook_event(
            {
                "hook_event_name": "PreToolUse",
                "tool_name": f"mcp__ai-office-memory__{ten}",
                "session_id": sid,
                "tool_input": {"ma_phien": ma_phien, "ma": ma},
                "cwd": str(tmp_path),
            },
            tmp_path,
        )

    sai = goi("S2", "S9")
    assert _quyet(sai) == "deny"
    assert sai["hookSpecificOutput"]["permissionDecisionReason"] == (
        "ma_phien phải là mã phiên của chính đoạn chat này (dòng 'Mã phiên này' do hook in ra)."
    )
    assert _quyet(goi("S2", "S2")) == "allow"
    chua = goi("S7", "S7")  # đúng mã phiên của đoạn chat nhưng sổ phiên chưa có dòng
    assert _quyet(chua) == "deny" and chua["hookSpecificOutput"]["permissionDecisionReason"] == CAU_CHUA_NHAN_VAI
    assert _quyet(goi("S2", "")) == "deny"
    for ten in CONG_CU_PHIEU:
        assert _quyet(goi("S2", "S2", ten)) == "allow", ten
    assert goi("S2", "S9", "office_brief") is None  # công cụ khác của ai-office-memory: không đụng

    import ai_office.hang_viec as hv

    def hong(*a, **k):
        raise RuntimeError("giả lập")

    monkeypatch.setattr(hv, "vai_cua_phien", hong)
    assert _quyet(goi("S2", "S2")) == "deny"  # lỗi bất kỳ: chốt đóng


def test_mcp_lo_cong_cu(ops) -> None:
    from ai_office import mcp_server
    from ai_office.mcp_server import MCP_TOOLS_V3, dispatch_tool

    ten = [t["name"] for t in MCP_TOOLS_V3]
    assert set(CONG_CU_PHIEU) <= set(ten) and len(ten) == len(set(ten))
    kq = dispatch_tool(ops.store, "phieu_cua_toi", {"ma_phien": "S2"})
    assert kq["ok"] is True and kq["vai"] == "content"
    assert mcp_server._ops(ops.store) is mcp_server._ops(ops.store)
    sai = dispatch_tool(ops.store, "phieu_cua_toi", {"ma_phien": "S9"})
    assert sai["ok"] is False and sai["loi"] == CAU_CHUA_NHAN_VAI


@pytest.mark.parametrize("nguon", ["startup", "resume"])
def test_session_start_nhac_cong_cu_phieu(tmp_path: Path, nguon: str) -> None:
    out = office_hook.handle_session_start(
        {"session_id": "S2", "source": nguon}, tmp_path, tmp_path / ".claude" / "state"
    )
    ctx = out["hookSpecificOutput"]["additionalContext"]
    assert "Mã phiên này: S2" in ctx
    assert "phieu_cua_toi" in ctx and "bản sao chỉ đọc" in ctx
    assert (
        "Phiếu việc: tasks/<mã>.md là bản sao chỉ đọc. Đổi phiếu bằng công cụ phiếu của ai-office-memory "
        "(phieu_cua_toi, nhan_phieu, binh_luan, doi_trang_thai, nop_ket_qua, cham_cheo, tao_viec_con, "
        "dan_link_van_hanh), luôn truyền ma_phien=<mã phiên này>."
    ) in ctx


def test_chuyen_lai_bo_qua_tep_sao(ops, tmp_path: Path) -> None:
    a = _tao(ops, "Viết bài A")
    b = _tao(ops, "Viết bài B")
    them_binh_luan(ops, a, noi_dung="Thêm ảnh")
    chay_cong_cu(ops, "nhan_phieu", {"ma_phien": "S2", "ma": b})
    for ma in (a, b):
        assert la_tep_sao(_tep(tmp_path, ma).read_text(encoding="utf-8"))
    dem = lambda: ops.conn.execute("SELECT COUNT(*) FROM phieu_binh_luan").fetchone()[0]  # noqa: E731
    n = dem()

    thu = chuyen_du_lieu_phieu(ops, thu=True)
    assert thu["da_chuyen"] == 0 and thu["binh_luan_moi"] == 0
    kq = chuyen_du_lieu_phieu(ops)
    assert kq["da_chuyen"] == 0 and kq["binh_luan_moi"] == 0 and kq["khong_doc_duoc"] == []
    assert kq["sao_luu"] is None  # chỉ có tệp sao: không có gì để sao lưu
    assert dem() == n
    assert ops.conn.execute("SELECT status FROM office_tasks WHERE task_code = ?", (b,)).fetchone()[0] == "in_progress"


PHIEU_CU = """---
ma: "261207-14j"
ten: Sửa nhỏ ND-01
trang_thai: CHỜ CHẤM
nguoi_lam: content
nguoi_cham: leader
---

# 261207-14j Sửa nhỏ ND-01

## Kết quả

- Video: `thanh-pham/261207-14d/final-v3.mp4`, 1080 × 1920.

## Nhật ký

- 2026-12-07 09:00 content: Đã dựng lại.
"""


def test_chuyen_giu_muc_ket_qua_cua_phieu_cu(tmp_path: Path, bao: list[str]) -> None:
    """Lần chuyển dữ liệu biến tệp cũ thành tệp sao: mục "Kết quả" AI ghi trong tệp cũ phải thành trường kết quả,
    để bản sao và trang Kết quả của phiếu vẫn chỉ tới đúng tệp thành phẩm (kể cả ở thư mục phiếu khác)."""
    from ai_office.task_files import list_task_files

    (tmp_path / "tasks").mkdir()
    (tmp_path / "tasks" / "261207-14j.md").write_text(PHIEU_CU, encoding="utf-8", newline="\n")
    video = tmp_path / "thanh-pham" / "261207-14d" / "final-v3.mp4"
    video.parent.mkdir(parents=True)
    video.write_bytes(b"\x00" * 16)
    store = OfficeMemoryStore(db_path=tmp_path / ".memory" / "office_brain.db", office_root=tmp_path, enable_neural=False)
    try:
        ops = OfficeOperationsEngine(store, roster_preset="modular_v5")
        ops.enable_role("content")
        assert doc_moc(ops.conn, MOC_DA_CHUYEN) is None  # công ty cũ: chưa chuyển
        kq = chuyen_du_lieu_phieu(ops)
        assert kq["da_chuyen"] == 1
        row = ops.conn.execute("SELECT draft_output FROM office_tasks WHERE task_code = '261207-14j'").fetchone()
        assert "thanh-pham/261207-14d/final-v3.mp4" in row[0]
        txt = _tep(tmp_path, "261207-14j").read_text(encoding="utf-8")
        assert la_tep_sao(txt) and "thanh-pham/261207-14d/final-v3.mp4" in txt.split("## Kết quả\n", 1)[1]
        assert [f["duong_dan"] for f in list_task_files(tmp_path, "261207-14j")["ket_qua"]] == [
            "thanh-pham/261207-14d/final-v3.mp4"
        ]
    finally:
        store.close()


def test_khuon_tep_sao_khop_mau() -> None:
    raw = (TPL / "forms" / "phieu-viec.md").read_bytes()
    assert not raw.startswith(b"\xef\xbb\xbf")
    txt = raw.decode("utf-8")
    assert unicodedata.is_normalized("NFC", txt) and "\r" not in txt
    dong = txt.split("\n")
    assert dong[0].startswith("Máy chủ sinh tệp này; không viết tay")
    i = dong.index("---")
    j = dong.index("---", i + 1)
    assert list(yaml.safe_load("\n".join(dong[i + 1 : j]))) == list(KHOA_TEP_SAO)
    assert [d[3:] for d in dong if d.startswith("## ")] == list(DAU_MUC_TEP_SAO)
    for tok in ("<mã phiếu phòng><a-z>", "261130-09a"):
        assert tok in txt, tok


def _doc(rel: str) -> str:
    raw = (TPL / rel).read_bytes()
    assert not raw.startswith(b"\xef\xbb\xbf"), rel
    txt = raw.decode("utf-8")
    assert unicodedata.is_normalized("NFC", txt), rel
    return txt


def test_luat_moi() -> None:
    luat = _doc("LUAT-CHUNG.md")
    muc5 = luat.split("\n## 5.", 1)[1].split("\n## 6.", 1)[0]
    for ten in CONG_CU_PHIEU:
        assert f"`{ten}`" in muc5, ten
    for tok in ("bản sao", "Không có việc.", "[ĐÁNH THỨC #", "`tao_viec_con`", "ma_phien"):
        assert tok in muc5, tok
    assert "liệt kê lại `tasks/`" not in luat
    for tok in ("261130-09a", "261130-09b", "hỏi theo mục 12", "Giờ hiện tại", "**Các lúc khác hỏi bằng biểu mẫu**",
                "AskUserQuestion", "KẸT THIEU_CONG_CU", "owner_approvals", "không cần phiếu riêng trong DECISIONS.md"):
        assert tok in luat, tok

    for vai in VAI_7_BUOC:
        ho_so = _doc(f"agents/{vai}.md")
        assert "phiếu chỉ đổi bằng công cụ phiếu" in ho_so, vai
        assert (
            "Làm đúng 7 bước ở mục 5 của `CLAUDE.md`; phiếu chỉ đổi bằng công cụ phiếu (bảng đối chiếu ở mục 5). "
            "Riêng với vai này:"
        ) in ho_so, vai
    for vai in ("leader", "sale-cskh", "san-pham-dao-tao"):
        assert "`cham_cheo`" in _doc(f"agents/{vai}.md"), vai
    assert "nộp bằng `nop_ket_qua`" in _doc("agents/san-xuat.md")

    ceo = _doc("agents/ceo.md")
    giao = ceo.split("\n## Giao việc", 1)[1].split("\n## ", 1)[0]
    assert "tao_viec_con" in giao and "Tạo phiếu từ `forms/phieu-viec.md`" not in giao
    assert "phieu_cha" in giao and "can_ban_giao" in giao
    for tok in ("`Duyệt <mã>`", "Hỏi chủ theo mục 12 của `CLAUDE.md`", "`viec_cho_chu`", "không có công cụ chạy lệnh",
                "Chạy lệnh ở đâu", "disallowedTools: Bash, NotebookEdit"):
        assert tok in ceo, tok

    nhan_vai = _doc("skills/nhan-vai/SKILL.md")
    for tok in ("phieu_cua_toi", "nop_ket_qua", "Không có việc.", "[ĐÁNH THỨC #", "binh_luan",
                'dòng "Giờ hiện tại" của hook', "261205-01a", "giữ nguyên mã đó",
                "không ghi đè thành `chưa có dữ liệu`", "`subagent_type` là tên vai"):
        assert tok in nhan_vai, tok
    truong_phong = _doc("skills/truong-phong/SKILL.md")
    for tok in ("tao_viec_con", "cham_cheo", "nop_ket_qua", "`261205-01a`", "`261205-01b`",
                "Mã phiếu con là mã phiếu phòng cộng một chữ"):
        assert tok in truong_phong, tok
    # Chủ duyệt ở Hộp thư hoặc gõ trong đoạn chat CEO (docs/36); vai không tự đặt trạng thái.
    assert "Hộp thư" in luat and "Hộp thư" in nhan_vai and "chủ nhắn số, gõ `Duyệt <mã>` hoặc bấm nút" in ceo
    assert "Chỉ lời duyệt của chủ trong chat" not in luat
    assert "＠[CEO] sẽ mở cổng" not in nhan_vai
    assert "lời duyệt của chủ |" not in luat
    assert "Việc con đã xong hết" in luat and "ban-gop.md" in luat
    assert "tự `cham_cheo` được" in ceo
    assert "Máy chủ không tự đóng phiếu phòng của bạn" in truong_phong
    san_xuat = _doc("agents/san-xuat.md")
    assert "Đặt `CHỜ DUYỆT` kèm số tín dụng" not in san_xuat
    assert "`can_chu_duyet`" in san_xuat and "Hộp thư" in san_xuat
    for rel in ("agents/leader.md", "agents/social.md", "agents/sale-cskh.md", "agents/san-pham-dao-tao.md",
                "agents/so-lieu.md", "skills/cong-kiem-duyet/SKILL.md"):
        assert 'Mục "Chấm chéo" của phiếu' not in _doc(rel), rel
    truc_ban = _doc("skills/truc-ban/SKILL.md")
    assert "[ĐÁNH THỨC #" in truc_ban
    dong = next(d for d in truc_ban.splitlines() if "[ĐÁNH THỨC #" in d and d.startswith("|"))
    for tok in ("send_message", "so-phien.md", "mo-doan-chat", "phieu_cua_toi", 'tra_loi_web(loai="tien_do")'):
        assert tok in dong, tok


def test_chi_chuyen_du_lieu_doc_tep_vao_bang() -> None:
    """Chỉ lần chuyển dữ liệu còn gọi bộ đọc tệp phiếu (`upsert_markdown_task_file`)."""
    goi = sorted(
        p.relative_to(REPO_ROOT / "src").as_posix()
        for p in (REPO_ROOT / "src" / "ai_office").rglob("*.py")
        if ".upsert_markdown_task_file(" in p.read_text(encoding="utf-8")
    )
    assert goi == ["ai_office/chuyen_phieu.py"]


# ---- Đợt sửa sau lượt kiểm Task 8 ----


def _bam(ops, ma: str) -> str | None:
    r = ops.conn.execute("SELECT bam FROM phieu_tep_bam WHERE ma_phieu = ?", (ma,)).fetchone()
    return None if r is None else str(r[0])


@pytest.mark.parametrize("chi_kiem", [True, False])
def test_sinh_lai_dong_thoi_khong_bao_nham(ops, tmp_path: Path, bao: list[str], chi_kiem: bool) -> None:
    """Tiến trình khác vừa ghi bản sao mới nhưng chưa commit mã băm: không được coi là tệp bị sửa ngoài."""
    from ai_office.phieu_tep import dong_bo_tep_phieu

    ma = _tao(ops)
    bam_cu = _bam(ops, ma)
    ops.conn.execute("UPDATE office_tasks SET title = 'Viết bài mới' WHERE task_code = ?", (ma,))
    ops.conn.commit()
    dong_bo_tep_phieu(ops, ma=ma)  # "tiến trình kia": ghi tệp mới và mã băm mới
    moi = _tep(tmp_path, ma).read_bytes()
    ops.conn.execute("UPDATE phieu_tep_bam SET bam = ? WHERE ma_phieu = ?", (bam_cu, ma))  # mã băm mới chưa commit
    ops.conn.commit()
    bao.clear()

    kq = dong_bo_tep_phieu(ops, chi_kiem=chi_kiem)

    assert kq["bi_sua"] == [] and bao == []
    assert not any(h["loai"] == "tep_bi_sua" for h in liet_ke_hoat_dong(ops.conn, ma))
    assert _tep(tmp_path, ma).read_bytes() == moi
    import hashlib

    assert _bam(ops, ma) == hashlib.sha256(moi).hexdigest()  # mã băm được ghi lại lặng lẽ


def test_khoa_tep_sao_giua_cac_tien_trinh(tmp_path: Path) -> None:
    """Khoá tệp sao chặn được mọi bộ mở tệp khác (tiến trình khác, luồng khác) tới khi người giữ nhả."""
    import threading
    import time

    from ai_office.phieu_tep import _khoa_tep_sao

    duong = tmp_path / "t.db.tep-sao.khoa"
    da_giu = threading.Event()

    def giu() -> None:
        with _khoa_tep_sao(duong):
            da_giu.set()
            time.sleep(0.4)

    t = threading.Thread(target=giu)
    t.start()
    assert da_giu.wait(5)
    t0 = time.monotonic()
    with _khoa_tep_sao(duong):
        cho = time.monotonic() - t0
    t.join()
    assert cho >= 0.25


def test_chuyen_lai_khong_doc_tep_bi_sua_vao_bang(ops, tmp_path: Path, bao: list[str]) -> None:
    """Sau khi lật chiều, tệp bị bỏ dòng ban_sao và đổi trang_thai không bao giờ được đọc vào phiếu đã có."""
    ma = tao_phieu_cua_chu(ops, tieu_de="Chạy quảng cáo Tết", nguoi_nhan="content", ngan_sach_vnd=500000)["task_code"]
    tep = _tep(tmp_path, ma)
    txt = tep.read_text(encoding="utf-8")
    assert "\ncan_chu_duyet: có\n" in txt
    sua = (
        txt.replace("ban_sao: có\n", "")
        .replace("trang_thai: MỚI", "trang_thai: XONG")
        .replace("can_chu_duyet: có", "can_chu_duyet: không")
    )
    tep.write_text(sua, encoding="utf-8")
    assert not la_tep_sao(sua)
    # Một tệp kiểu cũ mang mã mới hẳn vẫn được đọc vào (chỉ mã chưa có trong bảng).
    (tmp_path / "tasks" / "261201-77.md").write_text(
        "---\nma: 261201-77\nten: Việc cũ còn sót\ntrang_thai: MỚI\nnguoi_lam: content\nnguoi_cham: leader\n---\n\n"
        "# 261201-77 Việc cũ còn sót\n",
        encoding="utf-8",
    )

    thu = chuyen_du_lieu_phieu(ops, thu=True)
    assert thu["da_chuyen"] == 1 and thu["bo_qua_da_co"] == [f"{ma}.md"]
    kq = chuyen_du_lieu_phieu(ops)

    row = ops.conn.execute(
        "SELECT status, requires_ceo_approval, title FROM office_tasks WHERE task_code = ?", (ma,)
    ).fetchone()
    assert (row[0], row[1], row[2]) == ("not_started", 1, "Chạy quảng cáo Tết")
    moi = tep.read_text(encoding="utf-8")
    assert la_tep_sao(moi) and "\ntrang_thai: MỚI\n" in moi and "\ncan_chu_duyet: có\n" in moi
    assert any(h["loai"] == "tep_bi_sua" for h in liet_ke_hoat_dong(ops.conn, ma))
    assert kq["da_chuyen"] == 1
    assert ops.conn.execute("SELECT title FROM office_tasks WHERE task_code = '261201-77'").fetchone()[0] == (
        "Việc cũ còn sót"
    )


def test_cli_chuyen_lai_can_co(ops, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """Đã có mốc: lệnh chuyển dữ liệu từ chối nếu không có --them-ma-moi; có cờ thì không ghi đè phiếu đã có."""
    from ai_office import cli

    ma = _tao(ops)
    tep = _tep(tmp_path, ma)
    txt = tep.read_text(encoding="utf-8")
    tep.write_text(txt.replace("ban_sao: có\n", "").replace("trang_thai: MỚI", "trang_thai: XONG"), encoding="utf-8")
    capsys.readouterr()
    assert cli.main(["phieu", "chuyen-du-lieu", "--root", str(tmp_path)]) == 1
    kq = json.loads(capsys.readouterr().out)
    assert kq["ok"] is False and "--them-ma-moi" in kq["loi"]
    assert ops.conn.execute("SELECT status FROM office_tasks WHERE task_code = ?", (ma,)).fetchone()[0] == "not_started"
    assert cli.main(["phieu", "chuyen-du-lieu", "--them-ma-moi", "--root", str(tmp_path)]) == 0
    kq = json.loads(capsys.readouterr().out)
    assert kq["ok"] is True and kq["da_chuyen"] == 0
    assert ops.conn.execute("SELECT status FROM office_tasks WHERE task_code = ?", (ma,)).fetchone()[0] == "not_started"
    assert la_tep_sao(tep.read_text(encoding="utf-8"))


def test_moi_hook_chan_truoc_cong_cu_cho_toi_30_giay(tmp_path):
    """Hook PreToolUse quá trần thì Claude Code cho thao tác đi qua không kiểm: mọi hook chặn chờ đủ 30 giây (10/12/2026)."""
    from ai_office.workspace_manager import _build_claude_settings

    st = _build_claude_settings(REPO_ROOT, tmp_path)
    for g in st["hooks"]["PreToolUse"]:
        for h in g["hooks"]:
            assert h["timeout"] >= 30, g.get("matcher")


def test_cho_mcp_khoi_dong_va_hook_sau_cong_cu_du_lau(tmp_path):
    """VPS bận thì MCP văn phòng khởi động quá 30 giây: Claude Code phải chờ đủ lâu; hook chép hộp cuối lượt lên web cũng vậy."""
    from ai_office.workspace_manager import _build_claude_settings

    st = _build_claude_settings(REPO_ROOT, tmp_path)
    assert int(st["env"]["MCP_TIMEOUT"]) >= 120000
    for g in st["hooks"]["PostToolUse"]:
        for h in g["hooks"]:
            assert h["timeout"] >= 30, g.get("matcher")
