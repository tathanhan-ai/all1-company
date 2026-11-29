# Hướng dẫn thao tác góc tay (công thức nấu ăn), không mặt người

Mục lục: 1 Là gì · 2 Nhận biết · 3 Cấu trúc, nhịp · 4 Chia clip · 5 Khả năng cần có · 6 Kịch bản · 7 Prompt · 8 Rủi ro · 9 Hậu kỳ · 10 Dự toán

## 1. Dạng này là gì, khi nào dùng
Video 40–47 s, khổ dọc, hướng dẫn một công thức hoặc một thao tác bằng tay: chỉ thấy đôi tay, dụng cụ, nguyên liệu trên một "phim trường" cố định (bàn, thớt, bát, nồi). Không có mặt người. Một giọng đọc ngoài hình giảng từng bước, phụ đề hiện từng câu, mỗi bước kèm một lý do ngắn. Mục tiêu thường là xây kênh (lưu, theo dõi), không bán hàng trực tiếp.

Dùng cho nấu ăn, pha chế, thủ công, chăm cây, làm đẹp tại nhà, sửa đồ nhỏ: bất cứ thứ gì chia được thành 6–8 bước làm bằng tay. Cách đổi món: chỉ cần "thẻ công thức" mới (mục 6) và ảnh khung đầu mới. Món có nhiều thao tác tay nhỏ (cuốn, gói, nhào) khó hơn món dùng dụng cụ lớn.

## 2. Nhận biết khi xem video mẫu
- Không thấy mặt; thấy tay áo, dụng cụ, nguyên liệu. Camera cố định, góc cao 45–60° nhìn xuống; cảnh cuối thường macro ngang với nền mờ.
- 10–12 cảnh nhưng chỉ ~6 cú cắt thật: vài cảnh là một take liền (đo bằng ffmpeg với ngưỡng 0,3 và 0,15 rồi so). Take dài 10–12 s cho bước chính, cảnh 1,5–2 s cho chi tiết.
- Đồ nền cố định xuyên video (bàn gỗ, bình hoa, hũ, bát, thớt), màu ấm đậm. Cắt thẳng, không hiệu ứng chuyển cảnh.
- Giọng đọc ngoài hình rất đều; phụ đề thanh màu (vàng chữ đỏ) mỗi câu một khối; thường không nhạc; có thể có tiếng bếp rất nhỏ.
- Hook nêu nỗi đau trong 3 s đầu; mỗi bước có "lý do"; lúc chờ nấu có câu kêu gọi theo dõi; kết bằng gắp thành phẩm sát ống kính + "thích thì lưu lại".
- Mẫu đăng lại từ video nước khác thường có lời dịch máy lỗi (sai tên nguyên liệu, sai thuật ngữ): học cấu trúc, viết lời mới đúng tiếng Việt.

## 3. Cấu trúc và nhịp
- Khổ 9:16, 40–47 s. Hook (0–3 s: nỗi đau + hứa hẹn) → 6–8 bước (mỗi bước = một take + một lý do) → cảnh chờ có lời mời theo dõi → thành phẩm macro → "lưu lại".
- Trung bình ~4 s/cảnh. Cảnh nhanh cho chi tiết (rắc hành, rót nước tương); take dài cho thao tác chính.
- Chữ trên hình: chỉ phụ đề. Tỉ lệ có mặt người: 0.
- Âm: giọng + tiếng bếp nhỏ; nhạc tùy chọn (hỏi người dùng).

## 4. Cách chia cảnh/clip
- **Mỗi bước nấu = một clip 10 s** (trong đó 2–3 shot nhỏ do prompt tự cắt). Clip kết 4–6 s. Khoảng 5 clip cho 45 s.
- Mỗi clip bắt đầu từ ảnh khung đầu RIÊNG của bước đó, cùng bộ đồ nền, rồi **nối bằng cắt thẳng** (mẫu cũng vậy). Không nối khung cuối→khung đầu vì mỗi bước là một cảnh khác.
- Khi trạng thái vật đổi giữa clip (cá sống → chín), cắt thẳng sang ảnh khung đầu của bước sau; đừng bắt một clip làm cả hai trạng thái.
- Làm THỬ clip khó nhất trước (thao tác dụng cụ cắt xuyên vật, chất lỏng nhiều). Nếu hỏng: chia thành 2 clip 5 s (một cảnh động tác, một cảnh "đã làm xong" bắt đầu từ ảnh kết quả); hoặc dùng video tham chiếu chuyển động (`formats/chep-chuyen-dong.md`, hỏi người dùng vì liên quan bản quyền); hoặc đổi sang bước "làm sẵn".
- Ảnh khung đầu cần ~8 ảnh cho 5 clip (mỗi ảnh x4 ứng viên để chọn đúng hình vật).

