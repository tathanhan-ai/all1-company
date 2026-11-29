# Phim ngắn dựng theo nhịp cắt và nhạc của một video mẫu

Mục lục: 1 Là gì · 2 Nhận biết · 3 Cấu trúc và nhịp · 4 Chia clip · 5 Khả năng công cụ · 6 Kịch bản · 7 Prompt · 8 Rủi ro · 9 Hậu kỳ · 10 Dự toán
Trạng thái: đã làm thật với một công cụ video; một công cụ khác từ chối cảnh nhạy cảm nên không dùng được. Công cụ còn lại chưa kiểm.

## 1. Dạng này là gì, khi nào dùng
Phim ngắn 20–30 giây, kể chuyện bằng **hình và nhạc** (ít hoặc không lời), dựng **đúng các mốc cắt của một mẫu** để cảm xúc rơi đúng nhạc. Ví dụ: cảnh nhân vật biến đổi (xác sống kiểu phim, không ghê rợn chi tiết) giữa hai người thân. Dùng với `formats/bam-mau-video-co-san.md` khi mẫu là phim ngắn/quảng cáo kể chuyện.

## 2. Nhận biết khi xem video mẫu
Mốc cắt đều và nhanh (3–5 giây một đoạn); một **khoảng lặng** kịch tính rồi một **cú đập** cắt sang hồi tưởng; màu từng hồi khác nhau (hiện tại tối nâu ấm, hồi tưởng cam đào, kết chạng vạng tím hồng); đôi khi khung phim 16:9 đặt giữa nền đen dọc kèm end card quảng cáo.

## 3. Cấu trúc và nhịp
- Chỉ làm phần phim, **bỏ end card/logo giới thiệu** của mẫu trừ khi người dùng muốn.
- Lập shot list từ mốc cắt đo được của mẫu (`scripts/cat_shot.py`), ví dụ 13 mốc trong 22 giây; ghi rõ khoảng lặng (nhân vật hạ vũ khí/dang tay), cú đập, điểm nhạc fade.
- Khổ giống mẫu (nếu mẫu là 16:9 trong khung dọc thì giữ viền đen).

## 4. Cách chia clip
- **Mỗi shot một clip** (thường 4 giây), cắt đúng số giây: nhiều công cụ không tự cắt shot nên đừng nhồi 4 shot vào một clip dài.
- Bắt đầu bằng **ít ảnh**: dùng vài ảnh có sẵn tạo nhiều clip bằng prompt chuyển động khác nhau (cận mặt bằng "camera đẩy sát vào mặt", không cắt-phóng ảnh rộng vì mặt chỉ vài trăm điểm ảnh). Thêm ảnh dần ở chỗ hỏng.
- Shot ngắn khó làm thì dùng **ảnh tĩnh + zoom/rung** ở bước dựng (phương án B).
- Thử trước shot dễ hỏng (chạy qua nước, trời đổi màu).

## 5. Khả năng cần có ở công cụ
Bắt buộc: ảnh → video 4 s · tham chiếu nhân vật.
Nên có: thoại không cần (phim ít lời).
Cảnh dễ bị chặn: nhân vật trẻ em làm chủ thể, vũ khí chĩa vào người, bạo lực. Có công cụ chặn từ ngay lúc gửi, có công cụ từ chối ở bước sinh. Thiết kế **đường dự phòng** từ đầu (ảnh tĩnh, đổi cảnh, hoặc đổi công cụ do người dùng chạy).

## 6. Khung kịch bản
Thường không lời; kể bằng hình. Hỏi người dùng: giữ nhạc của mẫu hay nhạc khác. **Nhạc thương mại của mẫu có thể bị gắn bản quyền khi chạy quảng cáo**: nêu rủi ro, đề xuất nhạc khác hoặc tự soạn khớp mốc (`scripts/soan_nhac.py`). Nếu người dùng vẫn muốn dùng nhạc của mẫu, dựng theo mốc nhạc.

## 7. Khung prompt
- Mô tả màu bằng **số đo của mẫu** (đo bằng `scripts/do_mau.py`): tỉ lệ điểm ảnh tối, màu chủ đạo từng hồi. Chỉnh tông bằng từ cụ thể (ví dụ "hồng cá hồi" thay "cam") khi ảnh ngả hơn mẫu.
- Nhân vật "người châu Á trông như thật"; nhân vật biến đổi: da nhợt, mắt đục, **không** máu me chi tiết.
- Prompt chuyển động từng shot: một câu, một động tác chính ("đẩy cận mặt", "chạy qua sóng", "ngồi tựa nhau, trời chuyển tím").
- Bị chặn thì **viết nhẹ lại** (bỏ "tay chạm tóc", "đẩy cận mặt bé"); cất bản gốc để so; **không dò bộ lọc** từng clip.

## 8. Rủi ro đã gặp và cách tránh
- Công cụ A từ chối cảnh có trẻ em (không ra video); công cụ B chặn cảnh người lớn chĩa vũ khí: đổi hướng hoặc dùng phương án B.
- Ảnh khung đầu chọn bằng đường dẫn tệp trong hộp chọn có thể **nhầm hàng**: kiểm tương quan ô khung đầu với ảnh dự định trước khi gửi (chốt chặn, không tốn chi phí).
- Ảnh biển ngả cam hơn mẫu (R/B 1,87–1,90 so với 1,60): cân ở dựng và trong prompt.
- Nhân vật trẻ em nhìn già hơn tuổi: nêu tuổi và tỉ lệ cơ thể trong prompt.
- Hộp "quyền sử dụng hình ảnh" của công cụ: **người dùng** quyết định bấm đồng ý.

## 9. Hậu kỳ
Dựng theo mốc cắt của mẫu; đo màu từng hồi của mẫu và của clip rồi cân (`scripts/do_mau.py`); nhạc fade đúng chỗ; SFX kiểu phim tự tổng hợp (drone, tim đập, hít thở, boom) hơn là âm "ting/sparkle" rẻ, và hỏi người dùng có nhạc nền hay chỉ SFX. Bỏ end card của mẫu, gắn nhãn AI theo nền tảng.

## 10. Dự toán thô
8–12 clip × 4 s; cộng 20%; thử 2–3 clip trước. Nếu cảnh bị chặn thì tính thêm đường dự phòng (ảnh tĩnh, 0 chi phí công cụ video).
