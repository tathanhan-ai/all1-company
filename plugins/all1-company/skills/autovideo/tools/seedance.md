# Seedance (ByteDance)
Tra cứu lần cuối: 15/10/2026 · Mức tin cậy: chủ yếu từ trang chính thức của ByteDance Seed, Dreamina, BytePlus; nhiều con số chỉ có ở nguồn thứ cấp hoặc mâu thuẫn giữa các nguồn; chưa chạy thực tế.

Mục lục: 1 Là gì · 2 Điều khiển · 3 Đầu vào · 4 Đầu ra · 5 Âm thanh · 6 Nhất quán · 7 Nội dung · 8 Prompt · 9 Chi phí · 10 Khung kiểm · 11 Lỗi · 12 Nguồn

## 1. Là gì, làm được gì
Họ model video của ByteDance, tạo hình và âm thanh trong cùng một lượt. Hai đời đang dùng:

| | Seedance 2.0 (ra tháng 2/2026) | Seedance 2.5 (ra cuối tháng 7/2026) |
|---|---|---|
| Độ dài | 4–15 s | 4–30 s liền một lượt; Dreamina có chế độ video dài (beta) tới 180 s |
| Tham chiếu | 9 ảnh + 3 video + 3 âm thanh (Dreamina nêu tổng 12) | tổng tới 50; nguồn thứ cấp: 30 ảnh + 10 video + 10 âm thanh |
| Biến thể | Fast, Mini (nhanh/rẻ hơn), bản 4K riêng | gồm bản sửa clip (Edit) |
| Mã model (BytePlus) | `dreamina-seedance-2-0-260128` | `dreamina-seedance-2-5-260628` |

Điểm mạnh: nhiều ảnh/video/âm thanh làm tham chiếu trong một yêu cầu, nhiều shot liên tục trong một clip, chuyển động người chân thực, âm thanh đồng bộ (thoại, tiếng động, nhạc nền). Chính ByteDance thừa nhận còn yếu ở: nhất quán nhiều chủ thể cùng lúc, chữ trong hình, sửa phức tạp, thỉnh thoảng méo tiếng.
Seedance 2.5 không mở ở Mỹ; các vùng Châu Á, Châu Âu, Trung Đông, Nam Mỹ có (thông báo ghi tài khoản đăng ký trả phí, trên 16 tuổi, mở theo đợt). Cách chắc nhất là mở chọn model trên tài khoản thật.

## 2. Cách điều khiển
- **Dreamina** (dreamina.capcut.com, có giao diện tiếng Việt): chọn AI Video → Seedance. Người dùng tự đăng nhập; agent điều khiển bằng trình duyệt. Chế độ tham chiếu đa phương thức bật bằng công tắc "Omni" và nút `+` để thêm tệp.
- **BytePlus ModelArk API** (cho máy chủ ngoài Trung Quốc: `https://ark.ap-southeast.bytepluses.com/api/v3`): tạo tác vụ (`content_generation.tasks.create`), hỏi kết quả theo id, tải video từ URL (hết hạn sau ~24 giờ, nên tải ngay). Khóa API do người dùng tự cấp.
- **Nền tảng khác** có Seedance: Dola (dola.com), BytePlus Playground, Higgsfield (`tools/higgsfield.md`), fal, Together, Atlas Cloud, Runware, Artlist, Runway (thông báo "sắp có"). Tham số và giới hạn mỗi nơi khác nhau; nhiều nơi giới hạn thấp hơn bản gốc (ví dụ chỉ tới 720p).
- Thuận nhất cho agent: ModelArk nếu có khóa; nếu không thì Dreamina bằng trình duyệt.

