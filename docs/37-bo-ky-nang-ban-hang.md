# 37 · Bộ kỹ năng tư vấn, bán hàng, bán thêm, nhân rộng (28/12/2026)

Trạng thái: đã gắn vào khung ở bản 5.3.90, đã cài lên All1 ngày 28/12/2026. Mục 6 có 5 điều chủ dự án cần quyết; chưa quyết thì khung chạy theo cách ghi ở cột "Đang làm".

Nguồn: bộ nhớ của hai văn phòng khách đang chạy thật (chỉ đọc, lấy cách làm), và năm mảng nghiên cứu trên mạng tra ngày 28/12/2026. Tài liệu này không có tên shop, tên khách, giá, mã hội thoại.

## 1. Có gì mới

| Kỹ năng | Vai | Làm gì |
|---|---|---|
| `khung-ban-hang` | mọi vai, đọc kèm | 10 luật, đường đi của khách qua 7 chặng, vai nào lo chặng nào, cách chuyền lời khách giữa các vai, bảng câu hỏi cho người chấm. Kèm `cong-thuc-va-bang-tra.md`: 11 phép tính có ví dụ |
| `chon-giup-khach` | Sale & CSKH | Bảng "khách nói gì thì chọn món nào, vì sao", có cả lúc nên nói khách chưa cần mua |
| `ban-them-dung-luc` | Sale & CSKH | Bảng mời thêm chủ duyệt một lần: một món, một lần, sau khi chốt |
| `cham-khach-sau-mua` | Sale & CSKH | Hỏi thăm, nhắc tới hạn, xin đánh giá, mời quay lại. Không tự gửi tin nào |
| `luyen-tu-van` | Sale & CSKH | 17 ca chung và 2 ca mỗi ngành để thi trước khi trả lời khách thật; người chấm giữ đáp án riêng |
| `nhan-rong` | Leader | Tìm chỗ nghẽn, qua 5 cổng rồi mới tăng; có ngưỡng dừng viết trước |

Sửa theo: `tra-loi-khach-all1` và tệp rà mỗi giờ, 6 tệp theo ngành, `kich-ban-tu-van-chot-don`, `cham-khach-im-lang`, `chung-cat-hoi-thoai`, `bao-cao-hoi-thoai`, `soat-ai-kenh-chat`, `bang-gia-va-chinh-sach`, `dong-goi-san-pham`, `tai-lieu-cho-nguoi-ban`, `xay-kenh-tu-so-0`; trang `wiki/san-pham.md` có mục 3b "Mời thêm đã duyệt" và danh sách món chỉ người thật được trả lời; một câu trong `LUAT-CHUNG.md`.

Công ty đang chạy tự nhận thêm kỹ năng vào vai khi cập nhật, trừ khi chủ đã tự bớt kỹ năng của vai đó (`KY_NANG_THEM_SAU`).

## 2. Học được gì từ hai văn phòng khách

- Tư vấn được hay không nằm ở **một câu hỏi then chốt**, không phải ở số câu hỏi. Khách trả lời câu đó xong là chọn được món.
- Khách mất nhiều nhất ở khâu **đã đủ thông tin mà chưa có đơn**, không phải ở khâu trả lời. Vì vậy `nhan-rong` bắt tìm chỗ dồn ứ trước khi tăng khách.
- Chủ tự trả lời khách hay hơn AI ở những câu ngoài kịch bản, nhưng câu đó trôi mất. `chung-cat-hoi-thoai` giờ ghi câu khách, câu chủ đáp nguyên văn và cách nghĩ trong một dòng.
- Hai món tên gần giống nhau là chỗ AI hay báo nhầm giá. Giờ phải hỏi lại một câu kèm cả hai tên và giá.
- Có món chủ không cho AI tư vấn (hàng đặt riêng, món cần người có nghề). Trang sản phẩm có chỗ ghi, AI không báo giá, không mời món đó.

## 3. Nghiên cứu nói gì, và đã đổi gì

- Mời thêm trước khi chốt làm một phần khách bỏ luôn đơn chính, nên chỉ mời sau khi chốt.
- Mẫu nhỏ hay cho số đẹp giả: 3 trên 10 khách có thể là 11% hay 60%. Mọi tỷ lệ phải kèm số khách đã đếm.
- Nhiều luật quá thì AI theo kém đi. Khung chung giữ 10 luật, mỗi luật một chỗ; việc thật sự cấm thì chặn bằng công cụ.
- AI chấm bài AI hay cho qua. Bài thi có lỗi nặng tính trượt cả bài, và người chấm phải trích nguyên câu.
- Không tìm thấy phép đo nào ở Việt Nam về mời thêm qua chat hay tỷ lệ bom hàng khi mời thêm. Chỗ đó tài liệu ghi "chưa biết" và bảo công ty tự đếm.

## 4. Mười hai vòng xét duyệt

