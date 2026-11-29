# Nhân vật giới thiệu đồ vật thật trong bối cảnh hợp sản phẩm

Mục lục: 1 Là gì · 2 Nhận biết · 3 Cấu trúc, nhịp · 4 Chia clip · 5 Khả năng công cụ · 6 Kịch bản · 7 Prompt · 8 Rủi ro · 9 Hậu kỳ · 10 Dự toán

## 1. Dạng này là gì, khi nào dùng
Một nhân vật AI đứng trong bối cảnh hợp với sản phẩm (đồ gia dụng trong bếp, đồ chăm sóc cá nhân trong phòng tắm...) và giới thiệu một món đồ THẬT: cầm, chạm, mở, chỉ đúng chỗ đang nói. Có chữ làm nổi bật từ khóa, hiệu ứng âm thanh và nhạc.
Là dạng lai: nhân vật nói liền một take (như `formats/nguoi-mau-thoi-trang.md` biến thể B) + sản phẩm là đồ cứng cần giữ đúng hình (nắp, quai, nút, tem, logo).
Dùng khi người dùng có ảnh thật của sản phẩm và thông tin về nó (ghi chú, hoặc một file âm thanh/lời giới thiệu của hãng). Không cần video mẫu. Mục tiêu: bán hàng, giới thiệu tính năng, kéo vào giỏ hàng.
Không dùng khi sản phẩm không có ảnh thật đủ góc (công cụ sẽ bịa hình dạng), hoặc khi cần chứng minh kết quả sử dụng thật bằng quay thật.

## 2. Nhận biết khi xem video mẫu
- Người nói thân mật như nhân viên bán hàng, đứng sau mặt bàn/quầy, camera cố định, một bối cảnh.
- Tay chạm vào sản phẩm đúng lúc nhắc đến bộ phận đó (nhấc quai, mở nắp, ấn nút); sản phẩm luôn rõ trong khung.
- Thẻ chữ ngắn (từ khóa) hiện ở góc hình khi nhắc đến tính năng; SFX nhẹ khi thẻ hiện; nhạc nền nhẹ.
- Dọc 9:16, 30–35 s, khoảng 4 thẻ chữ mỗi 10 s.

## 3. Cấu trúc và nhịp
- 9:16, 30–35 s. Ví dụ đã chạy: 4 clip 8 + 8 + 8 + 10 s (≈ 34 s thô, còn 31–34 s sau rút lặng).
- Khung: **clip 1** hook + nhận diện sản phẩm (màu/biến thể, điểm thấy ngay như quai xách) → **clip 2** cấu tạo hay (nắp, bộ phận nhiệt...) → **clip 3** điểm mạnh nhất (chất liệu, bộ phận chính) → **clip 4** điều khiển, dung tích, dùng được cho gì, câu chốt kêu gọi.
- Mỗi clip 1–2 tính năng, 7–8 động tác nối nhau, mỗi động tác gắn với từ đang nói. Cử động liên tục, đổi mỗi ~0,6–1 s, có lý do.
- Camera cố định ngang ngực, không zoom, khung từ đầu tới hông + mặt bàn (đầu ~1/5 chiều cao khung), nhân vật hướng camera ≤ 30°, không xoay lưng. Vì sao: xoay ngang làm méo; sản phẩm chỉ xoay trong phạm vi các ảnh thật có (mặt trước, 3/4, mở nắp, bên trong).
- Muốn xem chi tiết thì đưa sản phẩm lại gần ống kính, không zoom số (nguồn độ phân giải thấp sẽ mờ).
- Chữ: ~14 thẻ trong 34 s, mỗi thẻ ~1,5–2 s, 1–2 thẻ "hero" cho điểm mạnh nhất.
- Kết: giữ khung cuối ~1,2 s để hợp âm nhạc chốt ngân qua lúc nói xong.

