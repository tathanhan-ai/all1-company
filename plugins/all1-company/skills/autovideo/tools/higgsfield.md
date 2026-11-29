# Higgsfield
Tra cứu lần cuối: 15/10/2026 · Mức tin cậy: chủ yếu từ trang trợ giúp chính thức và trang chủ Higgsfield (đã đọc); giá và tên gói đổi liên tục nên chỉ có nguồn thứ cấp; chưa chạy thực tế.

Mục lục: 1 Là gì · 2 Điều khiển · 3 Đầu vào · 4 Đầu ra · 5 Âm thanh · 6 Nhất quán · 7 Nội dung · 8 Prompt · 9 Chi phí · 10 Khung kiểm · 11 Lỗi · 12 Nguồn

## 1. Là gì, làm được gì
Nền tảng gộp hơn 30 model ảnh/video/âm thanh của nhiều hãng vào một tài khoản và một hệ tín dụng, kèm công cụ riêng của Higgsfield. Vì vậy hồ sơ này chỉ nói phần **riêng của Higgsfield** và cách dùng nền tảng; thông số từng model xem `tools/kling.md`, `tools/seedance.md`, `tools/cong-cu-anh.md`.
- **Model video có mặt** (theo trang trợ giúp): Seedance 2.5 / 2.0 / Fast / Mini, Kling 3.0 / Turbo / Omni / Motion Control / 2.6, Veo, Sora, Wan, Grok Imagine, Minimax Hailuo; trang chủ còn nêu Wan 3.0 "Unlimited" (30 s) và model riêng Higgsfield DoP.
- **Model ảnh**: Soul (2.0 và Soul Cinema, của Higgsfield), Nano Banana, Seedream, GPT Image, Recraft, FLUX, Popcorn (storyboard, sửa nhiều khung liên kết).
- **Công cụ riêng**:
  - Cinema Studio (hiện bản 4.0, chạy trên Seedance 2.5): dựng cảnh điện ảnh có điều khiển máy quay, ống kính, ánh sáng, nhân vật và địa điểm lưu sẵn.
  - DoP: ảnh → video bằng **preset chuyển động camera/hiệu ứng**.
  - Soul ID, Soul Cast, AI Influencer: nhân vật cố định / nhân vật hư cấu.
  - Marketing Studio: từ đường dẫn hoặc ảnh sản phẩm ra quảng cáo, video kiểu UGC, nhiều phiên bản A/B, có lip-sync.
  - Canvas (bảng nút nối các model), Supercomputer (agent nhận mô tả, tự chọn model, giao sản phẩm), Lipsync Studio, Reframe, Personal Clipper.
  - Genjutsu (chuyển chuyển động / đổi chi tiết trong clip), Katana (sửa clip bằng một lệnh), Ads Studio: chỉ thấy tên và mô tả một dòng trên trang chủ, chưa có tài liệu chi tiết.
- Kém/giới hạn: chất lượng phụ thuộc model bên dưới; hàng đợi dài ở model chất lượng cao (nên dùng Turbo cho bản nháp).

## 2. Cách điều khiển
- **Web** (higgsfield.ai): người dùng tự đăng nhập, agent dùng trình duyệt.
- **MCP** cho agent trò chuyện (Claude, ChatGPT dạng plugin, Cursor...): URL `https://mcp.higgsfield.ai/mcp`, thêm làm "custom connector", đăng nhập và cấp quyền trong cửa sổ của Higgsfield, không dùng khóa API.
- **CLI** cho agent mã (Claude Code, Codex, OpenClaw...): `npm i -g @higgsfield/cli`, rồi `higgsfield auth login` (đăng nhập qua trình duyệt do người dùng làm), kỹ năng đi kèm `npx skills add higgsfield-ai/skills`. Lệnh sinh: `higgsfield generate create <model> --prompt "..."` (nguồn thứ cấp còn nêu `model list`, `generate cost`, `account status`, `--json`; chưa kiểm, chạy `higgsfield --help` để xác nhận).
- **Điều kiện**: phải có gói trả phí. Mọi lượt sinh qua MCP/CLI/Canvas/Supercomputer **luôn trừ tín dụng**; các model "Unlimited" và lượt miễn phí chỉ áp dụng trên web. Không có trần chi tiêu tự động: agent phải hỏi người dùng và đọc chi phí trước khi chạy hàng loạt.
- Agent không đọc được tệp đính kèm trong chat; tệp tham chiếu đưa qua cửa sổ tải lên riêng của Higgsfield (MCP). Kết quả xuất hiện trong mục Assets thường trong ~60 s. Hết phiên đăng nhập thì ngắt rồi nối lại connector.
- Chỉ bật các công cụ cần thiết, giữ thao tác tốn tiền sau bước xác nhận.

