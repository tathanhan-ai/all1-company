# Chép chuyển động: nhân vật AI làm lại y hệt động tác của video mẫu

Mục lục: 1 Là gì · 2 Nhận biết · 3 Cấu trúc, nhịp · 4 Chia clip · 5 Khả năng cần có · 6 Kịch bản · 7 Prompt · 8 Rủi ro · 9 Hậu kỳ · 10 Dự toán

## 1. Dạng này là gì, khi nào dùng
Lấy một video người làm một chuỗi động tác (nhảy, tập, diễn một điệu) làm MẪU CHUYỂN ĐỘNG, rồi tạo video mới trong đó một nhân vật AI khác, trong bối cảnh mới, làm lại đúng trình tự, nhịp, hướng xoay. Người dùng cần chuyển động giống mẫu; bối cảnh và người thì khác. Thường dùng cho video nhảy theo trend, "nhân vật thương hiệu nhảy bài đang hot".

Hai điều cần hỏi người dùng trước khi làm: (1) họ có quyền dùng video mẫu và nhạc không (học chuyển động thì ổn, nhưng đăng lại nhạc/ cảnh quay của người khác là việc khác); (2) nhân vật dùng là ai (cần ảnh tham chiếu). Không sao chép mặt người mẫu.

## 2. Nhận biết khi xem video mẫu
- Một cú máy liền (0 cú cắt), một người toàn thân hoặc gần toàn thân, camera cố định.
- Chuyển động mạnh, đa dạng: vắt tay, nhảy co chân, xoay quay lưng, dang tay, đá chân, cúi, xoay lại.
- Có nhạc nền; thường độ phân giải thấp và khổ vuông/dọc.
- Khung hình chặt: đầu có thể chạm mép trên hoặc chân bị cắt (quan trọng, xem rủi ro).

## 3. Cấu trúc và nhịp
- Không có hook hay lời: nhịp do mẫu quyết định. Giữ đúng trình tự, đúng thời điểm các cú xoay.
- Độ dài = độ dài mẫu (hay gặp 15–30 s). Không thêm chữ; âm thanh sau cùng là nhạc gốc nếu người dùng có quyền, hoặc nhạc người dùng cung cấp.
- Chuẩn "đạt": mốc động tác khớp mẫu (so tờ khung hình 2 khung/s đặt cạnh nhau) · hướng xoay đúng lúc, không xoay thừa/thiếu · nhân vật giống ảnh tham chiếu và đồng nhất xuyên đoạn · không chữ lạ, không tay/chân thừa-thiếu.

## 4. Cách chia cảnh/clip
- Cắt mẫu thành các đoạn ≤ độ dài clip tối đa của công cụ (thường 10 s). Ưu tiên cắt ở chỗ hai tư thế gần giống nhau để chỗ nối đỡ lộ.
- Mỗi đoạn = một clip. Làm đoạn đầu trước, duyệt mắt, rồi mới nhân bản cho các đoạn sau (thử nhỏ trước).
- Nối các đoạn bằng cắt/ffmpeg; kiểm tư thế tại chỗ nối. Chưa có cách "nối động tác" tự động; nếu lệch tư thế thì chọn điểm cắt khác.
- Chuẩn bị mẫu cho mỗi đoạn: **bỏ tiếng** và **mở rộng góc** (mục 7).

## 5. Khả năng cần có ở công cụ
- [ ] Nhận đồng thời ảnh nhân vật (danh tính) + video chuyển động (tham chiếu) + prompt; hoặc chế độ "motion control/ motion reference" riêng
- [ ] Video tham chiếu dài ≥ 10 s, cho phép bỏ tiếng
- [ ] Clip đầu ra ≥ 10 s
- [ ] Nhân vật giữ được danh tính khi quay lưng (băng đô, áo, quần… vẫn đúng)
- [ ] Ảnh nhân vật toàn thân tạo được từ ảnh tham chiếu (miễn phí/rẻ)
- [ ] Khổ ngang hoặc dọc theo yêu cầu
Không cần: thoại, nhiều shot.

## 6. Khung kịch bản
Không có kịch bản lời. Thay bằng **bản đồ chuyển động** để kiểm: bảng mốc giây → động tác (ví dụ 0–2 s vắt tay; 2–4 s nhấc gối; ~5 s xoay quay lưng; 6–8 s giơ tay + đá chân; ~9 s xoay lại). Lập bảng từ tờ khung hình của mẫu.
Hỏi người dùng: nhân vật (ảnh tham chiếu) · bối cảnh mới (đơn giản, sáng, đồ nền ít) · quần áo (nên ôm để thấy chân khi đá) · khổ ngang hay dọc · giữ nhạc gốc hay thay · cần giống mẫu đến đâu (từng giây hay cùng điệu).

## 7. Khung prompt
**Chuẩn bị video mẫu** (bắt buộc, 0 chi phí):
1. Cắt đoạn ≤ 10 s; **bỏ tiếng** (`ffmpeg -an -c:v copy`). Mẫu còn nhạc có thể làm công cụ báo lỗi âm thanh và vẫn bị tính phí.
2. **Mở rộng góc**: thu nhỏ mẫu vào GIỮA khung đầu ra (ngang 16:9), nền trơn cùng tông căn phòng sáng, mép mờ dần để không thành hình chữ nhật cứng. Tỉ lệ thu nhỏ 0,62 · 0,74 · 0,86. Vì sao: công cụ chép cả KHUNG HÌNH của mẫu, nên mẫu cắt sát đầu thì kết quả cũng cắt đầu; dặn "lùi khung" trong prompt không có tác dụng.

