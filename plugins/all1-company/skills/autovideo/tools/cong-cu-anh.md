# Công cụ tạo ảnh (khung đầu, ảnh nhân vật, ảnh sản phẩm)
Tra cứu lần cuối: 15/10/2026 · Mức tin cậy: hỗn hợp, ghi rõ từng mục; Gemini và OpenAI đọc từ tài liệu chính thức của hãng, các công cụ còn lại chủ yếu từ nguồn thứ cấp; chưa chạy thực tế.

Mục lục: 1 Chọn theo việc · 2 Bảng so sánh · 3 Ghi chú từng công cụ · 4 Điều khiển · 5 Giữ nhân vật · 6 Chữ trong ảnh · 7 Nội dung · 8 Prompt · 9 Chi phí · 10 Khung kiểm · 11 Lỗi · 12 Nguồn

Tên model ảnh đổi mỗi vài tháng (riêng họ Gemini ra bốn bản trong 2026). Hồ sơ này cho biết **họ công cụ** và điểm cần kiểm; luôn chạy mục 10 để biết tên và mức hiện hành.

## 1. Chọn theo việc
- **Ảnh nhân vật/khung đầu cần giữ giống ảnh tham chiếu** và có nhiều ảnh vào: họ Gemini (Nano Banana) hoặc GPT Image; cả hai có tài liệu rõ về nhiều ảnh tham chiếu.
- **Ảnh có chữ** (poster, bao bì, biển hiệu): GPT Image hoặc Gemini; kiểm chữ tiếng Việt có dấu bằng một ảnh thử (mục 6).
- **Ảnh phong cách/nghệ thuật, không cần giống ảnh gốc từng chi tiết**: Midjourney.
- **Cần API ổn định, tự động hóa nhiều ảnh**: Gemini API, OpenAI API, BFL (FLUX), BytePlus (Seedream).
- **Ảnh liền mạch với công cụ video đang dùng**: Kling Image (cùng tài khoản Kling), Soul trong Higgsfield, Seedream trong Dreamina; đỡ phải chuyển tài khoản.
- Muốn chắc: tạo cùng một yêu cầu ở hai công cụ, người dùng chọn.

## 2. Bảng so sánh (tại thời điểm tra)
| Họ / bản hiện hành | Nhiều ảnh tham chiếu | Giữ nhân vật | Chữ trong ảnh | Tỉ lệ / độ phân giải | Điều khiển |
|---|---|---|---|---|---|
| **Gemini "Nano Banana"** 2.1 (khuyến nghị), Pro (cao cấp), 2 Lite (rẻ, nhanh) | Tổng tới 14: 2.1 nhận 10 vật + 4 nhân vật; Pro nhận 6 vật + 5 nhân vật + 3 phong cách (bảng gốc bị làm phẳng, kiểm lại) | Có chế độ nhân vật; sửa nhiều lượt giữ phần còn lại | Tốt, đa ngôn ngữ (theo hãng); 2.1 "rõ hơn" | 1K/2K/4K (Lite chỉ 1K); nhiều tỉ lệ gồm 1:1, 3:2, 2:3, 3:4, 4:3, 4:5, 5:4, 9:16, 16:9, 21:9 | App Gemini (2 miễn phí, 2.1 cần gói Google AI), Gemini API (trả phí), nền tảng khác |
| **OpenAI GPT Image** 2.5 (`flare` nhanh, `sunburst` chính xác khi sửa), `gpt-image-2` còn dùng | Nhiều ảnh ở lệnh sửa; có mặt nạ | Hãng nói giữ chủ thể từ ảnh tham chiếu tốt hơn; tài liệu vẫn cảnh báo khó giữ nhân vật qua nhiều lượt | Cải thiện, vẫn khó đặt chữ chính xác vị trí | Cạnh bội của 16, ≤ 3840 px, tỉ lệ ≤ 3:1; trên 2560×1440 là thử nghiệm; nền trong suốt PNG/WebP | ChatGPT, API (có thể cần xác minh tổ chức) |
| **Midjourney** V8.x (V8.1 mặc định từ tháng 6/2026; một nguồn nói V8.2 từ cuối tháng 7) | Ảnh gợi ý + trọng số, style reference, moodboard; Omni/Character Reference: nguồn mâu thuẫn, nhiều nguồn nói chỉ V7 | Yếu hơn các công cụ trên nếu không có Omni Reference | Tốt hơn trước nếu đặt chữ trong ngoặc kép | `--hd` gốc 2K | Web midjourney.com; không thấy API chính thức, chỉ bên bán lại |
| **FLUX** (BFL): FLUX.2 (pro/flex/klein/dev) và FLUX 3 Image (ra 1/10/2026 theo nguồn thứ cấp) | FLUX.2: tới 10 (thứ cấp); FLUX 3 Image: tới 10 | Chưa thấy tài liệu riêng về giữ nhân vật | Có cải thiện (chủ yếu qua demo của hãng) | FLUX 3 Image gốc ~5456×3072; FLUX.2 ~4 MP | API và playground của BFL, MCP |
| **Seedream** (ByteDance) 5.0 Lite và 5.0 Pro | Lite tới 14; Pro tới 10 (thứ cấp) | Chưa có tài liệu riêng | Quảng bá đa ngôn ngữ; chưa kiểm | Lite 2K–4K; Pro 1K–2K | BytePlus ModelArk API, Dreamina, Higgsfield |
| **Kling Image** 3.0 / 3.0 Omni | Tới 10 ảnh/element | Chế độ "series" tạo chuỗi 4–6 khung nhất quán | Chưa tài liệu hóa độ tin cậy | 2K/4K gốc | Web Kling (cùng tài khoản video), API |
| **Higgsfield Soul** 2.0 / Soul Cinema | 1 ảnh tham chiếu (khóa ô prompt) + Soul ID | Mạnh nhất cho một người cố định (xem `tools/higgsfield.md`) | Không nêu | Tùy chọn trong giao diện | Web, MCP, CLI |
Ideogram và Recraft hay được khuyên cho chữ/vector (nguồn thứ cấp); chưa tra tài liệu.