## 3. Đầu vào hỗ trợ
Phụ thuộc model. Những gì riêng của nền tảng:
- **Cinema Studio 4.0**: tới 50 tham chiếu (ảnh, video, Soul Cast, Elements); chế độ References (clip mới), Forward/Backward Extend (kéo dài, video tải lên ≤ 30 s), Edit Video (sửa vùng). Bản 3.5/3.0 nhận video tải lên ≤ 15 s; 3.0 nhận 9 tham chiếu; 2.5 không nhận video tải lên.
- **DoP**: bắt buộc có ảnh khung đầu (PNG/JPG), không tạo từ chữ thuần; chọn một preset; prompt mô tả cảnh; bật Enhance để model mở rộng prompt.
- **Seedance trên Higgsfield**: 2.0 nhận 9 ảnh + 3 video + 3 âm thanh; 2.5 nhận 30 + 10 + 10; thẻ `@character`, `@style`, `@motion`, `@audio`; có chế độ khung đầu/cuối.
- **Kling trên Higgsfield**: nhiều shot, khung đầu/cuối, Elements, bật/tắt âm thanh; Motion Control nhận ảnh nhân vật + video mẫu (tay phải thấy rõ, không cắt cảnh).
- Nhiều ảnh tham chiếu cho ảnh: tùy model (Nano Banana mạnh về tham chiếu sản phẩm/nhân vật).

## 4. Đầu ra
- Seedance 2.5: 4–30 s, tới 1080p ở gói Pro/Plus trở lên, **không có ở gói thấp nhất**; 2.0: 4–15 s, 480p–4K; Kling 3.0/Omni: 3–15 s tới 4K; Turbo tới 1080p; Motion Control 3–30 s. DoP: 3 hoặc 5 s. Qua CLI trang giới thiệu ghi video tới 15 s, ảnh tới 4K: kiểm từng model.
- Tỉ lệ video: 9:16, 16:9, 1:1, 4:3, 3:4, 21:9 tùy model; có "auto" theo ảnh vào; Edit → Reframe để đổi khung clip đã xong.
- **Watermark**: tài khoản miễn phí có dấu nhìn thấy trên mọi lượt sinh; mọi gói trả phí không có dấu cho lượt sinh mới (clip cũ có dấu vẫn giữ, phải sinh lại). Dấu nhận diện AI vô hình vẫn còn. Không bán riêng việc gỡ dấu; cách hợp lệ là nâng gói.

## 5. Âm thanh và thoại
- Âm thanh gốc có ở Seedance, Kling 3.0/2.6, Veo, Cinema Studio 2.5 trở lên (thoại, tiếng động, nhạc trong cùng lượt). Công tắc âm thanh ở Seedance không đổi chi phí.
- Công cụ âm thanh: Text to Speech, Voice Change, **Translate** (18 ngôn ngữ, chưa xác nhận có tiếng Việt), giọng sẵn nam/nữ, nhân bản giọng từ mẫu MP3/WAV, thanh trượt cảm xúc; lồng tiếng/dubbing video.
- Lip-sync: ảnh → video (Veo 3.1, Kling Lipsync, Kling Avatars 2.0, Higgsfield Speak 2.0, Wan Speak, Infinite Talk) và video → video (Kling, Sync Lipsync). Nhập lời vào ô "Audio text" hoặc tạo giọng trước.
- Tiếng Việt: phụ thuộc model bên dưới; xem `tools/kling.md` và `tools/seedance.md` (chưa kiểm).

