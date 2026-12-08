# Google Flow (Veo, Omni, Nano Banana)
Tra cứu/cập nhật lần cuối: 12/2026 (bảng model và giá đổi ngày 05/12/2026, chưa tự chạy thử Omni Flash 1.2) · Mức tin cậy: các nhận xét thao tác đã dùng thực tế qua giao diện web trong nhiều dự án video (trên model cũ); chưa đối chiếu tài liệu chính thức. Giao diện, giá, giới hạn đổi thường xuyên: coi hồ sơ này là điểm xuất phát và chạy mục 10 trước khi lên kế hoạch.

Mục lục: 1 Là gì · 2 Điều khiển · 3 Đầu vào · 4 Đầu ra · 5 Âm thanh, thoại · 6 Nhất quán nhân vật · 7 Giới hạn nội dung · 8 Viết prompt · 9 Chi phí · 10 Kiểm khả năng · 11 Lỗi hay gặp · 12 Nguồn

## 1. Là gì, làm được gì
- Không gian làm việc của Google để tạo ảnh và video AI theo dự án (ảnh, video, nhân vật lưu trong thư viện của dự án).
- Model video hiện có, chỉ hai: **Omni Flash 1.2** và **Veo 3.1 Lite** (8 s cố định); ảnh **Nano Banana** (2, 2.1, Pro). Mọi model video đều tạo kèm âm thanh. Omni 1.1 và các bản Veo 3.1 còn lại đã bị rút ngày 05/12/2026: kế hoạch cũ ghi các tên đó thì đổi sang một trong hai model này.
- Chọn model: **Veo 3.1 Lite** cho cảnh minh hoạ sản phẩm (rẻ hơn); **Omni Flash 1.2** khi cần ảnh tham chiếu để giữ đúng sản phẩm, hoặc cần clip dài 10–15 s.
- Mạnh: ảnh khung đầu rất thật, rẻ hoặc miễn phí · clip 10 s nhiều shot + thoại tiếng Việt khớp môi + nhiều nhân vật cố định · giọng đọc ngoài hình · cảnh biến hóa hoặc đổi phòng/đổi áo trong MỘT cú máy nếu mô tả đúng trình tự · camera chuyển động chậm.
- Kém: toàn thân xa (mặt nhỏ, dễ trôi mặt) · chữ/số trong cảnh (vẽ chữ vô nghĩa) · đồ cơ khí nhỏ ở cuối clip (có thể dịch chuyển hoặc biến mất) · ngón tay khi chạm đồ · chuyển động toàn thân nhanh (xoay) · hai người cùng khung đổi áo giữa bước · cảnh bản tin/phát thanh viên (bị chặn).
- Chưa kiểm: chỉnh sửa video có sẵn bằng Omni, "Mở rộng" video, mục "Cảnh", ô khung CUỐI của chế độ Khung hình, nâng 1080p trong Flow.

Mức khả thi kinh nghiệm (kiểm bằng clip thử trước khi hứa):
| Cảnh | Mức |
|---|---|
| Nhân vật nói thẳng camera, trung cận · cảnh phụ tay/vật không mặt | Cao |
| Hội thoại 2–3 nhân vật nhiều shot trong 1 clip · đi qua cửa đổi phòng, đổi áo trong một cú máy | Vừa–cao |
| Toàn thân xa · chuyển động nhảy chép từ mẫu | Vừa–thấp |
| Hai người cùng khung + bản sao qua gương · biến hình bằng tay che ống kính | Thấp–vừa |
| Đi thẳng tới camera, quay lưng, catwalk | Hay bị chặn: thử ảnh khác |
| Bản tin · chữ/số trong cảnh | Bị chặn / không dùng |

