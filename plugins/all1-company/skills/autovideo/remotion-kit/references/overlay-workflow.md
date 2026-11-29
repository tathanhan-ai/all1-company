# Quy trình lớp chữ nền trong suốt (phụ đề, thẻ keyword, logo, chữ chốt) và Montage

Dùng cho clip do công cụ AI tạo: chữ được vẽ ở một lớp riêng (PNG có alpha) rồi ffmpeg ghép đè lên video gốc. **Vì sao không để Remotion ôm luôn video gốc:** Remotion giải mã từng khung rồi encode lại, làm lệch màu và giảm chất lượng clip AI (đo thật: màu lệch tới ~9/255 khi khung trung gian là JPEG). Đường PNG alpha + ffmpeg chỉ encode clip một lần.

## Mục lục
1. Tổng quan quy trình
2. Đo video gốc, khớp fps
3. Lấy mốc từ và đặt mốc thẻ
4. Viết JSON cho từng lớp
5. Bảng cỡ chữ và vùng an toàn
6. Render, soi, ghép, kiểm
7. Montage (ghép clip có chuyển cảnh)
8. Lỗi thường gặp

## 1. Tổng quan quy trình

```
video gốc (master)  ──ffprobe──►  fps, rộng, cao, độ dài
lời nói trong video ──chép lời──►  mốc từ (word timestamps)
                                      │
JSON (mốc từ + thẻ + chữ chốt + logo) ┘
        │
        ▼  npx remotion render OverlayAll out/overlay --sequence --image-format=png --props=<json>
chuỗi PNG có alpha (element-000.png, ...)
        │
        ▼  python scripts/ghep_cuoi.py master.mp4 -o final.mp4 --overlay out/overlay
final.mp4  ──► kiểm chữ không che mặt, xem lại khung thật
```

Làm trong thư mục dự án đã copy từ `kit/` (xem `README-REMOTION.md`, Bước 2): `scripts/ghep_cuoi.py`, `scripts/kiem_chu_mat.py` và công cụ chép lời nằm ở thư mục `scripts/` của gói Autovideo (gốc skill, ngang hàng với `remotion-kit/`), không nằm trong `kit/`. Composition có sẵn: `Subtitles`, `KeywordCards`, `EndCard`, `LogoBug` (từng lớp riêng), `OverlayAll` (cả bốn trong một JSON, một lần render). JSON mẫu: `public/data/*.sample.json`. Xem trước trong `npx remotion studio` (Studio nạp dữ liệu mẫu; render dòng lệnh thì chỉ dùng JSON của bạn).

## 2. Đo video gốc, khớp fps

```bash
ffprobe -v error -select_streams v:0 -show_entries stream=width,height,r_frame_rate,nb_frames,duration -of default=nw=1 master.mp4
```

Ghi bốn số vào JSON: `fps`, `width`, `height`, `durationSec`. Vì sao phải khớp: chuỗi PNG không mang thông tin thời gian, ffmpeg gán `fps` của video cho nó; lệch fps thì chữ trôi dần so với tiếng.

- Clip tạo bằng công cụ AI thường có fps riêng (24 hoặc 30, tùy công cụ): luôn đọc thực tế, đừng giả định.
- Master ghép từ nhiều clip khác fps: dựng master ở **một fps cố định** trước (`-vf fps=30`), rồi mới tính mốc và render chữ.
- Video quay bằng điện thoại thường có fps biến thiên (VFR): đổi sang fps cố định trước (`ffmpeg -i in.mp4 -vf fps=30 -c:a copy out.mp4`).
- Render đúng khổ video; script ghép sẽ cảnh báo nếu PNG khác khổ và tự co lại.
- Luôn ghi `durationSec` bằng độ dài video; bỏ trống thì độ dài tính theo phần tử cuối cùng + 0,5 s.

## 3. Lấy mốc từ và đặt mốc thẻ

**Mốc từ** là danh sách `{w, t, d}` (từ, giây bắt đầu, độ dài giây). Composition cũng nhận dạng `{word, start, end}` của whisper/faster-whisper, không cần đổi tên. Lấy từ công cụ chép lời có mốc từ (xem thư mục `scripts/` của gói Autovideo; hoặc faster-whisper với `word_timestamps`).