## 5. Khả năng cần có ở công cụ
(Thoại khớp môi bằng ngôn ngữ của bạn là điều kiện loại trừ sớm: nhiều công cụ không hỗ trợ. Kiểm `tools/<công cụ>.md` mục 5 và bằng một clip thử. Không hỗ trợ thì làm clip câm + lồng tiếng: bỏ phần lời nói/narrator khỏi prompt video, xem `references/06-ke-hoach-san-xuat.md` mục 3.)
- [ ] Ảnh khung đầu sinh từ chữ, rất thật, góc cao, nhiều ứng viên một lượt
- [ ] Ảnh → video với khung đầu chỉ định, clip 10 s và clip ngắn 4–6 s
- [ ] Nhiều shot trong một clip bằng prompt có mốc thời gian
- [ ] Giọng đọc ngoài hình tiếng Việt tạo ngay trong clip (hoặc dùng giọng đọc ngoài ghép sau)
- [ ] Giữ giọng cùng kiểu giữa các clip (kiểm), nếu không thì ghép giọng một nguồn
- [ ] Mô phỏng vật lý đủ ổn: chất lỏng, hơi nước, dao cắt, vật đổi trạng thái (chưa chắc, kiểm bằng clip thử)
- [ ] Tỉ lệ 9:16
Không cần: nhân vật lưu sẵn, khớp môi.

## 6. Khung kịch bản
**Thẻ công thức** (người dùng đưa hoặc agent soạn rồi duyệt): tên món · 6–8 bước · mỗi bước 1 câu lý do · vật dụng/nguyên liệu · thời gian từng bước. Từ thẻ sinh ra: lời đọc từng clip, danh sách ảnh khung đầu, prompt clip, dữ liệu phụ đề.
- Lời 150–160 chữ cho ~46 s. Mỗi clip 10 s ≤ ~35–37 chữ (3,6–3,9 chữ/s), clip 6 s ≤ ~15–17 chữ. Mỗi clip phải kết thúc câu trước khi hết clip.
- Hook: nêu nỗi đau + hứa hẹn kết quả trong 3 s. Mỗi bước: việc làm + lý do ("cho thịt trắng hơn", "để khử mùi"). Một câu mời theo dõi lúc chờ nấu. Kết: cảm giác thành phẩm + "lưu lại làm nhé".
- Không chữ số trong lời (viết "mười phút", "tám phút"). Tên nguyên liệu và thuật ngữ đúng chuẩn. Thời gian nấu là thật; không bịa giá, không bịa công dụng sức khỏe.
- Ví dụ clip 1 (viết mới, trung tính): "Mua cá về hấp mà cứ bị tanh, không ngon? Hôm nay tôi chỉ cách làm chuẩn nhất. Đầu tiên, đặt dao chéo xuống chỗ thịt dày, khía từng nhát đều tay, cá sẽ thấm vị hơn."
- Hỏi người dùng: món đầu tiên (đúng món mẫu hay đổi) · giọng đọc nữ/nam, vùng miền · giọng đọc tạo trong từng clip hay thu một lần rồi ghép (xem rủi ro) · có tên kênh/logo/lời mời theo dõi riêng không · nhạc nền có hay không · màu ấm đậm như mẫu hay trung tính "đồ trắng ra trắng".

## 7. Khung prompt
**Ảnh khung đầu** (~1.500 ký tự, không ảnh tham chiếu):
```
Vertical 9:16 real smartphone photo, high-angle about 50–60°, <vật + trạng thái của bước này>.
A hand in a plain white cotton long sleeve, short natural nails, no rings, exactly five fingers, <đang làm gì>.
Fixed set: <bàn gỗ tối, bình hoa, hũ nguyên liệu ... GIỮ NGUYÊN mọi ảnh>. White objects stay neutral white.
Sharp focus over the whole frame, ordinary natural colours. No face, no text, no logo.
```
**Prompt clip** (khung đầu = ảnh trên):
```
Vertical 9:16 real smartphone video of a home cooking step, phone fixed on a stand (nothing of it visible),
bright clean kitchen light, sharp focus, hands only: no face and no body above the sleeves is ever visible.
The video starts exactly from the attached image. The same <vật>, the same board, the same table and the same
sleeve in every shot.
Shot 1 (0–1.5 s): <cảnh/góc>. <hành động>.
Shot 2 (1.5–7.8 s): <cận hơn>. <tả CHÍNH XÁC chuyển động và kết quả nhìn thấy: số nhát, nhịp, vết còn lại>.
Shot 3 (7.8–10 s): <đặc tả kết quả>.
Audio: an off-screen female narrator with a clear, warm, lively Vietnamese voice, brisk and friendly like a
home-cooking host, not an announcer, saying exactly: "<lời>". Every sentence is said once; she finishes the
last word before the clip ends. Nobody on screen speaks. Under her voice only quiet natural kitchen sounds
matching the action. No music. NO subtitles, NO captions, NO on-screen text, NO logo, NO watermark.
```
- Tả cả điều KHÔNG được xảy ra ("con dao không xuyên qua thớt", "vật vẫn nguyên một khối") và lặp "same … in every shot": chống đổi vật và biến dạng giữa shot.
- Giữ nguyên bộ đồ nền ở mọi prompt ảnh để các clip trông cùng một phim trường.
- Vùng miền giọng, tốc độ đọc, cách viết thoại: `tools/flow.md` mục 5, 8. Nguyên tắc chung: `references/07-viet-prompt.md`.