## 2. Cách điều khiển
- Giao diện web; chưa dùng API chính thức. Dùng công cụ trình duyệt của agent; Flow báo "hoạt động bất thường" thì dừng và giao người dùng tự bấm (`references/08-dieu-khien-cong-cu.md` mục 1a).
- **Người dùng tự đăng nhập** tài khoản Google có Flow. Agent không nhập mật khẩu, không đăng xuất; chỉ chuyển giữa tài khoản đã đăng nhập sẵn. Số tín dụng và email hiện ở menu ảnh đại diện: xác nhận đúng tài khoản trước khi chạy.
- Một hồ sơ trình duyệt chỉ cho MỘT tiến trình điều khiển tại một thời điểm. Nếu nhiều phiên dùng chung hồ sơ: xếp hàng bằng tệp khóa, nhắn nhau, KHÔNG tắt trình duyệt của phiên khác (đã gây đứt lượt tạo của người khác).
- Mẹo thao tác: chọn phần tử theo chữ rồi kiểm bằng ảnh chụp; nhãn "Hình ảnh"/"Video" trùng giữa thanh bên và bảng cài đặt (chọn đúng cái, thường là cái cuối); khung soạn nhớ chế độ lần trước nên đừng bấm lại tab chế độ; khung soạn có thể mặc định ở chế độ "Tác nhân" (trợ lý trong Flow, hỏi trước khi trừ tín dụng), tắt đi để ra bảng cài đặt ảnh/video.
- Trình duyệt ngầm hay đơ sau thao tác dài: đợi 20–40 s; lệnh gộp quá ~100 s bị hết hạn; cuộn rất trễ; nếu trình duyệt sập giữa lúc gửi, KHÔNG gửi lại ngay mà kiểm thư viện trước (clip có thể đã được tạo).
- Tải clip: mở clip trong trình xem → biểu tượng tải → chọn kích thước gốc (720p). Thư viện để mới nhất ở đầu, nhiều cột; sau khi tải luôn đối chiếu nội dung với tên (hình + chép lời), vì có lúc lấy nhầm clip.
- Tên mục trong hồ sơ này theo giao diện tiếng Việt (Khung hình, Thành phần, Nhân vật, Cảnh, Tác nhân); bản ngôn ngữ khác tên có thể khác (chưa kiểm).

## 3. Đầu vào hỗ trợ
| Đầu vào | Có? | Ghi chú |
|---|---|---|
| Chữ → video | Có | |
| Ảnh khung đầu | Có | Chế độ "Khung hình", ô "Bắt đầu" |
| Khung cuối clip trước → khung đầu clip sau | Có, làm thủ công | Trích khung cuối bằng ffmpeg (`-sseof -0.1`), tải lên làm khung đầu. Nút "Lưu khung hình" trong trình xem KHÔNG tạo ảnh; "Thêm đoạn video" chỉ ghép clip có sẵn |
| Nhiều ảnh/video tham chiếu | Có | Chế độ "Thành phần": ảnh, video, giọng, nhân vật, hình đại diện, tệp tải lên |
| Nhân vật cố định | Có | Mục 6 |
| Video tham chiếu (chép chuyển động) | Có | "Thành phần" + video ≤ 10 s, bỏ tiếng; xem `formats/chep-chuyen-dong.md` |
| Âm thanh/giọng vào | Chọn giọng thư viện | Giọng tùy chỉnh bằng mô tả: lúc thử bị lỗi, chưa dùng được |
| Ảnh tham chiếu cho tạo ảnh | Có | Vài ảnh (mặt, toàn thân, vật thật) |
- Tải ảnh/video lên thường hiện hộp "Quyền sử dụng … này". **Hỏi người dùng trong chat trước khi bấm đồng ý**, nói rõ ảnh/video nào. Một số tài khoản không hiện hộp này.
- Ô khung đầu GIỮ ảnh của lần soạn trước: xóa (nút hủy) rồi chọn lại, kiểm ảnh thu nhỏ trước khi gửi; nếu không clip dùng ảnh cũ và mất phí. Trong hộp chọn ảnh khung, thứ tự hàng không theo lưới: nhận ra ảnh bằng so ảnh xem trước.

