# Teaser phim drama ngắn: một clip nhiều cú cắt, nhiều giọng

Mục lục: 1 Là gì · 2 Nhận biết · 3 Cấu trúc, nhịp · 4 Chia clip · 5 Khả năng cần có · 6 Kịch bản · 7 Prompt · 8 Rủi ro · 9 Hậu kỳ · 10 Dự toán

## 1. Dạng này là gì, khi nào dùng
Teaser phim drama đời thường (thừa kế, ngoại tình, mẹ chồng–nàng dâu, hào môn…) dài 10 s, hoặc 20 s ghép từ hai clip. Trong MỘT clip có 4–5 cú cắt, 2–3 nhân vật AI nói tiếng Việt khớp môi, câu cuối lật thế cờ, cuối cùng một dòng chữ kêu gọi theo dõi để xem tập sau. Làm thành loạt nhiều tập. Mục tiêu: giữ chân người xem, kéo theo dõi kênh; chưa bán gì.

Dùng khi người dùng muốn phim ngắn giải trí, kênh truyện nhiều tập, hoặc cần một mẫu minh họa "AI làm được phim". Phim dài nhiều phút: xem `formats/phim-quang-cao-dai.md`.

## 2. Nhận biết khi xem video mẫu
- Dọc 9:16, dài đúng ~10 s, 24 fps; một bối cảnh; camera gần như tĩnh.
- 4–5 cú cắt (trung bình 2–2,5 s/cú): 1 cảnh rộng, 2–3 cận mặt luân phiên, 1 cú phản ứng cuối < 1 s. Mặt cao khoảng 25–35% khung ở cú cận.
- 30–37 chữ thoại (3,4–3,8 chữ/s), 2–3 giọng khác nhau, 4 câu, mỗi câu một cú cắt; cắt rơi vào khoảng lặng 0,4–0,9 s.
- Hình kiểu phim truyền hình: xóa phông, ánh sáng mềm, màu trung tính, da mịn.
- Không phụ đề, không nhạc nền liên tục; cuối có chữ "XEM TIẾP" (thường trắng viền đen), có khi kèm tiếng đập trầm.
- Dấu hiệu AI hay thấy: chữ giả trên hồ sơ/biển, ngón tay dính khi chạm đồ, người nền đứng im không chớp.
- Cẩn thận khi nhờ AI khác "xem" mẫu: có thể đếm thừa cú cắt hoặc báo có nhạc nền mà thực tế không có. Đo bằng máy (ffmpeg scene, RMS ở chỗ nghỉ) rồi mới tin.

## 3. Cấu trúc và nhịp
| Giây | Việc | Cỡ cảnh |
|---|---|---|
| 0–2 | Câu khiêu khích/chiếm thế, có hành động với đạo cụ | rộng/trung, thấy bối cảnh và 2 người |
| 2–6 | Qua lại ngắn, kẻ mạnh gạt đi (leo thang) | cận mặt luân phiên |
| 6–9 | **Câu chốt lật thế cờ** (người yếu thế hóa ra nắm bài) hoặc tối hậu thư | trung cận qua vai, có động tác |
| 9–10 | Phản ứng của người bị lật + chữ kêu gọi | cận, đẩy vào rất chậm |
Quy tắc nhịp: một câu = một cú cắt; cắt rơi đúng chỗ ngưng thoại; cú cuối ngắn. Giữ chân bằng xung đột ngay giây 0, không dựng trước. Không câu nào có số, tên riêng, ngày giờ.

## 4. Cách chia cảnh/clip
- 1 tập = 1 clip 10 s; nhiều shot được tạo ngay trong clip bằng prompt "Shot n (a–b s): …", không phải tạo từng shot rồi ghép.
- Tập 20 s = 2 clip nối bằng cắt thẳng. Clip A: 2 nhân vật (ít lỗi nhất); clip B: 3 nhân vật nhưng mỗi shot tối đa 2 người trong khung. Cho cú cắt giữa hai clip rơi đúng một sự kiện trong truyện (chuông cửa, đồ vật rơi) để lệch nhẹ vẫn mượt.
- Raccord: lặp NGUYÊN VĂN đoạn tả phòng và áo từng người trong cả hai prompt.
- Tối đa 3 người nói trong một clip; người thứ ba chỉ nên hiện ở mép vai.
- Phương án dự phòng nếu công cụ không tự cắt shot: tạo từng shot 4–6 s rồi dựng cắt (đắt gấp 2–3 lần, phải khớp giọng và ánh sáng từng clip).

