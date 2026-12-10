# -*- coding: utf-8 -*-
"""Tạo GIỌNG ĐỌC ngoài công cụ video, bằng dịch vụ giọng miễn phí edge-tts (cần mạng và `pip install edge-tts`).

Dùng khi: công cụ video không đọc/khớp môi được ngôn ngữ của bạn (làm clip CÂM rồi lồng tiếng), hoặc bạn muốn giọng đọc ngoài hình
nhất quán cả video. Giọng này không khớp môi nhân vật: chọn cảnh không cận miệng, cảnh tay/vật, cảnh ngoài hình.
Ngôn ngữ khác tiếng Việt: dùng --liet-ke-giong <mã ngôn ngữ> (ví dụ en, ja) để chọn giọng.

Đầu vào lời đọc (một trong ba):
    --text "Câu cần đọc."                 một câu
    --file loi.txt                        mỗi dòng một đoạn (id tự đặt c01, c02, ...)
    --file loi.json                       [{"id": "c1", "text": "...", "rate": "+8%", "pitch": "+0Hz", "voice": "vi-VN-HoaiMyNeural"}, ...]
Ra thư mục -o: <id>.mp3 cho từng đoạn và giong.json (id, lời, tệp, độ dài giây). Thêm --noi-lien để ghép tất cả
thành giong-noi-lien.wav (có khoảng lặng giữa các đoạn) kèm mốc từng đoạn trong giong.json.

Mẹo: viết SỐ thành chữ trong lời đọc (script cảnh báo khi thấy chữ số); tốc độ +0% là tự nhiên, +8..+15% là nhịp quảng cáo;
muốn mốc từng TỪ để đặt phụ đề thì chạy tiếp moc_tu.py trên giong-noi-lien.wav.
Giọng khác (dịch vụ trả phí hoặc người thật thu): bỏ qua script này, đưa tệp âm thanh vào bước dựng như bình thường.

Ví dụ:
    python tao_giong.py --liet-ke-giong vi
    python tao_giong.py -o giong/ --text "Quán sách nhỏ, cà phê thơm, chỗ ngồi yên tĩnh."
    python tao_giong.py -o giong/ --file loi.json --giong vi-VN-HoaiMyNeural --noi-lien --lang 0.4

Cần: ffmpeg (đo độ dài, ghép), numpy (chỉ khi --noi-lien), edge-tts.
Mã thoát: 0 = xong; 1 = lỗi; 2 = sai tham số.
"""
from __future__ import annotations

import asyncio
import json
import os
import re
import socket
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True      # không để __pycache__ cạnh script
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _chung as C  # noqa: E402

C.dung_utf8()
edge_tts = C.nhap_tuy_chon("edge_tts")
np = C.nhap_tuy_chon("numpy")

GIONG_MAC_DINH = "vi-VN-HoaiMyNeural"   # nữ; nam: vi-VN-NamMinhNeural

# Lỗi mạng / WebSocket của edge-tts (1006, hết giờ, mất kết nối) thường chỉ tạm thời: thử lại 3 lần, chờ 5, 15, 45 giây.
CHO_THU_LAI = (5, 15, 45)
# Cả lượt chạy (mọi đoạn, kể cả thời gian chờ) phải xong trong trần 900 giây của `ai-office video run tao_giong.py`;
# chừa 60 giây cho đo độ dài và ghép. Hết giờ thì dừng thử lại và báo lỗi tạm thời.
GIOI_HAN_GIAY = 840
MOI_LAN_TOI_DA = 120  # một lần gọi edge-tts cho một đoạn quá chừng này coi như treo mạng (lỗi tạm thời)
_ngu = asyncio.sleep
_dong_ho = time.monotonic
_DAU_HIEU_MANG = ("1006", "timed out", "timeout", "connection reset", "connection aborted", "connection closed",
                  "connection refused", "cannot connect", "websocket", "network", "temporarily", "server disconnected",
                  "getaddrinfo", "name resolution")


class TepRaRong(RuntimeError):
    """edge-tts chạy xong mà tệp ra rỗng: dịch vụ ngắt giữa chừng, coi là lỗi tạm thời."""


def la_loi_tam_thoi(e):
    """Lỗi mạng hay lỗi tạm thời của dịch vụ giọng (đáng thử lại). Lỗi tham số, lỗi tệp trên máy thì không."""
    if isinstance(e, (TepRaRong, TimeoutError, asyncio.TimeoutError, ConnectionError, socket.gaierror, socket.timeout)):
        return True
    if isinstance(e, (ValueError, TypeError, KeyError, AttributeError, PermissionError, FileNotFoundError,
                      IsADirectoryError, NotADirectoryError)):
        return False
    for lop in type(e).__mro__:
        if str(getattr(lop, "__module__", "")).split(".")[0] in ("aiohttp", "edge_tts"):
            ma = getattr(e, "status", None)
            # 4xx (trừ 408 hết giờ, 429 quá tải) là yêu cầu sai, thử lại cũng vậy
            return not (isinstance(ma, int) and 400 <= ma < 500 and ma not in (408, 429))
    chu = str(e).lower()
    return any(k in chu for k in _DAU_HIEU_MANG)


