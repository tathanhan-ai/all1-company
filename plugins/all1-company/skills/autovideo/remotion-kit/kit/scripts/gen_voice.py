#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Sinh GIỌNG ĐỌC + CAPTION KARAOKE khớp giọng cho 1 composition.

Chạy:  python scripts/gen_voice.py
Tạo:   public/<TARGET>/voiceover/<id>.mp3
       src/<TARGET>/voiceoverDurations.ts   (độ dài thật từng câu, đo bằng ffprobe)
       src/<TARGET>/captions.ts             (mốc từng từ để caption highlight + SFX + wordF)

⚠️ id + THỨ TỰ trong SEGMENTS phải KHỚP mảng SCRIPT của comp (src/<TARGET>/script.tsx).
Cần: pip install edge-tts  +  ffprobe trong PATH.
"""
import asyncio
import json
import subprocess
import sys
from pathlib import Path

if any(a in ("-h", "--help") for a in sys.argv[1:]):   # --help chỉ in hướng dẫn, KHÔNG sinh giọng
    print(__doc__)
    sys.exit(0)

import edge_tts

from viet_doc import to_speech  # phiên âm thuật ngữ tiếng Anh -> đọc đúng tiếng Việt

sys.stdout.reconfigure(encoding="utf-8")  # console Windows cp1252 nghẹn tiếng Việt

TARGET = "explainer"                 # tên thư mục comp trong src/ và public/
VOICE = "vi-VN-NamMinhNeural"        # nam ấm. Nữ trẻ: "vi-VN-HoaiMyNeural"

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
AUDIO_DIR = ROOT / "public" / TARGET / "voiceover"
TS_OUT = ROOT / "src" / TARGET / "voiceoverDurations.ts"
CAP_OUT = ROOT / "src" / TARGET / "captions.ts"

# (id, lời đọc, rate, pitch)
# - Nhịp chuẩn video ngắn: rate +16..+20%. Ad đạo lý/chậm: +0..+6%. Pitch +20Hz = tông sáng; 0Hz = trầm.
# - Số viết thành CHỮ trong lời đọc: 3.5 -> "ba chấm năm", 24/7 -> "hai mươi tư trên bảy", 100% -> "một trăm phần trăm".
# - Không em-dash, không emoji trong lời đọc.
SEGMENTS = [
    ("hook", "Việc to cỡ nào cũng chia được thành những bước mười lăm phút. Đây là cách bắt đầu ngay cả khi bạn đang rất ngại.", "+16%", "+20Hz"),
    ("p1", "Bước một. Viết ra đúng một việc đầu tiên làm xong trong mười lăm phút. Không phải làm báo cáo, mà là mở file và gõ ba ý chính. Nhỏ tới mức không còn lý do để hoãn.", "+17%", "+20Hz"),
    ("p2", "Bước hai. Hẹn giờ rồi làm cho xong, xong mới nghĩ bước tiếp theo. Đồng hồ chạy thì đầu óc thôi cò kè, và mỗi bước xong lại tạo đà cho bước sau.", "+17%", "+20Hz"),
    ("cta", "Bấm theo dõi để nhận thêm mẹo nhỏ mỗi ngày.", "+18%", "+20Hz"),
]


async def synth(text: str, out: Path, rate: str, pitch: str) -> None:
    last = None
    for attempt in range(8):  # edge-tts hay NoAudioReceived -> thử lại, lùi dần
        try:
            await edge_tts.Communicate(text, VOICE, rate=rate, pitch=pitch).save(str(out))
            if out.exists() and out.stat().st_size > 0:
                return
        except Exception as e:
            last = e
        await asyncio.sleep(2.0 + attempt)
    raise RuntimeError(f"TTS that bai: {text[:40]} ({last})")


def duration(path: Path) -> float:
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
        capture_output=True, text=True,
    )
    return round(float(r.stdout.strip()), 3)


def build_lines(text: str, dur: float):
    """Chia lời đọc (CHỮ GỐC, không phiên âm) thành dòng ≤5 từ + mốc từng từ.
    Thời gian phân bổ theo độ dài từ + cộng nhịp nghỉ ở dấu câu, chuẩn hoá khớp đúng độ dài audio thật."""
    words = text.split()
    weights = []
    for w in words:
        wt = max(2.0, len(w))
        if w.endswith((".", "!", "?", "…")):
            wt += 7
        elif w.endswith((":", ";")):
            wt += 5
        elif w.endswith(","):
            wt += 3
        weights.append(wt)
    tot = sum(weights) or 1.0
    t = 0.0
    timed = []
    for w, wt in zip(words, weights):
        d = dur * wt / tot
        timed.append({"w": w, "t": round(t, 3), "d": round(d, 3)})
        t += d
    lines, cur = [], []
    for tw in timed:
        cur.append(tw)
        if tw["w"].endswith((".", "!", "?", "…", ":", ";", ",")) or len(cur) >= 5:
            lines.append(cur)
            cur = []
    if cur:
        lines.append(cur)
    return [{"t0": ln[0]["t"], "t1": round(ln[-1]["t"] + ln[-1]["d"], 3), "words": ln} for ln in lines]


async def main() -> None:
    AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    durs, caps = [], {}
    for i, (sid, text, rate, pitch) in enumerate(SEGMENTS, 1):
        out = AUDIO_DIR / f"{sid}.mp3"
        print(f"[{i}/{len(SEGMENTS)}] {sid}")
        await synth(to_speech(text), out, rate, pitch)   # ĐỌC bản phiên âm
        dur = duration(out)
        durs.append((sid, dur))
        caps[sid] = build_lines(text, dur)                 # HIỂN THỊ chữ gốc
        print(f"      {dur}s")
    lines = ["// Thoi luong (giay) do that - gen_voice.py tu ghi.",
             "export const VO_SECONDS: Record<string, number> = {"]
    lines += [f'  "{sid}": {dur},' for sid, dur in durs]
    lines.append("};\n")
    TS_OUT.parent.mkdir(parents=True, exist_ok=True)
    TS_OUT.write_text("\n".join(lines), encoding="utf-8")
    CAP_OUT.write_text(
        "// Caption highlight theo loi doc - gen_voice.py tu ghi.\n"
        'import type { CapLine } from "../timeline";\n'
        "export const CAPTIONS: Record<string, CapLine[]> = "
        + json.dumps(caps, ensure_ascii=False) + ";\n",
        encoding="utf-8",
    )
    print(f"\nTong: {sum(d for _, d in durs):.1f}s -> {TS_OUT.name} + {CAP_OUT.name}")


if __name__ == "__main__":
    asyncio.run(main())
