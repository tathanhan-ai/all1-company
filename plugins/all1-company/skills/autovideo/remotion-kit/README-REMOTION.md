# Bộ dựng Remotion của Autovideo

Đây là bộ dựng của skill Autovideo. Khi agent đã tạo xong ảnh/clip bằng công cụ AI, phần này đưa chúng thành video hoàn chỉnh bằng code (Remotion → MP4) và ffmpeg: chữ, phụ đề, logo, chuyển cảnh, giọng đọc, hiệu ứng âm thanh, nhạc nền. Mọi thứ đều **data-driven**: mỗi video mới chỉ sửa dữ liệu (JSON, kịch bản hình, lời đọc), không viết lại code.

Bộ dựng KHÔNG chứa thông tin sản phẩm, thương hiệu hay logo nào. Nội dung, màu, CTA lấy từ người dùng hoặc từ dự án đang làm. Viết code Remotion thì nạp thêm skill `remotion-best-practices` (API chính thức) nếu có.

## Mục lục
1. Trong thư mục có gì
2. Chọn đường dựng
3. Bước 0: kiểm tra máy và cài phần thiếu
4. Bước 1: chốt 4 thứ trước khi làm
5. Bước 2: khởi tạo dự án
6. Bước 3: làm một video giải thích (explainer)
7. Lớp chữ nền trong suốt và Montage
8. Chuẩn "khớp giọng + sinh động"
9. Bẫy đã vấp
10. Đặt tên và lưu file

## 1. Trong thư mục có gì

| Đường dẫn (tính từ `remotion-kit/`) | Là gì |
|---|---|
| `kit/` | **Dự án Remotion khởi đầu, chạy được ngay.** Copy nguyên thư mục này để bắt đầu. |
| `kit/src/overlay/` | **Lớp chữ nền trong suốt**: `Subtitles`, `KeywordCards`, `EndCard`, `LogoBug`, `OverlayAll` (gộp tất cả) và `Montage` (ghép clip có chuyển cảnh). Nhận dữ liệu từ JSON. |
| `kit/public/data/*.sample.json` | JSON mẫu cho từng composition trên (sao chép rồi sửa). |
| `kit/src/explainer/` | Khung video giải thích/mẹo/bản tin/cách làm: cảnh `hero` → `point` × N → `cta`, nhân vật cartoon, caption karaoke, SFX tự động, nhạc nền |
| `kit/src/cast/` | 10 nhân vật cartoon + 13 cảm xúc + bộ icon SVG + `planSfx` (SFX khớp giọng) |
| `kit/src/stick/` | Rig người que (forward-kinematics) + 12 động tác theo frame + comp demo |
| `kit/src/footage/` | Bộ phận ráp clip 16:9 vào khung dọc: `Shot` (crop/zoom/Ken Burns), `Ring`, `toCard`, `PopWords`, `SceneCaptions` |
| `kit/src/timeline.ts` | `buildTimeline()` → DURS/STARTS/TOTAL + `wordF(id, i)` = frame thật của từ thứ i |
| `kit/scripts/` | `gen_voice.py` (giọng + caption) · `viet_doc.py` (phiên âm từ tiếng Anh) · `gen_music.py` · `gen_sfx.py` · `gen_sfx_extra.py` |
| `kit/public/sfx/` | 13 SFX tự tổng hợp (không dính bản quyền): ting, sparkle, whoosh, pop, coin, ding, lock, impact, riser, shimmer, click, notif, swipe |
| `references/overlay-workflow.md` | Quy trình lớp chữ: JSON → PNG sequence → ghép ffmpeg, bảng cỡ chữ/vùng an toàn, lỗi thường gặp |
| `references/formats.md` | 7 định dạng video: khi nào dùng, dựng thế nào, bài học đã rút |
| `references/cast.md` | Nhân vật, cảm xúc, pose, icon: tra khi dựng cảnh |
| `references/voice-audio.md` | Giọng đọc, phiên âm, caption, SFX, nhạc, âm lượng |
| `references/script-rules.md` | Viết kịch bản video ngắn: cấu trúc, chống tường chữ, an toàn quảng cáo |
| `references/ffmpeg-montage.md` | Edit/montage clip có sẵn + nhạc bằng ffmpeg (KHÔNG Remotion) |
| `references/setup.md` | Kiểm tra & cài Node.js / Python / ffmpeg cho Windows, Mac, Linux + lỗi cài đặt hay gặp |