| Vòng | Xét gì | Thấy gì |
|---|---|---|
| 1 | Quyền hạn, mâu thuẫn với luật cũ | 14 điểm, đã sửa |
| 2 | Pháp luật, đạo đức | 12 điểm, sửa phần lớn; phần còn lại là việc chủ quyết (mục 6) |
| 3 | Bằng chứng, phép tính | Phép tính đúng; thiếu 12 điều kiện đi kèm, đã thêm |
| 4 | Sáu ngành khác nhau | 12 điểm, đã sửa |
| 5 | Chấm mù lần 1, bản cũ với bản mới | Bản mới **chưa hơn** bản cũ, có một lỗi nặng. Viết lại phần trả lời khách |
| 6 | Làm phiếu thật trên dữ liệu giả | 4 phiếu ra đáp án đúng; khoảng 25 chỗ khó hiểu, đã sửa |
| 7 | Chấm mù lần 2, 58 tin khách, 34 tin lấy lại từ vòng 5 | Bản mới 162 trên 174 điểm, bản cũ 149; hỏi chủ thừa 1 lần so với 8 |
| 8 | Chọn đúng kỹ năng khi nhận phiếu | 23 trên 24 |
| 9 | Câu chữ, độ dễ hiểu | 25 điểm, đã sửa |
| 10 | Khách khó, bẫy nhiều lượt, 12 cuộc | 12 kẽ hở, đã bịt |
| 11 | Chạy lại các lỗi thật đã gặp ở hai văn phòng khách | 2 chỗ hở, đã bịt |
| 12 | Thi cuối, 40 cuộc mới, người ra đề không đọc kỹ năng, hai người chấm riêng | Bản mới nhỉnh hơn một chút: 110 với 106 và 103 với 102, trên 120 điểm. Hơn ở 17 ca, kém 7, hoà 16 theo người thứ nhất; 9, 7, 24 theo người thứ hai. Bốn chỗ yếu đã sửa, làm lại 8 ca yếu đều đạt (người làm tự đọc, không chấm mù) |

**Đọc các con số này thế nào.** Hơn nửa đề ở vòng 7 lấy lại từ vòng 5, là đề đã dùng để sửa, nên điểm vòng 7 có phần quen đề. Vòng 12 mới là số đáng tin: với tin khách thường ngày, bản mới **chỉ hơn bản cũ chút ít**, chênh lệch nằm trong mức may rủi. Bản cũ (5.3.88) vốn đã trả lời khá. Phần được thêm thật sự nằm ở chỗ khác: bảng chọn, bảng mời thêm, lịch chăm sau mua, cách nhân rộng, bài thi trước khi cho AI nhắn khách, và các chốt cho khách khó ở vòng 10.

Giới hạn của các vòng chấm mù: đề và người chấm đều là AI, chưa có khách thật. Số đo thật phải lấy từ `luyen-tu-van` phần B, bốc 30 cuộc trò chuyện của chính công ty.

## 5. Dùng thế nào

1. Điền trang sản phẩm mục 1, 1b, 4. Rồi giao phiếu `chon-giup-khach`.
2. Giao `luyen-tu-van` trước khi cho AI trả lời khách thật.
3. Khi khách đủ thông tin đều có mã đơn trong ngày: `ban-them-dung-luc`, rồi `cham-khach-sau-mua`.
4. Bán đều rồi mới `nhan-rong`.

## 6. Việc chủ dự án cần quyết

| Việc | Đang làm | Cách khác | Vì sao phải quyết |
|---|---|---|---|
| AI tự giới thiệu là AI ngay câu đầu | Chỉ nói thật khi khách hỏi | Câu chào đầu ghi "trợ lý AI của shop" | Luật Trí tuệ nhân tạo 134/2025, Điều 11, có hiệu lực từ 01/3/2026: khách phải biết mình đang chat với AI |
| Khách xin bớt | Trả lời ngay "chưa có chương trình giảm". Khách nhắc lại con số mà vẫn muốn mua thì hỏi chủ một lần | Hỏi chủ ngay từ lần đầu như bản cũ | Cách cũ làm khách chờ và chủ có nhiều câu hỏi giống nhau |
| Nha khoa, phòng khám, xem vận hạn | Có luật hẹp hơn, chuyển người thật khi đụng sức khoẻ | Không nhận ngành này cho tới khi luật sư xem | Quy định riêng của ngành, và mức trần giảm giá 50% còn hai văn bản nói khác nhau |
| Nhắc khách im lặng lần đầu | Giữ lịch cũ, 30 phút tới 1 giờ | Để tới hôm sau | Nghiên cứu về giỏ hàng bỏ dở cho thấy nhắc trong giờ đầu có thể phản tác dụng; chưa có phép đo trên chat |
| Xin đánh giá | Chỉ xin sau khi khách tự nói hài lòng | Xin mọi khách | Kỹ năng `xin-va-tra-loi-danh-gia` của vai Web đang bảo xin mọi khách như nhau. Google cấm chọn riêng khách hài lòng để xin |