## 3. Đầu vào hỗ trợ
- **Chữ → video**, **ảnh → video**, **tham chiếu đa phương thức**, **khung đầu/cuối**, **kéo dài video**, **sửa clip** (đổi một đoạn/nhân vật/hành động).
- **Vai trò ảnh trong API**: `reference_image` (nhân vật/phong cách), `first_frame`, `last_frame` (chỉ khi có khung đầu), `reference_video` (chuyển động/camera), `reference_audio` (âm thanh).
- **Giới hạn tệp 2.0** (nguồn thứ cấp): ảnh ≤ 30 MB mỗi ảnh; video 2–15 s mỗi cái, tổng ≤ 15 s, ≤ 200 MB; âm thanh 2–15 s, tổng ≤ 15 s, MP3/WAV ≤ 15 MB. Một số nơi nói tổng 12 tệp là giới hạn cứng, nơi khác thì không: lấy 12 làm mức an toàn.
- **Khung đầu/cuối không dùng chung với tham chiếu** trong cùng một lượt (nhiều nền tảng xác nhận); chỉ âm thanh mà không có ảnh/video đi kèm thì không tạo được.
- Video tham chiếu qua API phải là URL công khai; âm thanh gửi dạng base64 hoặc URL tùy nền tảng.
- Video mẫu để copy chuyển động: dùng `reference_video` rồi nói trong prompt phần nào cần lấy (camera, nhịp, động tác).

## 4. Đầu ra
- Độ dài: 4–15 s (2.0), 4–30 s (2.5). Tỉ lệ: 16:9, 9:16, 1:1, 4:3, 3:4, 21:9 (API; 2.5 thêm `adaptive` theo đầu vào). Dreamina liệt kê 3 tỉ lệ chính 16:9, 9:16, 1:1.
- Độ phân giải **mâu thuẫn giữa các nguồn**: API chính thức nêu 480p/720p/1080p, trang gói tài nguyên nêu thêm 4K, API công khai của 2.5 theo một nguồn chỉ tới 720p, Dreamina quảng cáo 4K (qua công cụ nâng cấp). Tạm coi: 720p chắc chắn, 1080p tùy gói/nền tảng, 4K cần kiểm trên tài khoản. 24 khung hình/giây gốc, gói trả phí nâng 30/60 bằng nội suy.
- Định dạng MP4 hoặc MOV. Có watermark nhìn thấy ở tài khoản miễn phí/dùng thử; gói trả phí tải bản không dấu; API có tham số `watermark`. Cách hợp lệ: dùng gói trả phí/API hoặc cắt/zoom nhẹ hoặc phủ logo riêng. Có thêm dấu nhận diện AI không nhìn thấy (C2PA).

## 5. Âm thanh và thoại
- Âm thanh stereo sinh cùng hình: thoại, tiếng động môi trường, nhạc nền; có thể dùng âm thanh tham chiếu để định nhịp/giọng. API `generate_audio` mặc định bật (một số nền tảng luôn bật).
- Lip-sync có ở gói trả phí trên Dreamina.
- Ngôn ngữ: 2.0 "8+ ngôn ngữ" (nguồn thứ cấp nêu Anh, Trung kèm phương ngữ, Nhật, Hàn); 2.5 "10+ ngôn ngữ" (nguồn thứ cấp nêu Anh, Tây Ban Nha, Pháp, Đức, Bồ Đào Nha, Nhật, Hàn, Trung). **Tiếng Việt: không nguồn chính thức nào xác nhận**; một bài đánh giá thứ cấp nói Dreamina liệt kê tiếng Việt, một số nguồn khác không có → chưa kiểm thực tế, phải thử một câu ngắn trước.
- Nhiều giọng: viết `Thoại (tên người): "câu nói"`; gán người nói bằng `@ảnh` nhân vật. Nêu rõ "không phụ đề" hoặc "không nhạc nền" khi không muốn, vì model dễ tự thêm.
- Hướng xử lý nếu tiếng Việt kém: lồng tiếng Việt riêng ở bước dựng; hoặc đưa file giọng Việt làm `reference_audio` để model khớp khẩu hình (chưa kiểm thực tế).

## 6. Nhất quán nhân vật / vật thể
- Đưa ảnh nhân vật/sản phẩm làm tham chiếu và gọi bằng `@Image1`... trong prompt; mỗi tham chiếu một vai trò. Bảng nhân vật (character sheet) và bảng phân cảnh (storyboard) cũng dùng được làm tham chiếu.
- Nhiều shot trong một clip giữ ánh sáng và nhân vật khá ổn, nhưng nhất quán nhiều chủ thể cùng lúc vẫn là điểm yếu được thừa nhận. Khuyến nghị: 1–8 chủ thể trong ảnh, đoạn tham chiếu 5–10 s; thêm tệp không làm ổn định hơn.
- Muốn giữ nhân vật qua nhiều clip: dùng cùng ảnh neo mỗi lần, hoặc dùng "nhân vật lưu sẵn" của nền tảng (xem `tools/higgsfield.md`).
- Hay trôi: chi tiết nhỏ (xăm, logo, chữ), mặt khi góc máy thay đổi nhiều.

