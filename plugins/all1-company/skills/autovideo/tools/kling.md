# Kling (Kuaishou)
Tra cứu lần cuối: 15/10/2026 · Mức tin cậy: chỉ từ tài liệu chính thức (hướng dẫn trên kling.ai và tài liệu API) cộng nguồn thứ cấp; chưa chạy thực tế.

Mục lục: 1 Là gì · 2 Điều khiển · 3 Đầu vào · 4 Đầu ra · 5 Âm thanh · 6 Nhất quán · 7 Nội dung · 8 Prompt · 9 Chi phí · 10 Khung kiểm · 11 Lỗi · 12 Nguồn

## 1. Là gì, làm được gì
Công cụ video (và ảnh) AI của Kuaishou. Tài liệu API ghi nhận các model sau (cập nhật gần nhất tháng 9/2026):

| Model | Điểm khác | Độ dài | Độ phân giải |
|---|---|---|---|
| 3.0 Turbo (ra tháng 6/2026) | Nhanh, rẻ hơn; có âm thanh gốc và nhiều shot; không khung cuối, không element | 3–15 s | 720p, 1080p |
| 3.0 | Thêm khung đầu + cuối, element ảnh, Motion Control | 3–15 s | 720p, 1080p, 4K |
| 3.0 Omni | Thêm video tham chiếu, element video; mạnh nhất về tham chiếu | 3–15 s | 720p, 1080p, 4K |
| O1 | Tham chiếu đa ảnh/video, không có âm thanh, không nhiều shot | 3–10 s | 720p, 1080p |
| 2.6, 2.5 Turbo | Đời cũ: 2.6 có âm thanh; 2.5 Turbo không | 5/10 s | 720p, 1080p |

Đã công bố nhưng chưa dùng để lập kế hoạch: **Kling 4.0** (nguồn thứ cấp thuật lại thông báo của Kling cuối tháng 9/2026). Bản Flash đang truy cập sớm cho nhóm hạn chế, bản đầy đủ hẹn "trong tháng 10", chưa thấy giá và API. Khi người dùng nói có 4.0, chạy khung kiểm ở mục 10 để biết thật.

Mạnh: nhiều shot trong một clip, âm thanh gốc nhiều ngôn ngữ, element (nhân vật/đồ vật + giọng), chuyển chuyển động từ video mẫu. Kém: vật lý phức tạp (bóng nảy, ném cao), đếm chính xác số lượng ("đúng 10 con"), thoại tiếng Việt (xem mục 5).

## 2. Cách điều khiển
- **Web/ứng dụng kling.ai**: người dùng tự đăng nhập, agent điều khiển bằng trình duyệt. Quay video làm element chỉ có trên ứng dụng điện thoại.
- **API chính thức** (kling.ai/document-api): địa chỉ gốc `https://api-singapore.klingai.com` cho máy chủ ngoài Trung Quốc. Xác thực bằng API Key gửi dạng `Authorization: Bearer <khóa>`; kiểu cũ dùng Access Key + Secret Key ký JWT (HS256, hiệu lực ~30 phút). Tạo tác vụ rồi hỏi kết quả theo `task_id`, có webhook. Khóa do người dùng tự đặt vào biến môi trường; agent không nhập hay in khóa ra chat.
- **Giới hạn tốc độ**: không giới hạn QPS, chỉ giới hạn số tác vụ chạy cùng lúc theo gói tài nguyên; vượt thì lỗi 1303 → chờ rồi thử lại, giãn dần.
- **Nền tảng đối tác** (fal, Freepik/Magnific, Higgsfield, Atlas Cloud...): cùng model nhưng tên tham số và giá khác; đọc tài liệu của nền tảng đó, đừng dùng lại tham số của API gốc. Xem `tools/higgsfield.md` cho Higgsfield.
- Thuận nhất cho agent: API nếu người dùng đã có khóa (ổn định, đọc được chi phí); nếu không thì trình duyệt.

