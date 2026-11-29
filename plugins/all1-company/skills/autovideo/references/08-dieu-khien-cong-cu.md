# Bước 8: Điều khiển công cụ tạo ảnh/video, thu source về

Mục tiêu: agent trực tiếp dùng công cụ để tạo ảnh và clip theo `prompts/`, kiểm từng sản phẩm, rồi mang source về. Skill **không kèm script bấm giao diện của công cụ nào** vì giao diện đổi liên tục; agent dùng cách điều khiển có sẵn và tuân thủ các nguyên tắc dưới đây.

Mục lục: 1 Chọn cách điều khiển (1a Chrome + cổng gỡ lỗi) · 2 Trước khi chạy · 3 Vòng làm mỗi cảnh · 4 Kiểm clip ngay khi về · 5 Lỗi và cách xử lý · 6 Giữ phiên làm việc an toàn · 7 Ghi chép · 8 Khi không điều khiển được

## 1. Chọn cách điều khiển (ưu tiên từ trên xuống)
1. **API hoặc MCP chính thức của công cụ/nền tảng**: ổn định nhất, đọc được trạng thái và chi phí. Khóa API do người dùng tự đặt vào biến môi trường; agent không nhận hoặc ghi khóa vào file/chat.
2. **Điều khiển trình duyệt** bằng công cụ trình duyệt sẵn có của agent (ví dụ Claude in Chrome), với phiên **người dùng đã tự đăng nhập**. Đọc màn hình hiện tại mỗi bước (giao diện đổi, đừng tin trí nhớ); ưu tiên đọc cấu trúc trang hơn bấm theo tọa độ cũ.
3. **Giao "gói sản xuất" cho người dùng tự chạy** nếu không có cách 1–2, hoặc công cụ cảnh báo hoạt động bất thường: file prompt + thông số + hướng dẫn tên file; họ tải clip về cho agent kiểm và dựng.

### 1a. Giới hạn khi điều khiển trình duyệt
- Công cụ chặn, hỏi xác minh, hiện CAPTCHA hay báo "hoạt động bất thường": dừng, báo người dùng, chuyển sang cách 3. Không đổi cách mở trình duyệt, không giả dấu vân tay, không chia nhiều tài khoản để né.
- Nhiều dịch vụ hạn chế thao tác tự động. Nói trước với người dùng là tài khoản có thể bị hạn chế.

## 2. Trước khi chạy (0 chi phí)
1. Mở công cụ, xác nhận **đúng tài khoản, đúng dự án/không gian làm việc**.
2. Làm *Khung kiểm khả năng thực tế* (`tools/<tên>.md` mục 10) → cập nhật bảng khả năng hôm nay.
3. Đọc **số dư thật**; so với dự toán đã duyệt. Thiếu → dừng, báo.
4. Xác nhận cài đặt sẽ dùng khớp kế hoạch: model, độ dài, tỉ lệ, độ phân giải, số ứng viên mỗi lần.
5. Hộp thoại đồng ý (điều khoản, quyền hình ảnh/giọng): **người dùng tự bấm**; agent dừng và hỏi.

## 3. Vòng làm mỗi cảnh
1. **Ảnh**: tạo ứng viên → xem kỹ (phóng to mặt, trang phục, nền, chữ lạ) → chọn → cho người dùng duyệt ảnh khung đầu quan trọng.
2. **Clip thử** cho cảnh đại diện → xem (tờ khung + nghe/ghi lời) → Cổng 3.
3. **Lô clip ≤ 6 cảnh/lượt**, gửi thưa (nghỉ giữa các lượt). Mỗi cảnh gửi *nguyên văn* prompt trong `prompts/Cxx.txt`; kiểm ô khung đầu/ảnh tham chiếu trước khi gửi (nhiều giao diện giữ lại ảnh của lần trước: gửi nhầm là mất chi phí).
4. **Lấy clip về** với tên chuẩn `Cxx-vN.mp4` vào `clips/`; đối chiếu *hình trong clip với mã cảnh* (lỗi dịch vụ hoặc thứ tự hiển thị có thể làm đặt nhầm tên).
5. Ghi `tien-do.md`: cảnh, công cụ/model, thời điểm, chi phí, kết quả, ghi chú.

## 4. Kiểm clip ngay khi về
Dùng `scripts/` (`kiem_*`, `to_khung.py`, `cat_shot.py`, `moc_tu.py`, `do_mau.py`):
- **Hình**: tờ khung 16 ô; mặt/nhận dạng so tham chiếu; ngón tay, tay chân; chữ lạ do công cụ in; ✦/logo công cụ ở góc.
- **Cuối clip**: đồ vật có biến mất/dịch chuyển không; mặt có trôi không; cử động lạ.
- **Tiếng**: chép lời bằng `moc_tu.py` và so với thoại dự kiến (đủ, đúng, đúng người nói, không bịa thêm); khoảng lặng; tiếng thừa đầu/cuối clip.
- **Màu**: so tông với các clip kề nhau (`do_mau.py`) để biết có nhảy màu ở chỗ nối.
- **Nhịp**: số cú cắt trong clip nhiều shot đúng kế hoạch chưa.
Clip hỏng → sửa prompt/ảnh theo nguyên nhân gốc (xem 5) rồi làm lại; không dùng clip hỏng và không ghép chữa cháy nếu lỗi ở nhận dạng.