## 5. Khả năng cần có ở công cụ
(Thoại khớp môi bằng ngôn ngữ của bạn là điều kiện loại trừ sớm: nhiều công cụ không hỗ trợ. Kiểm `tools/<công cụ>.md` mục 5 và bằng một clip thử. Không hỗ trợ thì làm clip câm + lồng tiếng: bỏ phần lời nói/narrator khỏi prompt video, xem `references/06-ke-hoach-san-xuat.md` mục 3.)
- [ ] Clip dọc ≥ 10 s
- [ ] Tự cắt nhiều shot theo prompt có mốc thời gian
- [ ] Thoại tiếng Việt khớp môi, nhiều giọng KHÁC nhau gán đúng người nói
- [ ] Nhân vật lưu sẵn (tên + giọng + ảnh) dùng lại giữa các clip và các tập
- [ ] 2–3 nhân vật trong một clip
- [ ] Tạo nhân vật từ ảnh tải lên (ổn định hơn tạo từ mô tả chữ)
- [ ] Ảnh khung đầu không bắt buộc
- [ ] Hoạt hình/nhân hóa (nếu người dùng muốn thú vật đóng thay người)

## 6. Khung kịch bản
- 4 câu, 30–36 chữ cho 10 s. Mỗi câu 8–12 chữ: câu mở quá ngắn hay bị nuốt mất. Câu 1 khiêu khích; câu 2 đáp ngắn; câu 3 kẻ mạnh gạt đi; câu 4 lật (hoặc ra tối hậu thư); 1 s cuối im lặng.
- Lật bằng thông tin người xem chưa biết nhưng nghe là hiểu ngay. Kịch bản **theo đặc thù nhân vật** hài và dễ nhớ hơn bê nguyên chuyện người sang nhân vật khác (ví dụ mèo diễn drama thì chuyện "triệt sản", "sợi lông trắng" có sức hơn chuyện đứng tên tài sản của người).
- Ví dụ (viết mới, trung tính): "Anh cả: Bố mất rồi, căn nhà này từ nay thuộc về anh. / Em gái: Anh nên đọc lại giấy tờ trước khi nói thế. / Anh cả: Giấy tờ nào cũng không đổi được chuyện anh là con trưởng. / Em gái: Người đứng tên căn nhà này từ năm ngoái là em, anh ạ."
- Loạt nhiều tập: giữ nhân vật, đổi xung đột; cuối mỗi tập có "móc" cho tập sau.
- Hỏi người dùng: đề tài và nhân vật · giọng vùng miền · chữ cuối chính xác (ví dụ "BẤM THEO DÕI ĐỂ XEM TIẾP") và tem số tập · có dùng người thật hay nhân vật tự tạo · chuẩn hình (phim truyền hình xóa phông hay ảnh điện thoại thật).

## 7. Khung prompt
**Nhân vật** (tạo trước ở công cụ, mỗi người: tên, giọng khác nhau rõ về giới/độ cao, chân dung có trang phục dùng trong phim). Trong prompt gọi đúng TÊN đã đặt.

**Prompt clip:**
```
Vertical 9:16 Vietnamese TV drama scene, 10 seconds, photorealistic, soft warm indoor light, shallow depth of
field, static camera, 24 fps. Only the actors' natural voices and faint room tone: no music, no subtitles,
no captions, no text on screen, no logo.
Setting: <MỘT bối cảnh: đồ nội thất, đèn, cửa>.
Characters: <Tên A: tuổi, tóc, áo + 1–2 đặc điểm nhận dạng>; <Tên B: ...>. Each keeps the SAME outfit in
every shot.
Shot 1 (0–2.5 s): medium-wide shot. <A> <hành động với đạo cụ>. <A> says in a sharp Vietnamese voice: "<câu 1>"
Shot 2 (2.5–4.5 s): close-up of <B>, <biểu cảm>. <B> says softly: "<câu 2>"
Shot 3 (4.5–6.6 s): close-up of <A>, <A> says harshly: "<câu 3>"
Shot 4 (6.6–9 s): medium close-up of <B> over <A>'s shoulder, <động tác đơn giản>. <B> says calmly: "<câu chốt>"
Shot 5 (9–10 s): close-up of <A>, anger turns into shock, eyes widening, silence.
```
- Vì sao có từng khối: "SAME outfit in every shot" chống đổi áo giữa shot; lặp đặc điểm nhận dạng của nhân vật chính chống mất mặt (quên một lần là mất mái tóc, nốt ruồi); shot 3 người chỉ rõ "2 người trong khung, người thứ ba chỉ là mép vai/tóc".
- Nhắc màu áo từng người ("never black, never green") khi hai người dễ lẫn.
- Thú vật đóng thay người: ghi "REAL animals, fully furry bodies, no human faces/skin/hands, clothes tailored for them". Tả áo kiểu người quá mạnh ("suit jacket over a shirt") sẽ đổi thành người thật.
- Vùng miền của giọng: xem `tools/flow.md` mục 5. Kỹ thuật nhân vật: `tools/flow.md` mục 6; nguyên tắc chung: `references/04-nhan-vat-tai-san.md`.