## 6. Nhất quán nhân vật / vật thể
- **Soul ID**: huấn luyện từ ảnh của một người: tối thiểu 20, tối đa 80 ảnh (nhiều góc, nét mặt, ít nhất một ảnh toàn thân, ảnh gần đây, không kính râm/mũ/khăn che mặt/ảnh nhóm). Huấn luyện vài phút. Dùng trong model Soul và trong Seedance qua Elements. Một Soul ID là một người; nhiều nhân vật nhất quán thì dùng Elements. Kết quả "rõ ràng là cùng một người" chứ không giống từng điểm ảnh. Chỉ tải ảnh của chính mình hoặc người đã cho phép. Một nguồn thứ cấp báo Soul ID chưa dùng được với Kling Motion Control (chưa kiểm).
- **Soul Cast / AI Influencer**: tạo nhân vật hư cấu (không có thật) ngay trong nền tảng; Cinema Studio 2.5 dùng tối đa 3 Soul Cast.
- **Elements** (từ Cinema Studio 3.5, theo dự án, dùng lại giữa các dự án): nhân vật, địa điểm, đạo cụ lưu sẵn, gọi bằng `@`. `@character` chỉ giữ nhất quán trong một lượt; Elements giữ qua nhiều lượt.
- **Soul Cinema**: ảnh cận cảnh điện ảnh, hợp làm khung đầu cho Kling/Seedance; có Soul HEX để khóa bảng màu.
- Hay trôi: ảnh huấn luyện yếu, đổi phong cách mạnh, góc lạ.

## 7. Giới hạn nội dung và bộ lọc
- Bộ lọc chạy hai tầng (lúc nhập prompt và lúc tải ảnh) cộng bộ lọc riêng của hãng model bên dưới. Hay bị cờ nhầm: đồ bơi, thể thao, hình y khoa/giải phẫu, ảnh tham chiếu mơ hồ, câu chữ nhập nhằng. Chặn bản quyền khi có nhân vật có bản quyền, tên thương hiệu, thương hiệu đội thể thao, tên họa sĩ còn sống làm "phong cách" (tóm từ trang trợ giúp qua tìm kiếm; trang gốc không mở được trong lúc tra).
- Đổi hướng hợp lệ: mô tả diện mạo bằng từ trung tính thay cho tên nhân vật/thương hiệu, đổi ảnh tham chiếu có bố cục rõ hơn, bỏ từ nghe nhạy cảm, hoặc thử model khác (ngưỡng mỗi hãng khác nhau). Lượt sinh lỗi thường được hoàn tín dụng tự động (xem Manage Account → Usage); nếu không, liên hệ hỗ trợ kèm mã lượt sinh.
- Dùng Soul ID chỉ với người đã cho phép.

## 8. Cách viết prompt
- Viết theo model được chọn (xem hồ sơ model đó); Higgsfield tự thêm tùy chọn như Enhance hoặc để agent tự chọn model.
- **DoP**: prompt tả cảnh, preset quyết định chuyển động máy. Nhóm preset: Effects (hiệu ứng), Basic Camera Control, Epic Camera Control, Catch the Pulse, New/Trending, Mix (kết hợp). Tên preset cụ thể (ví dụ Dolly In, FPV Drone, 360 Orbit) lấy từ nguồn thứ cấp: đọc danh sách thật trong giao diện.
- **Cinema Studio**: đặt thông số thay vì chỉ dùng chữ: thân máy (35mm, 8mm, DV), ống kính (sắc nét tới anamorphic, cổ điển), khẩu độ, chuyển động (POV, Robot Arm, Helicopter...), thể loại, thời kỳ, nhịp, bảng màu, ánh sáng. Bản 2.0: tạo ảnh anh hùng trước rồi "Use as ref for video"; một shot xếp tối đa 3 chuyển động camera. Bản 3.5: có thể nhờ agent tách kịch bản thành các shot với thông số điền sẵn.
- **Soul/Soul Cinema**: tả cảnh, chủ thể, tâm trạng; khi gắn ảnh tham chiếu thì ô prompt bị khóa.
- Luôn thêm câu loại trừ (không phụ đề, không chữ) nếu model có xu hướng tự thêm.