**Ảnh nhân vật:** tạo bằng công cụ ảnh từ ảnh tham chiếu (mặt + toàn thân); toàn thân hoặc từ khoảng trống trên đầu đến gối/giày, nền phòng sáng đơn giản, đồ ôm, đúng tỉ lệ khung đầu ra.

**Prompt video** (ảnh = thành phần 1, video mẫu = thành phần 2):
```
Image 1 is the CHARACTER. The video is a MOTION REFERENCE. The character performs exactly the same dance
as in the reference video: the same moves in the same order, the same rhythm second by second, the same arm
and leg positions, the same turns including turning her back to the camera. Only swap the dancer: do not
copy the reference's face, clothes or background. Ignore the pale margin and the small inner frame of the
reference; take only the motion and the size of the person as the framing. The whole frame is one bright
room, no frame inside a frame. Keep the character's identity (face, hair, outfit). Fixed camera, whole
body visible with headroom. No text, no logo.
```
Vì sao: nói rõ "ảnh là người, video là chuyển động" tránh công cụ trộn cả hai; "chỉ đổi người nhảy" tránh chép mặt/áo/nền của mẫu. Tên chế độ và cách đưa hai thành phần: `tools/flow.md` mục 3, 8.

## 8. Rủi ro đã gặp và cách tránh
| Vấn đề | Nguyên nhân | Cách chữa |
|---|---|---|
| Lỗi âm thanh nhưng vẫn mất phí | Mẫu có nhạc | Luôn bỏ tiếng trước khi tải lên |
| Kết quả cắt đầu/chân giống mẫu | Công cụ chép khung hình của mẫu | Mở rộng góc mẫu; đo bằng tờ khung hình |
| Người quá nhỏ sau khi mở góc | Cỡ người không tăng tuyến tính theo tỉ lệ thu nhỏ (0,62 → 0,74 chỉ lớn thêm ~6%) | Thử 0,86; khi người dùng nói "lớn hơn một chút" thì làm 2 mức rồi cho chọn |
| Ở mức lớn, chân cắt ở đùi/gối | Khung chặt | Chấp nhận hoặc giảm mức; nói rõ đánh đổi |
| Xoay quay lưng trễ ~0,5–1 s, quay mặt về sớm ~1 s | Đoạn quay lưng bị nén | Thử đoạn ngắn hơn, ảnh nhân vật cùng tỉ lệ khung mẫu, thêm headroom cho mẫu; không đòi tuyệt đối |
| Tay chân co theo tỉ lệ khác | Nhân vật nhỏ hơn người mẫu | Chấp nhận lệch nhỏ; chọn nhân vật có tỉ lệ gần mẫu nếu người dùng cần chính xác |
| Điểm khó: xoay thân, tay chân che nhau, mờ chuyển động | Giới hạn công nghệ | Thử 1 đoạn ngắn trước; báo mức khả thi cho người dùng |
| Hộp xác nhận "quyền sử dụng" khi tải video/ảnh lên | Cơ chế của công cụ | Hỏi người dùng từng lần; không tự bấm đồng ý |
| Số dư hiển thị cập nhật chậm | Màn hình trễ vài phút | Đọc lại sau vài phút khi đối chiếu chi phí |
Đo nhịp bằng số (tương quan năng lượng chuyển động) chỉ tham khảo vì phụ thuộc khung; so bằng mắt từng giây, đặt cạnh nhau, đáng tin hơn.

## 9. Hậu kỳ
- Nối các đoạn; kiểm tư thế tại chỗ nối.
- Gắn nhạc gốc chỉ khi người dùng xác nhận có quyền; nếu không, dùng nhạc người dùng đưa hoặc để im.
- Xử lý dấu hiệu của công cụ ở góc hình (cắt/phóng nhẹ hoặc phủ logo).
- Giao kèm video so sánh 2 cột (mẫu | kết quả) vì người dùng thường nhận xét theo mốc giây:
  `ffmpeg -i mau.mp4 -i ketqua.mp4 -filter_complex "[0:v]scale=-2:540[a];[1:v]scale=-2:540[b];[a][b]hstack=inputs=2[v]" -map "[v]" -map 0:a -shortest ra.mp4`
- Kiểm: tờ khung hình 2 khung/giây (`scripts/to_khung.py --moi 0.5`) của mẫu và của kết quả, nhận dạng nhân vật (nhất là khi quay lưng), không chữ lạ.
- Xem `references/09-dung-hau-ky.md`, `references/10-kiem-va-giao.md`, `scripts/`.

## 10. Dự toán thô
- Mỗi đoạn ≤ 10 s: 1 clip chính + 1–2 clip thử cỡ người/độ lớn; video 20 s ≈ 2 đoạn × (1–3 clip) = 2–6 clip. Mỗi lần lỗi âm thanh = mất đủ một clip. Dự phòng +30%.
- Ảnh nhân vật: 3–5 ảnh miễn phí/rẻ, ~20 phút.
- Mỗi clip tạo khoảng 1,5–2 phút. Quy ra đơn vị tính phí: `tools/flow.md` mục 9.
- Mức khả thi: sát điệu và đúng trình tự là làm được; khớp từng khoảnh khắc (đặc biệt cú quay lưng) là khó, báo trước.