## 7. Giới hạn nội dung và bộ lọc
- **Khuôn mặt người thật**: ảnh/video chứa người thật bị chặn ở bước quét đầu vào; ByteDance nói dùng chân dung thật cần xác minh danh tính hoặc ủy quyền hợp pháp trước. Trên ModelArk có quy trình xác minh và ủy quyền chân dung trong bảng điều khiển, và thư viện hơn 10.000 nhân vật ảo dùng sẵn. Bản thân ảnh nhân vật AI trông rất giống người thật đôi khi cũng bị từ chối (báo cáo thứ cấp).
- Nhân vật/thương hiệu có bản quyền, người nổi tiếng/chính trị: bị chặn. Prompt nhắc trẻ em ("bé", "child") bị soi kỹ.
- Đổi hướng hợp lệ: nhân vật hư cấu mô tả chung, ảnh của chính người dùng sau khi hoàn tất ủy quyền, hoặc nhân vật ảo của nền tảng; tả cảnh theo cái camera nhìn thấy, bỏ lời kể tâm lý; prompt quá ngắn mơ hồ cũng bị giữ lại, thêm bối cảnh/máy quay.

## 8. Cách viết prompt
Chọn tác vụ trước (chữ→video, tham chiếu, sửa, kéo dài, khung đầu/cuối), vì tác vụ quyết định tham số hợp lệ. Cấu trúc ba lớp, đặt sau một "danh mục tệp" nếu có đính kèm:
1. **Tóm tắt**: một câu gồm chủ thể, nơi chốn, sự kiện, phong cách, chuyển động máy.
2. **Diễn biến**: chia theo mốc giây nguyên liền nhau (`0-3s`, `3-8s`...) hoặc `Shot 1 / Shot 2`, mỗi đoạn ghi hình, hành động, máy quay, thoại, âm thanh. Không để hở mốc; đừng ép mốc cho chuyển động rất nhanh lặp lại.
3. **Ghi chú nhất quán**: khung hình, môi trường, không khí, âm thanh phải giữ suốt clip.
Quy tắc phụ:
- Gọi tệp theo thứ tự tải lên: `@Image1`, `@Video1`, `@Audio1`; mỗi thẻ phải có tệp thật, mỗi tệp một vai trò ("@Image1 là khung đầu", "lấy chuyển động máy từ @Video1", "@Audio1 làm nhạc nền").
- Đừng in nhãn lên ảnh; gán tên bằng chữ trong prompt.
- Dùng động từ đúng tác vụ: "thay thế" trong prompt tham chiếu làm model hiểu nhầm thành sửa video.
- Storyboard thì ghi rõ phong cách loại trừ, kẻo ra nét vẽ line-art đúng nghĩa đen.
- Prompt dài chi tiết được (tới ~10.000 ký tự ở một số nền tảng); hỗ trợ tiếng Anh và tiếng Trung chắc chắn; tiếng Việt chưa kiểm, nên viết phần hình bằng tiếng Anh.
- Kết quả có yếu tố ngẫu nhiên: cùng đầu vào không đảm bảo cùng đầu ra; "không đổi ảnh gốc" không phải cam kết.
- Ví dụ ngắn: `Tóm tắt: A baker opens a shop at dawn, handheld, warm light. 0-4s: wide shot of @Image1 unlocking the door. 4-9s: close-up of her hands shaping dough. Dialogue (Baker): "Fresh bread in ten minutes." Giữ: cùng tạp dề, không phụ đề.`

