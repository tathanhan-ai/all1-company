# Cảnh đời thường một cú máy + giọng đọc ngoài hình

Mục lục: 1 Là gì · 2 Nhận biết · 3 Cấu trúc, nhịp · 4 Chia clip · 5 Khả năng cần có · 6 Kịch bản · 7 Prompt · 8 Rủi ro · 9 Hậu kỳ · 10 Dự toán

## 1. Dạng này là gì, khi nào dùng
Video ngắn (15–25 s) quay một khung cảnh đời thường bằng MỘT cú máy từ trên cao (kiểu drone) lùi và nâng chậm. Người trong cảnh rất nhỏ, không có nhân vật chính, không chữ. Một giọng đọc ngoài hình (thường nữ, trầm, hoài niệm) kể một ý cảm xúc, nhạc nhẹ ở dưới. Mục tiêu: gợi cảm xúc, giữ kênh nội dung, được chia sẻ. Thường không bán hàng và không kêu gọi.

Dùng khi người dùng muốn video hoài niệm về quê hương, tuổi thơ, bữa cơm, mùa mưa; hoặc cảnh không khí không lời (bão sắp tới, mưa lớn). Biến thể: dọc hoặc ngang; có giọng đọc, hoặc chỉ âm thanh môi trường + nhạc.

## 2. Nhận biết khi xem video mẫu
- 0 cú cắt: đo cảnh bằng ffmpeg (`select='gt(scene,0.25)'`) không ra cú nào; camera lùi và nâng đều, không rung, không xoay.
- Cỡ cảnh rộng, nhìn trước-xuống khoảng 25–30°, người cao chỉ khoảng 8–14% khung.
- Không chữ, không phụ đề. Nếu có logo kênh nhỏ ở góc thì không sao chép.
- Giọng đọc 60–90 chữ trong 18–20 s (4–5 chữ/s), nghỉ ~0,5 s giữa câu; nhạc nhỏ hơn giọng và nhỏ dần ở 2 s cuối.
- Hình như ảnh drone thật: màu tự nhiên hơi nhạt, tương phản thấp, nét sâu cả khung, không điện ảnh.
- Lời và hình không khớp từng từ (lời gợi tâm trạng, hình chung chung "ruộng, trẻ con, chiều tà").
- Có nhiều cú cắt hoặc nhân vật nói chuyện thì là dạng khác: xem `formats/phim-ngan-nhieu-shot.md`.

## 3. Cấu trúc và nhịp
- Khổ 16:9 hoặc 9:16. Nhiều công cụ video không có khổ vuông: nếu mẫu vuông, hỏi người dùng chọn dọc hay ngang (cắt vuông từ ngang mất ~44% bề ngang).
- Dài 16–25 s. Lời 4 nhịp: **hook** câu hỏi quen thuộc (0–3 s) · **đối lập** (3–8 s) · **luận điểm** (8–13 s) · **kết** trở về (14–20 s). Không CTA.
- Camera: một hướng (lùi + nâng), tốc độ đều, hơi chậm lại ở cuối. Chữ trên hình: không. Mặt người: gần như không có (người rất xa).
- Âm: giọng + nhạc. Biến thể thời tiết: âm môi trường (gió, mưa, sấm) + nhạc, không giọng.

## 4. Cách chia cảnh/clip
- Một clip ≤ độ dài tối đa của công cụ (thường 8–10 s): 20 s = 2 clip, 25 s = 3 clip.
- Tạo MỘT ảnh khung đầu (chọn 1 trong 3–4 ứng viên) cho clip 1. Clip 2, 3 dùng **khung cuối thật của clip trước** (trích bằng ffmpeg `-sseof -0.1`) làm khung đầu, để hình liền mạch.
- Chia lời theo clip: mỗi clip ≤ ~37 chữ (≤ ~32 nếu giọng cảm xúc), đọc xong trước khi clip hết. Vì sao: công cụ có sàn tốc độ đọc, quá chữ thì câu cuối bị cắt mà vẫn tính phí (xem `tools/flow.md` mục 5).
- Kiểm chỗ nối: tương quan khung cuối clip trước với khung đầu clip sau ≥ 0,95 (≥ 0,98 là liền). Chuyển động hoặc tiếng hơi lệch thì che bằng cắt chéo 0,3–0,5 s.
- Dài hơn nữa: thêm clip thứ 3; không kéo giãn clip.