def doc_loi(a):
    """Trả danh sách đoạn [{id, text, rate, pitch, voice}]."""
    if a.text:
        return [{"id": "c01", "text": a.text}]
    if not a.file:
        C.loi("Thiếu lời đọc: dùng --text \"...\" hoặc --file loi.txt|loi.json. Xem: python tao_giong.py --help")
    C.phai_co_tep(a.file, "tệp lời đọc")
    p = Path(a.file)
    if p.suffix.lower() == ".json":
        try:
            j = json.loads(p.read_text(encoding="utf-8"))
        except ValueError as e:
            C.loi("JSON lỗi: %s" % e)
        if isinstance(j, dict):
            j = j.get("doan") or j.get("segments") or j.get("loi") or []
        ds = []
        for i, d in enumerate(j, 1):
            if isinstance(d, str):
                d = {"text": d}
            if not str(d.get("text", "")).strip():
                C.canh_bao("Đoạn %d trống, bỏ qua." % i)
                continue
            d = dict(d)
            d.setdefault("id", "c%02d" % i)
            ds.append(d)
        return ds
    dong = [x.strip() for x in p.read_text(encoding="utf-8").splitlines() if x.strip()]
    return [{"id": "c%02d" % i, "text": t} for i, t in enumerate(dong, 1)]


def kiem_loi(ds):
    for d in ds:
        t = d["text"]
        if re.search(r"\d", t):
            C.canh_bao("Đoạn '%s' có chữ số: giọng đọc dễ đọc sai số; hãy viết thành chữ (\"hai mươi tư\", \"một trăm phần trăm\")." % d["id"])
        if re.search(r"[%/&@#]|—|–", t):
            C.canh_bao("Đoạn '%s' có ký hiệu (%% / & @ # hoặc gạch dài): nên viết thành chữ hoặc bỏ." % d["id"])
        so_chu = len(t.split())
        d["_so_chu"] = so_chu


async def tao_mot(d, giong, rate, pitch, ra):
    comm = edge_tts.Communicate(d["text"], d.get("voice") or giong, rate=d.get("rate") or rate, pitch=d.get("pitch") or pitch)
    await comm.save(str(ra))


def _bao_loi_tam_thoi(d, e, so_lan, het_gio=False):
    nang = (C.cach_cai_van_phong("giong-doc") if C.trong_van_phong_ai()
            else "nâng cấp:  pip install -U edge-tts")
    C.loi("edge-tts không tạo được đoạn '%s' sau %d lần%s (%s).\n"
          "  Đây là lỗi mạng hoặc lỗi tạm thời của dịch vụ giọng: chạy lại lệnh sau ít phút thường được. Nếu phải báo Kẹt,"
          " ghi ly_do bắt đầu bằng TAM_THOI: để hệ thống tự thử lại sau 30 phút (không phải CHO_CHU).\n"
          "  Nếu lỗi là 403: kiểm giờ của máy (mã xác thực tính theo giờ) rồi thử lại; vẫn lỗi là dịch vụ đổi cách xác thực,"
          " bản edge-tts cũ không còn chạy -> %s"
          % (d["id"], so_lan, " (hết trần thời gian %d giây)" % GIOI_HAN_GIAY if het_gio else "", str(e)[:160], nang))


async def tao_tat_ca(ds, giong, rate, pitch, thu_muc):
    bat_dau = _dong_ho()
    for d in ds:
        ra = thu_muc / (d["id"] + ".mp3")
        lan = 0
        while True:
            lan += 1
            try:
                con = GIOI_HAN_GIAY - (_dong_ho() - bat_dau)
                if con <= 0:
                    _bao_loi_tam_thoi(d, TimeoutError("hết thời gian"), lan - 1, het_gio=True)
                await asyncio.wait_for(tao_mot(d, giong, rate, pitch, ra), timeout=min(MOI_LAN_TOI_DA, con))
                if ra.exists() and ra.stat().st_size > 0:
                    break
                raise TepRaRong("tệp ra rỗng")
            except Exception as e:
                if not la_loi_tam_thoi(e):
                    C.loi("edge-tts lỗi ở đoạn '%s', không phải lỗi mạng nên không thử lại: %s: %s\n"
                          "  Kiểm tên giọng (--giong), tốc độ (--toc-do), cao độ (--cao-do) và lời đọc của đoạn này."
                          % (d["id"], type(e).__name__, str(e)[:160]))
                if lan > len(CHO_THU_LAI):
                    _bao_loi_tam_thoi(d, e, lan)
                cho = CHO_THU_LAI[lan - 1]
                if _dong_ho() - bat_dau + cho > GIOI_HAN_GIAY:
                    _bao_loi_tam_thoi(d, e, lan, het_gio=True)
                C.canh_bao("Đoạn '%s' lỗi mạng lần %d (%s), chờ %d giây rồi thử lại." % (d["id"], lan, str(e)[:80], cho))
                await _ngu(cho)
        d["tep"] = ra.name