## 9. Chi phí và hạn mức
- Dreamina: tín dụng; có tín dụng miễn phí hằng ngày và đợt dùng thử Seedance 2.5; gói Basic/Standard/Advanced/Ultra với số tín dụng hằng tháng từ vài nghìn tới hàng trăm nghìn (trang bản Việt Nam). Chi phí mỗi clip chỉ hiện trong ứng dụng. Gói trả phí gỡ watermark, mở 60 fps, lip-sync, độ phân giải cao.
- ModelArk: tính theo token; gói tài nguyên 3 tháng (Light/Production/Premium), không hoàn, hết gói thì chuyển trả theo mức dùng. Chưa có bảng giá đọc được trong lúc tra.
- Nền tảng thứ ba tính khác (ví dụ Higgsfield khoảng 22–23 tín dụng cho clip 2.0, 5 s, 720p theo nguồn thứ cấp). Dặn agent đọc chi phí hiển thị trước khi bấm tạo.

## 10. Khung kiểm khả năng thực tế (0 chi phí trước)
1. Người dùng đăng nhập; đọc gói và số dư tín dụng; kiểm tài khoản có Seedance 2.5 hay chỉ 2.0 (chọn model trong AI Video).
2. Ghi: danh sách model (2.0/Fast/Mini/4K/2.5), độ dài chọn được, độ phân giải tối đa gói cho phép, tỉ lệ, công tắc âm thanh, chế độ tham chiếu (Omni) và khung đầu/cuối.
3. Mở nút `+` để xem giới hạn tệp hiển thị (số ảnh/video/âm thanh, dung lượng); đọc chi phí cạnh nút tạo khi đổi độ dài/độ phân giải (không bấm).
4. Có khóa API: đọc bảng điều khiển ModelArk để biết model nào đã bật cho khóa, gói tài nguyên còn lại và vùng máy chủ; chưa thấy lệnh API miễn phí để liệt kê model (chưa kiểm).
5. Thử thật khi cần, nhỏ nhất: 4 s, 480p hoặc 720p, một ảnh minh họa (không phải mặt người thật), một câu thoại ngắn tiếng cần dùng để xem ngôn ngữ/khẩu hình.
6. Ghi thành bảng khả năng hôm nay.

## 11. Lỗi hay gặp và cách xử lý
| Triệu chứng | Nguyên nhân thường gặp | Xử lý |
|---|---|---|
| Báo "đầu vào có thể chứa người thật" | Quét khuôn mặt | Mục 7: nhân vật hư cấu/ủy quyền/nhân vật ảo |
| Tham số bị từ chối khi vừa có khung đầu vừa có tham chiếu | Hai chế độ loại trừ nhau | Chọn một chế độ; dùng khung đầu làm `@Image1` trong chế độ tham chiếu |
| Video tham chiếu bị từ chối | Ngoài 2–15 s hoặc quá dung lượng | Cắt gọn bằng ffmpeg trước khi tải |
| Thẻ `@` không ăn | Không có tệp tương ứng, hoặc nhãn in trên ảnh | Đánh số theo thứ tự tải lên, bỏ nhãn trên ảnh |
| Tự thêm phụ đề/nhạc | Không dặn loại trừ | Ghi "không phụ đề, không nhạc nền" |
| Nhân vật lệch giữa các shot | Nhiều chủ thể, quá nhiều tham chiếu | Giảm chủ thể, giữ 1–8, mỗi ảnh một vai |
| Độ phân giải thấp hơn mong đợi | Gói hoặc nền tảng giới hạn | Đọc mục 4 và bảng khả năng hôm nay |

## 12. Nguồn (tra ngày 15/10/2026)
- seed.bytedance.com/en/blog/seedance-2-0-official-launch; dreamina.capcut.com (trang Seedance 2.0, 2.5, bài hướng dẫn); ai.byteplus.com/en/activity/seedance2-0 và seedance2-5; byteplus.com/en/blog/dreamina-seedance2-5 (chính thức).
- docs.together.ai/docs/seedance2.0-quickstart; datacamp.com (Seedance 2.0 API guide); rendley.com (How to prompt Seedance 2.5); morphic.com (flagged prompts); Higgsfield help center (thứ cấp).
Mức tin cậy: cao với danh sách tính năng và nơi dùng; trung bình với giới hạn tệp, độ phân giải, ngôn ngữ thoại (nguồn mâu thuẫn); thấp với giá.
