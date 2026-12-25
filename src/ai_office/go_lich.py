"""Gỡ một bài đang hẹn khỏi lịch Facebook (`ai_office.go_lich`), chung cho nút trên web, lệnh của chủ trong chat và người gác.

Gỡ gồm hai việc, thiếu một là hỏng (all1 24/12/2026: CEO tự chuyển bài cũ về bản nháp theo lời chủ, sổ đăng vẫn ghi bài cũ
đang hẹn, nên bài thay cùng giờ đã được đồng ý mà nằm im không ai báo):

1. Lời "bỏ" của chủ vào sổ duyệt. Thiếu nó thì gỡ xong máy lại hẹn chính bài cũ, vì lời đồng ý cũ còn hiệu lực.
2. Vai Đăng bài chuyển bài về bản nháp trên Facebook, kiểm lại, rồi ghi `go_khoi_lich` vào sổ đăng.
"""
from __future__ import annotations

import sqlite3
from datetime import datetime
from pathlib import Path

from . import so_duyet
from .bai_tuan import BaiDang, gio_bang_chu
from .desktop_bridge import enqueue_web_instruction, gui_rieng_vai


def loi_go_mot_bai(bai: BaiDang, ma_bam: str) -> str:
    """Lệnh cho vai Đăng bài gỡ đúng một bài đã hẹn trên Facebook.

    Gỡ là chuyển về bản nháp, không phải xoá (12/12/2026): xoá là vĩnh viễn nên Claude luôn dừng lại đòi chủ gõ xác nhận
    trong đoạn chat, thành ra chủ bấm gỡ trên web rồi vẫn phải mở app; bản nháp lấy lại được nên không cần.
    """
    dong_dau = next((d.strip() for d in str(bai.chu_thich or "").splitlines() if d.strip()), "")[:120]
    return (
        f"Chủ bảo gỡ bài {bai.ma_bai} (hẹn {gio_bang_chu(bai.gio_dang)}) khỏi lịch: "
        "chủ không muốn bài này lên Facebook nữa và đã bỏ bài trong sổ duyệt.\n"
        "1. Mở Meta Business Suite của Fanpage, mục Nội dung (Content), thẻ Đã lên lịch (Scheduled).\n"
        f"2. Tìm đúng bài hẹn {gio_bang_chu(bai.gio_dang)}"
        + (f", chữ đầu: \"{dong_dau}\"" if dong_dau else "")
        + ". Chỉ gỡ bài này, không đụng bài hẹn nào khác. Không thấy trong Đã lên lịch mà Drafts có đúng bài này (cùng chữ "
        "đầu) thì bài đã được chuyển từ trước: không bấm gì, sang thẳng bước 4.\n"
        f"3. Gọi dang_bai_go_kiem(ma_bai=\"{bai.ma_bai}\"): sổ duyệt cho biết chính chủ đã bảo gỡ bài này "
        "(duoc_go). Chỉ khi duoc_go là true: mở menu ... của bài, Manage post (Quản lý bài viết), chọn Move to Drafts "
        "(Chuyển thành bản nháp). Không chọn Delete post: bản nháp lấy lại được nên không cần chủ xác nhận thêm, còn xoá "
        "thì không. Không thấy mục Move to Drafts, thấy hai bài giống nhau hoặc không chắc đúng bài thì dừng, báo lại bằng "
        "tra_loi_web và không bấm gì.\n"
        "4. Kiểm ở Planner (Lịch nội dung), đúng tuần của bài: ô ngày đó không còn bài này và bài có trong Drafts là đã gỡ "
        "xong, kể cả khi thẻ Scheduled còn một dòng đỏ \"Failed to publish\" (danh sách hiển thị sót, không bấm gì vào dòng "
        "đó). Planner còn bài thì dừng và báo lại. Gỡ xong: "
        f"gọi dang_bai_ghi_so(ma_bai=\"{bai.ma_bai}\", ma_bam=\"{ma_bam}\", trang_thai=\"go_khoi_lich\"), "
        "rồi báo chủ bằng tra_loi_web."
    )


def giao_dang_bai(conn: sqlite3.Connection, bai: BaiDang, ma_bam: str) -> int:
    """Giao thẳng vai Đăng bài gỡ bài; trả mã lệnh. Lời "bỏ" của chủ phải có trong sổ duyệt từ trước."""
    text = loi_go_mot_bai(bai, ma_bam)
    inbox_id = enqueue_web_instruction(
        conn, text, kind="chi_dao", meta={"ma_bai": bai.ma_bai, "nguon": "chu-go-khoi-lich"}, target_role="dang-bai"
    )
    gui_rieng_vai(conn, "dang-bai", inbox_id, text)
    return inbox_id


def ten_bai(bai: BaiDang, dai: int = 60) -> str:
    """Tên bài để chủ nhận ra: dòng chữ đầu, không phải mã."""
    dong = next((" ".join(d.split()) for d in str(bai.chu_thich or "").splitlines() if d.strip()), "")
    return f"“{dong if len(dong) <= dai else dong[: dai - 1].rstrip() + '…'}”" if dong else bai.ma_bai


def buoc_tiep_ket_gio(conn: sqlite3.Connection, root: Path, bai: BaiDang, now: datetime) -> tuple[str, str] | None:
    """(câu cho chủ, việc CEO làm tiếp) khi bài khác đang giữ đúng giờ đăng của `bai`; None khi giờ còn trống."""
    giu = so_duyet.bai_giu_gio(conn, root, bai, now)
    if giu is None:
        return None
    cu, dang_go = giu
    if dang_go:
        return (
            f"Bài cũ {cu.ma_bai} cùng giờ đang được gỡ khỏi lịch Facebook, gỡ xong thì máy tự hẹn bài {bai.ma_bai}.",
            "Không phải làm gì thêm: Đăng bài gỡ xong thì bài này tự vào lượt hẹn giờ.",
        )
    return (
        f"Chưa vào lịch được: bài cũ {cu.ma_bai} còn giữ đúng giờ này trên lịch Facebook, mỗi giờ chỉ hẹn một bài.",
        f"Chủ đã bảo thay hay gỡ bài cũ thì gọi lam_theo_lenh(loai=\"bac_bo\", ma=\"{cu.ma_bai}\") ngay trong lượt này, kể cả "
        "khi bài đã được chuyển về bản nháp trên Facebook. Chủ chưa nói thì hỏi một câu: gỡ bài cũ để đăng bài mới, hay đổi "
        "giờ bài mới?",
    )
