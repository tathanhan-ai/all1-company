# Bước 6: Kế hoạch sản xuất

Mục tiêu: biến kịch bản thành **bảng cảnh làm được thật** với công cụ đã chọn, kèm dự toán, để người dùng duyệt ở Cổng 2. Đây là bước quyết định việc tốn bao nhiêu tiền và có làm được không.

Mục lục: 1 Bảng khả năng hôm nay · 2 Bảng cảnh · 3 Chọn công cụ · 4 Chia clip và cách nối · 5 Dự toán · 6 Thứ tự sản xuất · 7 Đầu ra

## 1. Kiểm khả năng thực tế của công cụ (0 chi phí)
Mỗi công cụ đổi liên tục. Trước khi lên bảng cảnh, làm "Khung kiểm khả năng thực tế" ở mục 10 của `tools/<công cụ>.md` và ghi **bảng khả năng hôm nay** vào `02-ke-hoach.md`:
- model nào đang có; độ dài clip; tỉ lệ khung; độ phân giải;
- có khung đầu/khung cuối, ảnh tham chiếu, nhân vật lưu sẵn, thoại/âm thanh tự sinh, nhiều shot trong clip không;
- số dư/hạn mức thật và giá một ảnh/một clip theo cài đặt sẽ dùng.
Khác với hồ sơ thì tin vào những gì quan sát được và ghi chú lại để cập nhật hồ sơ.

## 2. Bảng cảnh (`04-bang-canh.md`)
Mỗi dòng một cảnh/clip:
| # | Mốc/thời lượng | Loại cảnh | Lời thoại | Hình: bối cảnh + ánh sáng THẬT | Hành động (trình tự) | Camera | Nhân vật + trang phục | Nối với cảnh sau | Cách tạo (ảnh→clip / chữ→clip / Remotion) |
Quy tắc:
- **Mỗi cảnh một dáng/hoạt động riêng, khác cảnh khác**; có đạo cụ hợp cảnh (nhiều hơn người dùng kể), người phụ, động vật, chuyển động thật (đi, đạp xe, quay, cúi, với tay…); nhiều cảnh thấy cả thân hình. Cảnh nào chỉ là một dáng đứng đọc thoại một mình → thêm hành động hoặc cắt bằng cảnh phụ. (Video không có người: mỗi cảnh một vật, một góc, một hành động của tay riêng; đổi cỡ cảnh và chuyển động camera.)
- **Khác các video người dùng đã làm** bằng địa điểm/đạo cụ/hành động (hỏi hoặc xem danh sách video cũ).
- **Cảnh khó/hook làm riêng** một đoạn và cho người dùng xem trước.
- Trang phục, kiểu tóc, trang điểm đổi theo bối cảnh khi hợp ý (ghi vào cột nhân vật).
- Bối cảnh/ánh sáng mô tả cụ thể và đời thường (không "đẹp chung chung").

## 3. Chọn công cụ
1. Lấy **tick-list khả năng cần có** từ `formats/<dạng>.md` mục 5.
2. Đối chiếu với bảng khả năng hôm nay của từng công cụ người dùng có. Chọn công cụ thỏa nhiều mục *bắt buộc* nhất; mục "nên có" chỉ để phá hòa.
3. **Ngôn ngữ thoại là điều kiện loại trừ sớm.** Nhiều công cụ chỉ đọc và khớp môi tốt vài ngôn ngữ; ngôn ngữ khác có thể bị dịch sang tiếng Anh hoặc đọc sai. Nếu video cần thoại bằng tiếng của người dùng (ví dụ tiếng Việt), kiểm bằng một clip thử. Công cụ không đáp ứng thì chọn công cụ khác, hoặc tạo clip hình **câm** rồi thêm giọng từ dịch vụ giọng đọc (`scripts/tao_giong.py`)/người thật và dựng khớp (mất khớp môi nên ưu tiên cảnh không cận miệng, cảnh ngoài hình, cảnh tay/vật).
4. Một video có thể dùng **nhiều công cụ** (ví dụ ảnh bằng công cụ A, clip nói bằng công cụ B, cảnh phụ bằng C) nếu có lợi — nhưng cẩn thận nhất quán nhân vật giữa các công cụ và đừng trộn nhiều nguồn giọng.
5. Nói với người dùng lý do chọn và phương án thay thế (công cụ B nếu A hết hạn mức/bị chặn).
6. Nếu không công cụ nào đáp ứng cảnh khó: đổi cảnh, thay bằng Remotion (đồ họa, chữ, cắt dán), hoặc ghép (chuyển cảnh che) thay vì cố ép công cụ.