## 5. Lỗi và cách xử lý
| Triệu chứng | Nguyên nhân thường gặp | Xử lý |
|---|---|---|
| Không tạo được ảnh / hết hạn mức ảnh | Hạn mức của model ảnh đang chọn | Đổi model ảnh khác của cùng công cụ, hoặc chờ; hỏi người dùng nếu cần đổi tài khoản |
| Bị chặn nội dung (thông báo không tính phí) | Nội dung rơi vào nhóm hay bị lọc | Đổi bối cảnh/vật/ảnh ứng viên/diễn đạt (`references/07-viet-prompt.md` mục 9). Chặn 3 lần → đổi cảnh |
| "Hoạt động bất thường" / yêu cầu xác minh / CAPTCHA | Gửi quá dày hoặc nghi ngờ tự động | **Dừng ngay, báo người dùng**, nghỉ (vài chục phút), giảm nhịp gửi. Người dùng tự xác minh hoặc tự đăng nhập tài khoản khác của họ. Không lách |
| Dịch vụ tạo video lỗi / không hoạt động | Quá tải tạm thời hoặc nội dung | Thử lại tối đa 2–3 lần cách nhau; đổi ảnh khung đầu; đổi cảnh |
| Clip dùng ảnh cũ | Ô khung đầu giữ ảnh lần trước | Xóa ô, nạp lại, kiểm hình thu nhỏ trước khi gửi |
| Lời bị cụt hoặc bịa thêm | Quá giới hạn chữ/giây, hoặc dặn nói tới sát cuối | Rút lời, chừa đuôi, tách thành 2 clip |
| Sai giọng vùng miền | Lời thiếu từ đặc trưng | Chèn từ đặc trưng vào lời, làm lại |
| Nhân vật trôi / lệch | Cỡ cảnh quá xa, thiếu khối nhận dạng | Đổi khung gần hơn, lặp khối nhận dạng, đổi ứng viên |
| Lấy nhầm ảnh/clip cũ về | Công cụ chưa sinh xong nên ô đầu lưới vẫn là lô trước; hoặc khớp nhầm bản tải lên | Chụp ô đầu làm mốc, so mã băm, chờ và lấy lại có giới hạn lần; chọn ô theo chỉ số; luôn nhìn ảnh trước khi nhận |
| Việc mới báo không thấy ô khung đầu | Tiến trình cũ chưa dừng vẫn điều khiển cùng trang | Liệt kê và dừng đúng tiến trình của mình (không đụng phiên khác) trước khi gửi việc mới |
| Bị chặn dù prompt vô hại | Một yếu tố trong ảnh khung đầu (trang phục giống đồng phục lực lượng chức năng, trẻ em làm chủ thể, người giống người thật) | Cô lập bằng prompt tối giản và đổi từng yếu tố (ví dụ đồng phục → áo phản quang/áo thường); đọc thông báo thật trên trang; không lách |
| Lượt tạo biến mất, không ra clip | Công cụ bỏ lượt | Kiểm thư viện trước, rồi gửi lại |
| Công cụ treo, màn hình trống | Nhiều tác vụ chạy cùng lúc, phiên hết hạn | Đợi, tải lại, kiểm sản phẩm đã có trong thư viện của công cụ trước khi tạo lại (tránh tạo trùng, mất phí) |

## 6. Giữ phiên làm việc an toàn
- Một hồ sơ trình duyệt/tài khoản chỉ nên có **một tiến trình điều khiển** tại một thời điểm; không đóng hoặc tắt trình duyệt đang chạy nếu không chắc nó là của mình (có thể đang phục vụ phiên khác).
- Không nhập mật khẩu, mã thanh toán, mã xác thực thay người dùng. Không đổi cài đặt tài khoản, không mua thêm gói.
- Chạy dài thì báo tiến độ ngắn và báo ngay khi kẹt.
- Dữ liệu người dùng (ảnh nhân vật, sản phẩm) chỉ tải lên đúng công cụ đã thống nhất.

- **Chạy nhiều luồng song song** chỉ với hồ sơ/tài khoản của chính người dùng, mỗi hồ sơ một tiến trình và chỉ một lô ảnh tại một thời điểm (hai lô lẫn lưới ảnh), nhịp thưa. Báo rõ cho người dùng clip chạy ở đâu.

## 7. Ghi chép
`tien-do.md` luôn cập nhật: cảnh nào xong/đang chờ/hỏng, **giờ bắt đầu và kết thúc từng bước, chi phí từng bước** (để cuối video tổng kết bước nào lâu nhất, tốn nhất), chi phí đã dùng/còn lại, việc tiếp theo. Phiên sau (hoặc agent khác) đọc file này để làm tiếp. Bài học mới (một prompt làm clip tốt hơn, một lỗi lặp) ghi vào `bai-hoc.md`.

## 8. Khi không điều khiển được công cụ
Tạo thư mục `goi-san-xuat/` viết cho người **không rành kỹ thuật**:
- `HUONG-DAN.md`: bằng lời thường, từng bước đánh số: mở công cụ nào, chọn chế độ/model/độ dài/tỉ lệ nào (gọi tên nút như họ sẽ thấy), dán prompt ra sao, tải về đặt tên gì, thả vào đâu. Mỗi bước một việc kèm "bạn sẽ thấy…" để họ biết đã đúng. Cuối file: 3 lỗi hay gặp và cách xử lý.
- `canh-NN.txt`: mỗi cảnh một file: prompt ảnh, prompt video, ảnh khung đầu cần dùng (tên file), thông số, tên file xuất (`Cxx-v1.mp4`).
- `THU-TU.md`: thứ tự làm (ảnh trước, một clip thử rồi báo lại cho agent, sau đó cả lô) và ô tick tiến độ.
Người dùng chạy và thả clip vào `clips/`; agent tiếp tục từ mục 4.