## 8. Rủi ro đã gặp và cách tránh
| Vấn đề | Nguyên nhân | Cách chữa |
|---|---|---|
| Người thứ ba đổi áo/nhầm màu | Nhiều người, prompt không cố định áo | Ghi áo từng người + "SAME outfit"; shot chỉ 2 người |
| Câu thoại ngắn đầu bị nuốt | Câu quá ngắn | Mỗi câu ≥ 8 chữ |
| Nhân vật chính mất nhận dạng (mất mái, nốt ruồi) | Prompt lần sau quên đặc điểm | Lặp đặc điểm trong MỌI prompt; so với ảnh tham chiếu bằng máy |
| Mặt trẻ/mềm hơn ảnh gốc | Chân dung nhân vật là ảnh toàn thân hoặc phong cách khác | Tạo nhân vật từ ảnh mặt cận, trang phục đúng phim; chấp nhận "đủ giống" và nói rõ |
| Bàn tay trượt, vật nhỏ biến dạng (phong bì gấp kín) | Vật nhỏ khó | Chọn đạo cụ đơn giản (tờ giấy mở sẵn); tránh cận cảnh chữ trên đạo cụ |
| Tiếng đập trầm hoặc tiếng lạ cuối clip | Công cụ tự thêm khi shot cuối "đứng hình, im lặng" | Nghe/đo clip gốc trước khi thêm hiệu ứng của mình |
| Lấy nhầm clip cũ về | Lượt gửi vừa bị chặn nên "clip mới nhất" là clip cũ | So khung hình với clip trước; đối chiếu thoại whisper |
| Bị báo hoạt động bất thường | Gửi liên tiếp nhiều lượt | Dừng, nghỉ ≥ 20 phút, giãn lượt; đổi tài khoản do người dùng tự đăng nhập (xem `tools/flow.md` mục 7, 11) |
| Cú xoay người nhanh, tóc biến dạng | Chuyển động toàn thân mạnh | Giữ nhân vật ngồi/đứng tại chỗ; tránh xoay nhanh |

## 9. Hậu kỳ
- Gần như không dựng: ghép 2 clip bằng cắt thẳng (nếu 20 s), chữ cuối, tem số tập, tiếng đập (nếu cần), chuẩn âm −16 LUFS.
- Chữ cuối: sans đậm in hoa, trắng viền/bóng đen, giữa-dưới, hiện ~0,9–1,2 s cuối, cỡ ~9–11% chiều rộng khung; vẽ bằng `remotion-kit/` hoặc ffmpeg, đừng nhờ công cụ video vẽ chữ.
- Tem tròn số tập đặt ở góc có dấu hiệu của công cụ để che luôn (xem `tools/flow.md` mục 4).
- Tiếng đập: chỉ thêm khi clip gốc CHƯA có (sine 45–60 Hz + đuôi vang 0,7–1 s, đỉnh khoảng −8 dB, đúng lúc chữ hiện). Loa điện thoại không có dưới ~150 Hz nên thêm lớp 55–165 Hz.
- Không nhạc nền theo mẫu; nếu người dùng muốn nhạc thì để nhỏ hơn thoại ≥ 12 dB.
- Kiểm: đếm cú cắt (`scripts/cat_shot.py`), chép lời và căn với kịch bản (`scripts/moc_tu.py --loi-kich-ban`, đủ 4 câu đúng chữ), tờ khung hình (`scripts/to_khung.py`), so mặt nhân vật chính với tham chiếu, nhờ mô hình nghe kiểm "giọng khác nhau và đúng người nói", chữ không che mặt. Ghi rõ cái gì chưa kiểm.
- Xem `references/09-dung-hau-ky.md`, `scripts/`.

## 10. Dự toán thô
- Nhân vật: 2–3 ảnh nhân vật (nên miễn phí hoặc rẻ), lần đầu ~20 phút; dùng lại cho cả loạt.
- 1 tập 10 s = 1 clip, dự phòng +100% (thực tế hay làm 2–3 lần: lỗi áo, lỗi mặt, rồi đạt); 20 s = 2 clip, thường đạt ngay nếu prompt đã mẫu.
- Loạt 6 tập ≈ 6 clip + 20–30% dự phòng. Mỗi clip 3–5 phút tạo + 10 phút kiểm. Gửi giãn cách để tránh bị chặn.
- Quy ra đơn vị tính phí: `tools/flow.md` mục 9.