## 4. Cách chia cảnh/clip
- Một clip = một cụm tính năng + một hành động cơ khí chính (mở nắp, nhấc bộ phận, đặt lại), mỗi động tác cơ khí ≤ ~2 s, sản phẩm luôn trong khung ở góc gần giống ảnh thật. Ít động tác cơ khí = ít méo.
- Nối liền: khung cuối clip n = khung đầu clip n+1. NHƯNG cuối clip công cụ có thể làm đồ "dịch chuyển/biến mất" (ví dụ nắp đang mở bỗng đóng): xem clip tới cuối; nếu hỏng thì cắt clip ở khung còn đúng, lấy chính khung đó làm khung đầu clip kế (prompt ghi "the lid stays open the whole clip, never closes or disappears"), bỏ câu nói bị cắt khỏi lời. Cách này không tốn thêm clip.
- Hai biến thể (hai màu) cùng bàn: chọn một "sản phẩm chính" chịu mọi động tác, cái kia đứng yên cạnh (tránh công cụ trộn hai sản phẩm).
- Cận chi tiết (chữ, logo, tem): chèn ảnh thật (chuyển động nhẹ) thay vì nhờ công cụ vẽ, vì công cụ vẽ chữ trên đồ vật sai nhẹ (tên hãng lệch chữ).
- Kế hoạch dự phòng nếu động tác cơ khí hỏng: bỏ động tác đó; hoặc đưa sản phẩm vào làm "thành phần tham chiếu" cùng nhân vật lưu sẵn (nếu công cụ có); hoặc chỉ nói về bộ phận đó và chèn ảnh thật.

## 5. Khả năng cần có ở công cụ
(Thoại khớp môi bằng ngôn ngữ của bạn là điều kiện loại trừ sớm: nhiều công cụ không hỗ trợ. Kiểm `tools/<công cụ>.md` mục 5 và bằng một clip thử. Không hỗ trợ thì làm clip câm + lồng tiếng: bỏ phần lời nói/narrator khỏi prompt video, xem `references/06-ke-hoach-san-xuat.md` mục 3.)
Bắt buộc:
- [ ] Tạo ảnh với nhiều ảnh tham chiếu trong cùng lần (nhân vật 1–2 ảnh + sản phẩm thật 2–3 ảnh, ≥ 4)
- [ ] Ảnh khung đầu → video, 9:16
- [ ] Tiếng nói tiếng Việt tự sinh trong clip, môi khớp
- [ ] Clip 8–10 s
Nên có:
- [ ] Nhiều ứng viên ảnh khung đầu mỗi lần (chọn ảnh có logo/tem/nút đúng)
- [ ] Khung cuối hoặc cách tải ảnh khung cuối của clip trước làm khung đầu clip sau
- [ ] Nhân vật lưu sẵn; chế độ tham chiếu thành phần (sản phẩm + nhân vật)
- [ ] Xuất không dấu chìm của công cụ
Không cần: nhiều shot trong một clip; chuyển chuyển động từ video mẫu.
Phía dựng (cần trong `remotion-kit/` + `scripts/`): vẽ lớp chữ trong suốt, tạo nhạc/SFX, chỉnh màu, phiên âm có mốc từ.