- **Chép lời từ chính file master cuối** (sau khi cắt, tăng tốc, thay nhạc). Mốc lấy từ bản trước khi cắt sẽ lệch.
- **Sửa chính tả trước khi render.** Chép lời hay sai dấu, tên riêng, số. Phụ đề phải khớp điều thật sự được nói; đừng dán chữ kịch bản nếu giọng đọc đã đổi ý.
- **Kiểm mốc bằng mắt:** soi 3 khung (đầu, giữa, cuối), rồi nghe 10 giây xem từ sáng lên có khớp tiếng không. Mốc lệch đều ~0,1–0,2 s thì chỉnh `layout.lead` (từ sáng sớm hơn), không sửa từng từ.
- Đoạn có nhạc to hoặc nhiều người nói chồng nhau cho mốc kém: kiểm kỹ hơn, hoặc cho `hide` đoạn đó.
- Phụ đề **một dòng, tối đa ~4 từ** (`maxWords`, `maxChars`): người xem đọc nhanh, mắt không rời mặt nhân vật. Dòng quá dài tự co cỡ chữ, nhưng nên ngắt ngắn từ đầu.

**Mốc thẻ keyword:** chọn từ khóa trong mốc từ, đặt `t` = giây của từ đó trừ 0,05–0,15 (thẻ hiện ngay trước hoặc cùng lúc lời nói, không sau).
- Giữ `d` = 1,6–2,6 giây; không quá một thẻ cùng lúc; cách nhau ≥ 2 giây.
- Xen kẽ trái/phải (`ax: "l"` rồi `"r"`) để mắt không dồn một bên.
- Chữ ngắn: `text` ≤ 3 từ mỗi dòng, ≤ 2 dòng; `sub` ≤ 4 từ. Một thẻ = một ý. Thẻ nhấn mạnh nhất cuối video dùng `hero: true`.

**Chữ chốt (`EndCard`):** `t` đặt lúc câu chốt bắt đầu hoặc ~1–2 giây trước hết video; đừng để phụ đề chồng lên (đưa đoạn đó vào `subtitles.hide`).

## 4. Viết JSON cho từng lớp

Mọi vị trí là **tỉ lệ khung (0..1)**, mọi cỡ chữ/độ dày viền tính theo khung có **cạnh ngắn = 1080 px** rồi tự co theo độ phân giải. Một JSON gộp (`OverlayAll`), khóa nào vắng thì lớp đó không vẽ:

```json
{
  "fps": 30, "width": 1080, "height": 1920, "durationSec": 42.5,
  "zones": [{"x0": 0.3, "y0": 0.15, "x1": 0.7, "y1": 0.45, "t0": 3.0, "t1": 9.5, "label": "mặt"}],
  "subtitles": {"words": [{"w": "Xin", "t": 0.5, "d": 0.3}], "style": {"activeColor": "#FFD83D"}, "layout": {"y": 0.74}},
  "cards": {"items": [{"t": 4.2, "d": 2.2, "text": "ĐIỂM NỔI BẬT", "sub": "DÒNG PHỤ", "x": 0.04, "y": 0.06, "ax": "l"}]},
  "logo": {"src": "logo/logo.png", "corner": "tl"},
  "endcard": {"t": 39.5, "lines": [{"text": "Lời chốt"}], "button": {"text": "Nút", "bg": "#FFD83D", "ink": "#1B1814"}}
}
```

| Lớp | Khóa chính | Ghi chú |
|---|---|---|
| `subtitles` | `words`, `style` (font, weight, size, uppercase, color, activeColor, activeScale, strokeWidth, strokeColor, shadow, box), `layout` (x, y, maxWords, maxChars, breakGap, hold, maxWidth, lead), `hide` | Từ đang nói đổi `activeColor` + to `activeScale`. `font` chọn trong Be Vietnam Pro, Montserrat, Roboto, Nunito, Oswald, Lexend, Anton; hoặc `fontFile` (font của bạn trong `public/`, phải đủ dấu) |
| `cards` | `items` {t, d, text, sub, x, y, ax, size, tilt, hero, alt, fixed}, `style` (bg, ink, subBg, subInk, size, uppercase…), `zones`, `debug` | `x` là mép trái/phải/tâm tùy `ax`; `y` là mép trên thẻ |
| `endcard` | `t`, `d`, `y`, `lines`, `button`, `note`, `scrim`, `style`, `badge` | `badge` = tem tròn (nhãn + số tập), có `x, y, size, t, d` riêng |
| `logo` | `src`, `corner` hoặc `x,y`, `margin`, `logoWidth`, `opacity`, `t0, t1`, `plate` | `src` là PNG nền trong suốt của bạn đặt trong `public/`; gói không kèm logo nào. Để trống thì không vẽ gì |
| `zones` | `{x0,y0,x1,y1,t0?,t1?,label?}` | Vùng cấm cho thẻ keyword (mặt người) |

Logo cũng dùng được để che một góc hình (ví dụ dấu hiệu của công cụ AI khi gói của bạn không có bản xuất sạch): đặt `corner`/`x,y` đúng góc đó và bật `plate` (tấm nền đặc bo tròn) cho kín.

## 5. Bảng cỡ chữ và vùng an toàn

