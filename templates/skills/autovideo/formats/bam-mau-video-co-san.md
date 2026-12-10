# Bám mẫu: làm video mới theo một video có sẵn

Mục lục: 1 Là gì · 2 Nhận biết · 3 Cấu trúc và nhịp · 4 Chia clip · 5 Khả năng công cụ · 6 Kịch bản · 7 Prompt · 8 Rủi ro · 9 Hậu kỳ · 10 Dự toán

## 1. Dạng này là gì, khi nào dùng
Người dùng đưa một video (thường là video đang chạy tốt của người khác) và nói "làm tương tự", "làm y hệt nhưng cho nhân vật/sản phẩm của tôi". Autovideo giữ **bố cục, cảnh, động tác, ánh sáng, nhịp cắt, kỹ xảo, cấu trúc lời** của mẫu, và đổi **nhân vật, nội dung, thương hiệu**.
"Y hệt" nghĩa là y hệt cách kể và cách quay, không phải sao chép mặt người, logo, lời nguyên văn hay nhạc có bản quyền (`references/luat-chung.md` mục 5). Mẫu chỉ là nguồn học cấu trúc.
Trong VanPhongAI, máy có ALL1 WorkFlow thì vai Sản xuất video phân tích mẫu bằng skill `lam-theo-video-mau` (công cụ `flow_decompose_video`, không tốn tín dụng); mặc định chỉ học cấu trúc.
Đây là dạng **quy trình**: nó chạy trước và quyết định cách dùng các công thức khác (nhân vật nói, biến hóa, phim ngắn…). Chọn công thức phụ theo kiểu cảnh của mẫu.

## 2. Nhận biết khi xem video mẫu
Người dùng gửi file video kèm câu "giống video này". Các kiểu mẫu hay gặp: quay POV bằng điện thoại, vài cú máy dài nối bằng vật chắn camera, tình huống hài có twist cuối, nhân vật nói thẳng camera kèm chữ đồ họa, tình huống gag + lời quảng cáo nghiêm túc, mẹo/hướng dẫn ngắn có mascot.

## 3. Cấu trúc và nhịp (quy trình 7 bước)
1. **Phân tích mẫu kỹ trước khi làm gì khác** (0 chi phí, `references/02-phan-tich-video-mau.md`). Phải trả lời được:
   - **Ai nói câu nào**: nhân vật nào, trong hay ngoài khung, nam hay nữ. Không đảo vai người nói.
   - **Hành động từng đoạn** và **nguyên nhân từng sự kiện** (vì sao họ cười, vì sao đổ nước, vì sao quay đi).
   - **Đạo cụ** và số lượng vật thể trong khung.
   - **Nghĩa của lời** (không dịch máy móc; hiểu mạch, hài, mỉa).
   - **Nhịp**: số cú cắt, từ/giây, khoảng lặng, điểm che nối, kiểu phụ đề, SFX (đo mốc giây bằng máy, ví dụ tiếng "ting" lúc chữ hiện), có nhạc nền thật không.
   - **Màu và ánh sáng** (đo số).
   - **Dấu hiệu AI** trong mẫu: nhiều mẫu đưa lỗi AI (ngón tay, nước, chân) vào lời như "luật" để biến điểm yếu thành hài.
   Công cụ xem video đôi khi sai (đếm thừa cú cắt, báo có nhạc khi không có): luôn đối chiếu bằng số đo (`scripts/cat_shot.py`, `moc_tu.py`, `to_khung.py`).
2. **Lập bảng theo giây**: giây · cảnh · ai nói gì · hành động · điểm che nối · SFX. Đây là xương sống.
3. **Hỏi các điểm chốt** (một tin): giữ twist/kết hay đổi; nhân vật nào của họ thay vai nào; trang phục (mục 6); giọng và công cụ giọng nếu họ có chỉ định; nhạc (dùng lại nhạc mẫu cần hỏi bản quyền); thông điệp/CTA.
4. **Bảng duyệt** (Cổng 1 và 2): bảng theo giây của mẫu + lời đề xuất + bảng clip + dự toán. Chưa duyệt thì chưa tốn chi phí.
5. **Thử trước các cảnh rủi ro** (mục 8), thường 2 clip.
6. **Làm lô và kiểm từng sản phẩm** (ảnh, clip) trước khi đi tiếp: khung hình, lời, người nói, số lượng vật thể. Báo tiến độ mỗi lần gửi và nhận kết quả; không im quá 2 phút khi chờ công cụ.
7. **Dựng, kiểm, giao** (`references/09`, `10`).

## 4. Cách chia clip
- Mẫu trông như "một cú máy dài" thường là **vài cú máy** nối bằng chỗ che: người hay vật đi ngang ống kính, mặt cận che camera, đi qua cửa, quay lưng, bóng tối. Đo `cat_shot.py` để tìm đúng chỗ nối và dùng **cùng cách che** ở bản mới.
- Mỗi clip (thường 8–10 s) có **khung đầu riêng**, tạo từ ảnh tham chiếu nhân vật. Với nhân vật nói, **không** lấy khung cuối clip trước làm khung đầu clip sau (mặt trôi dần).
- "Làm liền mạch một cú" chỉ áp dụng khi mẫu thật sự liền mạch.
- Muốn khớp nhịp nhạc của mẫu: cắt đúng các mốc cắt của mẫu (xem `formats/phim-ngan-dung-nhac-mau.md`).