## 6. Khung kịch bản
**Bước 0, hồ sơ sản phẩm (hỏi người dùng nếu thiếu)**: chỉ có hai nguồn được phép lấy thông tin để nói: lời/ghi chú người dùng đưa và ảnh thật. Lập bảng: ý (diễn đạt lại) · chắc chắn? · nguồn. Việc phải xác nhận trước khi viết: các con số (khối lượng, kích thước, dung tích); lệch giữa các ảnh (ví dụ màu bên trong ở ảnh này khác ảnh kia); cách đọc tên hãng/mã; màu hoặc phiên bản làm chính; câu kêu gọi; có nói giá/khuyến mãi không (mặc định: không giá, không số lượng, không bảo hành, không "nhà mình dùng"). Kích thước thật cần để nhân vật cầm/bưng đúng tỉ lệ.
Nếu nguồn là file âm thanh: phiên âm hay sai tên riêng và từ chuyên (ví dụ "quai" thành "quay", "vung" thành "vùng"); sửa tay và hỏi lại. File âm thanh chỉ để lấy thông tin, không dùng làm giọng, không chép nguyên văn.
**Lời**: diễn đạt lại thân mật như người bán đang nói với khách; thêm chỉ chi tiết nhìn thấy trên ảnh; sáng tạo bằng giọng, tình huống, câu đệm, không thêm tính năng. Viết số thành chữ, bỏ mã sản phẩm dài khỏi lời (chỉ tên hãng) để đủ chỗ nói. ≤ ~34 chữ/clip 8 s, ≤ ~43 chữ/clip 10 s.
Ví dụ trung tính (máy xay sinh tố, hai màu):
| Clip | Lời | Hành động theo nhịp |
|---|---|---|
| 1 (8 s) | "Chị em ơi, sáng nào cũng vội thì phải có em này đấy! Máy xay có hai màu, trắng kem và xanh bạc hà. Quai cầm chắc tay, nhấc đi đâu cũng dễ." | chống hông nghiêng đầu → vẫy tay → tay vuốt về máy trắng rồi máy xanh → nắm quai máy xanh nhấc lên vài phân → đặt xuống, cười |
| 2 (8 s) | "Cối xay dày, ít ồn. Nắp khóa hai lớp, lắc mạnh cũng không văng." | mở nắp, chỉ vào gioăng → đóng, khóa → lắc nhẹ cả cối |
| 3 (8 s) | "Lưỡi dao bốn cánh xay mịn cả đá. Nhìn đáy này, gọn mà chắc nhé!" | nhấc cối lại gần camera → nghiêng cho thấy lưỡi dao → gõ nhẹ thành cối |
| 4 (10 s) | "Chỉ hai nút thôi, ai cũng dùng được. Xay sinh tố, xay đá, xay sốt đều xong. Thích thì bấm giỏ hàng bên dưới nhé!" | ấn nút → ôm thân máy → quét tay "mọi món" → chỉ xuống "giỏ hàng", cười/vẫy |
Hook ở clip 1; câu kêu gọi ở clip cuối (còn thừa chỗ). Hỏi người dùng: trang phục (hợp bối cảnh, mức thu hút), kiểu tóc mỗi video, giọng vùng miền (chèn từ đặc trưng vào lời, xem `formats/nhan-vat-noi-truoc-camera.md` mục 6), có nhạc không.

## 7. Khung prompt
Tiếng Anh; chi tiết theo công cụ: `tools/`; nguyên tắc: `references/07-viet-prompt.md`.
**Ảnh khung đầu** (ảnh tham chiếu: 1–2 ảnh nhân vật + 2 ảnh sản phẩm thật)
```
MEDIUM phone photo held at chest height, <tỉ lệ>, framed from the top of her head down to her hips, the counter in front of her cutting across the bottom. Her head takes about 1/5 of the frame height, face sharp, camera level, no equipment visible.
Relaxed lively pose, NOT stiff: weight on one leg, head tilted, one hand on her hip, the other resting on top of the product, bright friendly smile, looking at the camera.
The first attached images are the ONLY source of her face, hair and body (character references: do NOT copy their clothes/background/layout; make ONE photograph). Same person, identical bone structure. Copy identifying marks from the reference.
Outfit: <đồ hợp bối cảnh>. Setting: <bối cảnh thật>, daylight, neutral-cool white balance.
On the counter stand <số lượng> REAL <sản phẩm>, copied faithfully from the last attached photos: <hình dạng, quai, dải, nút, đèn, nhãn>. Same size. Do not invent extra buttons or other text.
Look: ordinary clean phone photo, flat lighting, deep focus, no film grain, real skin, no text anywhere.
Avoid: different face, extra products, deep plunging neckline, deformed hands, glowing skin, watermark, collage, two people.
```
**Video clip nói**
```
Phone video, one continuous take, <tỉ lệ>. Starts exactly from the attached image. Camera completely still, framing unchanged, no equipment visible.
Same face, hair, outfit, and the SAME <sản phẩm> exactly as in the image: shape, handles, bands, panels, buttons, lights and printed labels never change shape or colour. Natural mouth movement, hands with exactly five fingers.
She talks like a friendly seller presenting a product, warm lively body language, never frozen, face mostly toward the camera (< 30 degrees).
She says in Vietnamese: "<lời>"
(1) at the start ...; (2) during <ý> she <chạm đúng bộ phận> ...; (3) she sets it back gently; (4) at the very end a pleased smile.
Voice: clear warm young female voice, quick natural pace, sentences flowing, only tiny breaths. Room tone, no music. Each sentence said exactly once.
Deep focus, neutral colours, no yellow cast. The background stays exactly the same. NO subtitles, NO captions, NO on-screen text, no watermark, no logo (the printed brand label on the product stays as in the image).
```
Clip kế: thêm "the video starts from the attached frame; <trạng thái đồ hiện tại, ví dụ the lid is open and stays open>".
Không đặt cụm tiếng Việt trong ngoặc kép ở phần tả hành động; tránh nước chảy, lửa, trẻ em trong cảnh.

