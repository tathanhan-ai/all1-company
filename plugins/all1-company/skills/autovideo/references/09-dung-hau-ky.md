# Bước 9: Dựng hậu kỳ (Remotion + ffmpeg)

Mục tiêu: từ clip/ảnh thô của công cụ AI ra **video hoàn chỉnh** (cắt đúng chỗ, nối mượt, màu ổn, chữ đẹp, âm thanh sạch). Công cụ nằm trong `remotion-kit/` (đọc `remotion-kit/README-REMOTION.md` cho cách cài và render) và `scripts/` (đọc `scripts/README.md`).

Mục lục: 1 Dòng chảy · 2 Chọn ffmpeg hay Remotion · 3 Xử lý clip thô · 4 Cắt · 5 Màu · 6 Tiếng · 7 Lớp chữ · 8 SFX và nhạc · 9 Ghép cuối · 10 Dựng thuần Remotion · 11 Cấu trúc thư mục

## 1. Dòng chảy
```
clips/ (thô) → xử lý góc/dấu hiệu công cụ → cắt theo ranh giới shot → chuẩn hóa (độ phân giải, fps, âm) →
khớp màu chỗ nối → nối → master.mp4 + giong.wav → lớp chữ (PNG alpha) → SFX + nhạc → ghép cuối → kiểm → giao
```
Làm phần 0 chi phí trước và song song với lúc công cụ AI đang tạo clip (lớp chữ, SFX, nhạc, khung dựng).

## 2. Chọn ffmpeg hay Remotion
- **ffmpeg / scripts**: cắt, nối, đổi tốc độ, chuẩn âm, khớp màu, ghép lớp chữ lên clip. Nhanh, không đổi màu clip ngoài ý muốn.
- **Remotion**: lớp chữ/đồ họa (phụ đề, thẻ keyword, CTA, logo), cảnh hoạt hình/người que, ghép nhiều clip có chuyển cảnh phức tạp, hoạt cảnh sơ đồ.
- **Quy tắc quan trọng**: nếu clip là video AI mà chỉ cần chữ đè lên, render lớp chữ ra **chuỗi PNG có alpha** rồi ghép bằng ffmpeg. Lý do: Remotion re-encode video nhúng vào và làm đổi màu; lớp PNG thì giữ nguyên clip gốc.

## 3. Xử lý clip thô
- **Dấu hiệu của công cụ ở góc hình** (ví dụ ký hiệu/ watermark): dùng bản xuất không dấu nếu gói của người dùng có; nếu không, **cắt+phóng nhẹ** khỏi khung, hoặc **phủ logo của chính người dùng** (`scripts/che_goc_logo.py`). Không xóa dấu bằng cách khác.
- **Chuẩn hóa**: đưa mọi clip về cùng độ phân giải/fps (`scripts/dung_clip.py`), phóng đại bằng thuật toán chất lượng (Lanczos) nếu cần.
- **Thẻ màu (color tag) phải đồng nhất.** Clip từ các công cụ khác nhau có thể gắn thẻ màu khác nhau (BT.709, BT.601…). Nối chúng thành một master lẫn thẻ làm lớp chữ chồng lên **biến mất sạch sau chỗ nối** mà ffmpeg không báo lỗi. `dung_clip.py` đưa mọi đoạn về BT.709; `ghep_cuoi.py` tự phát hiện và gắn lại thẻ nếu master bị lẫn. Nếu dựng bằng cách khác, tự kiểm lớp chữ còn hiện đủ ở cuối video.
- **Render Remotion cho clip AI** phải dùng `--image-format=png --color-space=bt709`; mặc định JPEG làm lệch màu clip (đã đo khoảng 9/255). Lớp chữ trong suốt thì dùng chuỗi PNG như mục 2.

