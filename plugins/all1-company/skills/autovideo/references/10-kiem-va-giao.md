# Bước 10: Kiểm trước khi giao, giao, sửa theo nhận xét

Mục tiêu: người dùng nhận video **đã được kiểm kỹ**, kèm báo cáo trung thực, và việc sửa theo nhận xét diễn ra nhanh, rẻ.

## 1. Bảng kiểm trước khi giao
Ghi rõ mục nào đã kiểm bằng gì, mục nào chưa kiểm.

| Nhóm | Kiểm gì | Công cụ |
|---|---|---|
| Hình tổng thể | Tờ khung toàn video: nhịp, cỡ cảnh, chữ lạ, nhảy màu, đứng hình | `scripts/to_khung.py` |
| Nhân vật | Mặt/nhận dạng từng clip so với tham chiếu; đồng nhất xuyên suốt | `scripts/kiem_nhan_dang.py` |
| Sản phẩm | Hình dạng, màu, logo, nút khớp ảnh gốc; không biến mất ở cuối clip | xem tờ khung + ảnh sản phẩm |
| Chữ / đồ họa | Chính tả, đúng thông tin; không che mặt; không đè vùng giao diện nền tảng | `scripts/kiem_chu_mat.py`, xem khung |
| Tiếng | Lời đủ/đúng/đúng người; không vấp, lặp, thừa chỗ nối, cụt chữ; khoảng lặng hợp lý | `scripts/kiem_tieng.py`, `scripts/moc_tu.py`; thêm một lượt cho Gemini nghe cả loạt clip để bắt chữ lặp/thừa (`scripts/xem_video_gemini.py --hoi "..."`, tiết kiệm lượt: một lần cho nhiều clip). **Đừng dùng kết luận vùng miền của nó làm bằng chứng**, người dùng nghe tai quyết |
| Âm lượng | Cân giữa giọng/SFX/nhạc; loudness bản cuối | `scripts/kiem_ban_giao.py` |
| Màu | Không nhảy màu chỗ nối; cân trắng; không ngả vàng/xanh | `scripts/do_mau.py` |
| Kỹ thuật | Độ phân giải, fps, độ dài, khổ khung, khung đen đầu/cuối, dung lượng | `scripts/kiem_ban_giao.py` |
| Nội dung | Thông tin sản phẩm đúng nguồn; không có điều cấm (giá, ngày giờ, cam kết…); đúng thông điệp | đọc lại lời + bảng cảnh |
| Pháp lý / nền tảng | Không dùng mặt/logo/nhạc không phép; nhãn nội dung AI nếu nền tảng yêu cầu | nhắc người dùng |

Lưu ý thành thật: agent không nghe được giọng như người nghe (chỉ có phiên âm và số đo). Nói rõ "chưa nghe bằng tai; đã kiểm bằng phiên âm + số đo" và nhờ người dùng nghe ở các đoạn có giọng.

## 2. Gói giao
1. Video cuối (đặt tên có phiên bản: `ten-video-v1.mp4`) trong `giao/`.
2. Ảnh tóm tắt khung hình (tờ khung).
3. Báo cáo ngắn: đã làm gì; kiểm gì, chưa kiểm gì; chi phí đã dùng/còn lại; các chỗ rủi ro hoặc người dùng nên xem kỹ (mốc giây); hướng sửa nhanh.
4. Nếu có biến thể (hook khác nhau, độ dài khác): đặt tên rõ và nói khác ở đâu.
5. Gợi ý nhạc/hậu kỳ nếu video không kèm nhạc (thể loại, BPM, bố cục theo giây) để người dùng tự chọn.
6. Nhắc nhãn nội dung do AI tạo và chính sách nền tảng.

## 3. Cổng 4: nhận xét và sửa
- Mời người dùng nhận xét **theo mốc giây** ("giây 12–15 …"), hoặc theo từng nhóm: lời, hình, nhạc, chữ, nhịp.
- **Sửa theo thứ tự chi phí**: (1) hậu kỳ 0 chi phí (cắt, nhịp, màu, chữ, âm thanh, SFX) → (2) thay một clip → (3) làm lại ảnh/clip nhiều cảnh. Báo chi phí trước khi làm lại bằng công cụ AI.
- Hiểu đúng lời phàn nàn: "chậm/bị ngắt" thường là nhịp và khoảng lặng; "hơi xỉn" khác "ngả vàng"; "chuyển cảnh chớp nhoáng" thường là mảnh shot; "khó hiểu" là kịch bản. Sửa đúng nguyên nhân gốc, đừng chỉ sửa triệu chứng.
- Đổi nhịp thì soạn lại nhạc/SFX khớp mốc mới.
- Mỗi lần sửa lưu phiên bản mới, giữ bản cũ.

## 4. Lỗi phổ biến cần soi riêng
- Đồ vật biến mất/dịch chuyển ở cuối clip; mặt trôi ở toàn thân xa.
- Màu nhảy giữa hai clip nối bằng khung cuối→khung đầu.
- Tiếng thừa hoặc cụt ở chỗ nối clip.
- Phụ đề sai chính tả, sai số liệu; chữ đè vùng bị giao diện che.
- Lời nói không khớp thông tin sản phẩm.

## 5. Sau khi giao
1. Cập nhật `tien-do.md` (trạng thái: đã giao v1, chờ nhận xét).
2. **Tổng kết hiệu suất** (làm mỗi video, không cần người dùng nhắc; người dùng bảo "xem lại lần làm này" thì làm ngay): từ mốc giờ và chi phí trong `tien-do.md`, nêu **bước nào lâu nhất, bước nào tốn credit nhất, vì sao, và lần sau làm thế nào nhanh/rẻ hơn** (chạy song song, bỏ bản dự phòng, sửa ở khâu dựng thay vì làm lại clip, tái dùng ảnh/công cụ đã có...). Ghi 3–5 dòng vào `bai-hoc.md` và báo người dùng.
2b. Ghi `bai-hoc.md`: lỗi gặp, cách chữa, prompt hiệu quả, chi phí thực so với dự toán. Đây là kinh nghiệm tích lũy; nếu là công thức dạng mới, lưu thành `cong-thuc-<dạng>.md` (xem `references/03-chon-dang-video.md` mục 3).
3. Hỏi người dùng có điều gì muốn **lưu cho lần sau** không (phong cách, nhân vật, bài học): nếu có, ghi vào thư mục tùy chỉnh của họ theo `references/11-tuy-chinh.md` mục 4.
4. Hỏi người dùng có muốn làm tiếp (tập 2, biến thể, khổ khác, nền tảng khác) không.