## 8. Rủi ro đã gặp và cách tránh
- **Đồ biến mất/dịch chuyển ở khoảng 1 s cuối clip**: xem mục 4 (cắt ở khung đúng, dùng làm khung đầu clip kế).
- **Chữ/logo trên sản phẩm sai nhẹ** (tên hãng lệch chữ trên lòng nồi, nhãn vô nghĩa): tạo 3–4 ứng viên ảnh khung đầu và chọn ảnh có logo/tem/nút đúng; soi từng ảnh và clip cạnh ảnh thật; cận chữ bằng ảnh thật.
- **Méo khi mở/nhấc** (nắp, quai, bộ phận bên trong): ít động tác cơ khí, mỗi động tác ≤ 2 s, soi từng clip với ảnh thật tương ứng (mặt trước, mở nắp, bên trong).
- **Số liệu/ảnh mâu thuẫn**: hỏi người dùng, đừng tự chọn rồi nói như chắc chắn.
- **Màu nhảy giữa khung / giữa clip**: công cụ có thể nhảy nhẹ độ sáng/tông ở một khung và lệch tông giữa hai clip. Đo màu NỀN TĨNH (mặt bàn, gạch trắng) từng khung; khử nhảy trong clip (gain trung vị của vài vùng nền, kẹp ±5%, lọc ~5 khung) và khớp TÔNG ở chỗ nối (kẹp ±3%, giữ nguyên độ sáng). Đừng khóa mọi clip về clip 1 (gỗ và bàn trắng trôi ngược nhau, clip lệch ngả cam). Đừng dùng bộ chỉnh da theo mặt nạ cho cảnh có gỗ (gỗ ngả tím hồng).
- **Tiếng cụt chữ cuối ở chỗ cắt hình**: cắt hình theo khung làm cụt đuôi tiếng đang ở ~50% biên độ. Giữ thêm ~0,14 s tiếng sau chỗ cắt hình và trộn đè lên đầu clip kế (vốn gần im); cân CẢ clip một lần rồi mới cắt; kiểm RMS 20 ms quanh chỗ cắt (phải tắt dần, rồi mới vào chữ sau).
- **Sàn tốc độ đọc**: ≤ ~34 chữ/8 s (đo được 4,0–4,4 chữ/s), ≤ ~43 chữ/10 s thì không clip nào cụt. Vượt thì cụt đuôi.
- **Phiên âm cả video bỏ sót đoạn** khi có SFX/nhạc: kiểm lại bằng cách cắt riêng đoạn đó.
- **Mặt hơi trẻ/mềm và da hơi ấm hơn ảnh gốc**: ghi nhận cho người dùng; làm lại clip nếu họ muốn sát hơn (chỉnh chữ/nhạc/âm thanh không tốn thêm clip).
- **Bị chặn/bất thường**: lửa, nước, ảnh giống người nổi tiếng; "hoạt động bất thường" sau nhiều lượt → dừng ~25 phút hoặc người dùng tự đăng nhập tài khoản khác; không lách (`references/08-dieu-khien-cong-cu.md`).
- **Ô khung đầu của công cụ giữ ảnh cũ** → clip lấy nhầm khung và mất tiền: xóa ô cũ, kiểm ảnh đúng trước khi gửi.
- **Dấu của công cụ ở góc hình**: bản xuất không dấu nếu gói có; không thì cắt/zoom nhẹ ở khung hợp, hoặc phủ logo riêng.