## 3. Ghi chú từng công cụ
- **Gemini**: ID hiện hành `gemini-nano-banana-2.1`; `gemini-3-pro-image` (Pro); `gemini-3.1-flash-lite-image` (Lite). `gemini-3.1-flash-image` (bản 2) đã bị đánh dấu ngừng từ tháng 10/2026 (chưa ngày tắt); các ID "preview" cũ đã ngừng; Imagen 4 ngừng từ tháng 8/2026. Chế độ "suy nghĩ" luôn bật, tìm kiếm Google/ảnh làm tư liệu có sẵn. Mọi ảnh có SynthID vô hình; app thêm dấu hiệu AI nhìn thấy (tham khảo mục 4 để xử lý hợp lệ). API không có bậc miễn phí cho ảnh.
- **GPT Image**: sửa ảnh với nhiều ảnh vào (`image[]` trong API sửa). Không có `input_fidelity` ở `gpt-image-2`. Chất lượng `low` đến `max`; một lượt phức tạp có thể ~2 phút. Có thể cần xác minh tổ chức.
- **Midjourney**: giá trị mạnh là gu thẩm mỹ. Với agent: chỉ điều khiển qua web bằng trình duyệt do người dùng đăng nhập; không dùng dịch vụ bán lại API không chính chủ khi chưa hỏi người dùng (rủi ro về điều khoản và tài khoản).
- **FLUX 3 Image**: bố cục bằng JSON các vùng (mỗi vùng có id, mô tả, toạ độ chuẩn hóa 0–1000 theo thứ tự trên, trái, dưới, phải); sửa một vùng bằng cách gửi lại id; vùng còn lại giữ nguyên. Mới ra, nên thử trước khi dựa vào.
- **Seedream 5.0 Pro**: mã `seedream-5-0-pro-260628` trên ModelArk, không hỗ trợ xuất chuỗi/stream; ảnh tham chiếu ≤ 30 MB mỗi ảnh, nhận nhiều định dạng thông dụng. Chủ yếu từ nguồn thứ cấp.
- **Kling Image 3.0 Omni**: gọi `@element` như ở video; có chế độ chuỗi nhiều khung theo storyboard.

## 4. Cách điều khiển
- **App web** (Gemini, ChatGPT, Midjourney, Dreamina, Kling): người dùng tự đăng nhập; agent dùng trình duyệt, tải ảnh về thư mục dự án và đặt tên có số thứ tự. Tải bằng nút của công cụ. Ảnh từ app Gemini có thêm dấu AI nhìn thấy: dùng bản xuất không dấu nếu gói/API có, không thì cắt/zoom nhẹ hoặc phủ logo riêng.
- **API**: Gemini (khóa từ Google AI Studio), OpenAI (khóa tổ chức), BFL (khóa + nạp tín dụng), BytePlus (khóa ModelArk). Khóa do người dùng tự đặt vào biến môi trường; agent không nhập khóa vào chat hay ghi vào file dự án.
- **MCP/CLI**: Higgsfield (xem `tools/higgsfield.md`); BFL có MCP cho Claude/Cursor.
- Ảnh tạo qua API thường trả URL tạm (ví dụ ~24 giờ ở BytePlus) → tải ngay.

