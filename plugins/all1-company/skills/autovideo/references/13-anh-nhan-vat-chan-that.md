# Tạo ảnh nhân vật trông như ảnh thật (quy trình, luật viết prompt, bảng lỗi)

Dùng ở **bước 4** (ảnh neo, ảnh tham chiếu) và **bước 7** (ảnh khung đầu của từng clip, ảnh bài đăng) bất cứ khi nào người dùng muốn nhân vật trông như người thật chụp bằng điện thoại. Đây là nước ảnh **mặc định** của skill (`phong-cach/chan-that-dien-thoai.md`); chỉ chuyển kiểu khác khi người dùng nói rõ.
Công thức rút từ nhiều lô ảnh làm thật bằng Nano Banana (Flow, Gemini). Công cụ ảnh khác: thử **một ảnh** trước rồi mới nhân bản (xem `tools/cong-cu-anh.md`).

Mục lục: 1 Việc cần làm trước · 2 Quy trình 7 bước · 3 Ba luật viết prompt · 4 Kiểm một ảnh · 5 Bảng lỗi · 6 Nối sang clip · 7 Giới hạn và an toàn

## 1. Việc cần làm trước: chốt biến số (hỏi một lần, kèm đề xuất mặc định)
| Biến số | Hỏi | Mặc định đề xuất |
|---|---|---|
| Ảnh tham chiếu mặt | Có 3–4 ảnh rõ mặt (chính diện, nghiêng) chưa? Nhân vật thật hay tạo mới? | Chưa có thì tạo ảnh neo từ mô tả (bước 2 dưới đây) |
| Khung hình | Từ đâu tới đâu? | Ngực trở lên hoặc thắt lưng trở lên, mặt ≥ 1/4 chiều cao khung |
| Mức che phủ trang phục | Đồ gì, mức nào? | Đồ đời thường mặc ra đường, kín đáo |
| Ai chụp | Selfie tay, gương, người khác chụp, đặt máy? | Người khác chụp (tay không vươn về camera, ít lỗi hơn) |
| Nước ảnh | Ban ngày, flash đêm, đèn vàng đêm? | Ban ngày; công thức ở `phong-cach/chan-that-dien-thoai.md` mục 3 |
| Hoạt động | Đang làm gì? (động từ, giữa động tác) | Một việc đời thường, không "đứng tạo dáng" |
| Bối cảnh | Ở đâu, ngày nào, có ≥ 4 vật có màu cụ thể nào? | Chỗ quen thuộc hơi bừa |
| Dấu nhận dạng | Nốt ruồi, xăm, sẹo, kính, phụ kiện cố định? | Không có thì bỏ khối 8–9 |
Người dùng có gu riêng (kiểu tóc, dáng người, dấu cố định) thì đọc `~/.autovideo/` (xem `references/11-tuy-chinh.md`) và dùng thay mặc định.

## 2. Quy trình 7 bước
1. **Chốt biến số** (mục 1). Nhân vật là **người lớn**, trang phục đầy đủ. Mặt của người thật chỉ dùng khi chính chủ đồng ý (`references/luat-chung.md`).
2. **Có tham chiếu mặt chưa?**
   - Có: đính 3–4 ảnh khi tạo; viết **một câu** nhận dạng (tuổi, sắc tộc/quốc tịch như người dùng nói, màu tóc, nét mặt đặc trưng). Câu dài hơn thì ảnh tham chiếu bị lấn át.
   - Chưa: tạo **ảnh neo** từ mô tả (tắt kiểm face-lock bằng `--khong-tham-chieu` khi rà), tạo 4 ứng viên, chọn ảnh đúng nhất, rồi dùng ảnh đó làm tham chiếu cho mọi ảnh sau. Lưu vào `assets/` và mô tả vào `nhan-vat.md`.