## 5. Khả năng cần có ở công cụ
(Thoại khớp môi bằng ngôn ngữ của bạn là điều kiện loại trừ sớm: kiểm `tools/<công cụ>.md` mục 5; nếu không hỗ trợ thì làm clip câm + lồng tiếng, xem `references/12-long-giong-ngoai.md`.)
Bắt buộc: ảnh khung đầu (ảnh → video) · tham chiếu nhân vật · clip 8–10 s · tạo ảnh có ảnh tham chiếu.
Nên có: thoại tự sinh · nhiều shot trong một clip · nhân vật lưu sẵn · xuất độ phân giải cao.
Cảnh "rủi ro cao" cần thử sớm: nội dung dễ bị bộ lọc (cắt rời bộ phận cơ thể, súng, lửa, trẻ em làm chủ thể, đồng phục lực lượng chức năng, người nổi tiếng); đồ vật có chữ/số; hai người cùng khung.

## 6. Khung kịch bản
- **Bám mạch mẫu**, thay nội dung theo thông điệp của người dùng. Họ dặn "đừng sáng tạo thêm" thì không thêm tình tiết hay câu thoại; chỉ trau chuốt lời Việt cho tự nhiên (đọc to, có phản ứng + lý do + hỏi tiếp, không cộc).
- Lời người dùng đã sửa thì giữ nguyên văn.
- **Trang phục**: hỏi người dùng. Thường giữ cảnh/động tác/ánh sáng của mẫu nhưng **đổi trang phục theo nhân vật của họ**; món đồ gắn với tình tiết (ví dụ giày trượt) thì chọn món tương đương.
- **Bối cảnh bản địa hóa**: đổi bối cảnh sang thứ khán giả của họ quen (ví dụ cảnh sát → đội bảo vệ khu phố) khi mẫu nước ngoài, nhưng nói rõ đã đổi.
- Hook của mẫu giữ vai trò; nếu hook mẫu không hợp khán giả mới, đề xuất hai bản hook.
- Không bịa số liệu, giá, kết quả.

## 7. Khung prompt
- **Ảnh khung đầu**: tả khung mẫu bằng lời (cỡ cảnh, góc, ánh sáng, tư thế, đạo cụ), thêm nhân vật của người dùng (khối nhận dạng) và trang phục đã chốt. Mẫu quay điện thoại thật thì dùng khối trong `phong-cach/chan-that-dien-thoai.md`.
- **Clip**: hành động theo trình tự từng giây của mẫu; ai nói câu nào (nếu có thoại: đặt trong ngoặc kép, mỗi câu "said exactly once"); âm nền; câu cấm chữ/logo.
- **Danh sách "luôn dặn" của dự án**: mỗi lỗi lặp (xăm vẽ hai lần, chữ lạ, nói thừa câu cuối, ngón tay) ghi một lần vào danh sách và đưa vào mọi prompt sau, thay vì sửa từng lần.
- Muốn giọng mặc định của công cụ thì **không** mô tả giọng trong prompt (`references/07-viet-prompt.md` mục 5).

## 8. Rủi ro đã gặp và cách tránh
Sáu sai lầm làm bám mẫu tốn thời gian và chi phí:
1. **Phân tích nông** (nhầm ai nói, đảo vai, bỏ sót nguyên nhân sự kiện) → bảng theo giây và duyệt trước.
2. **Tự thêm hoặc bịa nội dung** ngoài mẫu và ngoài ý người dùng → bám mẫu, hỏi trước khi thêm.
3. **Giọng/âm thanh sai nguồn người dùng dặn** → chốt dịch vụ giọng ngay ở kế hoạch (đăng nhập, hạn mức), không tự dùng giọng khác.
4. **Không kiểm từng sản phẩm trung gian** → người dùng phát hiện lỗi thay mình.
5. **Im lặng khi chờ công cụ** → báo mỗi lần gửi/nhận.
6. **Phát hiện lỗi lặp mà sửa lẻ** → ghi vào danh sách "luôn dặn".
**Bị chặn nội dung**: không lách. Cô lập nguyên nhân bằng prompt tối giản và đổi từng yếu tố (trang phục giống đồng phục chính thức thì đổi sang áo phản quang/áo thường; cảnh cắt rời cơ thể thì thay bằng vật khác hợp mạch, ví dụ quả cầu hologram; trẻ em làm chủ thể thì dựng lại khung). Thử cảnh rủi ro đầu tiên, trước khi làm cả lô.
**Chỉ làm lại đúng clip được chỉ ra**; muốn mở rộng thì hỏi trước (chi phí là tiền thật của người dùng).

## 9. Hậu kỳ
Dựng theo mốc cắt và nhịp của mẫu. Phụ đề theo kiểu mẫu (từng chữ, một dòng ngắn…), kiểm không che mặt. SFX đo từ mẫu: SFX ở đầu để hook chói, sau đó thưa (xem `references/09-dung-hau-ky.md` mục 8). Màu: hỏi người dùng muốn "giống mẫu 100%" (đo số rồi cân) hay "tươi sáng nhưng thật"; sở thích khác nhau từng người. Gắn nhãn nội dung AI nếu nền tảng yêu cầu.

## 10. Dự toán thô
Phân tích và bảng duyệt: 0 chi phí. Lô clip: 8–14 clip 8–10 s; **cộng 20%** làm lại; thử riêng 2 clip rủi ro trước (khoảng 2 × giá một clip). Thời gian: vài giờ cho video ~1 phút nếu chuẩn bị đủ công cụ; video 1,5 phút nhiều chỗ che nối lâu hơn.