## 4. Chia clip và cách nối
- Độ dài clip tối đa của công cụ quyết định số clip. Một clip nên chứa một khối lời liền mạch (≤ giới hạn chữ ở bước 5).
- Cách nối: (a) **khung cuối clip trước → khung đầu clip sau** chỉ hợp cảnh không cần nhận dạng mặt (phong cảnh, vật, tay); với nhân vật có mặt thì mặt trôi dần qua nhiều clip, nên tạo khung đầu mới cho từng clip từ ảnh tham chiếu và che chỗ nối bằng cửa, vật, chuyển động; (b) cắt cứng theo nhịp; (c) chuyển cảnh che (whip, zoom, chớp) ở hậu kỳ khi không thể nối liền.
- Ghi vào bảng cảnh cách nối từng chỗ. Cảnh cần thoại và cảnh chỉ hình có thể tạo bằng hai loại clip khác nhau.
- **Cách tính phí khác nhau theo công cụ** (theo giây, theo clip cố định, theo model, có hay không tính thêm cho âm thanh). Công thức dạng video viết theo một công cụ chỉ để tham khảo số clip; khi chia clip phải tính theo cách tính của công cụ đã chọn: tính theo giây thì chia clip ngắn đúng nhu cầu từng cảnh, tính theo clip cố định thì tận dụng đủ độ dài.
- Chạy theo lô nhỏ (≤ 6 cảnh/lượt) để một lỗi không phá cả lô.

## 5. Dự toán
- Số ảnh × giá ảnh, số clip × giá clip (theo bảng khả năng hôm nay), cộng **20% dự phòng** làm lại, cộng chi phí dịch vụ khác (giọng đọc, nhạc) nếu có.
- Thời gian ước tính: mỗi lô ảnh/clip mất vài phút đến chục phút; video 1 phút thường mất vài giờ cả quy trình.
- Âm thanh gốc của một số công cụ tính thêm phí. Video đời thường cần tiếng nền (rót nước, lật trang) dùng âm thanh gốc hoặc thư viện SFX có giấy phép của người dùng; bộ SFX tự soạn của skill thiên về hiệu ứng chuyển cảnh/điện ảnh.
- Nói rõ phần nào **0 chi phí** (hậu kỳ, lớp chữ, nhạc tự soạn).
- Ghi trần chi phí người dùng chấp nhận; vượt trần thì dừng và hỏi.

## 6. Thứ tự sản xuất
1. Ảnh neo và ảnh khung đầu → **người dùng xem/duyệt**.
2. **Một clip thử** (cảnh đại diện) → xem tờ khung + nghe → Cổng 3.
3. Lô clip ≤ 6 → kiểm từng clip → làm lại clip hỏng.
4. Phần 0 chi phí song song: lớp chữ, SFX, nhạc, khung dựng.
5. Dựng → kiểm → giao.

## 7. Đầu ra và Cổng 2
`02-ke-hoach.md` (dạng video, công cụ, bảng khả năng hôm nay, dự toán, rủi ro, phương án B) và `04-bang-canh.md`. Gửi người dùng bản tóm tắt: phong cách, số cảnh/clip, công cụ, **số chi phí + dự phòng**, thời gian, rủi ro. **Chờ OK rõ ràng về nội dung và chi phí** rồi mới bước 7.
Chế độ "duyệt rồi làm" hay "làm một mạch" do người dùng nói; chưa rõ thì hỏi một câu.