## 5. Giữ nhân vật và sản phẩm qua nhiều ảnh
1. Tạo **ảnh neo** (thân trên + toàn thân, nền trơn, ánh sáng đều), người dùng duyệt.
2. Từ ảnh neo, tạo các góc/biểu cảm cần dùng bằng cách đưa ảnh neo làm tham chiếu và **nhắc lại phần bất biến** trong prompt ("cùng áo xanh, cùng tóc, không thiết kế lại").
3. Mỗi khung đầu cho clip video sinh từ ảnh neo + mô tả cảnh; nếu công cụ có nhân vật lưu sẵn (Soul ID, Elements, Element của Kling) thì đăng ký sau bước 1.
4. Gắn nhãn ảnh trong prompt: "Ảnh 1: nhân vật; Ảnh 2: sản phẩm; đặt sản phẩm vào tay nhân vật Ảnh 1".
5. Đừng nhồi nhiều ảnh: nhiều ảnh cùng vai trò làm lệch; mỗi ảnh một việc.
Dễ trôi: logo nhỏ, hoa văn, chữ trên áo, số ngón tay, màu da đổi theo ánh sáng.
Khung đầu cho video: tỉ lệ khớp tỉ lệ video (9:16 hay 16:9), mỗi cạnh ≥ 300 px, chủ thể có chỗ để chuyển động, bàn tay/cơ thể thấy rõ nếu sau đó dùng chuyển chuyển động, không chữ nhỏ.

## 6. Chữ trong ảnh
- Gemini, GPT Image, Kling nói có sinh chữ đọc được; Midjourney V8 cải thiện nếu chữ nằm trong ngoặc kép; FLUX có cải thiện (demo của hãng).
- **Chữ tiếng Việt có dấu chưa thấy nguồn nào xác nhận**: ảnh thử trước (mục 10). Nếu sai dấu, đừng bắt model vẽ chữ; tạo ảnh không chữ rồi thêm chữ ở bước dựng (Remotion/ffmpeg), vì chữ thêm sau luôn đúng và sửa được.
- Giữ chữ ngắn; ghi nguyên văn trong ngoặc kép, vị trí, cỡ, màu; yêu cầu "chỉ xuất hiện một lần, không thêm ký tự".

## 7. Giới hạn nội dung và bộ lọc
Hay bị chặn hoặc từ chối: người nổi tiếng/chính trị, khuôn mặt người thật khi dùng làm đầu vào ở một số nền tảng, nhân vật và thương hiệu có bản quyền, nội dung tình dục, bạo lực chân thực, nội dung có trẻ em ở bối cảnh nhạy cảm. Trên một số nền tảng cả ảnh người AI quá giống người thật cũng bị quét.
Đổi hướng hợp lệ: nhân vật hư cấu mô tả chung, ảnh chính người dùng hoặc người đã đồng ý, mô tả diện mạo thay vì tên thương hiệu/nhân vật, cảnh gợi thay vì cận cảnh. Ảnh AI của các hãng lớn mang dấu nhận diện vô hình (SynthID, C2PA...); để nguyên, đừng tìm cách gỡ.

## 8. Cách viết prompt ảnh
- Cấu trúc chung: **bối cảnh → chủ thể → chi tiết (trang phục, chất liệu, ánh sáng) → bố cục/góc máy → ràng buộc** ("không chữ", "không logo"). Nêu mục đích ("ảnh quảng cáo", "khung đầu video 9:16") để model chọn độ hoàn thiện.
- Ảnh có người nên có: tuổi, dáng, trang phục, biểu cảm, tư thế, ánh sáng, độ cao máy. **Muốn "ảnh thật như điện thoại chụp": đừng tả ống kính hay thông số máy** (85mm, f/1.4, 8K làm ra ảnh studio); tả người, ánh sáng phẳng đời thường, hậu cảnh nét có tên vật, và dùng khung `phong-cach/khung-prompt-anh-chan-that.md` + `references/13-anh-nhan-vat-chan-that.md`. Công thức đó rút từ Nano Banana (Flow, Gemini): với GPT Image, Midjourney, FLUX, Seedream, Kling Image, Soul thì thử MỘT ảnh rồi ghi kết quả vào bảng mục 8 của `phong-cach/chan-that-dien-thoai.md`.
- Ảnh đa tham chiếu: đánh nhãn theo thứ tự ("Ảnh 1...", "Ảnh 2...") và nói chúng tương tác thế nào.
- Gemini: sửa nhiều lượt trong cùng một cuộc hội thoại để giữ phần chưa đổi. GPT Image: để mặt nạ và nhắc "giữ nguyên phần còn lại". FLUX 3: dùng danh sách vùng JSON khi cần đặt vị trí chính xác.
- Ngôn ngữ prompt: Gemini và GPT Image đọc được tiếng Việt, nhưng chi tiết hình nên viết tiếng Anh cho ổn định; chữ cần hiện trong ảnh giữ nguyên tiếng gốc (chưa kiểm).
- Ví dụ ngắn: `Ảnh 1 là nhân vật. Chụp cận cảnh nửa người, nhân vật Ảnh 1 cầm hộp trà (Ảnh 2) bên cửa sổ, ánh sáng sáng sớm mềm, khung dọc 9:16, không chữ, không logo, giữ nguyên áo và tóc.`

