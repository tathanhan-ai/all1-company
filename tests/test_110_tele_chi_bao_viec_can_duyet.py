"""Telegram báo đủ mọi việc web đang chờ chủ (`viec_cho_chu`), đúng danh sách web đang hiện (chủ dặn 14/12/2026)."""
from __future__ import annotations

import datetime as dt
import json
from pathlib import Path
from typing import Any

import pytest

from ai_office import so_duyet, viec_cho_chu as vcc
from ai_office.bai_tuan import VN_TZ, content_hash_hien_thi, load_week
from ai_office.desktop_notices import record_notice
from ai_office.memory_store import OfficeMemoryStore
from ai_office.office_ops import OfficeOperationsEngine

NOW = dt.datetime(2026, 12, 14, 9, 0, tzinfo=VN_TZ)


@pytest.fixture()
def ops(tmp_path: Path):
    ws = tmp_path / "ws"
    ws.mkdir()
    store = OfficeMemoryStore(db_path=ws / ".memory" / "office_brain.db", office_root=ws, enable_neural=False)
    yield OfficeOperationsEngine(store, roster_preset="modular_v5")
    store.close()


def _lay(ops: Any, now: dt.datetime = NOW, **nguon: list[dict[str, Any]]) -> list[dict[str, str]]:
    return vcc.viec_cho_chu(
        ops, Path(ops.office_root), now,
        cau_hoi=lambda: nguon.get("cau_hoi", []), so_tay=lambda: nguon.get("so_tay", []),
        quyet_dinh=lambda: nguon.get("quyet_dinh", []),
    )


def _hoi(ops: Any, *cau: dict[str, Any], **kw: Any) -> None:
    ops.enqueue_question(session_id="s", role_slug="ceo", role_title="CEO", questions=list(cau), **kw)


def _cau(chu: str, header: str = "", *chon: str) -> dict[str, Any]:
    return {"question": chu, "header": header, "options": [{"label": c} for c in (chon or ("Có", "Không"))]}


def test_cau_hoi_va_xin_quyen(ops) -> None:
    _hoi(ops, _cau("Bài 01/12 xử lý thế nào?", "", "Sửa", "Gỡ bài"), _cau("Còn bài kia?"))
    _hoi(ops, _cau("Media xin chạy lệnh trên máy: dựng clip\nffmpeg -i bi-mat.mp4", "Xin quyền", "Cho phép một lần", "Từ chối"))
    quyen, hoi = _lay(ops, cau_hoi=ops.list_open_questions())
    assert quyen["loai"] == "xin_quyen" and "dựng clip" in quyen["tieu_de"] and "ffmpeg" not in quyen["tieu_de"]
    assert "ffmpeg" in quyen["cau_hoi"]["questions"][0]["question"]  # thẻ xin quyền phải hiện nguyên văn lệnh
    assert len(hoi["cau_hoi"]["questions"]) == 2
    assert hoi["tieu_de"] == "CEO: Bài 01/12 xử lý thế nào? (và 1 câu nữa)" and hoi["chi_tiet"] == "Chọn: Sửa / Gỡ bài"


def test_so_tay_chi_trang_cho_xac_nhan_va_doi_ban_thi_doi_khoa(ops) -> None:
    trang = {"page_name": "san-pham.md", "title_vi": "Sản phẩm", "content_state": "pending_review", "ma_ban": "a1"}
    (a,) = _lay(ops, so_tay=[trang, {**trang, "page_name": "x.md", "content_state": "approved"}])
    (b,) = _lay(ops, so_tay=[{**trang, "ma_ban": "a2"}])
    assert a["tieu_de"] == "Sản phẩm" and a["khoa"] != b["khoa"]


def _phieu(ops: Any, ma: str, trang_thai: str, **cot: Any) -> None:
    ops.conn.execute(
        "INSERT INTO office_tasks (task_code, goal_title, title, assignee_slug, reviewer_slug, status, created_at, updated_at) "
        "VALUES (?, 'm', ?, 'content', 'leader', ?, 'x', 'x')", (ma, f"Việc {ma}", trang_thai),
    )
    for c, v in cot.items():
        ops.conn.execute(f"UPDATE office_tasks SET {c} = ? WHERE task_code = ?", (v, ma))
    ops.conn.commit()


def test_phieu_ket_can_chu_va_phieu_cho_duyet(ops) -> None:
    _phieu(ops, "261214-01", "blocked", blocked_reason="CHO_CHU: cần đăng nhập Google Flow")
    _phieu(ops, "261214-02", "awaiting_ceo", decision_id="DEC-261214-02")
    _phieu(ops, "261214-03", "awaiting_ceo")
    _phieu(ops, "261214-04", "in_progress")
    ket, ket_qua = _lay(ops, quyet_dinh=[{"decision_id": "DEC-261214-02", "state": "pending"}])
    assert ket["loai"] == "can_chu" and ket["chi_tiet"] == "cần đăng nhập Google Flow"
    assert ket_qua["loai"] == "ket_qua" and "261214-03" in ket_qua["tieu_de"]  # 02 đã có thẻ Làn Đỏ kèm nút