### Biến thể: làng quê đời thường không drone (~15 s, dọc)
- 2 shot khác góc cùng một cảnh: ảnh A1 tạo mới (4 ứng viên, chọn 1), ảnh A2 **sửa từ A1** (cùng nhà, góc gần người lớn); không nối khung cuối. Hai clip 8 s tải bản độ phân giải cao.
- Nước ảnh "điện thoại chụp thiếu sáng, hạt nhiễu, không HDR/glow/cinematic" cho cảnh đêm cúp điện (nến, chõng tre, ấm tích, nhà ngói rêu).
- Chữ hai nhịp (nhịp 2 hiện ở giây ~8), gradient tối phía trên để chữ rõ; nhạc dân gian (ví dụ sáo trúc) từ nguồn người dùng đưa, đặt khoảng 5 dB dưới tiếng nền của clip; chồng ~0,4 s giữa hai shot.
- **Bẫy**: prompt ghi "người lớn nói chuyện/murmur" thì công cụ tạo LỜI rõ ràng không mong muốn. Muốn im thì ghi "mouths moving silently" hoặc không nhắc tiếng, chỉ liệt kê tiếng nền (dế, trẻ cười). Đã có lời không muốn mà không có công cụ tách giọng: dùng lại tiếng nền clip khác hoặc làm lại clip.
- Chữ tiếng Việt có dấu dễ gõ sai (ví dụ "dạy" thay "dậy"): kiểm chính tả trước khi dựng. Đường dẫn có dấu tiếng Việt có thể làm lệnh ghi ảnh của một số thư viện thất bại âm thầm: ghi bằng cách mã hóa rồi ghi tệp.

## 5. Khả năng cần có ở công cụ
(Thoại khớp môi bằng ngôn ngữ của bạn là điều kiện loại trừ sớm: nhiều công cụ không hỗ trợ. Kiểm `tools/<công cụ>.md` mục 5 và bằng một clip thử. Không hỗ trợ thì làm clip câm + lồng tiếng: bỏ phần lời nói/narrator khỏi prompt video, xem `references/06-ke-hoach-san-xuat.md` mục 3.)
- [ ] Ảnh → video với KHUNG ĐẦU chỉ định (bắt buộc)
- [ ] Dùng khung cuối clip trước làm khung đầu clip sau
- [ ] Clip ≥ 8–10 s
- [ ] Giọng đọc ngoài hình tiếng Việt tạo ngay trong clip; hoặc ghép giọng từ nguồn khác lên video câm
- [ ] Ra được clip "chỉ có giọng" (không nhạc, không tiếng nền) hoặc dễ loại phần thừa
- [ ] Đúng tỉ lệ dọc/ngang người dùng cần
- [ ] Công cụ ảnh rẻ/miễn phí, ra nhiều ứng viên một lượt
- [ ] Chuyển động camera chậm, đều, không rung (kiểm bằng một clip thử)

Không cần: nhân vật cố định, nhiều shot trong một clip, khớp môi.

## 6. Khung kịch bản
- 60–85 chữ cho ~20 s (sau khi chỉnh tốc độ ở dựng, ~4,2 chữ/s). Mỗi câu nói một lần; không chữ số; không tên riêng; không kêu gọi.
- Mở bằng câu hỏi ai cũng từng nghĩ để người xem gật đầu; giữa là đối lập (nơi này – nơi kia, hiện tại – ký ức); kết bằng hình ảnh "trở về".
- Hai kiểu: (a) triết lý hoài niệm, hình chung chung; (b) mini-story cảm xúc 50–65 chữ (xưng "con/mẹ"), hình phải có đủ yếu tố nhắc trong lời (người chờ ở cổng, khói bếp, trẻ chạy về). Kiểu (b) xúc động hơn nhưng đòi hình khớp ý.
- Ví dụ (viết mới, trung tính): "Sao mỗi lần về quê, mình cứ muốn ra con đường đất đầu làng? Thành phố cho mình việc làm, cho mình nhà cao, nhưng không giữ được tiếng gọi nhau những buổi chiều. Đi một vòng, lòng nhẹ lại, như vừa được về nhà."
- Hỏi người dùng: giọng nữ hay nam, vùng miền nào · tốc độ (nhanh như mẫu hay chậm hơn ~10%) · khổ · có nhạc không và nhạc lấy ở đâu (người dùng đưa hay tự soạn) · đề tài cảnh (tránh trùng video trước).

## 7. Khung prompt
**Ảnh khung đầu** (một ảnh):
```
Aerial drone photograph, high angle looking forward and down about 25–30°.
<cảnh>: <3–4 vật lớn ở tiền cảnh: bó rơm, hàng rào, ...>; <nhóm người nhỏ rải lộn xộn, đang làm gì>;
<nền xa: đường làng, cột điện, núi>. Clear sunny late afternoon, pale blue sky, natural muted colours,
low contrast, deep focus over the whole frame, looks like real drone footage. No text, no logo.
```
Vì sao như vậy: tiền cảnh lớn + người rải lộn xộn + bố cục thấp mới ra "ảnh thật"; tránh golden hour, cinematic, glow, bokeh vì ra ảnh quảng cáo. Nếu người dùng muốn chất điện ảnh thì đổi (hỏi trước).