Giá trị khởi điểm rút từ các video đã dựng; giao diện nền tảng đổi liên tục, hãy soi lại trên khung thật (chưa kiểm trên từng nền tảng).

**Vùng an toàn 9:16 (1080×1920):** chừa ~9% trên (thanh trạng thái, tìm kiếm), **~22% dưới** (mô tả, nút, thanh tiến trình), ~14% bên phải trong khoảng 45–85% chiều cao (cột nút thích/bình luận), ~5% bên trái.
**Vùng an toàn 16:9 (1920×1080):** chừa 5% mọi cạnh; phụ đề ở khoảng 84–90% chiều cao.

| Thành phần | 9:16 | 16:9 |
|---|---|---|
| Phụ đề `size` | 52–60 (mặc định 56) | 52–64 |
| Phụ đề `layout.y` (tâm dòng) | 0,70–0,76 (không thấp hơn 0,78) | 0,84–0,90 |
| Phụ đề `maxWords` | 3–4 | 4–6 |
| Thẻ keyword `size` | 50–62 | 56–72 |
| Thẻ keyword `x`, `y` | x 0,04 (trái) hoặc 0,96 (phải), y 0,05–0,12 | x 0,04/0,96, y 0,06–0,12 |
| End-card dòng chính / phụ | 64–76 / 48–56 | 64–80 / 48–56 |
| End-card nút `size` | 44–52 | 44–52 |
| End-card `y` (tâm khối) | 0,60–0,68 | 0,55–0,65 |
| Logo `logoWidth` | 0,14–0,22 | 0,08–0,12 |
| Logo `margin` | x 0,05, y 0,07 | x 0,03, y 0,05 |
| Tem `badge.size` | 100–130 | 100–130 |

Chữ nhỏ hơn ~40 đơn vị khó đọc trên điện thoại. Viền chữ (`strokeWidth` 6–10) giữ chữ rõ trên nền sáng lẫn tối; thêm `box` (nền mờ) khi nền video quá rối.

## 6. Render, soi, ghép, kiểm

1. **Soi một khung** (vài giây, trước khi render dài):
   ```bash
   npx remotion still OverlayAll out/f.png --frame=90 --image-format=png --props=data/overlay.json
   ffmpeg -y -ss 3 -i master.mp4 -i out/f.png -filter_complex "overlay=0:0" -frames:v 1 out/soi.png
   ```
   Thêm `"debug": true` vào `cards` để vẽ vùng cấm (đỏ) và khung thẻ (xanh lá = giữ vị trí gốc, xanh dương = đã dạt sang chỗ khác, cam = không còn chỗ trống); tắt khi render thật.
2. **Render chuỗi PNG alpha:**
   ```bash
   npx remotion render OverlayAll out/overlay --sequence --image-format=png --props=data/overlay.json
   ```
   Bắt buộc có `--sequence --image-format=png`; thiếu một trong hai thì ra video/ảnh không có alpha. Thử ngắn: thêm `--frames=0-89`. Tốc độ tham khảo: 12 giây ở 30 fps (360 khung 1080×1920) ~17 giây trên máy thử.
3. **Ghép bằng ffmpeg:**
   ```bash
   python scripts/ghep_cuoi.py master.mp4 -o final.mp4 --overlay out/overlay
   ```
   Muốn nhiều lớp chữ thì dùng `OverlayAll` để gộp trong một lần render (script nhận một chuỗi PNG). Script tự dò số chữ số tên file; có `--giong/--sfx/--nhac` thì ghép luôn âm thanh và chuẩn âm. Tự gõ ffmpeg thì:
   ```bash
   ffmpeg -i master.mp4 -framerate 30 -i out/overlay/element-%03d.png \
     -filter_complex "[0:v][1:v]overlay=0:0:eof_action=pass:format=auto[v]" -map "[v]" -map 0:a? -c:a copy \
     -c:v libx264 -crf 16 -preset slow -pix_fmt yuv420p -t <độ dài> final.mp4
   ```
   (`%03d` phải khớp số chữ số trong tên file; đo thật: màu chữ sau ghép lệch ≤ 1/255 so với JSON.)
4. **Kiểm trước khi giao:**
   - Chữ không che mặt: chạy `scripts/kiem_chu_mat.py` trên video đã ghép. Trùng mặt thì thêm vùng mặt (theo thời gian) vào `zones` để thẻ tự dạt, nâng `layout.y` hoặc `hide` phụ đề đoạn đó, rồi render lại.
   - Trích 3–4 khung từ `final.mp4` thật (đầu, một thẻ, một câu phụ đề dài nhất, end-card) và xem lại; thử dấu tiếng Việt ở dòng dài nhất.
   - `ffprobe` file cuối: đúng fps, khổ, độ dài, còn âm thanh.