## 2. Chọn đường dựng

| Đang có gì | Dùng | Vì sao |
|---|---|---|
| Clip/ảnh do công cụ AI tạo, cần thêm chữ, phụ đề, logo, chữ chốt | **Lớp chữ nền trong suốt** (mục 7) | Chữ render thành PNG có alpha, ffmpeg ghép đè lên clip gốc. Clip chỉ qua một lần encode nên Remotion không giải mã/đổi màu lại clip AI |
| Nhiều clip AI cần nối bằng chuyển cảnh hiệu ứng, cắt theo nhịp nhạc | **Montage** (mục 7) | Có whip, zoom_blur, flash, cut, khớp beat |
| Chỉ cần cắt thẳng các clip + nhạc, không hiệu ứng | **ffmpeg** (`references/ffmpeg-montage.md`) | Ít bước nhất, không re-encode thừa |
| Chưa có footage; video giải thích/mẹo/bản tin | **Explainer** (mục 6) | Nhân vật cartoon + caption + SFX, chỉ sửa kịch bản |
| Quảng cáo nhiều cảnh diễn minh hoạ | **Người que** | Xem `references/formats.md` mục 2 |
| Có clip quay màn hình/demo sản phẩm | **Ráp footage** | Xem `references/formats.md` mục 3 |
| Thương hiệu nghiêm túc (trường học, doanh nghiệp) | **Đồ họa vẽ tay SVG**, không cartoon | Xem `references/formats.md` mục 4 |

Remotion KHÔNG tự sinh được cảnh quay photoreal (người thật, cảnh quay điện ảnh). Loại đó phải dùng công cụ AI tạo ảnh/video. Remotion chỉ RÁP clip có sẵn và phủ chữ, nhạc, thương hiệu lên. Đừng hứa dựng loại này bằng code.

## 3. Bước 0: kiểm tra máy và cài phần thiếu (làm TRƯỚC mọi thứ)

Mỗi khi bắt đầu dựng, kiểm tra nhanh máy đã đủ công cụ chưa:

```bash
node --version && python --version && ffmpeg -version && ffprobe -version
```

- Cả 4 in ra phiên bản (Node ≥ 18) → sang bước tiếp, không nhắc gì thêm.
- Thiếu cái nào → nói với người dùng bằng lời dễ hiểu ("Máy đang thiếu Node.js và ffmpeg, mình cài giúp nhé, bạn chỉ cần bấm đồng ý khi được hỏi"), rồi cài phần thiếu. Trong gói ALL1: chạy skill `cai-dat` mức 3 (tự nạp lại PATH, không phải mở lại app). Ngoài gói ALL1: theo `references/setup.md`. Không bắt người dùng tự gõ lệnh.
- Cài tay theo `setup.md` xong thì **dặn người dùng tắt hẳn rồi mở lại ứng dụng đang chạy agent**, rồi kiểm tra lại cho tới khi đủ.
- Người dùng tự gõ mật khẩu máy / bấm "Yes" hộp thoại quyền quản trị. Agent không gõ mật khẩu hộ.
- Người dùng là công ty trên 3 người → nhắc Remotion cần giấy phép công ty (remotion.dev); cá nhân / công ty ≤ 3 người miễn phí.