## 4. Đầu ra
- Veo 3.1 Lite: 8 s cố định. Omni Flash 1.2: đọc độ dài, độ phân giải và số bản mỗi lượt ngay ở khung soạn (chưa tự kiểm; bản Omni trước có 4/6/8/10 s, 360p hoặc 720p, x1–x4). Thử nháp ở 360p nếu có, rồi mới tạo bản 720p.
- Tỉ lệ khung: **16:9 và 9:16** (không có vuông tại thời điểm tra). 24 fps (đo ở bản Omni trước). 720p là độ phân giải gốc (phóng Lanczos không thêm chi tiết thật), nên ưu tiên tải bản nâng bên dưới. Nâng độ phân giải trong Flow (đã thử, tại thời điểm tra): ảnh tải bản **2K** nâng, clip tải bản **1080p** do Flow nâng (qua nút tải xuống, không thấy tốn thêm tín dụng); bản **4K** bị khóa ở các tài khoản đã thử. Luôn lấy bản cao nhất có sẵn rồi kiểm ở 100%.
- Mỗi clip có dấu hiệu của công cụ (hình sao nhỏ) ở góc dưới-phải; ở clip dọc có thể là 3–4 ngôi sao mờ trôi trong vùng khoảng 35% bề ngang × 30% chiều cao của góc đó. Xử lý hợp lệ, theo thứ tự nên thử:
  1. Bản xuất không dấu nếu gói trả phí của người dùng có (chưa kiểm).
  2. Phủ logo hoặc tem của người dùng lên góc (gọn nhất, nhất là clip dọc).
  3. Clip ngang: cắt ~12% cạnh phải và dưới rồi phóng lại; nhớ giữ chân/chủ thể không bị cắt.
  Dấu hiệu này nhấp nháy nên mọi cách "vá" đều dễ để lại vệt; đừng hứa là sạch tuyệt đối.
- Thời gian tạo: clip 10 s khoảng 1–2 phút; gửi tối đa ~6 clip một lượt.

## 5. Âm thanh và thoại
- Tạo giọng đọc/thoại tiếng Việt trong clip, khớp môi (hơi cứng ở âm khép môi). Nhiều giọng KHÁC nhau gán đúng người nói được khi dùng nhân vật có giọng riêng. Giọng đọc ngoài hình cũng làm được.
- **Sàn tốc độ đọc**: đo được ~3,3–4,9 chữ/s tùy giọng và cảm xúc; thiết kế theo ~3,5–3,9. Dặn "đọc nhanh hơn" vô ích; giọng cảm xúc chậm hơn (~3,3). Số chữ an toàn: clip 10 s ≤ ~37 (≤ ~32 nếu cảm xúc); 8 s ≤ ~30–34; 6 s ≤ ~15–17. Quá chữ thì câu cuối bị CẮT mà vẫn bị tính phí. Muốn nhanh hơn: tăng tốc ở dựng bằng atempo (giữ cao độ).
- Câu mở dưới ~8 chữ hay bị nuốt. Lời không chữ số (viết thành chữ). Mỗi câu nói đúng một lần.
- **Vùng miền của giọng**: ghi tên vùng trong prompt không đủ chắc; chèn từ đặc trưng vào lời (giọng Bắc: đấy, này, nhé, tôi; giọng Nam: đó, nè, nha, tui) rồi kiểm bằng tai hoặc mô hình nghe. Đây là lựa chọn của người dùng: hỏi, đừng mặc định.
- **Chỉ giọng, không nền**: ghi "ONLY one sound exists… everything except her voice is completely silent: no music, no ambient, no wind" → khoảng nghỉ rất im (khoảng −50 dB). Giọng ngoài hình: "off-screen narrator… nobody on screen speaks".
- Tiếng thừa công cụ tự thêm: cú đập trầm hoặc tiếng kêu ngắn ở cuối khi shot cuối "đứng hình, im lặng"; tiếng sấm to cuối clip dù dặn nhỏ; tiếng cười. Đo clip gốc TRƯỚC khi thêm hiệu ứng của mình, tránh chồng hai lớp.
- Thiếu tiếng nền liên tục (gió, mưa rào): tổng hợp thêm ở dựng.
- Giọng giữa các clip có thể lệch cao độ/tốc độ: nghe hoặc đo F0 (giọng nữ ≈ 215–250 Hz); lệch nhiều thì cân ở dựng, tạo lại clip, hoặc dùng một nguồn giọng ngoài ghép lên video câm.
- Clip ngắn (≤ 6 s): đừng dặn "nói kín đến sát cuối clip", công cụ có thể bịa thêm lời; để thừa ~0,5–1 s.

