# -*- coding: utf-8 -*-
"""Dựng VIDEO KHUNG DỌC (mặc định 1080 × 1920) bằng MỘT lệnh FFmpeg từ tệp huong-dan-dung.json.

Không Node, không trình duyệt, không giấy phép trả phí (docs/26). Video gồm: nền màu; các cảnh trong vùng hình
(ảnh tĩnh phóng chậm hoặc ô màu), chuyển cảnh mờ dần; tiêu đề, phụ đề, tên kênh, chữ phụ (vẽ bằng phụ đề ASS với
phông đóng kèm trong `phong-chu/`, đủ dấu tiếng Việt); thanh tiến trình; logo; giọng đọc chuẩn độ to.

Tệp JSON (đường dẫn trong tệp tính từ thư mục chứa tệp JSON), ví dụ rút gọn:
  {"khung": "1080x1920", "fps": 30, "nen": "#F8FAF7",
   "vung": {"tieu_de": {"y": [288, 480], "phong": "Be Vietnam Pro", "dam": true, "co": 76, "mau": "#1F2937"},
            "hinh": {"y": [480, 1056]},
            "phu_de": {"y": [1056, 1200], "phong": "Noto Sans", "co": 60, "mau": "#1F2937", "vien": "#FFFFFF"},
            "ten_kenh": {"y": [1200, 1248], "x": 64, "co": 36, "mau": "#1F2937"},
            "tien_trinh": {"y": [280, 288], "mau": "#047857"}},
   "tieu_de": "Rep chậm là khách chê", "ten_kenh": "all1vn",
   "canh": [{"tu": 0, "den": 12, "hinh": "hinh/hinh-1.png", "phong_to": [1.0, 1.1], "chuyen": "mo-dan", "giay_chuyen": 0.5},
            {"tu": 12, "den": 20, "nen": "#047857"}],
   "chu_phu": [{"tu": 12.5, "den": 20, "chu": "Fanpage", "y": 700}],
   "logo": {"tep": "logo.png", "tu": 36.5, "cao": 240},
   "giong": "giong/giong-noi-lien.wav", "phu_de": "phu-de-khop.srt"}
Phông của thương hiệu không đóng kèm: đặt "thu_muc_phong": "<thư mục có tệp .ttf/.otf>"; tên phông trong "vung" phải là
TÊN HỌ ghi trong tệp phông (ví dụ "Montserrat"). Không có thư mục đó thì phông lạ được thay bằng Be Vietnam Pro, kèm cảnh báo.
Cảnh: "hinh" (ảnh) hoặc "nen" (màu); "phong_to" [đầu, cuối]; "do_sang" [đầu, cuối] (1 = giữ nguyên, 0,5 = tối hơn,
gần đúng); "chuyen": mo-dan | mo-den | truot-trai | truot-len | cat. Thiếu "do_dai" thì lấy cảnh cuối hoặc giọng, cái nào dài hơn.

Ví dụ:
    python dung_khung_doc.py thanh-pham/261207-04/video-nd01/huong-dan-dung.json -o thanh-pham/261207-04/video-nd01/
    python dung_khung_doc.py hdd.json -o ra/ --nhap                 # bản xem nhanh 540 × 960 (nhap.mp4)
    python dung_khung_doc.py hdd.json -o ra/ --ban-dang --trich-khung 3   # thêm ban-dang.mp4 <= 9,5 MB và 3 khung PNG
    python dung_khung_doc.py hdd.json --kiem                        # chỉ kiểm tệp JSON và tệp đầu vào, không dựng
    python dung_khung_doc.py --tu-kiem ra-thu/                      # dựng thử 3 giây có chữ tiếng Việt để kiểm máy

Ra (trong thư mục -o): final.mp4 (hoặc nhap.mp4), ban-dang.mp4 nếu có --ban-dang, khung/khung-NN.png nếu có
--trich-khung, lenh-dung.txt (đúng lệnh FFmpeg đã chạy, để ghi vào lenh-da-chay.md).
Cần: ffmpeg + ffprobe (bản có libass, libx264). Mã thoát: 0 = xong; 1 = lỗi dựng; 2 = tệp JSON hoặc đầu vào sai.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import sys
import unicodedata
from pathlib import Path

sys.dont_write_bytecode = True      # không để __pycache__ cạnh script
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _chung as C  # noqa: E402

THU_MUC_PHONG = Path(__file__).resolve().parent.parent / "phong-chu"
GIOI_HAN_BAN_DANG_MB = 9.5          # Claude in Chrome tải tối đa 10 MB mỗi lần (docs/26)

# Họ phông đóng kèm -> tên họ trong tệp phông (libass tìm theo tên họ trong fontsdir).
PHONG_DONG_KEM = {
    "be vietnam pro": "Be Vietnam Pro",
    "bevietnampro": "Be Vietnam Pro",
    "noto sans": "Noto Sans",
    "notosans": "Noto Sans",
}
PHONG_MAC_DINH = "Be Vietnam Pro"
CHUYEN_CANH = {"mo-dan": "fade", "mo-den": "fadeblack", "truot-trai": "slideleft", "truot-len": "slideup", "cat": "fade"}

VUNG_MAC_DINH = {
    "tieu_de": {"y": [288, 480], "phong": "Be Vietnam Pro", "dam": True, "co": 76, "mau": "#1F2937"},
    "hinh": {"y": [480, 1056]},
    "phu_de": {"y": [1056, 1200], "phong": "Noto Sans", "dam": True, "co": 60, "mau": "#1F2937", "vien": "#FFFFFF"},
    "ten_kenh": {"y": [1200, 1248], "x": 64, "phong": "Noto Sans", "co": 36, "mau": "#1F2937"},
    "tien_trinh": {"y": [280, 288], "mau": "#047857"},
}


class LoiDauVao(Exception):
    """Tệp JSON hoặc tệp đầu vào sai: báo rõ để người soạn sửa (mã thoát 2)."""


# ----------------------------------------------------------------------------
# Đọc và kiểm tệp hướng dẫn dựng
# ----------------------------------------------------------------------------


def _nfc(s) -> str:
    return unicodedata.normalize("NFC", str(s))


def _mau(raw, ten) -> str:
    """'#RRGGBB' -> 'RRGGBB' (chữ hoa)."""
    s = str(raw or "").strip()
    if not re.fullmatch(r"#?[0-9A-Fa-f]{6}", s):
        raise LoiDauVao("Màu '%s' ở %s phải dạng #RRGGBB." % (raw, ten))
    return s.lstrip("#").upper()


def _so(raw, ten, toi_thieu=None) -> float:
    try:
        v = float(raw)
    except (TypeError, ValueError):
        raise LoiDauVao("%s phải là số (đang là %r)." % (ten, raw))
    if toi_thieu is not None and v < toi_thieu:
        raise LoiDauVao("%s phải >= %s (đang là %s)." % (ten, toi_thieu, v))
    return v


def _cap_so(raw, ten, mac_dinh):
    if raw is None:
        return list(mac_dinh)
    if not isinstance(raw, (list, tuple)) or len(raw) != 2:
        raise LoiDauVao("%s phải là cặp [đầu, cuối]." % ten)
    return [_so(raw[0], ten + "[0]", 0), _so(raw[1], ten + "[1]", 0)]


def _ho_phong(raw) -> tuple[str, bool]:
    """Trả (tên họ phông đóng kèm, có phải phông đóng kèm không)."""
    khoa = re.sub(r"[-_ ]?(regular|semibold|bold|medium|light|vf)$", "", str(raw or "").strip().lower())
    khoa_gon = khoa.replace(" ", "")
    for k, ho in PHONG_DONG_KEM.items():
        if khoa == k or khoa_gon == k.replace(" ", ""):
            return ho, True
    return PHONG_MAC_DINH, False


def doc_huong_dan(duong_dan: str) -> dict:
    """Đọc huong-dan-dung.json, điền mặc định, kiểm hợp lệ. Ném LoiDauVao khi sai."""
    p = Path(duong_dan)
    if not p.is_file():
        raise LoiDauVao("Không thấy tệp hướng dẫn dựng: %s" % duong_dan)
    try:
        j = json.loads(p.read_text(encoding="utf-8-sig"))
    except ValueError as e:
        raise LoiDauVao("Tệp JSON lỗi cú pháp: %s" % e)
    if not isinstance(j, dict):
        raise LoiDauVao("Tệp JSON phải là một đối tượng {...}.")
    goc = p.resolve().parent
    canh_bao = []

    m = re.fullmatch(r"\s*(\d+)\s*[xX×]\s*(\d+)\s*", str(j.get("khung", "1080x1920")))
    if not m:
        raise LoiDauVao("'khung' phải dạng RỘNGxCAO, ví dụ 1080x1920.")
    w, h = int(m.group(1)), int(m.group(2))
    if w % 2 or h % 2:
        raise LoiDauVao("Khung %dx%d phải là số chẵn (libx264 yêu cầu)." % (w, h))
    fps = int(_so(j.get("fps", 30), "fps", 1))

    thu_muc_phong = None
    if j.get("thu_muc_phong"):
        thu_muc_phong = (goc / str(j["thu_muc_phong"])).resolve()
        if not thu_muc_phong.is_dir() or not [f for f in thu_muc_phong.iterdir() if f.suffix.lower() in (".ttf", ".otf")]:
            raise LoiDauVao("'thu_muc_phong' %s không có tệp .ttf/.otf nào." % thu_muc_phong)

    vung = {}
    raw_vung = j.get("vung") or {}
    if not isinstance(raw_vung, dict):
        raise LoiDauVao("'vung' phải là đối tượng {tieu_de, hinh, phu_de, ten_kenh, tien_trinh}.")
    for ten, md in VUNG_MAC_DINH.items():
        v = dict(md)
        v.update(raw_vung.get(ten) or {})
        y0, y1 = _cap_so(v.get("y"), "vung.%s.y" % ten, md["y"])
        if not (0 <= y0 < y1 <= h):
            raise LoiDauVao("vung.%s.y = [%s, %s] phải nằm trong khung cao %d và đầu < cuối." % (ten, y0, y1, h))
        v["y"] = [int(round(y0)), int(round(y1))]
        if "mau" in v:
            v["mau"] = _mau(v["mau"], "vung.%s.mau" % ten)
        if v.get("vien"):
            v["vien"] = _mau(v["vien"], "vung.%s.vien" % ten)
        if "phong" in v:
            ho, co = _ho_phong(v["phong"])
            if not co and thu_muc_phong is not None:
                ho = _nfc(v["phong"]).strip()          # phông riêng của thương hiệu, tên họ do người soạn ghi
            elif not co:
                canh_bao.append("Phông '%s' của vùng %s không đóng kèm; dùng %s (đủ dấu tiếng Việt)." % (v["phong"], ten, ho))
            v["phong"] = ho
        vung[ten] = v
    vung["hinh"]["y"][0] -= vung["hinh"]["y"][0] % 2          # vùng hình chẵn cho bộ mã hoá
    vung["hinh"]["y"][1] -= (vung["hinh"]["y"][1] - vung["hinh"]["y"][0]) % 2

    raw_canh = j.get("canh")
    if not isinstance(raw_canh, list) or not raw_canh:
        raise LoiDauVao("'canh' phải là danh sách ít nhất 1 cảnh.")
    canh = []
    cuoi = 0.0
    for i, c in enumerate(raw_canh, 1):
        if not isinstance(c, dict):
            raise LoiDauVao("Cảnh %d phải là đối tượng {...}." % i)
        tu = _so(c.get("tu", cuoi), "canh[%d].tu" % i, 0)
        den = _so(c.get("den"), "canh[%d].den" % i, 0)
        if den <= tu:
            raise LoiDauVao("Cảnh %d: 'den' (%s) phải lớn hơn 'tu' (%s)." % (i, den, tu))
        if abs(tu - cuoi) > 0.05:
            raise LoiDauVao("Cảnh %d bắt đầu ở %s giây nhưng cảnh trước kết thúc ở %s: các cảnh phải nối liền." % (i, tu, cuoi))
        hinh = None
        if c.get("hinh"):
            hinh = (goc / str(c["hinh"])).resolve()
            if not hinh.is_file():
                raise LoiDauVao("Cảnh %d: không thấy tệp hình %s" % (i, hinh))
        chuyen = str(c.get("chuyen", "mo-dan"))
        if chuyen not in CHUYEN_CANH:
            raise LoiDauVao("Cảnh %d: 'chuyen' = %r, chọn một trong %s." % (i, chuyen, ", ".join(CHUYEN_CANH)))
        canh.append({
            "tu": tu, "den": den, "hinh": hinh,
            "nen": _mau(c["nen"], "canh[%d].nen" % i) if c.get("nen") else None,
            "phong_to": _cap_so(c.get("phong_to"), "canh[%d].phong_to" % i, [1.0, 1.08] if hinh else [1.0, 1.0]),
            "do_sang": _cap_so(c.get("do_sang"), "canh[%d].do_sang" % i, [1.0, 1.0]),
            "chuyen": chuyen,
            "giay_chuyen": _so(c.get("giay_chuyen", 0.5), "canh[%d].giay_chuyen" % i, 0),
        })
        cuoi = den
    for i, c in enumerate(canh[:-1]):
        d = 1.0 / fps if c["chuyen"] == "cat" else max(1.0 / fps, c["giay_chuyen"])
        if d >= min(c["den"] - c["tu"], canh[i + 1]["den"] - canh[i + 1]["tu"]):
            raise LoiDauVao("Chuyển cảnh %d->%d dài %.2f giây, phải ngắn hơn cả hai cảnh." % (i + 1, i + 2, d))
        c["giay_chuyen"] = d

    def tep_tuy_chon(khoa):
        if not j.get(khoa):
            return None
        f = (goc / str(j[khoa])).resolve()
        if not f.is_file():
            raise LoiDauVao("Không thấy tệp '%s': %s" % (khoa, f))
        return f

    logo = None
    if j.get("logo"):
        lg = j["logo"] if isinstance(j["logo"], dict) else {"tep": j["logo"]}
        f = (goc / str(lg.get("tep", ""))).resolve()
        if not f.is_file():
            raise LoiDauVao("Không thấy tệp logo: %s" % f)
        logo = {"tep": f, "tu": _so(lg.get("tu", 0), "logo.tu", 0), "cao": int(_so(lg.get("cao", 240), "logo.cao", 8)),
                "x": lg.get("x"), "y": lg.get("y")}

    chu_phu = []
    for i, x in enumerate(j.get("chu_phu") or [], 1):
        if not isinstance(x, dict) or not str(x.get("chu", "")).strip():
            raise LoiDauVao("chu_phu[%d] phải có 'chu'." % i)
        chu_phu.append({"tu": _so(x.get("tu", 0), "chu_phu[%d].tu" % i, 0), "den": x.get("den"), "chu": _nfc(x["chu"]),
                        "x": x.get("x"), "y": x.get("y"), "co": int(_so(x.get("co", 56), "chu_phu[%d].co" % i, 8)),
                        "mau": _mau(x.get("mau", "#1F2937"), "chu_phu[%d].mau" % i)})

    return {
        "goc": goc, "thu_muc_phong": thu_muc_phong, "w": w, "h": h, "fps": fps, "nen": _mau(j.get("nen", "#FFFFFF"), "nen"), "vung": vung,
        "tieu_de": _nfc(j.get("tieu_de", "")).strip(), "ten_kenh": _nfc(j.get("ten_kenh", "")).strip(),
        "canh": canh, "chu_phu": chu_phu, "logo": logo,
        "giong": tep_tuy_chon("giong"), "phu_de": tep_tuy_chon("phu_de"), "nhac": tep_tuy_chon("nhac"),
        "am_luong_nhac": _so(j.get("am_luong_nhac", 0.12), "am_luong_nhac", 0),
        "do_dai": _so(j["do_dai"], "do_dai", 0.5) if j.get("do_dai") else None,
        "canh_bao": canh_bao,
    }


# ----------------------------------------------------------------------------
# Lớp chữ (phụ đề ASS)
# ----------------------------------------------------------------------------


def _gio_ass(t: float) -> str:
    cs = int(round(max(0.0, t) * 100))
    return "%d:%02d:%02d.%02d" % (cs // 360000, cs // 6000 % 60, cs // 100 % 60, cs % 100)


def _mau_ass(rrggbb: str) -> str:
    return "&H00%s%s%s" % (rrggbb[4:6], rrggbb[2:4], rrggbb[0:2])


def _chu_ass(s: str) -> str:
    s = _nfc(s).replace("\\", "/").replace("{", "(").replace("}", ")")
    return s.replace("\r\n", "\n").replace("\n", "\\N")


def _do_dam(v) -> int:
    d = v.get("dam")
    if d is True:
        return 700
    if isinstance(d, (int, float)) and not isinstance(d, bool) and d >= 100:
        return int(d)
    return 400


def tao_ass(cfg: dict, do_dai: float, phu_de: list[dict]) -> str:
    w, h, vg = cfg["w"], cfg["h"], cfg["vung"]

    def kieu(ten, v, mac_dinh_co, vien=0):
        mau = v.get("mau", "1F2937")
        mau_vien = v.get("vien") or "FFFFFF"
        return ("Style: %s,%s,%d,%s,&H000000FF,%s,&H00000000,%d,0,0,0,100,100,0,0,1,%d,0,5,60,60,0,1"
                % (ten, v.get("phong", PHONG_MAC_DINH), int(v.get("co", mac_dinh_co)), _mau_ass(mau), _mau_ass(mau_vien),
                   _do_dam(v), vien))

    def giua(ten):
        y0, y1 = vg[ten]["y"]
        return (y0 + y1) // 2

    dong = [
        "[Script Info]", "ScriptType: v4.00+", "PlayResX: %d" % w, "PlayResY: %d" % h, "WrapStyle: 0",
        "ScaledBorderAndShadow: yes", "YCbCr Matrix: TV.709", "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, "
        "Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
        kieu("TieuDe", vg["tieu_de"], 76),
        kieu("PhuDe", vg["phu_de"], 60, vien=4 if vg["phu_de"].get("vien") else 0),
        kieu("TenKenh", vg["ten_kenh"], 36),
        kieu("ChuPhu", {"phong": vg["phu_de"].get("phong", PHONG_MAC_DINH), "dam": True}, 56),
        "", "[Events]", "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ]
    if cfg["tieu_de"]:
        dong.append("Dialogue: 1,%s,%s,TieuDe,,0,0,0,,{\\an5\\pos(%d,%d)}%s"
                    % (_gio_ass(0), _gio_ass(do_dai), w // 2, giua("tieu_de"), _chu_ass(cfg["tieu_de"])))
    if cfg["ten_kenh"]:
        x = int(vg["ten_kenh"].get("x", 64))
        dong.append("Dialogue: 1,%s,%s,TenKenh,,0,0,0,,{\\an4\\pos(%d,%d)}%s"
                    % (_gio_ass(0), _gio_ass(do_dai), x, giua("ten_kenh"), _chu_ass(cfg["ten_kenh"])))
    for x in phu_de:
        dong.append("Dialogue: 2,%s,%s,PhuDe,,0,0,0,,{\\an5\\pos(%d,%d)}%s"
                    % (_gio_ass(x["bat_dau"]), _gio_ass(min(x["ket_thuc"], do_dai)), w // 2, giua("phu_de"), _chu_ass(x["chu"])))
    for x in cfg["chu_phu"]:
        den = float(x["den"]) if x.get("den") not in (None, "") else do_dai
        px = int(x["x"]) if x.get("x") is not None else w // 2
        py = int(x["y"]) if x.get("y") is not None else giua("hinh")
        dong.append("Dialogue: 3,%s,%s,ChuPhu,,0,0,0,,{\\an5\\pos(%d,%d)\\fs%d\\c%s\\fad(250,0)}%s"
                    % (_gio_ass(x["tu"]), _gio_ass(den), px, py, x["co"], _mau_ass(x["mau"]).replace("&H00", "&H") + "&",
                       _chu_ass(x["chu"])))
    return "\n".join(dong) + "\n"


# ----------------------------------------------------------------------------
# Dựng lệnh FFmpeg
# ----------------------------------------------------------------------------


def _bt(v: float) -> str:
    """Số gọn cho biểu thức FFmpeg."""
    return ("%.4f" % v).rstrip("0").rstrip(".") or "0"


def tinh_do_dai(cfg: dict, giay_giong: float | None) -> float:
    if cfg["do_dai"]:
        return cfg["do_dai"]
    return round(max(cfg["canh"][-1]["den"], giay_giong or 0.0), 3)


def dung_lenh(cfg: dict, do_dai: float, ra_mp4: str, nhap: bool = False) -> list[str]:
    """Trả lệnh FFmpeg (danh sách tham số). Lệnh phải chạy với thư mục làm việc chứa chu.ass và phong/."""
    w, h, fps, D = cfg["w"], cfg["h"], cfg["fps"], do_dai
    y0, y1 = cfg["vung"]["hinh"]["y"]
    zw, zh = w, y1 - y0
    vao, loc = [], []
    so_vao = [0]

    def them_vao(*tham_so) -> int:
        """Thêm một đầu vào FFmpeg, trả chỉ số của nó (đếm đầu vào, không đếm tham số)."""
        vao.extend(tham_so)
        so_vao[0] += 1
        return so_vao[0] - 1

    loc.append("color=c=0x%s:s=%dx%d:r=%d:d=%s,format=yuv420p[nen]" % (cfg["nen"], w, h, fps, _bt(D)))

    canh = cfg["canh"]
    for k, c in enumerate(canh):
        truoc = canh[k - 1]["giay_chuyen"] if k > 0 else 0.0
        L = (c["den"] - c["tu"]) + truoc
        if k == len(canh) - 1:
            L += max(0.0, D - c["den"])           # giọng dài hơn cảnh cuối: giữ cảnh cuối tới hết
        n = max(1, int(round(L * fps)))
        z0, z1 = c["phong_to"]
        s0, s1 = c["do_sang"]
        sang = ""
        if abs(s0 - 1) > 1e-6 or abs(s1 - 1) > 1e-6:
            b0, b1 = (s0 - 1) * 0.6, (s1 - 1) * 0.6   # gần đúng: eq cộng độ sáng, không nhân
            sang = ",eq=brightness='%s+(%s)*min(t/%s,1)':eval=frame" % (_bt(b0), _bt(b1 - b0), _bt(max(L - truoc, 0.04)))
        if c["hinh"] is not None:
            idx = them_vao("-i", str(c["hinh"]))
            loc.append(
                "[%d:v]scale=%d:%d:force_original_aspect_ratio=increase,crop=%d:%d,setsar=1,"
                "zoompan=z='%s+(%s)*on/%d':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=%d:s=%dx%d:fps=%d,"
                "format=yuv420p,setsar=1%s[c%d]"
                % (idx, zw * 2, zh * 2, zw * 2, zh * 2, _bt(z0), _bt(z1 - z0), max(1, n - 1), n, zw, zh, fps, sang, k))
        else:
            loc.append("color=c=0x%s:s=%dx%d:r=%d:d=%s,format=yuv420p,setsar=1%s[c%d]"
                       % (c["nen"] or cfg["nen"], zw, zh, fps, _bt(n / float(fps)), sang, k))
    hien = "c0"
    for k in range(1, len(canh)):
        d = canh[k - 1]["giay_chuyen"]
        loc.append("[%s][c%d]xfade=transition=%s:duration=%s:offset=%s[x%d]"
                   % (hien, k, CHUYEN_CANH[canh[k - 1]["chuyen"]], _bt(d), _bt(canh[k - 1]["den"] - d), k))
        hien = "x%d" % k
    loc.append("[nen][%s]overlay=0:%d:eof_action=repeat[v0]" % (hien, y0))
    nhan = "v0"

    tt = cfg["vung"].get("tien_trinh")
    if tt and tt.get("mau"):
        ty0, ty1 = tt["y"]
        loc.append("color=c=0x%s:s=%dx%d:r=%d:d=%s[thanh]" % (tt["mau"], w, max(2, ty1 - ty0), fps, _bt(D)))
        loc.append("[%s][thanh]overlay=x='-w+w*t/%s':y=%d:eof_action=pass[v1]" % (nhan, _bt(D), ty0))
        nhan = "v1"

    lg = cfg["logo"]
    if lg:
        idx = them_vao("-loop", "1", "-framerate", str(fps), "-t", _bt(D), "-i", str(lg["tep"]))
        x = str(int(lg["x"])) + "-w/2" if lg.get("x") is not None else "(W-w)/2"
        y = str(int(lg["y"])) + "-h/2" if lg.get("y") is not None else "%d-h/2" % ((y0 + y1) // 2)
        loc.append("[%d:v]scale=-2:%d,format=rgba,fade=t=in:st=%s:d=0.4:alpha=1[logo]" % (idx, lg["cao"], _bt(lg["tu"])))
        loc.append("[%s][logo]overlay=x='%s':y='%s':enable='gte(t,%s)'[v2]" % (nhan, x, y, _bt(lg["tu"])))
        nhan = "v2"

    cuoi = "scale=540:960," if nhap else ""
    loc.append("[%s]ass=chu.ass:fontsdir=phong,%sformat=yuv420p[vra]" % (nhan, cuoi))

    if cfg["giong"]:
        idx = them_vao("-i", str(cfg["giong"]))
        am = "[%d:a]aresample=48000" % idx
        if cfg["nhac"]:
            idn = them_vao("-stream_loop", "-1", "-i", str(cfg["nhac"]))
            loc.append("[%d:a]aresample=48000,volume=%s[nhac]" % (idn, _bt(cfg["am_luong_nhac"])))
            loc.append("%s[giong]" % am)
            am = "[giong][nhac]amix=inputs=2:duration=first:normalize=0"
        loc.append("%s,loudnorm=I=-16:TP=-1.5:LRA=11,aresample=48000,apad=whole_dur=%s[ara]" % (am, _bt(D)))
    else:
        loc.append("anullsrc=r=48000:cl=mono,atrim=duration=%s[ara]" % _bt(D))

    chat = ["-preset", "veryfast", "-crf", "26"] if nhap else ["-preset", "medium", "-crf", "20"]
    return (["ffmpeg", "-hide_banner", "-nostdin", "-y", "-loglevel", "error"] + vao
            + ["-filter_complex", ";".join(loc), "-map", "[vra]", "-map", "[ara]",
               "-c:v", "libx264"] + chat + ["-pix_fmt", "yuv420p", "-r", str(fps),
               "-c:a", "aac", "-b:a", "192k", "-t", _bt(D), "-movflags", "+faststart", ra_mp4])


def _hien_lenh(lenh: list[str]) -> str:
    return " ".join('"%s"' % x if (" " in x or ";" in x or "'" in x) else x for x in lenh)


def chuan_bi_thu_muc_tam(cfg: dict, do_dai: float, tam: Path) -> None:
    """Ghi chu.ass và chép phông đóng kèm vào thư mục tạm (FFmpeg đọc bằng đường dẫn tương đối, khỏi thoát C:)."""
    phong = tam / "phong"
    phong.mkdir(parents=True, exist_ok=True)
    if not THU_MUC_PHONG.is_dir():
        raise LoiDauVao("Thiếu thư mục phông đóng kèm %s." % THU_MUC_PHONG)
    for f in THU_MUC_PHONG.glob("*.ttf"):
        shutil.copy2(f, phong / f.name)
    if cfg.get("thu_muc_phong"):
        for f in cfg["thu_muc_phong"].iterdir():
            if f.is_file() and f.suffix.lower() in (".ttf", ".otf"):
                shutil.copy2(f, phong / ("rieng-" + f.name))
    phu_de = []
    if cfg["phu_de"]:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import khop_phu_de  # noqa: E402  (cùng thư mục)
        phu_de = khop_phu_de.doc_srt(str(cfg["phu_de"]))
    (tam / "chu.ass").write_text(tao_ass(cfg, do_dai, phu_de), encoding="utf-8")


def chay_lenh(lenh: list[str], cwd: Path) -> None:
    import subprocess
    r = subprocess.run(lenh, cwd=str(cwd), capture_output=True)
    if r.returncode != 0:
        err = r.stderr.decode("utf-8", "replace")
        C.loi("FFmpeg báo lỗi (mã %d):\n%s" % (r.returncode, C.duoi(err, 1500)))


def xuat_ban_dang(nguon: Path, ra: Path, tam: Path, do_dai: float, gioi_han_mb: float = GIOI_HAN_BAN_DANG_MB) -> float:
    """Nén hai lượt về <= gioi_han_mb (mặc định 9,5 MB). Trả dung lượng MB."""
    bit_am = 96_000
    tong = gioi_han_mb * 1024 * 1024 * 8 * 0.96 / max(do_dai, 0.5)
    bit_hinh = int(max(300_000, tong - bit_am))
    nhat_ky = str(tam / "hai-luot")
    for _ in range(3):
        chung = ["ffmpeg", "-hide_banner", "-nostdin", "-y", "-loglevel", "error", "-i", str(nguon),
                 "-c:v", "libx264", "-preset", "medium", "-b:v", str(bit_hinh), "-passlogfile", nhat_ky, "-pix_fmt", "yuv420p"]
        chay_lenh(chung + ["-pass", "1", "-an", "-f", "null", os.devnull], tam)
        chay_lenh(chung + ["-pass", "2", "-c:a", "aac", "-b:a", str(bit_am), "-movflags", "+faststart", str(ra)], tam)
        mb = ra.stat().st_size / 1024.0 / 1024.0
        if mb <= gioi_han_mb:
            return mb
        bit_hinh = int(bit_hinh * 0.88)
    C.loi("ban-dang.mp4 vẫn %.1f MB sau 3 lần nén (giới hạn %.1f MB). Video quá dài cho một lần tải: báo phiếu KẸT." % (mb, gioi_han_mb))
    return mb


def trich_khung(nguon: Path, thu_muc: Path, so: int, do_dai: float) -> list[str]:
    thu_muc.mkdir(parents=True, exist_ok=True)
    ra = []
    for i in range(so):
        t = do_dai * (i + 1) / (so + 1)
        f = thu_muc / ("khung-%02d.png" % (i + 1))
        C.ffmpeg(["-ss", "%.2f" % t, "-i", str(nguon), "-frames:v", "1", str(f)])
        ra.append(str(f))
    return ra


def dung(duong_dan_json: str, thu_muc_ra: str, nhap=False, ban_dang=False, so_khung=0, giu_tam=False) -> dict:
    cfg = doc_huong_dan(duong_dan_json)
    for x in cfg["canh_bao"]:
        C.canh_bao(x)
    C.can_ffmpeg()
    giay_giong = C.thoi_luong(str(cfg["giong"])) if cfg["giong"] else None
    D = tinh_do_dai(cfg, giay_giong)
    if giay_giong and giay_giong > cfg["canh"][-1]["den"] + 0.05 and not cfg["do_dai"]:
        C.canh_bao("Giọng dài %.2f giây, cảnh cuối hết ở %.2f: giữ cảnh cuối tới hết giọng." % (giay_giong, cfg["canh"][-1]["den"]))
    ra = Path(thu_muc_ra).resolve()
    ra.mkdir(parents=True, exist_ok=True)
    tam = ra / "_tam-dung"
    if tam.exists():
        shutil.rmtree(tam)
    tam.mkdir(parents=True)
    chuan_bi_thu_muc_tam(cfg, D, tam)
    tep = ra / ("nhap.mp4" if nhap else "final.mp4")
    lenh = dung_lenh(cfg, D, str(tep), nhap=nhap)
    (ra / "lenh-dung.txt").write_text(_hien_lenh(lenh) + "\n", encoding="utf-8")
    C.in_("Đang dựng %s (%.1f giây, %d cảnh)..." % (tep.name, D, len(cfg["canh"])))
    chay_lenh(lenh, tam)
    tt = C.thong_tin(str(tep))
    kq = {"tep": str(tep), "giay": round(tt["dai"], 3), "rong": tt["video"]["w"] if tt["video"] else 0,
          "cao": tt["video"]["h"] if tt["video"] else 0, "co_tieng": tt["am"] is not None,
          "mb": round(tt["kich_thuoc_byte"] / 1024.0 / 1024.0, 2)}
    if ban_dang and not nhap:
        mb = xuat_ban_dang(tep, ra / "ban-dang.mp4", tam, D)
        kq["ban_dang"] = {"tep": str(ra / "ban-dang.mp4"), "mb": round(mb, 2)}
    if so_khung:
        kq["khung"] = trich_khung(tep, ra / "khung", so_khung, D)
    if not giu_tam:
        shutil.rmtree(tam, ignore_errors=True)
    return kq


def ban_dang_tu_mp4(nguon_mp4: str, thu_muc_ra: str, so_khung=0) -> dict:
    """Bản đăng <= 9,5 MB (và khung để kiểm) từ một MP4 đã dựng xong bằng cách khác, ví dụ phim Lemo-Opuscar."""
    nguon = Path(nguon_mp4).resolve()
    if not nguon.is_file():
        raise LoiDauVao("Không thấy tệp video: %s" % nguon)
    C.can_ffmpeg()
    ra = Path(thu_muc_ra).resolve()
    ra.mkdir(parents=True, exist_ok=True)
    dich = ra / "ban-dang.mp4"
    if dich == nguon:
        raise LoiDauVao("Tệp nguồn đã tên ban-dang.mp4 trong thư mục ra: đổi tên tệp nguồn hoặc chọn thư mục ra khác.")
    tt = C.thong_tin(str(nguon))
    D = float(tt["dai"])
    tam = ra / "_tam-dung"
    if tam.exists():
        shutil.rmtree(tam)
    tam.mkdir(parents=True)
    try:
        mb = xuat_ban_dang(nguon, dich, tam, D)
    finally:
        shutil.rmtree(tam, ignore_errors=True)
    kq = {"tep": str(nguon), "giay": round(D, 3), "rong": tt["video"]["w"] if tt["video"] else 0,
          "cao": tt["video"]["h"] if tt["video"] else 0, "co_tieng": tt["am"] is not None,
          "mb": round(tt["kich_thuoc_byte"] / 1024.0 / 1024.0, 2), "ban_dang": {"tep": str(dich), "mb": round(mb, 2)}}
    if so_khung:
        kq["khung"] = trich_khung(nguon, ra / "khung", so_khung, D)
    return kq


# ----------------------------------------------------------------------------
# Dựng thử để kiểm máy
# ----------------------------------------------------------------------------

CHU_THU = "Thử tiếng Việt: Đặng Ước Mơ ắ ằ ẳ ẵ ặ ơ ư đ"


def tu_kiem(thu_muc: str) -> dict:
    """Dựng 3 giây 1080 × 1920 có tiêu đề, phụ đề, chữ phụ tiếng Việt; kiểm bằng ffprobe; trích 1 khung PNG để nhìn dấu."""
    tm = Path(thu_muc).resolve()
    tm.mkdir(parents=True, exist_ok=True)
    (tm / "phu-de.srt").write_text("1\n00:00:00,200 --> 00:00:02,800\n%s\n" % CHU_THU, encoding="utf-8")
    hdd = {"khung": "1080x1920", "fps": 30, "nen": "#F8FAF7", "tieu_de": "Kiểm máy dựng video", "ten_kenh": "vanphongai",
           "canh": [{"tu": 0, "den": 1.5, "nen": "#047857"}, {"tu": 1.5, "den": 3, "nen": "#1F2937"}],
           "chu_phu": [{"tu": 0.3, "chu": "Đủ dấu: ỗ ữ ỹ ậ", "mau": "#FFFFFF"}], "phu_de": "phu-de.srt", "do_dai": 3}
    (tm / "huong-dan-dung.json").write_text(json.dumps(hdd, ensure_ascii=False, indent=2), encoding="utf-8")
    kq = dung(str(tm / "huong-dan-dung.json"), str(tm), so_khung=1)
    kq["dat"] = bool(abs(kq["giay"] - 3) < 0.2 and kq["rong"] == 1080 and kq["cao"] == 1920 and kq["co_tieng"])
    return kq


def main():
    ap = C.tao_parser(__doc__)
    ap.add_argument("huong_dan", nargs="?", metavar="huong-dan-dung.json", help="tệp hướng dẫn dựng")
    ap.add_argument("-o", "--ra", metavar="THƯ_MỤC", help="thư mục ra (mặc định: thư mục của tệp JSON)")
    ap.add_argument("--nhap", action="store_true", help="bản xem nhanh 540 × 960 (nhap.mp4)")
    ap.add_argument("--ban-dang", action="store_true", help="thêm ban-dang.mp4 <= 9,5 MB để tải lên qua trình duyệt")
    ap.add_argument("--trich-khung", type=int, default=0, metavar="N", help="trích N khung PNG vào khung/ để kiểm dấu, bố cục")
    ap.add_argument("--kiem", action="store_true", help="chỉ kiểm tệp JSON và tệp đầu vào, không dựng")
    ap.add_argument("--chi-lenh", action="store_true", help="in lệnh FFmpeg sẽ chạy rồi thoát (không dựng)")
    ap.add_argument("--giu-tam", action="store_true", help="giữ thư mục _tam-dung (chu.ass, phông) để soi lỗi")
    ap.add_argument("--tu-kiem", metavar="THƯ_MỤC", help="dựng thử 3 giây có chữ tiếng Việt để kiểm máy")
    ap.add_argument("--tu-mp4", metavar="TỆP.mp4", help="chỉ làm ban-dang.mp4 <= 9,5 MB (và --trich-khung) từ một MP4 đã dựng")
    ap.add_argument("--json", metavar="TỆP.json", help="ghi kết quả ra tệp JSON")
    a = ap.parse_args()

    try:
        if a.tu_mp4:
            kq = ban_dang_tu_mp4(a.tu_mp4, a.ra or str(Path(a.tu_mp4).resolve().parent), so_khung=a.trich_khung)
            C.in_("Bản đăng: %s (%.2f MB) từ %s (%.2f giây, %dx%d, %s tiếng)."
                  % (kq["ban_dang"]["tep"], kq["ban_dang"]["mb"], kq["tep"], kq["giay"], kq["rong"], kq["cao"],
                     "có" if kq["co_tieng"] else "không"))
            for f in kq.get("khung", []):
                C.in_("Khung: %s" % f)
        elif a.tu_kiem:
            kq = tu_kiem(a.tu_kiem)
            C.in_("Dựng thử: %s. %.2f giây, %dx%d, %s tiếng, %.2f MB. Khung để nhìn dấu: %s"
                  % ("ĐẠT" if kq["dat"] else "KHÔNG ĐẠT", kq["giay"], kq["rong"], kq["cao"], "có" if kq["co_tieng"] else "không",
                     kq["mb"], ", ".join(kq.get("khung", []))))
        else:
            if not a.huong_dan:
                ap.error("thiếu tệp huong-dan-dung.json (hoặc dùng --tu-kiem THƯ_MỤC)")
            if a.kiem or a.chi_lenh:
                cfg = doc_huong_dan(a.huong_dan)
                for x in cfg["canh_bao"]:
                    C.canh_bao(x)
                D = tinh_do_dai(cfg, None)
                C.in_("Tệp hợp lệ: %d cảnh, dài %.1f giây (chưa tính giọng), khung %dx%d." % (len(cfg["canh"]), D, cfg["w"], cfg["h"]))
                if a.chi_lenh:
                    C.in_(_hien_lenh(dung_lenh(cfg, D, "final.mp4", nhap=a.nhap)))
                kq = {"hop_le": True, "so_canh": len(cfg["canh"]), "giay": D}
            else:
                kq = dung(a.huong_dan, a.ra or str(Path(a.huong_dan).resolve().parent), nhap=a.nhap, ban_dang=a.ban_dang,
                          so_khung=a.trich_khung, giu_tam=a.giu_tam)
                C.in_("Xong: %s (%.2f giây, %dx%d, %s tiếng, %.2f MB)."
                      % (kq["tep"], kq["giay"], kq["rong"], kq["cao"], "có" if kq["co_tieng"] else "không", kq["mb"]))
                if kq.get("ban_dang"):
                    C.in_("Bản đăng: %s (%.2f MB)." % (kq["ban_dang"]["tep"], kq["ban_dang"]["mb"]))
                for f in kq.get("khung", []):
                    C.in_("Khung: %s" % f)
    except LoiDauVao as e:
        C.loi(str(e), ma=2)
    if a.json:
        C.ghi_json(a.json, kq)
    if a.tu_kiem and not kq["dat"]:
        sys.exit(1)


if __name__ == "__main__":
    main()