## 3. Đầu vào hỗ trợ
- **Chữ → video**, **ảnh → video** (khung đầu): có ở mọi model 3.0. Ảnh JPG/PNG, mỗi cạnh ≥ 300 px, tỉ lệ 1:2,5 đến 2,5:1; tối đa 50 MB (API) hoặc 10 MB (giao diện web Omni).
- **Khung cuối**: có ở 3.0, 3.0 Omni, O1; không có ở Turbo. Không có chế độ "chỉ khung cuối". Hai khung nên giống nhau, chuyển trong ≤ 5 s; khác nhiều thì model chuyển bằng một cú cắt thay vì chuyển mượt.
- **Nhiều ảnh/element** (Omni, web): tối đa 7 ảnh+element khi không có video, 4 khi có video. API: ≤ 3 element nếu có khung đầu.
- **Video tham chiếu** (chỉ Omni): 1 video, 3–15 s (API), MP4/MOV ≤ 200 MB. Có hai kiểu: tham chiếu đặc điểm, hoặc làm nền để sửa (kiểu nền không có âm thanh gốc, không nhiều shot).
- **Element**: ảnh chính diện + 1–3 ảnh bổ sung (tổng 2–4), hoặc video một nhân vật 3–8 s; gắn được giọng (clip 5–30 s một người). Tạo element miễn phí; số element lưu được phụ thuộc gói (30 / 50 / 150 / 500).
- **Motion Control** (chuyển chuyển động từ video mẫu sang ảnh nhân vật): video mẫu 3–30 s (hướng theo video) hoặc ≤ 10 s (hướng theo ảnh), một người, một cú liền, không chuyển máy, không che khuất, chuyển động vừa phải; ảnh thân trên hoặc toàn thân, tỉ lệ cơ thể khớp video.
- **Âm thanh vào**: giọng gắn vào element; Lip Sync riêng (giọng đọc tạo sẵn hoặc tải lên); Avatar 2.0 (ảnh + âm thanh → nhân vật nói, tới ~5 phút).

## 4. Đầu ra
- Độ dài 3–15 s, số nguyên (đời cũ: 5 hoặc 10 s). Nhiều shot (theo tài liệu API): tối đa 6 shot, mỗi shot ≥ 1 s, tổng bằng độ dài clip; giao diện web không nêu số shot tối đa.
- Tỉ lệ 16:9, 9:16, 1:1 (ảnh → video theo tỉ lệ ảnh). Số khung hình/giây: chưa tìm thấy con số chính thức.
- Dấu hiệu: API có `watermark_info.enabled` (mặc định tắt). Bản miễn phí trên web có watermark và không được ghi dùng thương mại (nguồn thứ cấp); gói trả phí gỡ watermark. Cách hợp lệ: dùng gói trả phí/API, hoặc cắt/zoom nhẹ, hoặc phủ logo riêng.

## 5. Âm thanh và thoại
- Âm thanh gốc (thoại + tiếng động + không khí) bật/tắt được; không dùng được khi đưa video làm đầu vào.
- Ngôn ngữ thoại chính thức: **Trung, Anh, Nhật, Hàn, Tây Ban Nha**, có phương ngữ/giọng (Quảng Đông, Tứ Xuyên, Anh-Anh, Anh-Ấn...). Thoại ngôn ngữ khác bị dịch sang tiếng Anh. **Tiếng Việt không nằm trong danh sách** → lip-sync tiếng Việt chưa kiểm thực tế và không nên dựa vào.
- Hướng xử lý cho video tiếng Việt: tắt âm thanh gốc, lồng tiếng Việt riêng rồi ghép ở bước dựng; hoặc thử một clip ngắn với thoại tiếng Việt để xem kết quả trước khi lên kế hoạch.
- Nhiều giọng: gán lời cho từng nhân vật (từ 3 nhân vật trở lên được), viết lời trong ngoặc kép, kèm cảm xúc, ví dụ `Người mẹ (nhẹ, ngạc nhiên): "..."`. Giữ mặt người đang nói trong khung để khẩu hình khớp.
- Giọng gắn sẵn vào element thì không mô tả lại giọng trong prompt.
- Tốc độ đọc tối đa (chữ/giây): chưa đo. Với video tiếng Việt, lời đọc do giọng ngoài đảm nhiệm nên tính theo giọng đó (xem `scripts/tao_giong.py`).