## 4. Cắt clip
- **Cắt theo ranh giới shot, không để mảnh shot.** Khi clip nhiều shot hoặc cuối clip AI bị lỗi, điểm vào/ra phải rơi trên ranh giới shot (`scripts/cat_shot.py` cho mốc). Lý do: mảnh shot vài khung hình xuất hiện thành "chớp nhoáng", người xem thấy giật.
- **Cắt theo khung**: nếu cuối clip có lỗi (đồ biến mất, mặt trôi), cắt tại khung cuối còn tốt (`clip.mp4@N` trong `dung_clip.py`) và dùng khung đó làm khung đầu cho clip kế khi nối liền.
- **Giữ đuôi tiếng** ~0,1–0,15 s sau câu cuối để không cụt chữ (người nghe nhận ra ngay): `dung_clip.py --duoi-tieng 0.14`. Mặc định tắt vì đuôi có thể kéo theo tiếng thừa của cảnh bị cắt; bật khi chữ cuối bị cụt rồi kiểm lại bằng `kiem_tieng.py`.
- Cắt khoảng lặng thừa; **chèn lặng ≤ 0,6 s** giữa các câu để không đứt mạch mà cũng không chậm.

## 5. Màu
- Công cụ có thể đổi tông màu giữa các clip/khung (nhất là khi nối bằng khung cuối→khung đầu). `scripts/do_mau.py` đo nền tĩnh từng clip → **khử nhảy màu trong clip và khớp tông ở chỗ nối**; đừng ép mọi clip về một clip mẫu (có thể làm hỏng clip đó).
- Muốn "sáng tươi nhưng thật": cân trắng trước (vùng trung tính phải R≈G≈B), làm sáng bằng gamma/lift, tránh tăng bão hòa; **đo trước/sau**, so cạnh bản gốc. "Xỉn" khác "ngả vàng" (xem `references/luat-chung.md`).
- Không dùng bộ lọc tự động làm da/gỗ/trắng ngả màu lạ; luôn xem lại ở khung có da và có vùng trắng.

## 6. Tiếng
- Giọng từ clip: chuẩn âm từng clip trước khi nối (`dung_clip.py`/`chuan_am.py`), cuối cùng loudnorm toàn bản (khoảng -14 đến -16 LUFS cho mạng xã hội).
- **Giọng lồng ngoài** (clip câm): tạo bằng `scripts/tao_giong.py` (hoặc người thật thu/dịch vụ giọng trả phí), đặt từng đoạn theo mốc cảnh, kiểm độ dài đoạn so với clip rồi đưa vào `ghep_cuoi.py --giong` như giọng thường. Không khớp môi nên ưu tiên cảnh không cận miệng.
- **Tốc độ nói**: công cụ có trần tốc độ đọc. Muốn nhanh hơn, làm ở hậu kỳ bằng `atempo` (thường +5–10%, không vượt ~+15% để khỏi mất tự nhiên). Rút lặng giữa các câu trước khi tăng tốc.
- Rà **lặp từ** trước khi giao: nghe chậm 0,5× và chạy `scripts/kiem_tieng.py`; sửa không tốn chi phí bằng cách cắt đoạn lặp (`drop`/`cut` trong file spec dựng), thử bằng ffmpeg `atrim`; cắt giữa âm tiết làm mất chữ nên thử vài điểm.
- Quét **tiếng vấp/lặp, tiếng thừa chỗ nối** bằng `scripts/kiem_tieng.py`; whisper hay làm tròn che lỗi vấp nên đừng chỉ dựa vào phiên âm.

## 7. Lớp chữ
- Phụ đề **ngắn một dòng** (≤ ~4 từ), từ đang nói được tô nổi; khung an toàn theo nền tảng (không dưới vùng giao diện của ứng dụng).
- Thẻ highlight keyword đặt vùng trống (thường góc trên), bám mốc từ (`scripts/moc_tu.py`).
- Chữ chốt/CTA cuối, logo góc của người dùng.
- **Không che mặt**: kiểm bằng `scripts/kiem_chu_mat.py` từng khung; mục tiêu 0 khung vi phạm.
- Chi tiết cách chạy: `remotion-kit/references/overlay-workflow.md`.