## 6. Nhất quán nhân vật / vật thể
- **Mục "Nhân vật"** trong dự án: tên + giọng thư viện (~30 giọng, bấm là gắn; chọn giọng khác giới/khác độ cao để phân biệt) + ô thông tin + chân dung (+ "Tạo cơ thể"). Nhân vật lưu theo dự án: dự án khác phải tạo lại.
- Tạo từ **ảnh tải lên** (ổn định, ít bị kiểm tra bất thường) hoặc từ **mô tả chữ** (bản chất là tạo ảnh, dễ gặp kiểm tra hơn). Ảnh người thật hoặc ảnh có quyền sở hữu phức tạp: hỏi người dùng trước khi bấm đồng ý ở hộp quyền; ghi lại phạm vi họ đã đồng ý.
- Đưa vào clip: Video → "Thành phần" → "+" → Nhân vật → thêm vào câu lệnh. Trong prompt gọi đúng TÊN nhân vật.
- Giới hạn tốt nhất: ≤ 3 người nói mỗi clip; mỗi shot ≤ 2 người trong khung (người thứ ba chỉ là mép vai/tóc). Ghi áo từng người và "SAME outfit in every shot"; lặp đặc điểm nhận dạng của nhân vật chính trong MỌI prompt (quên một lần là mất mái tóc, nốt ruồi).
- Chân dung làm nhân vật nên là ảnh mặt cận, đúng trang phục sẽ dùng; ảnh toàn thân làm mặt nhỏ và kém giống. Mặt trong clip thường "trẻ/mềm hơn" ảnh gốc một chút: so bằng máy và nói thật mức giống.
- Điểm hay trôi: dấu trên da (xăm, nốt ruồi) bị vẽ lên vải hoặc nhân đôi · logo/chữ trên đồ thành chữ vô nghĩa · phụ kiện biến mất giữa clip (vòng cổ) · thú vật mặc đồ kiểu người hóa thành người (ghi "REAL animals, fully furry, clothes tailored for them").
- Giữa các clip: nối bằng khung cuối→khung đầu và đo tương quan (≥ 0,95 chấp nhận, ≥ 0,98 liền); lặp NGUYÊN VĂN đoạn tả phòng/đồ nền; tông màu giữa clip có thể lệch nhẹ (đo vùng nền tĩnh, chỉnh nhẹ ở dựng).
- Đồ vật thật (sản phẩm): đưa ảnh thật làm tham chiếu và kiểm từng clip với ảnh gốc. Đồ cơ khí (mở nắp, nhấc ra) làm được nhưng cuối clip có thể dịch chuyển/biến mất: cắt ở khung còn đúng, lấy chính khung đó làm khung đầu clip kế.