5. Xóa chuỗi PNG sau khi ghép xong (rất nhiều file).

## 7. Montage (ghép clip có chuyển cảnh)

Chỉ dùng khi cần chuyển cảnh hiệu ứng hoặc cắt theo nhịp nhạc. Chỉ nối thẳng các clip thì dùng ffmpeg (`references/ffmpeg-montage.md`).

- Sao chép `public/data/montage.sample.json` thành `data/montage.json`, đổi `src` sang clip đặt trong `public/`, ghi `fps`, `width`, `height`.
- **Chế độ nối tiếp:** mỗi clip có `dur` (giây). **Chế độ mốc:** mỗi clip có `at` (giây trên timeline, clip đầu = 0) kèm `durationSec`; thêm `beat: {"bpm":100,"firstBeat":0.1,"snap":true,"snapEvery":2}` để kéo mốc cắt về beat gần nhất.
- `transition` của clip i là cách **rời** clip i sang clip i+1: `cut`, `whip`, `zoom_blur`, `flash`. Clip kế tiếp bắt đầu đúng mốc, chuyển cảnh chạy trong `transitionSec` (mặc định 0,3 s) ngay sau mốc. `transitionSfx` gắn tiếng (tên file trong `public/sfx`, không đuôi) vào từng loại.
- Tùy chọn: `rate` (tốc độ), `trimStart`, `slowZoom`, `music`, `flashes`, `beat.punch` (nhấp theo nhịp). Clip nguồn phải đủ dài: `trimStart + dur × rate + thời lượng chuyển cảnh`.
- **Render đúng cờ màu:**
  ```bash
  npx remotion render Montage out/montage.mp4 --image-format=png --color-space=bt709 --props=data/montage.json
  ```
  (`npm run montage`). Mặc định ảnh khung là JPEG làm lệch màu clip; đo thật: màu giữa khung lệch (47,131,199) so với nguồn (56,137,196) khi dùng JPEG, và (55,136,195) khi dùng PNG + bt709. PNG chậm hơn (thử: 330 khung 1080×1920 ~1,5 phút). Nhiều clip nặng mà thiếu RAM thì thêm `--concurrency=2`.
- Montage ra video; **chữ vẫn thêm bằng lớp chữ + ffmpeg** (dùng Montage làm `master.mp4`, mốc từ chép lại từ chính nó).

## 8. Lỗi thường gặp

| Triệu chứng | Nguyên nhân / cách xử lý |
|---|---|
| Chữ lệch dần so với tiếng | `fps` trong JSON khác video, hoặc video có fps biến thiên: đo lại bằng ffprobe, đổi video sang fps cố định |
| Chữ mẫu lạ hiện trong video thật | Remotion trộn `--props` với `defaultProps`; composition có sẵn đã để mặc định trống khi render dòng lệnh. Tự thêm composition thì đừng đặt dữ liệu mẫu làm `defaultProps` ngoài Studio |
| Độ dài chuỗi PNG sai | Thiếu `durationSec` hoặc `fps` trong JSON; `--props` trộn (không thay) với mặc định |
| Nền đen/trắng đặc thay vì trong suốt | Render ra mp4/JPEG: thiếu `--sequence --image-format=png` |
| ffmpeg báo không thấy file `element-%03d.png` | Số chữ số khác (render `--frames` ngắn thì ít chữ số hơn); dùng `scripts/ghep_cuoi.py` (tự dò) hoặc sửa `%0Nd` |
| Dấu tiếng Việt thành ô vuông | Font không có glyph: dùng font trong danh sách (đã nạp subset vietnamese) hoặc `fontFile` đã thử chuỗi "ữ ặ ỡ ợ" |
| Font không tải được | Google Fonts cần mạng lúc render đầu tiên; offline thì dùng `fontFile` |
| Thẻ keyword đè mặt | Thêm `zones` (theo thời gian), thêm `alt` cho thẻ; `debug: true` để soi. Cảnh báo "không còn vị trí trống" trong log: đổi vị trí tay |
| Phụ đề che nút nền tảng | Giữ `layout.y` ≤ 0,76 ở 9:16 |
| Phụ đề tràn mép | Giảm `maxWords`/`maxChars`/`size` (dòng quá rộng tự co, nhưng nên ngắt ngắn) |
| Logo có nền trắng thay vì trong suốt | PNG gốc không có kênh alpha: xuất lại PNG nền trong suốt |
| Chữ nhòe/sai màu sau ghép | Đã encode video gốc qua Remotion/JPEG trước đó; luôn lấy video gốc nguyên bản làm `--video` |
| Render lần đầu rất lâu | Remotion tải Chrome headless (~100 MB) một lần |