## 6. Nhất quán nhân vật / vật thể
- Tạo element từ ảnh nhiều góc hoặc video ngắn, gọi bằng `@tên` trong prompt; mỗi tham chiếu một vai trò rõ ràng, nếu không các tham chiếu tranh nhau.
- Ở 3.0 (không Omni) gắn tối đa 3 element vào khung đầu/cuối; element phải xuất hiện trong khung đó.
- Motion Control 3.0 có "gắn element" để giữ mặt khi xoay đầu/chuyển động dài; chỉ lấy khuôn mặt, không lấy quần áo, kiểu tóc, đạo cụ.
- Tên element không chứa nhau (`@An` và `@AnNhi` sẽ nhầm) và không trùng chữ thường trong prompt.
- Hay trôi: mặt khi đổi góc lớn, chữ/logo nhỏ, số lượng đối tượng. Model có nói giữ được chữ trên ảnh đầu vào (biển hiệu, logo); chưa kiểm thực tế.
- Muốn một chuỗi ảnh nhất quán trước khi làm video: Kling Image 3.0/Omni có chế độ "series" (chuỗi 4–6 khung, tối đa ~10 ảnh/element tham chiếu); xem `tools/cong-cu-anh.md`.

## 7. Giới hạn nội dung và bộ lọc
Hay bị chặn hoặc cờ (theo nguồn thứ cấp, chưa thấy chính sách chính thức chi tiết): người nổi tiếng/chính trị, khỏa thân, bạo lực chân thực, ảnh tham chiếu có nội dung nhạy cảm (lọc cả ảnh tải lên). Chưa có nguồn đáng tin về quy tắc với trẻ em: tránh dựng cảnh nhạy cảm có trẻ em và hỏi người dùng.
Đổi hướng hợp lệ: dùng nhân vật hư cấu mô tả chung; ảnh người thật chỉ khi là chính người dùng hoặc có phép; thể hiện bạo lực/va chạm bằng cách gợi (bóng, phản ứng) thay vì cận cảnh. Bị chặn thì đổi ý tưởng của cảnh, không thử đi thử lại biến thể sát nghĩa. Lỗi 1303 là quá tải số tác vụ, không phải lỗi nội dung.

## 8. Cách viết prompt
- **Chữ → video**: Chủ thể (ngoại hình, trang phục, tư thế) + chuyển động (đơn giản, vừa độ dài clip) + bối cảnh (ngắn). Thêm ngôn ngữ máy quay, ánh sáng, không khí nếu cần. Câu đơn giản, ít lớp ý.
- **Ảnh → video**: chỉ tả chuyển động của chủ thể, ảnh đã có cảnh rồi. Tả rõ động tác ("đưa tay đeo kính", không chỉ "đeo kính"). Ảnh tĩnh dễ ra video đứng yên; tả đi quá xa ảnh dễ bị cắt cảnh.
- **Nhiều shot**: web dùng nhãn `Shot 1 (3s): cỡ cảnh, góc, chuyển động, nội dung` hoặc mốc `[00:00-00:02]`. API: các shot ngăn bằng dấu chấm phẩy, tổng giây khớp độ dài, mỗi shot ≤ 512 ký tự. Muốn một cú liền: viết "một cú máy, không cắt". Model có thể gộp thành một shot nếu cảnh hợp, nên viết rõ khi cần cắt.
- **Thoại/âm thanh**: mỗi người một dòng, ghi ai nói, giọng, ngôn ngữ, câu trong ngoặc kép; tiếng động/nhạc để dòng riêng.
- **Máy quay**: dùng từ điện ảnh (cận cảnh, đẩy vào, theo sau, đối thoại hai người); với tả thời điểm dùng mốc giây ("ở giây thứ 8...").
- Độ dài prompt khuyến nghị ≤ 2.500 ký tự (tối đa 3.072). API không có trường negative riêng ở 3.0; wrapper bên thứ ba có.
- Ngôn ngữ prompt: tài liệu mẫu bằng tiếng Anh và tiếng Trung. Prompt tiếng Việt chưa kiểm; mặc định viết prompt hình ảnh bằng tiếng Anh, giữ nguyên lời thoại ở ngôn ngữ cần nói.
- **Chưa xác minh (kiểm khi dùng):** prompt tiếng Việt; câu "no text/no subtitles" trong prompt có hiệu lực không; ảnh khung đầu dùng chung với nhiều shot được không; hướng dẫn viết prompt cho Kling Image (hồ sơ này chưa có phần prompt ảnh và chưa có giá ảnh: dự toán ảnh phải đọc từ giao diện).
- Ví dụ ngắn: `Medium shot, @Chef in a small kitchen stirs a pot, steam rising, slow push-in, warm morning light. Chef (calm, in English): "Add salt at the end."`