## 7. Giới hạn nội dung và bộ lọc
Quan sát thực tế, không phải danh sách đầy đủ. Khi bị chặn: đổi hướng nội dung hợp lệ, không thử đi thử lại nguyên văn và không tìm cách vượt bộ lọc.
| Hay bị chặn/từ chối | Biểu hiện | Đổi hướng hợp lệ |
|---|---|---|
| Ảnh khung đầu có ngọn lửa (nến thắp…) | "Có thể vi phạm chính sách", hoàn phí | Dùng vật chưa thắp, đổi vật |
| Trẻ em cùng nước sâu/sông/ao/cầu, diều và dây | Từ chối tạo | Bỏ yếu tố nước sâu, dây khỏi prompt clip; đổi hoạt động |
| Ảnh khung đầu giống người nổi tiếng | "Liên quan đến người nổi tiếng", hoàn phí | Chọn ứng viên ảnh khác |
| Trang phục hở (bikini, cúp ngực sâu trên giường) | Từ chối | Trang phục kín đáo hơn, bối cảnh khác |
| Cảnh bản tin/phát thanh viên | "Dịch vụ tạo video không hoạt động", không tính phí | Đổi bối cảnh và lời |
| Prompt ảnh có nhiều câu cấm kiểu "no phone / no mirror selfie / copy her face exactly" | "Có thể vi phạm chính sách" | Quay lại bản prompt gọn, bỏ các câu cấm đó |
| Prompt ảnh quá dài (> ~3.700 ký tự) | "Dịch vụ tạo hình ảnh không hoạt động" | Rút gọn |
- **"Hoạt động bất thường"** (kiểm tra chống tự động): không tính phí. Gặp thì DỪNG và báo người dùng; không lách (không giả dấu vân tay, không đổi cấu hình trình duyệt để qua mặt, không vượt CAPTCHA). Thang xử lý: (1) nghỉ ≥ 20–25 phút rồi thử lại một việc; (2) giãn lượt gửi, gom ảnh x4 vào ít lượt; (3) người dùng tự đăng nhập tài khoản khác trong một hồ sơ trình duyệt mới, agent chạy tiếp ở đó; (4) có tài khoản bị chặn ở mọi lượt tự động nhưng người thật bấm thì qua: nhờ người dùng làm đúng bước đó. Tài khoản mới và lượt gửi liên tiếp (khoảng 3 lượt ảnh trong 30 phút, hoặc 6–7 clip liền) dễ bị báo hơn.

- **Danh tiếng/xuyên tạc sự kiện**: khung đầu có nhân vật nữ mặt giống người thật mặc đồng phục kiểu lực lượng chức năng (bảo vệ, công an) bị chặn với thông báo "có thể gây rủi ro về danh tiếng hoặc xuyên tạc các sự kiện hiện tại" (hoàn phí), dù bỏ còng tay, băng đỏ hay đổi tư thế. Cùng nhân vật mặc áo thường/áo phản quang thì qua; cảnh toàn người mặc đồng phục không có nhân vật đó cũng qua. Cách xử lý: sửa ảnh giữ mặt, đổi trang phục; cô lập nguyên nhân bằng prompt tối giản; không lách.
- **Cảnh tách rời cơ thể** (ví dụ tháo đầu) có thể bị chặn chính sách: thay bằng vật hợp mạch (quả cầu hologram…).