3. **Soạn prompt từ khung** `phong-cach/khung-prompt-anh-chan-that.md`: sao khung, điền `⟨…⟩`, xóa khối không dùng, dán **nguyên văn** một công thức `PHOTO_LOOK`, ghép negative từ `phong-cach/negative-anh-chan-that.md`. Dùng bản rút gọn nếu công cụ có giới hạn độ dài (Flow ≤ ~3.700 ký tự).
4. **Rà bằng máy**: `python "<thư mục skill>/scripts/kiem_prompt_anh.py" prompts/C01.txt --toi-da 3700`. Sửa mọi dòng LỖI và CẢNH BÁO, cân nhắc GỢI Ý. Script chỉ rà prompt (từ cấm, khối thiếu, độ dài), không biết ảnh ra sao.
5. **Tạo thử một ảnh** (Cổng 3 của quy trình). Ảnh rẻ thì tạo 4 ứng viên cùng prompt, chọn ảnh tốt nhất; ảnh tốn credit thì tạo một ảnh. Báo người dùng công cụ, model, số credit.
6. **Soi ảnh** theo mục 4. Sai thì tra bảng lỗi (mục 5), **viết lại prompt ĐẦY ĐỦ thành bản `-v2`, `-v3`**, không đưa patch lẻ vào cuối (patch lẻ làm khối mặt trôi xuống giữa prompt, công cụ nghe kém đi).
7. **Chốt ảnh đạt** vào `assets/`, ghi prompt đạt vào `bai-hoc.md` (để lần sau dùng lại nguyên văn). Chỉ khi ảnh đạt mới làm clip (`references/04-nhan-vat-tai-san.md` mục 3).

## 3. Ba luật viết prompt (rút từ nhiều lần ảnh hỏng)
1. **Negative là lớp yếu.** Thứ gì quan trọng thì viết thành **câu khẳng định** buộc công cụ vẽ ra điều ngược lại ("the background is as sharp as her face" thay vì chỉ cấm `blur`).
2. **Tả kỹ thuật phải kèm HỆ QUẢ NHÌN THẤY ĐƯỢC.** "Flash đánh thẳng" suông thì bị bỏ qua; "bóng đen gắt in trên tường phía sau, trán cháy trắng" thì ăn. "Hậu cảnh nét" suông thì bị bỏ; "balô đỏ, chậu cây và túi hồng rõ như mặt" thì ăn. Câu chứng minh kết thúc bằng "if … the image is WRONG".
3. **Chỗ tả NGƯỜI thì công cụ nghe, chỗ tả MÁY ẢNH thì nó bỏ.** Da, mồ hôi, tóc bết, nét mặt nằm trong khối nhân vật; đừng đẩy sang khối máy ảnh. Khối nhân vật còn `glass skin` là công cụ tự dựng ánh sáng đẹp.

Thêm mấy luật nhỏ:
- Tả **cơ mặt**, không tả tính từ ("má nhô lên, đuôi mắt nhăn", không "vui vẻ").
- Đặt **mặt ở đầu và nhắc lại ở dòng cuối**; khung càng rộng mặt càng nhỏ càng trôi.
- Không tả cỡ người; tả **trạng thái vải** (căng, nhăn, bung).
- Không tả điện thoại hay chân máy như vật trong khung; không ghi "camera app".
- Có xăm/nốt ruồi/sẹo: neo bằng **giải phẫu** + bảo công cụ **chép từ ảnh tham chiếu**; dấu có vùng ngoài khung thì bỏ khỏi prompt.
- Bối cảnh: **≥ 4 vật có màu cụ thể**, hơi bừa, **không có chữ** (biển, giấy, lịch, đồng hồ số, logo, số).

## 4. Kiểm một ảnh (xem ở 100%, cạnh ảnh tham chiếu)
- [ ] Mặt đúng tham chiếu (xương, mắt, mũi, môi, tóc); `scripts/kiem_nhan_dang.py` xếp ảnh cạnh nhau cho người nhìn
- [ ] Mắt mở, thần thái đúng ý, đầu hướng về camera
- [ ] Da cổ, vai, tay **có lỗ chân lông như da mặt**, không bóng mịn hơn
- [ ] Tay đủ năm ngón, tay selfie không dài mềm, vai không chảy
- [ ] Dấu nhận dạng đúng chỗ, đúng thứ tự, không nhảy sang chỗ khác
- [ ] Hậu cảnh nét, không xóa phông, có ≥ 4 vật màu, không chữ lạ, không giao diện app camera
- [ ] Màu hơi bẩn, tương phản thấp, không ngả vàng sạch sẽ; đo `scripts/do_mau.py` nếu nghi (R/B ≤ ~1,04 là sạch)
- [ ] Mặt dẹt, không khối như ảnh studio; không viền sáng quanh tóc
- [ ] Một người duy nhất, đủ trang phục, đúng mức che phủ đã chốt
- [ ] Nhìn vào **không "đẹp hơn thật"**. Nếu đẹp hơn thật thì giảm bớt