## 9. Chi phí và hạn mức
Tại thời điểm tra, trên web (tín dụng mỗi giây), Kling 3.0: có âm thanh 1080p 12 / 720p 9; không âm thanh 1080p 8 / 720p 6; thêm điều khiển giọng +2. Omni có video đầu vào (không âm thanh): 16 / 12. Motion Control 3.0: Pro 12, Standard 9. Avatar 2.0: 8 / 4. Ví dụ: clip 5 s, 1080p, có âm thanh = 60 tín dụng.
API tính theo "đơn vị" (1 đơn vị ≈ 0,14 USD): 3.0 không âm thanh 720p 0,6 / 1080p 0,8 đơn vị mỗi giây, 4K 3 đơn vị; Turbo (kèm âm thanh) 0,8 / 1,0.
Gói: nguồn thứ cấp mâu thuẫn về mức miễn phí (một số ghi tín dụng hằng ngày, bản mới hơn ghi không cố định); gói trả phí từ khoảng 10 USD/tháng. Dặn agent đọc số dư và chi phí thật trước khi chạy.

## 10. Khung kiểm khả năng thực tế (0 chi phí trước)
1. Người dùng đăng nhập; agent đọc gói và số dư tín dụng (trang membership/tài khoản).
2. Mở công cụ tạo video; ghi: model mặc định và danh sách model chọn được (có 3.0, Omni, Turbo, 4.0 Flash không), độ dài chọn được, độ phân giải, tỉ lệ, công tắc âm thanh gốc, công tắc nhiều shot, nút thêm khung cuối, ô `@` element.
3. Đổi từng tùy chọn và đọc chi phí hiển thị trên nút tạo (không bấm tạo).
4. Mở thư viện element: số đã có/hạn mức; kiểm element có giọng gắn không.
5. Có khóa API: đọc phần "Deduction Query" trong tài liệu để lấy số dư gói và mức chạy cùng lúc (chưa kiểm).
6. Chỉ khi cần thử thật: một clip 3 s, 720p (khoảng 18 tín dụng không âm thanh, 27 có âm thanh) để xem tỉ lệ, watermark, và thoại tiếng Việt nếu cần.
7. Ghi kết quả thành "bảng khả năng hôm nay" rồi mới lên kế hoạch.

## 11. Lỗi hay gặp và cách xử lý
| Triệu chứng | Nguyên nhân thường gặp | Xử lý |
|---|---|---|
| Ảnh → video đứng yên | Prompt không có động tác rõ | Tả động tác cụ thể, ngắn |
| Tự cắt cảnh giữa chừng | Khung cuối khác khung đầu quá nhiều, hoặc prompt xa ảnh | Khung đầu/cuối cùng chủ đề, ≤ 5 s |
| Muốn nhiều shot mà ra một shot | Model chọn một shot khi cảnh hợp | Bật nhiều shot/tùy chỉnh, ghi `Shot 1`, `Shot 2` |
| Thoại tiếng Việt bị đọc bằng tiếng Anh/sai | Ngoài danh sách ngôn ngữ | Tắt âm thanh gốc, lồng tiếng riêng |
| Mặt trôi khi đổi góc | Ít ảnh tham chiếu hoặc quá nhiều tham chiếu chồng vai trò | Element nhiều góc, mỗi ảnh một vai trò |
| Motion Control ra ngắn hơn video mẫu | Video mẫu có cắt/chuyển máy/chuyển động nhanh | Dùng video một cú liền, tốc độ vừa; tín dụng không hoàn |
| Lỗi 1303 | Vượt số tác vụ chạy cùng lúc | Hàng đợi, thử lại giãn dần |
| Bị chặn nội dung | Chủ đề/ảnh nhạy cảm | Mục 7: đổi ý tưởng của cảnh |

## 12. Nguồn (tra ngày 15/10/2026)
- kling.ai/quickstart: hướng dẫn VIDEO 3.0, VIDEO 3.0 Omni, Motion Control, Element Library, Start & End Frames, Image-to-Video, Text-to-Video prompt guide, Lip Sync, Avatar 2.0 (chính thức).
- kling.ai/document-api: Capability Map Video, Authentication, Concurrency Rules, Omni Video, Image to Video 3.0/Turbo, Motion Control 3.0, Pricing, API Updates (chính thức).
- Kling 4.0, gói thành viên, chính sách nội dung: fal.ai/learn (Kling 4.0), atlascloud.ai (Kling pricing/NSFW policy), eesel.ai (thứ cấp).
Mức tin cậy: cao với thông số model 3.0/Omni/Turbo và API (tài liệu chính thức, chưa chạy thật); trung bình với giá gói và chính sách nội dung; thấp với Kling 4.0.