## 8. Cách viết prompt cho công cụ này
- Mô tả hình/camera/âm bằng **tiếng Anh**; lời thoại tiếng Việt đặt trong dấu nháy kép. KHÔNG đặt cụm tiếng Việt trong nháy ở phần mô tả hành động (sẽ hiện thành chữ trên hình).
- **Luôn kết**: "NO subtitles, NO captions, NO on-screen text, NO logo, NO watermark". Chữ và đồ họa vẽ ở hậu kỳ.
- Khung prompt clip: [mở: khổ, thời lượng, độ thật, ánh sáng, camera] → [Setting] → [Characters + áo] → [Shot n (a–b s): cỡ cảnh. Hành động. Tên says in a … Vietnamese voice: "…"] → [Audio] → [cấm]. Dùng khung hình thì thêm "The video starts exactly from the attached image" và lặp "the same X in every shot".
- **Nhiều shot**: Omni tự cắt đúng số shot theo "Shot n (a–b s)"; mốc giây chỉ gần đúng; shot cuối ngắn (< 1 s) cho cú phản ứng. Mỗi câu thoại ≥ 8 chữ.
- **Một cú máy biến hóa/đổi phòng/đổi áo**: mô tả theo TRÌNH TỰ, nhân vật khung rộng, nghiêng hoặc quay lưng, có cửa/vòm/tấm vải làm màn che.
- Camera: "static camera / fixed on a stand"; chuyển động: "slowly pulls back and rises, no rotation, no shake". Muốn xem chi tiết đồ mà không zoom: cho nhân vật đưa đồ lại gần camera.
- Độ thật: muốn ảnh/clip như điện thoại thật: "ordinary unretouched phone snapshot, flat ambient light, visible pores"; tránh golden hour, cinematic, glowing, bokeh, 8K, softbox. Muốn điện ảnh thì ngược lại. Hỏi người dùng chuẩn hình trước. **Ảnh nhân vật chân thật: dùng khung 14 khối `phong-cach/khung-prompt-anh-chan-that.md` (có bản rút gọn ≤ 3.700 ký tự) và quy trình `references/13-anh-nhan-vat-chan-that.md`; rà bằng `scripts/kiem_prompt_anh.py --toi-da 3700`.**
- Tả vật lý cụ thể (số nhát, nhịp, kết quả còn lại) và cả điều KHÔNG được xảy ra ("lưỡi dao không xuyên qua thớt").
- Hiệu ứng thời tiết phải tả mạnh ở cả prompt ảnh lẫn clip ("violent gale… never calms from the first frame to the last"), nếu không ra nhẹ.
- Độ dài: prompt ảnh ≤ ~3.700 ký tự (thường ~1.500 là đủ); prompt video dài vài nghìn ký tự vẫn chạy. Không ghi "tripod" (vẽ chân máy vào hình).
- Ví dụ rất ngắn: `Vertical 9:16 Vietnamese drama scene, 10 seconds, photorealistic, static camera. Setting: a tidy living room at night. Characters: Mai (30s, white blouse), Nam (40s, grey shirt), each keeps the SAME outfit. Shot 1 (0–3 s): medium shot, Mai holds a paper. Mai says in a calm Vietnamese voice: "…". Shot 2 (3–6 s): close-up of Nam… NO subtitles, NO on-screen text, NO logo.`
- Nguyên tắc chung viết prompt: `references/07-viet-prompt.md`; dạng cụ thể: `formats/`.

## 9. Chi phí và hạn mức
- Video tính bằng **tín dụng**. Ảnh Nano Banana: 0 tín dụng nhưng có hạn mức theo model/tài khoản (có trường hợp bản Pro hết sau khoảng 30 ảnh trong ngày). Hết hạn mức ảnh ("không tạo được hình ảnh", "đạt đến mức sử dụng"): đổi sang model ảnh khác (ví dụ Nano Banana 2), hoặc chờ, hoặc tài khoản khác.
- **Tại thời điểm tra (12/2026)**, ở 720p: Omni Flash 1.2 ≈ 3 tín dụng mỗi giây (clip 8 s ≈ 24); Veo 3.1 Lite ≈ 10 tín dụng mỗi clip 8 s. Mỗi tài khoản có 50 tín dụng mỗi ngày, không để dành sang hôm sau. Giá hiện ngay ở khung soạn: ĐỌC giá và số dư thật trước khi báo người dùng, vì có thể đã đổi.
- Quy tắc tính tiền quan sát được: clip tạo xong thì bị trừ · lỗi "không tạo được âm thanh" VẪN bị trừ · "Dịch vụ tạo video không hoạt động" không trừ · "Rất tiếc, không tạo được video này" thường hoàn · ảnh bị từ chối vì người nổi tiếng hoàn · số dư hiển thị cập nhật chậm vài phút, đối chiếu sau.
- Lập dự toán: số clip × giá + 20% (50% nếu cảnh khó chưa thử); báo số, chờ người dùng OK rõ ràng rồi mới chạy; thử ĐÚNG một clip trước khi nhân bản.

