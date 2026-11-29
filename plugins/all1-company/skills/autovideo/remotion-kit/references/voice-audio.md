# Giọng đọc · caption · SFX · nhạc nền

## Giọng đọc (edge-tts, miễn phí, không cần key)

- Giọng: `vi-VN-NamMinhNeural` (nam, ấm) hoặc `vi-VN-HoaiMyNeural` (nữ trẻ). Đây là 2 giọng tiếng Việt miễn phí duy nhất và cũng là mức chất lượng cao nhất của bản free.
- Chỉnh biểu cảm theo từng đoạn bằng `rate` và `pitch`:

| Kiểu video | rate | pitch |
|---|---|---|
| Video nội dung nhịp nhanh (mẹo/bản tin) | +16..+20% | +20Hz |
| Quảng cáo nhanh mà rõ | +6..+16%, tăng dần về cuối | +0..+2Hz |
| Đạo lý / kể chuyện chậm | +0..+6% | 0Hz hoặc âm (trầm) |
| Câu CTA | nhanh hơn 1–2% so với thân bài | |

- Cần giọng hay hơn thì phải dùng TTS trả phí (FPT.AI, Google Cloud TTS, ElevenLabs), cần API key. Viết một hàm `synth()` thay thế nhưng giữ nguyên đầu ra (mp3 + đo ffprobe + `build_lines`) thì toàn bộ timeline, caption, SFX vẫn chạy.

## Phiên âm tiếng Anh (`viet_doc.py`)

- `to_speech(text)` đổi thuật ngữ tiếng Anh sang cách đọc tiếng Việt TRƯỚC khi đưa vào TTS. Ví dụ AI → "Ây-Ai", agent → "ây-giần", TikTok → "Tóp Tóp", Shopee → "Sô-pi".
- Khớp theo nguyên từ, từ dài được thay trước, nên "OpenAI" không bị "AI" chen vào. Riêng "AI" phân biệt hoa thường để không đụng chữ "ai" tiếng Việt.
- Chữ HIỂN THỊ (caption, tiêu đề) vẫn giữ nguyên tiếng Anh vì `build_lines` dùng text gốc.
- Gặp từ mới đọc sai thì thêm `"Từ": "cách-đọc"` vào `TERMS`, test bằng `python scripts/viet_doc.py`.

## Caption karaoke (`build_lines` trong gen_voice.py)

- Chia lời thành dòng tối đa 5 từ, ngắt ở dấu câu.
- Mốc từng từ = phân bổ theo độ dài từ, cộng nhịp nghỉ ở dấu câu (`.!?` +7, `:;` +5, `,` +3), rồi chuẩn hoá cho khớp ĐÚNG độ dài audio thật. Đây là ước lượng, không phải forced-alignment, nhưng lệch không đáng kể với edge-tts.
- Đầu ra là `captions.ts` gồm `{ [id]: CapLine[] }`. File này nuôi 3 thứ cùng lúc: caption, `planSfx`, và `wordF` (neo hiệu ứng).
- Hiển thị: từ đang đọc = màu nhấn + scale 1.08 + glow · đã đọc = trắng · chưa đọc = mờ. Đặt trong hộp nền tối gần như đặc, `bottom ≈ 430`.

## SFX (`planSfx` trong `src/cast/sfxAuto.ts`)

```ts
planSfx(SCENE_IDS, STARTS, CAPTIONS, { gap: 12, overrides: [
  { key: "hit", from: STARTS[0] + wordF("hook", 11) - 2, file: "pop", vol: 0.42, dur: 26 },
]})
```

- Mỗi cảnh từ cảnh thứ 2 trở đi có `whoosh` lúc chuyển cảnh, đặt sớm 5 frame.
- Đầu mỗi câu mới trong cảnh: `ting`, hoặc `coin` nếu câu nói về tiền. Hai tiếng cách nhau ít nhất `gap` frame.
- Cảnh `cta` có `ding`. Tiếng `ting` muộn nhất cả video được đổi thành `sparkle` làm cao trào.
- `overrides` thay tiếng gần nhất (trong vòng ±6 frame) hoặc thêm tiếng mới. Dùng cho điểm nhấn riêng như chip bật, khoá click, cú thump.
- `SFX_VOL`: whoosh .2 · ting .26 · coin .24 · sparkle .32 · ding .32 · pop .16.
- Người dùng than SFX to quá thì hạ đồng loạt 20–30%, đừng tắt hẳn.
- Muốn đổi tiếng thì sửa hàm trong `gen_sfx.py` và chạy lại. Tất cả tự tổng hợp nên không dính bản quyền.

## Nhạc nền (`gen_music.py`)

- `uplifting`: vòng C–G–Am–F, 96 BPM, có pad, sub bass, arp, kick 4/4 và hi-hat. Hợp quảng cáo và video tích cực.
- `--calm`: vòng Am–F–C–G, 72 BPM, không trống. Hợp đạo lý, kể chuyện, cảm xúc.
- Tự soạn bằng numpy nên an toàn kiểm duyệt quảng cáo. Người dùng có track riêng thì chép vào `public/bgm.mp3`.
- Nhạc có lời hoặc nhạc thương mại mà chạy quảng cáo thì cảnh báo người dùng về rủi ro bản quyền.
- Mix: `volume` 0.14–0.2, `loop` nếu ngắn hơn video. Muốn nhạc đi theo nhịp kịch bản thì truyền hàm vào volume, ví dụ `volume={(f) => interpolate(f, [...], [...])}`.

## Kiểm âm lượng (bắt buộc sau render)

```bash
ffmpeg -i out.mp4 -af volumedetect -f null - 2>&1 | grep -E "mean_volume|max_volume"
```

Kết quả cần: mean khoảng −21 đến −23 dB, max dưới −4 dB.
- mean thấp hơn −26 thì giọng nhỏ: kiểm tra volume voice có đúng 1.0 không.
- max vượt −1 thì có nguy cơ vỡ tiếng: hạ nhạc hoặc SFX.