## 8. SFX và nhạc
- **Hỏi người dùng** có nhạc nền không (một số người muốn video chỉ có giọng + SFX). Mặc định đề xuất: tự soạn, nhẹ.
- **Ưu tiên thư viện SFX đi kèm** (`thu-vien-sfx/`, 86 file chia 9 nhóm; tìm bằng `scripts/tim_sfx.py`, đặt vào `sfx.json` bằng `{"t": giây, "id": mã, "g": 0.5}` rồi chạy `scripts/soan_sfx.py`) hoặc thư viện riêng của người dùng (`~/.autovideo/thu-vien-sfx/`); chỉ tự tổng hợp loại thư viện thiếu. File thư viện lấy từ Mixkit: nhắc người dùng đọc mục giấy phép trong `thu-vien-sfx/README.md`, nhất là khi video chạy quảng cáo có tiền (`soan_sfx.py` tự chuẩn hóa đỉnh nên file vượt 0 dBFS không còn vấn đề). Quy tắc khởi điểm cho quảng cáo/giải thích: 1–2 SFX chói tần số cao ở 1–2 giây đầu để giữ người xem, sau đó thưa, khoảng 7 giây một SFX nhấn, bám nhịp cắt (con số này là kinh nghiệm cá nhân, đo hiệu quả rồi chỉnh). Phim kịch tính thì tự tổng hợp kiểu phim (drone, tim đập, hít thở, boom siêu trầm có lớp nghe được trên loa điện thoại) thay vì âm "ting/sparkle" rẻ.
- SFX tự tổng hợp (`scripts/soan_sfx.py`): whoosh ở chuyển cảnh, "boom/braam" ở điểm nhấn, tick, hơi thở trước câu quan trọng… Đặt theo mốc từ/cắt cảnh; không rải đều. Bộ tự tổng hợp thiên về hiệu ứng chuyển cảnh/điện ảnh; âm đời thường (rót nước, lật trang, chén) không có: dùng âm thanh gốc của clip (một số công cụ tính thêm phí) hoặc thư viện SFX có giấy phép của người dùng.
- Nhạc tự soạn (`scripts/soan_nhac.py`): chọn thể loại hợp tông (video sáng nhẹ không dùng nhạc "truyền động lực"); BPM khớp nhịp cắt; hợp âm chốt rơi đúng lúc nói xong.
- **Mức nhạc**: khoảng 10–11 dB dưới giọng khi có lời (13 dB thường quá nhỏ, 8 dB hơi to); cho người dùng nghe vài mức nếu họ chưa chắc.
- Nhạc tải từ ngoài: hỏi người dùng, ghi nguồn và giấy phép.

## 9. Ghép cuối
`scripts/ghep_cuoi.py`: master + chuỗi PNG chữ + giọng + SFX + nhạc, giữ khung cuối 1–2 giây, loudnorm, xuất mp4 (và bản nhẹ để xem nhanh). Render Remotion chạy nền, đặt số luồng hợp lý để máy không treo.

## 10. Dựng thuần Remotion
Dạng hoạt hình/giải thích hoặc ghép nhiều clip có chuyển cảnh whip/zoom/chớp: dùng composition của `remotion-kit` (`explainer`, `cast`, `stick`, `Montage`…). Timeline co giãn theo độ dài giọng thật. Xem `formats/hoat-hinh-code.md`.

## 11. Cấu trúc thư mục dựng
```
clips/    clip thô từ công cụ AI
clips-xu-ly/   đã xử lý góc/chuẩn hóa
dung/     master.mp4, giong.wav, mốc cắt, file cấu hình dựng (JSON)
chu/      JSON dữ liệu chữ + chuỗi PNG
am-thanh/ sfx.wav, nhac.wav
kiem/     tờ khung, báo cáo kiểm
giao/     bản cuối
```

## 12. Sai lầm hay gặp
- Dùng Remotion đè lên video AI → đổi màu clip. (Dùng PNG alpha.)
- Chuyển cảnh/chớp/zoom rải đều theo mẫu cố định thay vì phục vụ nghĩa của lời.
- Đổi nhịp cắt mà không soạn lại nhạc (nhạc lệch mốc).
- Quên kiểm âm thanh khi đổi tốc độ.
- Dựng xong mới phát hiện clip hỏng: kiểm clip ngay khi về (bước 8).