## 8. Rủi ro đã gặp và cách tránh
| Vấn đề | Cách tránh/chữa |
|---|---|
| Vật lệch giữa các clip (loài cá, hình vết khía, nền sáng hơn) | Cùng bộ đồ nền + prompt ảnh gần nhau; chọn ảnh ứng viên giống clip trước; chấp nhận lệch nhẹ và nói rõ |
| Ngón tay thừa/thiếu | Ghi "exactly five fingers", soi ảnh và từng clip |
| Vết khía/cắt mảnh hơn mẫu, hình "xòe quạt" không rõ | Tả số nhát và vết còn lại; làm thử clip này đầu tiên |
| Lỗi "không tạo được video này" | Thường được hoàn phí; gửi lại |
| Giọng các clip lệch (cao độ khác, clip ngắn đọc chậm) | Đo F0, nghe thử; lệch nhiều thì thu giọng một nguồn rồi ghép lên video câm |
| Câu cuối bị cắt | Giảm chữ; kiểm whisper từng câu |
| Bị báo hoạt động bất thường khi tạo ảnh nhiều lượt liền | Tạo ảnh x4 trong một lượt, ít lượt; dừng/nghỉ, không lách (`tools/flow.md` mục 7, 11) |
| Tiếng bếp thật không có (âm gốc chỉ có giọng) | Thêm foley tổng hợp rất nhỏ ở các mốc nhìn thấy trong hình; không đặt tiếng dao nếu không chắc nhịp từng nhát |
| Whisper nghe sai r/d/gi, "rưới" thành "dưới" | Phụ đề dùng chữ của kịch bản, chỉ lấy mốc thời gian từ whisper |

## 9. Hậu kỳ
- Nối 5 clip bằng cắt; xử lý dấu hiệu của công cụ ở góc dưới (phóng/cắt nhẹ hoặc phủ logo của người dùng; trên nền vân gỗ dễ còn vệt, nút của nền tảng đăng thường che góc này); cân giọng từng clip; dựng 1080×1920.
- Phụ đề: mốc từng từ (`scripts/moc_tu.py`) → thanh màu nổi (vàng) + chữ tương phản, mỗi câu một khối, vẽ PNG rồi ffmpeg overlay theo mốc (hoặc `remotion-kit/`). Không che thao tác của tay.
- Nhạc (nếu người dùng muốn): tự soạn theo nhịp để 4 ô nhịp = 10 s (≈ 96 BPM), đổi lớp nhạc đúng ở chỗ cắt clip, hợp âm chốt rơi khi câu cuối dứt, giữ khung cuối ~1,4 s, nhạc dưới giọng ~10 dB. Hạ nhạc theo giọng (sidechain) làm nhạc lúc nói quá nhỏ, thường không hợp ý người dùng: nghe thử.
- Màu: chỉnh nhẹ từng clip (đo R/B vùng trắng ≤ ~1,04 nếu muốn đồ trắng đúng trắng); gỗ/đồ ăn để ấm tự nhiên. Chuẩn âm −16 LUFS.
- Kiểm: tờ khung hình toàn video (`scripts/to_khung.py`), chép lời cả video (`scripts/moc_tu.py`, đủ ~150 chữ), đo màu, phụ đề đúng mốc. Chưa nghe được bằng tai thì nói thẳng.
- Xem `references/09-dung-hau-ky.md`, `remotion-kit/`, `scripts/`.

## 10. Dự toán thô
- 5 clip (4 × 10 s + 1 × 4–6 s) + ~8 ảnh khung đầu (mỗi ảnh x4 ứng viên). Dự phòng +20%; nếu bước khó (dao, chất lỏng) chưa kiểm thì +50%.
- Thời gian: ảnh 30–40 phút, mỗi clip 3–5 phút tạo + kiểm, dựng ~40 phút; tổng 2–3 giờ nếu công cụ không chặn.
- Món mới sau món đầu: thẻ công thức + ~6–8 ảnh khung đầu mới, cùng quy trình.
- Quy ra đơn vị tính phí: `tools/flow.md` mục 9.