**Prompt clip** (khung đầu = ảnh trên):
```
The video starts exactly from the attached image. The camera is a drone: it slowly and steadily pulls
backward and rises, no rotation, no shake, same speed throughout. <vài chuyển động nhỏ của người/vật>.
Audio: ONLY one sound exists in this clip: a warm, tender, slightly wistful female narrator reading
exactly, in Vietnamese: "<lời của clip này>". Everything except her voice is completely silent: no music,
no ambient sound, no wind, no birds. She finishes the last word before the clip ends.
NO subtitles, NO captions, NO on-screen text, NO logo, NO watermark.
```
- Giọng "cảm xúc" đọc chậm hơn bình thường; dặn "đọc nhanh hơn" không có tác dụng. Chỉnh tốc độ ở dựng.
- Vùng miền của giọng: xem `tools/flow.md` mục 5 và 8.
- Biến thể thời tiết: ghi cường độ cả trong prompt ảnh lẫn prompt clip ("violent gale… never calms from the first frame to the last", "dense rain streaks clearly visible"), và ghi thứ nhìn thấy được (cây nghiêng rạp, bụi bay ngang, tóc áo bay). Ghi nhẹ thì ra nhẹ.
- Nguyên tắc chung viết prompt: `references/07-viet-prompt.md`.

## 8. Rủi ro đã gặp và cách tránh
| Vấn đề | Nguyên nhân | Cách chữa |
|---|---|---|
| Mất câu cuối của lời | Quá chữ so với sàn tốc độ đọc của công cụ | Rút lời; tính theo bảng chữ/clip ở mục 4; tăng tốc ở dựng |
| Clip 2 bắt đầu từ ảnh cũ, không nối được | Ô khung đầu giữ lại ảnh của lần soạn trước | Xóa ô, chọn lại, kiểm ảnh thu nhỏ trước khi gửi; đo tương quan sau khi có clip |
| Màu không giống mẫu (trời xám hồng, đất nhạt) | Prompt "dusk/golden" | Đo màu bằng số (vùng trời gần chân trời, vùng đất) và so với mẫu; ghi rõ màu trời, màu rơm/đất |
| Bị chặn khi có trẻ em + nước/diều/dây | Bộ lọc nội dung | Bỏ nước sâu, diều, dây khỏi prompt clip; đổi hoạt động (xem `tools/flow.md` mục 7) |
| Sấm/tiếng thừa to ở cuối clip; không có gió/mưa liên tục | Công cụ tự thêm một tiếng lớn, thiếu nền liên tục | Hạ dần tiếng thừa ở dựng; thêm lớp gió/mưa tổng hợp |
| Mưa mảnh, gió yếu so với yêu cầu | Prompt ảnh chỉ tả nhẹ | Tả mạnh ở cả prompt ảnh và clip; hoặc phủ lớp sợi mưa ở dựng |
| Giọng hai clip lệch nhau | Mỗi clip đọc lại một lần | Nghe thử; lệch thì tạo lại clip hoặc thu giọng một lần bằng nguồn khác rồi ghép lên video câm |
| Dây điện, tay chân trẻ méo | Chi tiết nhỏ khó | Để người ở xa; soi tờ khung hình; làm lại clip nếu hỏng |
| Dấu hiệu của công cụ ở góc hình | Mọi clip có | Phóng/cắt nhẹ, hoặc phủ logo của người dùng (xem `tools/flow.md` mục 4) |

## 9. Hậu kỳ
- Nối clip bằng cắt; **tăng tốc cả hình và tiếng cùng một hệ số** (atempo 1,1–1,25 giữ cao độ) để đạt tốc độ đọc người dùng muốn; thêm đuôi chậm ~1,5–2,5 s cho cú máy.
- Nhạc: nhỏ hơn giọng khoảng 8 dB là nghe rõ nhạc mà không át lời (12 dB thường quá nhỏ); chọn đoạn nhạc đều, không mở đầu quá nhỏ; hạ dần 2–3 s cuối; chuẩn âm cuối ≈ −16 LUFS. Cho người dùng nghe thử vài mức trước khi render.
- Dựng 1080 trên cạnh ngắn bằng phóng Lanczos nếu clip 720p. Không chữ.
- Kiểm: tờ khung hình toàn video (`scripts/to_khung.py`: nhịp, chữ lạ, trẻ không méo), chép lời (`scripts/moc_tu.py`: đủ câu), RMS ở chỗ nghỉ và chỗ nối (không tiếng thừa, không nhảy mẫu), màu so mẫu.
- Công cụ: `references/09-dung-hau-ky.md`, `scripts/`.

## 10. Dự toán thô
- 2–3 clip + 1 ảnh khung đầu (3–4 ứng viên một lượt). Dự phòng +20% (1 clip làm lại); nếu lời cảm xúc dài hoặc cảnh có trẻ em/nước thì +50%.
- Thời gian: ảnh ~10 phút, mỗi clip 3–5 phút tạo + kiểm, dựng 30–40 phút; cả video khoảng 1–1,5 giờ nếu không bị chặn.
- Quy ra đơn vị tính phí của công cụ: xem `tools/flow.md` mục 9 (đọc số dư thật trước khi báo người dùng).