Gói trong dự án (`npm install`, `pip install edge-tts numpy`) cài ở Bước 2. Lớp chữ chỉ cần Node + ffmpeg; `edge-tts` chỉ cần khi dùng `gen_voice.py`. Font mặc định (Be Vietnam Pro, giấy phép mở) tải từ Google Fonts lúc render nên cần mạng; không có mạng thì dùng `fontFile`.

## 4. Bước 1: chốt 4 thứ trước khi làm

1. **Định dạng**: theo bảng ở mục 2.
2. **Khổ**: mặc định 9:16 1080×1920 @30fps. Feed 4:5 = 1080×1350. Với clip AI, khổ và fps **phải bằng clip gốc** (đo bằng ffprobe), không tự chọn.
3. **Giọng** (khi dùng `gen_voice.py`): nam `vi-VN-NamMinhNeural` / nữ `vi-VN-HoaiMyNeural`. Rate mặc định +16..+20%.
4. **Nhận diện**: màu nhấn, nhãn kênh, logo (PNG của người dùng), câu CTA cuối, thư mục xuất file.

Thiếu thông tin nào mà đoán không được thì hỏi người dùng. Kịch bản do người dùng đưa thì giữ đúng ý, chỉ cắt câu cho vừa nhịp.

## 5. Bước 2: khởi tạo dự án (lần đầu)

Dự án đã có workspace Remotion thì dùng lại, đừng tạo cái thứ hai.

```bash
cp -r "<thư mục gói>/remotion-kit/kit/." "<dự án>/video/"
cd "<dự án>/video"
npm install
pip install edge-tts numpy
python scripts/gen_music.py            # tạo public/bgm.mp3 (hoặc chép track của người dùng vào đúng tên đó)
```

Máy cần có `ffmpeg` + `ffprobe` trong PATH và Node 18 trở lên (đã kiểm ở Bước 0). Chỉ làm lớp chữ/Montage thì không cần `gen_music.py`; `Explainer` thì cần `gen_music.py` và `gen_voice.py` trước khi render.

## 6. Bước 3: làm một video giải thích (explainer)

1. **Kịch bản.** Viết/cắt theo `references/script-rules.md`. Mỗi khối là 1 id.
2. **Lời đọc.** Sửa `SEGMENTS` trong `scripts/gen_voice.py`, mỗi dòng dạng `(id, lời, rate, pitch)`. Id cuối là `cta`.
3. **Hình.** Sửa `META` + `SCRIPT` trong `src/explainer/script.tsx`, **cùng id, cùng thứ tự** với SEGMENTS.
4. Chạy `python scripts/gen_voice.py`. Script sinh mp3 và ghi đè `voiceoverDurations.ts` + `captions.ts` bằng số đo thật.
5. **Soi khung.** Chạy `npx remotion still Explainer out/f.png --frame=N --scale=0.4` rồi xem ảnh. Soi tối thiểu 3 khung: frame 0 (thumbnail), giữa hook (chip đã bật), giữa 1 cảnh point.
6. **Render.** Chạy `npx remotion render Explainer "out/<thư mục>/<tên>.mp4"`. Video dài thì cho chạy nền.
7. **Kiểm chứng** (bắt buộc, tự làm, không nhờ người dùng kiểm hộ):
   ```bash
   ffprobe -v error -show_entries format=duration:stream=codec_type -of default=nw=1 "<file>"
   ffmpeg -i "<file>" -af volumedetect -f null - 2>&1 | grep -E "mean_volume|max_volume"
   ```
   Kết quả cần: có cả stream video lẫn audio, **mean khoảng −21 đến −23 dB, max dưới −4 dB** (giọng nổi, không vỡ tiếng). Cuối cùng trích 1–2 frame từ file MP4 thật (`ffmpeg -ss <giây> -i … -frames:v 1`) để xem lại.

Làm video tiếp theo cùng định dạng thì **ghi đè** script + SEGMENTS rồi render ra tên file mới. Không đẻ composition mới cho mỗi video.