## 9. Hậu kỳ
Chi tiết: `references/09-dung-hau-ky.md`, `remotion-kit/`, `scripts/`.
1. **Dựng master** bằng công cụ dòng lệnh: nối clip (có thể cắt clip theo số khung), khử nhảy màu, chỉnh màu nhẹ (cân kênh nhẹ, gamma ~1,1, bão hòa nhẹ; đo gạch/nền trắng R/B về ~1,02), phóng 2× (Lanczos) + làm nét nhẹ cho nguồn 720p → 1080×1920, cân giọng từng clip. Hoàn thiện ở bước dựng này, KHÔNG đưa video qua bước dựng đồ họa nào đổi màu.
2. **Mốc từng từ** của giọng → đặt chữ và SFX đúng lúc nói.
3. **Chữ nổi bật từ khóa**: vẽ lớp trong suốt bằng đồ họa lập trình, xuất chuỗi ảnh PNG (fps khớp master), ghép bằng ffmpeg. Thẻ kiểu nhãn đánh dấu (nền vàng), đặt góc trên-trái/phải hoặc vùng trống trên đầu, nghiêng nhẹ; cỡ chữ chính ~57–64 px, chữ phụ ~30 px trên khung 1080×1920; 1–2 thẻ hero. Kiểm không chạm mặt bằng bộ dò mặt mỗi 2 khung (mục tiêu 0 khung).
4. **SFX** nhẹ: pop khi thẻ hiện, whoosh khi thẻ trượt; không át lời.
5. **Nhạc** (dạng này người dùng yêu cầu có nhạc; hỏi nếu khác): tự soạn khớp nhịp (ví dụ ~100–105 BPM, trưởng, guitar búng + marimba + bass + shaker + snap) sao cho hợp âm chốt rơi đúng lúc nói xong; đặt nhạc dưới giọng ~11 dB theo LUFS, giảm nhẹ dải ~2 kHz (~−4 dB) để không át lời, không cần sidechain; giữ khung cuối ~1,2 s cho hợp âm ngân. Đánh đổi: nhạc quá to át lời, quá nhỏ thì như không có; nhạc tải về cần hỏi người dùng về bản quyền; nghe thử mức trước khi render lần cuối.
6. **Kiểm cuối**: tờ khung hình toàn video; soi sản phẩm từng clip với ảnh thật; chép lời cả video (cắt riêng đoạn có SFX); RMS ở chỗ nối; đo màu nền tĩnh quanh chỗ nối; ghi rõ chưa nghe bằng tai phần giọng và nhạc.

## 10. Dự toán thô
- 4 clip (8 + 8 + 8 + 10 s) cho ~34 s; cộng 1 clip bỏ hoặc làm lại (dự phòng +25%, vì cuối clip đồ có thể dịch chuyển hoặc lời cụt).
- Ảnh khung đầu: 3–4 ứng viên mỗi video (chọn ảnh có logo đúng); khung đầu các clip sau lấy từ khung cuối clip trước.
- Phần dựng (chữ, SFX, nhạc, chỉnh màu) không tốn thêm clip, sửa nhiều lần được.
- Thời gian (tại thời điểm tra, kiểm lại): mỗi clip ~5 phút chạy công cụ; chữ + dựng + nhạc + ghép ~1–2 giờ làm sạch lần đầu.
- Thử clip 1 trước (hook + sản phẩm + một động tác cơ khí); đạt (mặt, sản phẩm, lời đủ, không chữ lạ) rồi mới làm 3 clip còn lại.