def test_hop_dang_cho_o_may(ops) -> None:
    record_notice(Path(ops.office_root) / ".memory" / "office_brain.db", session_id="s1", kind="permission_prompt", message="Cho phép?")
    (v,) = _lay(ops)
    assert v["loai"] == "o_may" and "Hộp xin quyền" in v["tieu_de"]


def test_de_xuat_ky_nang_khong_trung_the_lan_do(ops, monkeypatch: pytest.MonkeyPatch) -> None:
    ds = [
        {"proposal_code": "P1", "summary_title": "Thêm luật A", "status": "pending", "decision_id": "RED-SKILL-001"},
        {"proposal_code": "P2", "summary_title": "Thêm luật B", "status": "pending", "decision_id": None},
    ]
    monkeypatch.setattr("ai_office.skill_evolution.list_skill_proposals", lambda _c, **_k: ds)
    (v,) = _lay(ops, quyet_dinh=[{"decision_id": "RED-SKILL-001", "state": "pending"}])
    assert (v["loai"], v["tieu_de"]) == ("ky_nang", "Thêm luật B")


def test_len_cap(ops, monkeypatch: pytest.MonkeyPatch) -> None:
    du = {"du_dieu_kien": True, "chu_duyet": True, "toi": 4}
    monkeypatch.setattr(ops, "get_trust_roster", lambda: [
        {"agent_slug": "content", "display_name": "Content", "len_cap": du},
        {"agent_slug": "media", "display_name": "Media", "len_cap": {**du, "chu_duyet": False}},
        {"agent_slug": "ceo", "display_name": "CEO", "len_cap": None},
    ])
    (v,) = _lay(ops)
    assert v["tieu_de"] == "Content lên Lv.4"


def _lo(ws: Path, tuan: str, *bai: tuple[str, str]) -> None:
    d = ws / "campaigns" / f"tuan-{tuan}"
    d.mkdir(parents=True, exist_ok=True)
    (d / "a.png").write_bytes(b"x")
    ds = [
        {"ma_bai": ma, "tuan": tuan, "gio_dang": gio, "loai": "anh", "chu_thich": f"Chữ của {ma}\nDòng hai",
         "tep": [f"campaigns/tuan-{tuan}/a.png"], "ma_phieu": "", "mau": "xanh", "ly_do": []}
        for ma, gio in bai
    ]
    (d / "lo-bai.json").write_text(json.dumps({"tuan": tuan, "bai": ds}, ensure_ascii=False), encoding="utf-8")


def test_bai_fanpage_cho_dong_y(ops) -> None:
    ws = Path(ops.office_root)
    _lo(ws, "2026-12-14", ("T1214-01", "2026-12-16T20:00:00+07:00"), ("T1214-02", "2026-12-13T20:00:00+07:00"))
    (v,) = _lay(ops)
    assert v["loai"] == "bai" and v["tieu_de"] == "Thứ Tư, 8 giờ tối: Chữ của T1214-01"  # bài quá giờ không báo
    b = next(x for x in load_week(ws, dt.date(2026, 12, 14)) if x.ma_bai == "T1214-01")
    so_duyet.record(ops.conn, ma_bai=b.ma_bai, ma_bam=content_hash_hien_thi(ws, b), hanh_dong="dong_y", ghi_chu="",
                    giay_xem=9, da_xac_nhan_gia=False, nguon="web", now=NOW)
    assert _lay(ops) == []


def test_lo_tuan_sau_bao_ngay_khi_co_va_bai_sua_thi_bao_lai(ops) -> None:
    ws = Path(ops.office_root)
    _lo(ws, "2026-12-21", ("T1221-01", "2026-12-22T20:00:00+07:00"))
    (a,) = _lay(ops)  # mới thứ Hai tuần trước: web đã bật bài này lên
    d = ws / "campaigns" / "tuan-2026-12-21" / "lo-bai.json"
    d.write_text(d.read_text(encoding="utf-8").replace("Chữ của", "Bản sửa của"), encoding="utf-8")
    (b,) = _lay(ops)
    assert a["khoa"] != b["khoa"] and "Bản sửa của" in b["tieu_de"]


def test_mot_nguon_hong_khong_lam_cam_nguon_khac(ops, monkeypatch: pytest.MonkeyPatch) -> None:
    def hong(*_a: Any, **_k: Any) -> Any:
        raise RuntimeError("hỏng")

    monkeypatch.setattr(vcc, "_bai", hong)
    monkeypatch.setattr(ops, "get_trust_roster", hong)
    _hoi(ops, _cau("Làm tiếp không?"))
    assert [v["loai"] for v in _lay(ops, cau_hoi=ops.list_open_questions())] == ["cau_hoi"]