Cần định dạng thứ hai trong cùng dự án thì làm 4 việc:
- Copy `src/explainer/` sang `src/<tên>/`.
- Đổi `DIR` trong component mới.
- Đổi `TARGET` trong một bản copy của `gen_voice.py`.
- Thêm `<Composition>` ở `Root.tsx`.

## 7. Lớp chữ nền trong suốt và Montage

Đây là đường chính cho clip do công cụ AI tạo. Quy trình đầy đủ, bảng cỡ chữ, vùng an toàn, kiểm che mặt và lỗi thường gặp nằm ở `references/overlay-workflow.md`. Tóm tắt:

```bash
# 1) viết JSON (mẫu ở public/data/*.sample.json), ghi ĐỦ fps, width, height, durationSec của video gốc
# 2) render ra chuỗi PNG có alpha
npx remotion render OverlayAll out/overlay --sequence --image-format=png --props=data/overlay.json
# 3) ghép đè lên video gốc bằng ffmpeg
python <thư-mục-gói-Autovideo>/scripts/ghep_cuoi.py master.mp4 -o final.mp4 --overlay out/overlay   # chỉ chữ, giữ tiếng gốc; thêm --giong/--sfx/--nhac để ghép bản cuối
```

Composition lớp chữ: `Subtitles` (phụ đề ngắn một dòng, từ đang nói tô màu + to nhẹ), `KeywordCards` (thẻ highlight keyword, có vùng cấm để né mặt), `EndCard` (chữ chốt/CTA + tem số tập tùy chọn), `LogoBug` (logo PNG của người dùng), `OverlayAll` (cả bốn trong một lần render).

`Montage` ra thẳng MP4 (không phải PNG): `npm run montage` (đã gắn cờ màu đúng). Chỉ dùng khi cần chuyển cảnh hiệu ứng.

## 8. Chuẩn "khớp giọng + sinh động" (áp cho video explainer/cartoon)

1. **Đọc đúng tiếng Anh.** Lời đọc đi qua `to_speech()` (`viet_doc.py`) trước khi TTS. Màn hình vẫn giữ chữ gốc. Gặp từ đọc sai thì thêm 1 dòng vào `TERMS`, rồi test bằng `python scripts/viet_doc.py`.
2. **Caption karaoke bám giọng.** Mốc từng từ lấy theo độ dài audio thật. Từ đang đọc tô màu nhấn và phóng to 1.08. Mỗi dòng tối đa 5 từ.
3. **Caption trong vùng an toàn.** Đặt `bottom ≈ 430px` (khoảng 22% tính từ đáy). Sát đáy sẽ bị thanh nút của Reels/TikTok che. Chữ quan trọng đặt nửa trên màn hình.
4. **Frame 0 đẹp ngay.** Nền tảng lấy frame 0 làm thumbnail nên không fade từ đen, không delay tiêu đề. Hook có 3s tiêu đề to, sau đó thu nhỏ lên đầu và lộ các ý phụ.
5. **SFX khớp giọng.** Dùng `planSfx()`, đánh tiếng đúng đầu mỗi câu, không kêu trước giọng:
   - câu thường → `ting`
   - câu nói về tiền → `coin`
   - câu chốt muộn nhất → `sparkle`
   - chuyển cảnh → `whoosh`
   - CTA → `ding`
   - điểm nhấn riêng truyền qua `overrides` và neo bằng `wordF`
6. **Không đứng hình.** Camera zoom/pan chạy suốt cảnh, nhân vật lắc nhẹ (`head={Math.sin(f/8)*3}`), chip trải đều theo độ dài cảnh chứ không dồn hết vào 3 giây đầu. Hiệu ứng neo vào `wordF(id, i)`, không canh frame bằng tay.
7. **Âm lượng.** Voice 1.0 · nhạc nền 0.14–0.2 · SFX 0.16–0.32 (bảng `SFX_VOL`). Nhạc có thể đi theo đường cong: im ở hook để cú mở nặng, hạ khoảng 50% ở cảnh cần tập trung, fade cuối. Xem `references/voice-audio.md`. Nhạc nền có hay không là lựa chọn của người dùng, hãy hỏi.