## 9. Chi phí và hạn mức
- Gemini API (tại thời điểm tra, mỗi ảnh): 2.1 khoảng 0,034 USD (1K), 0,050 (2K), 0,113 (4K); Pro 0,134 (1K/2K), 0,24 (4K); Batch bằng nửa giá. Không có bậc miễn phí cho ảnh qua API. App Gemini: bản 2 miễn phí có giới hạn lượt, 2.1 cần gói Google AI.
- OpenAI: tính theo token đầu ra (khoảng 30 USD mỗi triệu token theo nguồn thứ cấp); ChatGPT có bậc miễn phí giới hạn.
- BFL: nạp tín dụng; FLUX 3 Image giá giới thiệu thấp tới đầu tháng 10/2026, sau đó tăng (nguồn thứ cấp). Seedream: tính theo ảnh (Lite khoảng 0,035 USD theo blog), Pro chưa rõ. Midjourney: gói thuê bao theo tháng. Đọc trang giá thật trước khi chạy hàng loạt.

## 10. Khung kiểm khả năng thực tế (0 chi phí trước)
1. Hỏi người dùng đang có công cụ nào: tài khoản app nào, khóa API nào. Chỉ kiểm cái có.
2. App: mở giao diện, ghi model đang chọn và các model khác chọn được, số ảnh tham chiếu tải lên được, tùy chọn tỉ lệ/độ phân giải, hạn mức lượt còn lại nếu có.
3. API: gọi lệnh liệt kê model (thường không tốn tiền; chưa kiểm cho từng hãng) để thấy tên model khả dụng hôm nay; đối chiếu bảng mục 2, ghi tên mới.
4. Đọc trang giá/tài khoản để biết số dư và mức giá mỗi ảnh theo độ phân giải.
5. Một ảnh thử nhỏ (1K, giá khoảng vài cent nếu trả phí): 2 ảnh tham chiếu + một câu chữ tiếng Việt có dấu + tỉ lệ 9:16. Đo: tỉ lệ ra đúng không, nhân vật giống không, chữ đúng dấu không, có dấu AI nhìn thấy không.
6. Ghi thành "bảng khả năng hôm nay".

## 11. Lỗi hay gặp và cách xử lý
| Triệu chứng | Nguyên nhân thường gặp | Xử lý |
|---|---|---|
| Sai dấu/chữ lạ trong ảnh | Model vẽ chữ tiếng Việt chưa tốt | Tạo ảnh không chữ, thêm chữ ở bước dựng |
| Nhân vật lệch giữa các ảnh | Không có ảnh neo, hoặc không nhắc bất biến | Mục 5 |
| Ảnh ra sai tỉ lệ so với video | Tỉ lệ để mặc định | Chọn tỉ lệ rõ khi tạo; kiểm kích thước thật |
| Model báo ngừng hoạt động / không tìm thấy | Tên model đã đổi hoặc bị ngừng | Liệt kê model (mục 10), dùng tên mới |
| Bị chặn nội dung | Mục 7 | Mô tả trung tính, nhân vật hư cấu |
| Mặt/tay méo | Khung hình quá xa, nhiều người | Khung gần hơn, ít nhân vật, tạo lại |
| Chờ rất lâu | Chất lượng cao hoặc giờ cao điểm | Dùng bản nhanh cho nháp, bản cao cấp cho ảnh chốt |

## 12. Nguồn (tra ngày 15/10/2026)
- ai.google.dev/gemini-api/docs (image-generation, pricing, changelog); gemini.google/overview/image-generation (chính thức).
- developers.openai.com (guides/image-generation, models/gpt-image-2, cookbook image prompting); openai.com/index/introducing-chatgpt-images-2-5 không mở được, dùng bản tin thứ cấp về ChatGPT Images 2.5.
- docs.bfl.ai (trang chính; trang riêng FLUX 3 không mở được) và techtimes.com (FLUX 3 Image); the-decoder.com, hedra.com (FLUX.2).
- Midjourney: the-decoder.com, blakecrosley.com, atlascloud.ai (thứ cấp; trang tài liệu Midjourney không mở được).
- Seedream: mer.vin, cometapi.com, dreamina.capcut.com. Kling Image 3.0: kling.ai/quickstart. Higgsfield: help center.
Mức tin cậy: cao với Gemini và OpenAI (tài liệu hãng); trung bình với Kling Image, Seedream, FLUX; thấp với Midjourney (nguồn mâu thuẫn, không có tài liệu chính thức đọc được).