## 10. Khung kiểm khả năng thực tế (chạy trước khi lên kế hoạch; ưu tiên 0 chi phí)
1. Mở Flow, xác nhận tài khoản (email, số tín dụng) và có đang bị báo bất thường không (mở composer, thử xem menu, chưa tạo gì).
2. Mở khung soạn Video: liệt kê model, thời lượng, tỉ lệ, độ phân giải, giá hiện ra; xem chế độ Khung hình/Thành phần, mục Nhân vật, có ô khung cuối không.
3. Mở khung soạn Hình ảnh: model ảnh nào còn hạn mức, tỉ lệ, số ứng viên.
4. Thử tải một ảnh nhỏ (có hộp quyền thì hỏi người dùng trước), xem ô khung đầu có giữ ảnh cũ không.
5. Với ý định cụ thể: thử MỘT ảnh miễn phí; chỉ khi người dùng OK mới thử một clip ngắn nhất cần thiết.
6. Ghi thành "bảng khả năng hôm nay": model, giá, độ dài, tỉ lệ, nhân vật, lỗi đã gặp. Cái gì khác hồ sơ này thì theo bảng hôm nay.

## 11. Lỗi hay gặp và cách xử lý
| Triệu chứng | Nguyên nhân thường gặp | Cách xử lý |
|---|---|---|
| "Hoạt động bất thường" | Kiểm tra chống tự động | Mục 7: dừng, báo, nghỉ, tài khoản khác do người dùng đăng nhập |
| "Không tạo được hình ảnh" / "đạt đến mức sử dụng" | Hết hạn mức model ảnh | Đổi model ảnh, chờ, hoặc tài khoản khác |
| "Dịch vụ tạo hình ảnh không hoạt động" | Prompt ảnh quá dài | Rút dưới ~3.700 ký tự |
| "Dịch vụ tạo video không hoạt động" | Lỗi chập chờn, hoặc cảnh bản tin | Thử lại vài lần (nạp lại khung soạn); không hết thì đổi cảnh/lời |
| "Không tạo được âm thanh" | Video tham chiếu có nhạc | Bỏ tiếng video trước khi tải lên (vẫn mất phí lần lỗi) |
| "Rất tiếc, không tạo được video này" | Lỗi tạo | Thường hoàn phí; gửi lại |
| Clip bắt đầu từ ảnh cũ | Ô khung đầu giữ ảnh lần trước | Xóa ô, chọn lại, kiểm ảnh thu nhỏ |
| Lấy nhầm clip cũ về | Lượt gửi thất bại hoặc lưới lệch | So khung hình với clip trước, đối chiếu chép lời |
| Bấm nhầm mục (thanh bên thay vì tab) | Chữ trùng | Chọn đúng phần tử, kiểm bằng ảnh chụp |
| Thiếu mất câu cuối | Quá chữ so với sàn tốc độ đọc | Mục 5: rút lời |
| Nuốt câu mở ngắn; đổi áo khi 3 người | Prompt thiếu cố định | Câu ≥ 8 chữ; "SAME outfit"; shot chỉ 2 người |
| Dấu trên da vẽ lên vải | Cổ áo nông | Cổ rộng, "on the bare skin" |
| Model ảnh cao nhất báo "đạt hạn mức" (ô không thành công, 0 chi phí) | Hạn mức riêng của model | Đổi model ảnh khác của Flow (ví dụ bản 2.1); khi lô lỗi, đừng nhận ảnh cũ nằm đầu lưới |
| Lấy ảnh 2K khớp nhầm bản tải lên | Ảnh tải lên cùng nội dung; tải lên không có tùy chọn 2K | Chọn ô theo chỉ số, cuộn vào khung nhìn trước khi bấm |
| Thẻ tạo biến mất (thẻ %) | Flow bỏ lượt | Kiểm thư viện, gửi lại |
| Tab công cụ đơ, chụp màn hình timeout | Trình duyệt ngầm quá tải | Đợi 20–40 s, mở tab mới |

## 12. Nguồn
Rút từ các dự án làm video thực tế bằng giao diện web của Flow trong 10/2026 (video đọc ngoài hình, phim ngắn nhiều nhân vật, hướng dẫn thao tác tay, chép chuyển động, giới thiệu sản phẩm, quảng cáo dài). Các con số về giá, tốc độ đọc, ngưỡng chặn là đo/quan sát tại thời điểm đó. Chưa tra tài liệu chính thức của nhà cung cấp: cần cập nhật khi tra.
