# Hai nhân vật nói chuyện với nhau (mẹo bếp mẹ và con, hỏi–đáp, tư vấn)

Mục lục: 1 Là gì · 2 Nhận biết · 3 Cấu trúc và nhịp · 4 Chia clip · 5 Khả năng công cụ · 6 Kịch bản · 7 Prompt · 8 Rủi ro · 9 Hậu kỳ · 10 Dự toán
Trạng thái: đã dùng thực tế với một công cụ (Flow, clip nhiều shot hai giọng); công cụ khác chưa kiểm.

## 1. Dạng này là gì, khi nào dùng
Hai nhân vật cố định (ví dụ mẹ và con, chủ và khách, thầy và trò) nói chuyện trong một bối cảnh cố định, thường chia sẻ mẹo hoặc hướng dẫn ngắn, mỗi mẹo một khối khoảng 10 giây. Hợp: mẹo bếp, mẹo vặt, hỏi–đáp sản phẩm, tư vấn. Có thể dùng chung với `formats/bam-mau-video-co-san.md`.

## 2. Nhận biết khi xem video mẫu
Hai người xuất hiện luân phiên; cận tay người lớn tuổi chỉ mẹo; chữ sticker tiêu đề lúc chỉ mẹo, không phụ đề, không nhạc; mỗi mẹo cùng một khuôn.

## 3. Cấu trúc và nhịp
- Khổ dọc, 30–40 s: 3 mẹo × 10 s, thêm một clip mời bấm link/CTA (6–8 s) nếu cần.
- Mỗi mẹo là **3 shot trong một clip 10 s** (khoảng 3,2 / 3,4 / 3,4 s): (1) người con than/hỏi, khung trung cận; (2) cận tay người kia chỉ mẹo; (3) người con kết quả/phản ứng.
- Lời ≤ khoảng 28 chữ cho 10 s; câu cuối kết thúc trước giây thứ 9, giây cuối mỉm cười không nói. Lời dài hơn 33 chữ/10 s hay bị cụt.
- Chữ chỉ là sticker tiêu đề ngắn lúc chỉ mẹo.

## 4. Cách chia clip
Mỗi mẹo một clip nhiều shot ("Shot n (a to b s)" trong prompt). Công cụ cắt shot đúng nếu nêu rõ mốc và ai nói câu nào; hai giọng khác nhau đúng người. Nối giữa các mẹo bằng cắt thẳng (cùng bối cảnh, cùng trang phục).

## 5. Khả năng cần có ở công cụ
(Thoại khớp môi bằng ngôn ngữ của bạn là điều kiện loại trừ sớm: kiểm `tools/<công cụ>.md` mục 5; không hỗ trợ thì xem `references/12-long-giong-ngoai.md`.)
Bắt buộc: ảnh khung đầu · tham chiếu nhân vật (hai người) · clip 10 s với nhiều shot · thoại hai giọng khác nhau trong một clip.
Nên có: tạo ảnh có SỬA từ ảnh đã đạt · xuất ảnh 2K và video 1080p.

## 6. Khung kịch bản
Mỗi mẹo: nỗi than quen thuộc → mẹo cụ thể (một hành động nhìn thấy được) → kết quả. Lời tự nhiên giữa hai người (phản ứng, lý do, hỏi tiếp), tránh đọc quảng cáo. Mẹo/thông tin phải là thật, không bịa số liệu. Hỏi người dùng: chủ đề các mẹo, quan hệ hai nhân vật, giọng vùng miền (công cụ có thể đọc "nhé" thành "nha"; chèn từ đặc trưng nếu cần), CTA.

## 7. Khung prompt
**Ảnh khung đầu (cách giữ nhân vật qua nhiều cảnh):** tạo ảnh A TỪ ĐẦU bằng ảnh tham chiếu nhân vật chính (người phụ tả bằng chữ), chọn tay 1/4. Các ảnh B/C/D **SỬA từ A** (đính A trước): giữ nguyên cả hai người, chỉ đổi tư thế/khung. Cách này giữ hai nhân vật nhất quán hơn tạo mới từng cảnh. Lấy ảnh ở độ phân giải cao nhất công cụ cho (2K).
**Clip:**
```
Vertical 9:16 real phone video, 10 seconds, three shots, camera handheld-still.
Shot 1 (0 to 3.2 s): medium-close, <người con> <than/hỏi>, says in Vietnamese: "<lời, ≤ ~9 chữ>"
Shot 2 (3.2 to 6.6 s): close-up of <người lớn>'s hands <làm mẹo>, <người lớn> says: "<lời>"
Shot 3 (6.6 to 10 s): <người con> shows the result, says: "<lời>", ends smiling silently for the last second.
SKIN MARKS: <khối dấu nhận dạng, xem dưới>. Each phrase said exactly once. Room tone only, no music.
NO subtitles, NO captions, NO on-screen text, no watermark, no logo.
```
**Khối dấu nhận dạng trên da** (bắt buộc nếu nhân vật có xăm/nốt ruồi): công cụ hay vẽ thêm dấu hoặc làm dấu nhảy chỗ. Ghi chính xác số lượng và vị trí: "exactly ONE tattoo on <vị trí>, ONE tiny mole <vị trí so với xăm>; no other marks on the skin", lặp ở cả prompt ảnh và prompt clip, và **soi vùng đó ở từng khung clip** chứ không chỉ ở ảnh.
Dáng người, trang phục, độ hở là lựa chọn của người dùng (hỏi); trang phục nên ôm vừa đủ để thể hiện dáng đã chọn, váy rộng dễ làm mất dáng.

## 8. Rủi ro đã gặp và cách tránh
- Công cụ ảnh báo hết hạn mức ở model cao nhất: đổi model ảnh khác của cùng công cụ; khi lô lỗi, đừng lấy ảnh cũ nằm đầu lưới (kiểm "không thành công" và so ảnh mới).
- Lấy ảnh 2K có thể khớp nhầm bản **tải lên** (tải lên không có tùy chọn 2K): chọn ô theo chỉ số, cuộn vào khung nhìn trước khi bấm.
- Lời quá dài bị cụt cuối; câu cuối phải xong trước giây 9.
- Dấu nhận dạng sai số lượng/vị trí (xem mục 7).
- Giọng đọc có thể lệch vùng miền: không mô tả giọng trong prompt, thêm từ đặc trưng vào lời; chỉ làm lại đúng clip bị chê.
- Dừng tiến trình theo tên script bằng lệnh khớp chuỗi có thể giết luôn shell của mình hoặc hàng đợi đang chạy: tìm đúng mã tiến trình rồi dừng.

## 9. Hậu kỳ
Dựng một lần mã hóa. Vá dấu của công cụ ở góc bằng cách hợp lệ (xem `references/09-dung-hau-ky.md` mục 3). Sticker tiêu đề dựng bằng Remotion hoặc ảnh PNG. **Âm thanh: không đặt `loudnorm` trong chuỗi nối khi cần khớp hình**: nó làm trễ khoảng 0,4 s, audio dài hơn hình và đoạn cuối câu bị cắt khi giới hạn theo độ dài hình. Cân tiếng bằng `atrim` theo độ dài hình rồi đo và chỉnh `volume` + `alimiter`; chuẩn hóa toàn bản ở bước cuối (`scripts/dung_clip.py`, `scripts/ghep_cuoi.py`).

## 10. Dự toán thô
3–4 clip 10 s; ảnh 3–4 (miễn phí hoặc rẻ); cộng 20% làm lại. Thời gian cả quy trình khoảng 1–2 giờ nếu có sẵn công cụ; vòng sửa làm tăng gấp rưỡi.