## 9. Chi phí và hạn mức
- Đơn vị: tín dụng; chi phí hiện trên nút Generate trước khi xác nhận, thay đổi theo model, độ phân giải, độ dài; mỗi ảnh trong lô 2–4 tính riêng.
- Tín dụng gói hết hạn cuối kỳ (không cộng dồn); gói nạp thêm và tự nạp hết hạn sau 90 ngày; lượt lỗi thường được hoàn; không dùng tín dụng khi chưa có gói đang hoạt động.
- Gói: tên và mức đổi nhiều lần trong 2026. Nguồn thứ cấp mới nhất (tháng 8/2026): Basic khoảng 9 USD/tháng, 120 tín dụng; Pro khoảng 29 USD/tháng, 600–900 tín dụng; Max khoảng 79 USD/tháng, 1.800–5.400 tín dụng; gói nhóm tính theo ghế. Trang trợ giúp chính thức không nêu giá. Không dựa vào con số này, đọc trang giá thật.
- **Unlimited models**: gói trung và cao; chỉ áp dụng trên web, chạy hàng đợi thường, có quy tắc dùng hợp lý cấm tự động hóa/kịch bản, chia sẻ tài khoản, bán lại; mua lẻ ở Marketplace; danh sách model và thời hạn xem ở trang giá. Vì vậy agent không điều khiển trình duyệt để chạy hàng loạt model Unlimited: hoặc đi qua MCP/CLI (tốn tín dụng, có kiểm soát), hoặc để người dùng tự thao tác từng lượt trên web.
- Ví dụ giá (nguồn thứ cấp, dễ cũ): clip Seedance 2.0 5 s 720p khoảng 22–23 tín dụng.

## 10. Khung kiểm khả năng thực tế (0 chi phí trước)
1. Người dùng đăng nhập (hoặc `higgsfield auth login`); đọc gói, số dư tín dụng, mục Usage; kiểm có phải gói trả phí (MCP/CLI cần).
2. Mở trang giá: ghi tên gói hiện tại, các model Unlimited kèm hạn.
3. Mở bộ chọn model của Video và Image; ghi model nào có, và Seedance 2.5 / Cinema Studio 4.0 / Kling 3.x có trong gói không.
4. Với từng model định dùng: ghi độ dài, độ phân giải, tỉ lệ, số tham chiếu; đọc chi phí trên nút Generate (không bấm).
5. Mở danh sách preset DoP và ghi tên thật; mở Cinema Studio xem thông số máy quay có.
6. Kiểm Soul ID/Elements đã có sẵn trong tài khoản; không huấn luyện mới khi chưa được người dùng xác nhận (tốn tín dụng và cần ảnh hợp lệ).
7. Có CLI: `higgsfield --help`; thử một ảnh nhỏ giá thấp để xác nhận quy trình MCP/CLI trả file xem được.
8. Ghi thành "bảng khả năng hôm nay".

## 11. Lỗi hay gặp và cách xử lý
| Triệu chứng | Nguyên nhân thường gặp | Xử lý |
|---|---|---|
| MCP/CLI báo lỗi quyền hoặc hết phiên | Phiên đăng nhập hết hạn | Ngắt và nối lại connector / đăng nhập lại |
| Tạo qua agent vẫn bị trừ tín dụng dù gói có "Unlimited" | Unlimited chỉ cho web | Dùng web cho model Unlimited, hoặc tính tín dụng |
| Không thấy Seedance 2.5 | Gói thấp nhất không có | Nâng gói hoặc dùng Seedance 2.0 |
| Bị cờ nội dung | Mục 7 | Mô tả trung tính, đổi ảnh/model |
| Clip miễn phí có dấu | Tài khoản miễn phí | Sinh lại bằng gói trả phí |
| Soul ID không giữ được mặt ở một số công cụ | Gắn với model huấn luyện; có thể không dùng được ở mọi công cụ | Kiểm trong giao diện; dùng Elements |
| Chờ rất lâu | Hàng đợi model chất lượng cao | Dùng Turbo/Fast cho nháp; báo hỗ trợ nếu kẹt quá lâu |

## 12. Nguồn (tra ngày 15/10/2026)
- higgsfield.ai (trang chủ, /cli); higgsfield.ai/creator-hub/help-center: Cinema Studio, Which tool, Which model, DoP, Soul ID, Seedance, Kling, lip-sync/voiceover, credits, Unlimited models, watermark, tích hợp agent (chính thức).
- Giá và tên gói: usagepricing.com, pricingsaas.com, blog.segmind.com (thứ cấp). Nội dung cờ NSFW/bản quyền: tóm từ trang trợ giúp qua tìm kiếm.
Mức tin cậy: cao với danh sách công cụ, cách kết nối agent, quy tắc tín dụng/watermark; trung bình với số liệu từng model qua Higgsfield; thấp với giá gói.