## 5. Bảng lỗi: triệu chứng, nguyên nhân, câu sửa
Tra bảng, lấy câu sửa, **viết lại prompt đầy đủ**. Bảng lỗi về nước ảnh còn có ở `phong-cach/chan-that-dien-thoai.md` mục 6.

### Mặt và nhận dạng
| Triệu chứng | Nguyên nhân | Câu sửa |
|---|---|---|
| Ra mặt người khác | Khung quá rộng, mặt < 15% khung | Kéo về ngực trở lên, thêm `She FILLS THE ENTIRE FRAME, head near the top edge`; đính thêm ảnh tham chiếu |
| Ra mặt khác sắc tộc | Thiếu neo sắc tộc, hoặc tả mặt bằng chữ quá dài | Nêu sắc tộc/quốc tịch như người dùng nói + màu tóc + đặc điểm mắt; cắt mô tả mặt còn một câu; negative `changed ethnicity` |
| Mặt trôi dù đã đính ảnh | Xoay đầu ngang | Mặt phải hướng camera. Không nhìn camera thì **liếc mắt**: `her eyes glance off to the side while her head stays turned toward the camera` |
| Mất mái tóc, mất nhận dạng | Prompt ghi vuốt tóc ra sau | Búi hoặc buộc được, nhưng giữ đặc điểm nhận dạng (`her fringe stays DOWN over her forehead`) |
| Mặt hờn dỗi, mắt lim dim | Chỉ ghi "mệt nhưng mắt sáng" | Tả cơ mặt: `cheeks pushed up by the smile, the outer corners of her eyes crinkle`, `EYES WIDE OPEN`; negative `pouting, heavy-lidded` |
| Nhắm tịt mắt | | `HER EYES MUST BE OPEN with the irises clearly visible` + negative `closed eyes, squinting` |
| Mặt trôi dần, trẻ hóa | Đổi tóc mạnh (búi cao, vuốt sạch mái) kèm "no makeup" | Giữ tóc gần tham chiếu; ghi `light minimal makeup` |

### Dấu nhận dạng
| Triệu chứng | Nguyên nhân | Câu sửa |
|---|---|---|
| Xăm hoặc nốt ruồi leo lên xương, vai | Neo bằng tên vùng chung chung | Neo bằng giải phẫu (mô mềm, bầu, má), khối `8_MARKS_ANATOMY_RULE`; thấy lệch thì đặt **thấp hơn** |
| Nốt ruồi mất, dính vào đầu dòng chữ xăm | Tả bằng chữ, dấu quá nhỏ | `COPY it from the attached reference`, `EASY TO OVERLOOK ... do not omit it`, `NOTHING is drawn at the start of the line` |
| Hai dấu sai thứ tự | Không neo thứ tự | `order_rule`: liệt kê từ TRÊN xuống DƯỚI + khoảng trống da giữa hai dấu + negative `reversed order of marks` |
| Xăm nhảy sang tay, cổ | Nhắc xăm khi vùng đó ngoài khung | **Xóa hẳn** khỏi prompt; đẩy sang negative |
| Xăm đổi chỗ lên cổ | Áo kín vùng đặt dấu mà vẫn bắt dấu phải hiện | Áo che vùng đó thì **bỏ dấu khỏi prompt** |

### Thân và trang phục
| Triệu chứng | Nguyên nhân | Câu sửa |
|---|---|---|
| Dáng không như ý | Tả cỡ người thay vì tả áo | Tả **trạng thái vải** (căng, nhăn, bung); trang phục hở đúng chỗ cần chứng minh dáng |
| Lộ nhiều hơn mức đã chốt | Thiếu `coverage`; hoặc dùng từ giảm nhẹ cạnh từ chính | Câu khẳng định về **vải**: `the fabric sits flat against the skin and stays in place`; bỏ từ tả bộ phận; negative nhóm TRANG PHỤC |
| Tay selfie dài mềm, vai chảy | Tay vươn về camera bị bóp phối cảnh | Khối `4_ARM_AND_HAND_RULE`; đổi sang người khác chụp |
| Da thân mịn bóng hơn da mặt (lộ AI nặng nhất) | Công cụ chỉ nghe lệnh tả da ở khối mặt | Khối `5_REAL_SKIN_TEXTURE_EVERYWHERE` + negative `glossy skin on body, body highlighter` |
| Thừa hoặc thiếu ngón | Tay làm chủ thể | `exactly five fingers`; giảm thao tác tay nhỏ; chọn ứng viên khác |