def noi_lien(ds, thu_muc, lang):
    """Ghép các đoạn thành giong-noi-lien.wav 48 kHz mono, có khoảng lặng `lang` giây; ghi mốc vào từng đoạn."""
    C.yeu_cau("numpy", np, "--noi-lien")
    sr = 48000
    khoi, t = [], 0.0
    for d in ds:
        x = C.doc_am(str(thu_muc / d["tep"]), sr=sr, kenh=1)
        d["bat_dau"] = round(t, 3)
        d["ket_thuc"] = round(t + len(x) / sr, 3)
        khoi.append(x)
        khoi.append(np.zeros(int(lang * sr), dtype=x.dtype))
        t += len(x) / sr + lang
    y = np.concatenate(khoi[:-1]) if len(khoi) > 1 else khoi[0]
    ra = thu_muc / "giong-noi-lien.wav"
    C.ghi_wav(str(ra), y, sr)
    return ra


def main():
    ap = C.tao_parser(__doc__)
    ap.add_argument("-o", "--ra", metavar="THƯ_MỤC", help="thư mục ra (mp3 từng đoạn + giong.json)")
    ap.add_argument("--text", help="một câu cần đọc")
    ap.add_argument("--file", metavar="LỜI.txt|LỜI.json", help="tệp lời đọc")
    ap.add_argument("--giong", default=GIONG_MAC_DINH, help="tên giọng (mặc định %s); xem --liet-ke-giong" % GIONG_MAC_DINH)
    ap.add_argument("--toc-do", default="+0%", help="tốc độ, ví dụ +10%% hoặc -5%% (mặc định +0%%)")
    ap.add_argument("--cao-do", default="+0Hz", help="cao độ, ví dụ +20Hz (sáng) hoặc -10Hz (trầm); mặc định +0Hz")
    ap.add_argument("--noi-lien", action="store_true", help="ghép các đoạn thành giong-noi-lien.wav")
    ap.add_argument("--lang", type=float, default=0.4, help="khoảng lặng giữa các đoạn khi --noi-lien, giây (mặc định 0,4)")
    ap.add_argument("--liet-ke-giong", nargs="?", const="vi", metavar="NGÔN_NGỮ", help="in danh sách giọng của ngôn ngữ (mặc định vi) rồi thoát")
    a = ap.parse_args()

    C.yeu_cau("edge-tts", edge_tts, "tao_giong.py")
    if a.liet_ke_giong:
        try:
            gs = asyncio.run(edge_tts.list_voices())
        except Exception as e:
            C.loi("Không lấy được danh sách giọng (cần mạng): %s" % str(e)[:120])
        pre = a.liet_ke_giong.lower()
        for g in sorted(gs, key=lambda x: x["ShortName"]):
            if g["Locale"].lower().startswith(pre):
                C.in_("  %-28s %-7s %s" % (g["ShortName"], g.get("Gender", ""), g["Locale"]))
        return
    C.can_ffmpeg()
    if not a.ra:
        C.loi("Thiếu -o THƯ_MỤC.")
    ds = doc_loi(a)
    if not ds:
        C.loi("Không có đoạn lời nào để đọc.")
    kiem_loi(ds)
    thu_muc = Path(a.ra)
    thu_muc.mkdir(parents=True, exist_ok=True)

    asyncio.run(tao_tat_ca(ds, a.giong, a.toc_do, a.cao_do, thu_muc))
    tong = 0.0
    for d in ds:
        d["giay"] = round(C.thoi_luong(str(thu_muc / d["tep"])), 3)
        d["chu_moi_giay"] = round(d["_so_chu"] / d["giay"], 2) if d["giay"] else None
        tong += d["giay"]
        d.pop("_so_chu", None)
        C.in_("  %-6s %5.2f s  %4.1f chữ/giây  %s" % (d["id"], d["giay"], d["chu_moi_giay"] or 0, d["text"][:60]))
    ra_noi = None
    if a.noi_lien:
        ra_noi = noi_lien(ds, thu_muc, a.lang)
    C.ghi_json(str(thu_muc / "giong.json"), {"giong": a.giong, "toc_do": a.toc_do, "cao_do": a.cao_do, "tong_giay": round(tong, 3),
                                              "noi_lien": ra_noi.name if ra_noi else None, "doan": ds})
    C.in_("Xong: %d đoạn, tổng %.1f giây -> %s" % (len(ds), tong, thu_muc / "giong.json"))
    if ra_noi:
        C.in_("Giọng nối liền: %s" % ra_noi)


if __name__ == "__main__":
    main()