## 9. Bẫy đã vấp

- **Id SEGMENTS lệch SCRIPT** thì cảnh câm hoặc caption sai cảnh. Luôn giữ cùng id, cùng thứ tự. `SCENE_IDS` tự lấy từ SCRIPT.
- **Headless Chromium thiếu glyph** `✓ ✕ → · —` và thiếu font emoji trong SVG, nên dùng `<Icon>` SVG của kit. Emoji trong chip HTML chạy được trên Windows nhưng không chắc chạy trên Linux/CI.
- **Font tiếng Việt**: dùng Be Vietnam Pro qua `@remotion/google-fonts` (subset `vietnamese`), đã nạp sẵn trong `Root.tsx`. Font riêng phải đủ dấu: thử chuỗi "ữ ặ ỡ ợ" trước khi chốt.
- **Console Windows cp1252** nghẹn tiếng Việt. Script Python nào cũng cần `sys.stdout.reconfigure(encoding="utf-8")`.
- **Ghi file tiếng Việt trên Windows**: không dùng PowerShell `Set-Content -Encoding UTF8` vì nó thêm BOM. Dùng công cụ ghi file của agent hoặc Python.
- **edge-tts `NoAudioReceived`**: script đã có retry 8 lần. Vẫn lỗi thì chạy lại.
- **Timing ghi trong kịch bản chỉ là ước lượng.** Đọc đủ chữ thường dài hơn 10–20%. Timeline thật luôn dựng theo độ dài giọng.
- **Clip nguồn ngắn hơn cảnh** thì hạ `rate` (ví dụ 0.83), đừng loop.
- **Số trong lời đọc** phải viết thành chữ: "3.5" → "ba chấm năm", "100%" → "một trăm phần trăm", "24/7" → "hai mươi tư trên bảy".
- Sửa lời đọc xong **phải chạy lại gen_voice** trước khi render, không thì dùng độ dài cũ.
- **Đưa video AI qua Remotion để render ra MP4 làm đổi màu.** Ảnh khung dạng JPEG (mặc định trong `remotion.config.ts`) làm lệch màu clip nguồn tới khoảng 9 mức trên thang 255 (đo trên clip thử). Với `Montage` luôn render bằng `--image-format=png --color-space=bt709` (đã có sẵn trong `npm run montage`); với chữ thì dùng đường PNG alpha + ffmpeg.
- **`--props` trộn với dữ liệu mặc định** của composition. Bản kit đã để mặc định trống khi render dòng lệnh để chữ mẫu không lọt vào video thật; tự thêm composition thì giữ nguyên nguyên tắc này.
- Chạy không giám sát (tự động theo lịch): dùng đường dẫn literal, tránh gán biến shell hay vòng `for` trong một lệnh, vì chúng dễ bật hỏi quyền.

## 10. Đặt tên và lưu file

- Xuất vào `out/<Kênh hoặc Chương trình>/`, không để lộn xộn ở gốc `out/`. Chuỗi PNG của lớp chữ để trong `out/<tên-video>/overlay/`, xóa sau khi ghép xong (rất nhiều file).
- Dữ liệu của từng video để trong `data/<tên-video>/` (JSON mốc từ, thẻ keyword, end-card). `public/data/*.sample.json` chỉ là mẫu.
- Tên gợi ý `D-M_N.mp4` (ngày-tháng_số thứ tự trong ngày), ví dụ `24-9_1.mp4`. Windows cấm `/` trong tên file.
- Làm hàng loạt/theo lịch thì ghi nhật ký chủ đề đã làm (`out/<kênh>/_da-lam.md`) để lần sau không lặp chủ đề.