### Nước ảnh và kỹ thuật
| Triệu chứng | Nguyên nhân | Câu sửa |
|---|---|---|
| Đẹp như quảng cáo, lộ AI | Lọt từ cấm | Chạy `scripts/kiem_prompt_anh.py`, bỏ các từ nó chỉ |
| Hậu cảnh bị xóa phông | Negative `background blur` là lớp yếu | `background_sharpness_PROVE_IT`: kể tên 3 vật hậu cảnh, "as sharp as the face" |
| Flash không nổ | Ghi "flash" suông | `flash_PROVE_IT` (bóng đen gắt trên tường, trán và ngực cháy trắng) |
| Ảnh một tông | Bối cảnh không có vật màu | Kể tên cụ thể ≥ 4 vật có màu |
| Mặt có khối như ảnh studio | Thiếu `flatness_rule` | Dán `flatness_rule` + `dirty_color_rule` + `uneven_shine` + `no_vignette` |
| Ảnh vỡ, bẩn | Thêm `film grain`/`noise` cho "giống thật" | Bỏ hẳn. Ảnh phone thật rất sạch: `CLEAN and sharp phone image` |
| Hiện giao diện app camera | Prompt ghi "camera app" | Ghi `an ordinary photograph taken with an iPhone`, không có chữ "app"; constraint `NOT a screenshot` |
| Nắng đổ lên tường không lên người | Mô tả suông | Cho nhân vật tự kéo rèm (`SUN_RULE`) |
| Chữ trong ảnh sai chính tả | Có biển, giấy, lịch trong khung | Bỏ hẳn vật có chữ; `no_writing_rule` |
| Màu ngả vàng, "filter Hàn" | Cảnh trắng toàn tập (áo trắng, ga trắng, cửa sổ sáng) | Tránh cảnh trắng-sáng; đồ vật màu bình thường; đóng bớt rèm |

### Bố cục
| Triệu chứng | Nguyên nhân | Câu sửa |
|---|---|---|
| Selfie gương ra hai người | Công cụ dựng cả người thật lẫn ảnh gương | `MIRROR_RULE` + negative `duplicate person, view from behind` |
| Ra ảnh vuông hoặc ngang | Thiếu khối tỉ lệ | Khối `0_OUTPUT_FORMAT` + dòng `12_CONSTRAINTS` + negative nhóm TỈ LỆ |
| Cảnh trông như ảnh quảng cáo nội thất | Bối cảnh quá gọn đẹp | Bối cảnh **hơi bừa thật** + negative nhóm BỐI CẢNH QUÁ SANG |

## 6. Nối sang clip
- Mỗi clip dùng **ảnh khung đầu tạo mới** từ ảnh tham chiếu + câu nhận dạng, không nối khung cuối clip trước (`references/04-nhan-vat-tai-san.md` mục 3.5).
- Cảnh đông người: sửa từ ảnh đã đạt (đính ảnh đạt đầu tiên + ảnh tham chiếu mặt).
- Prompt clip dùng **khối video** ở `phong-cach/chan-that-dien-thoai.md` mục 4, không mô tả giọng (`references/07-viet-prompt.md` mục 5).
- Màu ảnh khung đầu quyết định màu clip: ảnh ngả vàng thì clip ngả vàng. Soi màu ảnh trước khi làm clip.

## 7. Giới hạn và an toàn
- **Chưa kiểm hết**: công thức rút từ Nano Banana; Midjourney, Seedream, Kling Image, ảnh trong Higgsfield… có thể cần chỉnh. Tạo một ảnh thử và ghi vào `phong-cach/chan-that-dien-thoai.md` mục 8 hoặc bản riêng ở `~/.autovideo/`.
- Ảnh tạo ra **không phải ảnh của người thật**; đừng dùng làm "khách hàng thật", "lời chứng thật", "ảnh hiện trường"; gắn nhãn nội dung do AI tạo khi nền tảng yêu cầu.
- Không tạo ảnh chân thật của **người cụ thể, người nổi tiếng, hoặc trẻ em**; công cụ cũng hay chặn. Nhân vật luôn người lớn. Bị chặn: đổi nội dung, đừng tìm cách lách (`references/luat-chung.md`).
- Mặt người dùng đưa vào công cụ ảnh là dữ liệu cá nhân: chỉ dùng khi chính chủ đồng ý.
