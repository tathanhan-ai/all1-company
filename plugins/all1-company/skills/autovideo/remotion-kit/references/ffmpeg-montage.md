# Edit / montage clip có sẵn bằng ffmpeg (KHÔNG Remotion)

Dùng khi người dùng đưa **clip/ảnh có sẵn + nhạc** và muốn cắt ghép thành 1 video: tri ân, highlight, ghép nhạc, cắt khớp beat. Công cụ là ffmpeg + Pillow (PIL) + numpy/scipy; script viết mới cho từng dự án (đặt trong thư mục tạm), hoặc dùng sẵn các script ở `scripts/` của gói Autovideo (`dung_clip.py`, `ghep_cuoi.py`, `soan_nhac.py`...). Video xuất ra để cạnh file nguồn.

## Quy trình 5 bước (mỗi bước 1 script Python; tên dưới đây là ví dụ để bạn tự viết, không có sẵn trong gói)

1. `analyze_music.py`: phân tích nhạc.
2. `build_shots.py`: cắt và chuẩn hoá từng cảnh, ghép thành montage.
3. `build_ending.py`: cảnh kết.
4. `make_title.py`: vẽ PNG chữ trong suốt bằng PIL.
5. `build_final.py`: ghép nhạc, overlay chữ, hiệu ứng, xuất file.

## "Xem" được nội dung clip trước khi cắt

```bash
ffmpeg -i clip.mp4 -vf "fps=1/2,scale=200:-1,tile=5x6" -frames:v 1 sheet.png
```

Sau đó Read ảnh lưới này. Mục đích là chọn đúng khoảnh khắc đắt, và phát hiện **cảnh chèn lạ hoặc caption đã cháy sẵn vào pixel** (bản edit TikTok hay có) để tránh mốc cắt đó hoặc crop bỏ.

## Phân tích nhạc không cần librosa

- Decode sang WAV mono qua ffmpeg, rồi xử lý bằng numpy/scipy.
- RMS energy theo cửa sổ để tìm đoạn cao trào (điệp khúc).
- Spectral flux (`scipy.signal.stft`) để tìm onset và tempo.
- **Chiêu tạo cảm xúc:** cho khoảnh khắc mạnh nhất của clip TRÙNG đỉnh năng lượng nhạc, tức `music_start = t_đỉnh_nhạc − t_khoảnh_khắc`.

## Gotcha ffmpeg đã vấp

- **Slow-mo:** dùng `setpts=(PTS-STARTPTS)/speed` và đặt **`-t dur` ở OUTPUT** (sau `-vf`). Đặt `-t` ở input thì cảnh ra ngắn hụt khoảng 19%.
- **zoompan Ken Burns bị đen mép:** input phải LỚN hơn khung ra (prescale khoảng 1.3×), rồi dùng `x='(iw*zoom-W)/2':y='(ih*zoom-H)/2'`.
- **`fade=t=out` làm tối vĩnh viễn tới hết clip.** Muốn dip-to-black giữa 2 đoạn thì fade trên nhánh montage TRƯỚC khi concat.
- **Ảnh tĩnh làm overlay hoặc nền:** BẮT BUỘC `-loop 1` ở input, không thì ảnh chỉ hiện ở frame 0.
- **Khung gốc dính dải đen hoặc caption:** probe và trích frame để kiểm, crop theo từng cảnh.
- **Nhạc master sát 0 dB:** thêm `volume=0.85`, tránh méo khi qua AAC.

## Chữ đẹp = PIL, không dùng drawtext

- Vẽ PNG trong suốt: gradient fill, glow (GaussianBlur nhiều lớp), halo mờ thay cho khung đen, có tracking chữ.
- Overlay bằng ffmpeg, kèm fade và hiệu ứng trượt lên.
- **Font phải đủ dấu tiếng Việt.** Trên Windows, `constani.ttf` (Constantia Italic) đẹp và đủ dấu. **Georgia Italic và Gabriola thiếu glyph `ữ`** (hiện ô vuông). Render thử chuỗi "ữ ặ ỡ ợ" trước khi chốt font.
- Split 2 hình "hoà vào nhau": dùng `Image.composite(A, B, mask_gradient)` + quầng sáng ở vùng giao, đừng chia bằng vạch cứng.

## Tỉ lệ & encode

- Feed: 4:5 (1080×1350). Dọc: 9:16 (1080×1920).
- Encode: `-c:v libx264 -crf 18 -pix_fmt yuv420p -c:a aac -b:a 192k -movflags +faststart`

## Muốn chữ có hoạt họa (phụ đề từng từ, thẻ keyword, chữ chốt)

Chữ vẽ bằng PIL chỉ là ảnh tĩnh. Khi cần chữ chuyển động bám mốc lời, dùng các composition lớp chữ trong `kit/src/overlay/` (render PNG nền trong suốt rồi ghép bằng ffmpeg): xem `references/overlay-workflow.md`.
