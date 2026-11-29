# Nhân vật nói thẳng trước camera

Mục lục: 1 Là gì · 2 Nhận biết · 3 Cấu trúc, nhịp · 4 Chia clip · 5 Khả năng công cụ · 6 Kịch bản · 7 Prompt · 8 Rủi ro · 9 Hậu kỳ · 10 Dự toán

## 1. Dạng này là gì, khi nào dùng
Một nhân vật AI cố định nói thẳng vào ống kính để quảng cáo, giới thiệu hoặc kêu gọi hành động (khóa học, dịch vụ, sự kiện, sản phẩm số, thương hiệu cá nhân). Tiếng nói do công cụ sinh ngay trong clip; hình là nhân vật đang nói, xen cảnh phủ minh họa đúng ý đang nói.
Dùng khi thông điệp nằm ở lời và cần một "gương mặt" có cá tính để tạo niềm tin. Không dùng khi phải chứng minh bằng đồ vật thật (xem `formats/gioi-thieu-san-pham.md`) hoặc khi điểm nhấn là phép biến hóa (xem `formats/bien-hoa-mot-cu-may.md`; dạng này vẫn nhúng được vài cảnh biến hóa làm cảnh phủ).
Mục tiêu hay gặp: kéo đăng ký/nhắn tin, bán khóa học hoặc dịch vụ, báo chương trình, xây thương hiệu cá nhân.

## 2. Nhận biết khi xem video mẫu
- Người nói thẳng vào ống kính chiếm phần lớn thời lượng, môi khớp tiếng, tiếng nói gần như liên tục.
- Nền đổi theo ý lời nói, hoặc có cảnh phủ không mặt (tay bấm nút, vật thể 3D, hành lang, laptop mở ra) hiện lên trong khi tiếng vẫn chạy.
- Chữ trên hình: phụ đề từng từ, chip/thẻ từ khóa, màn kêu gọi cuối, logo nhỏ.
- Khổ ngang hoặc dọc, 35–100 s, mật độ đổi khung của mẫu thị trường thường dày (6–7 cú/10 s). Học cấu trúc, đừng bắt chước mật độ (xem mục 3).
- Người trong mẫu có thể là người thật; nhân vật AI chỉ cần cùng "họ" (nói + cảnh phủ + chữ).

## 3. Cấu trúc và nhịp
- Khổ theo nền tảng đăng (hỏi người dùng). Dài 30–100 s, khoảng 150–200 chữ/phút.
- Khung: hook 0–5 s (một câu gây tò mò hoặc gọi đúng nỗi đau) → vấn đề → giải pháp/chứng minh (mỗi ý chính một hình) → lợi ích → kêu gọi hành động (hai câu cuối, nhân vật nói thẳng camera).
- Nhân vật không đứng nói quá 3 clip liền: cứ 2–3 câu xen một cảnh phủ hoặc đổi nền.
- Đổi cảnh khoảng 5–6 s/lần (đổi clip hoặc chèn cảnh phụ). Đổi cỡ cảnh bằng chuyển động camera mượt (~0,6 s); không cắt nháy, không chớp trắng, không whoosh ở mỗi lần đổi khung. Vì sao: bản cắt mỗi 1–2 s bị chê "máy móc", bản thưa hơn (~1,5–2 lần đổi đột ngột/10 s) được duyệt.
- Cỡ cảnh: khung rộng/trung là mặc định; cận vừa (cửa sổ cắt ~0,7 khung) chỉ ở cụm từ khóa, tối đa 1 lần/clip; không cận sát (lộ lỗi mặt, nhìn gắt).
- Chữ: phụ đề đồng bộ từ + chip ở từ khóa + màn kêu gọi cuối; chữ không che mặt ở bất kỳ khung nào.
- Mỗi video khác video trước của cùng người dùng bằng địa điểm, đạo cụ, hành động, giờ trong ngày; không khác nhau chỉ bằng ánh sáng đẹp (xem mục 7 về "nước ảnh").

## 4. Cách chia cảnh/clip
Kiến trúc lõi: **dòng tiếng + dòng hình**.
- **Dòng tiếng**: mỗi câu lời = một clip nói 8–10 s do công cụ sinh; chỉ giữ tiếng của các clip này. Số chữ mỗi clip = tốc độ đọc đo được × thời lượng × ~0,85 (mục 8, "sàn tốc độ đọc"). Mẫu đã chạy: ≤ ~26 chữ/8 s khi muốn nói rõ, thong thả; ≤ ~34–38 chữ/8 s khi nói nhanh kiểu bán hàng trực tiếp.
- **Dòng hình**: phần lớn là chính clip nói (khung rộng, cận ở từ khóa); ở các câu cần minh họa thì phủ lên một clip khác trong khi tiếng vẫn chạy. Ba loại clip hình:
  1. Nói thẳng camera (có tiếng).
  2. Di chuyển/biến hóa (câm, khung rộng, 8 s, chỉ dùng ~0–6 s đầu vì cuối clip hay đứng yên cười). Cách viết: `formats/bien-hoa-mot-cu-may.md`.
  3. Cảnh phụ tay/vật không mặt (câm, dùng 1,3–2,5 s, mỗi clip 8 s đủ cắt 2–3 mảnh).
- **Bảng ghép lời → hình**: mỗi danh từ/ý chính có một hành động hoặc vật đi kèm, đúng thứ tự lời. Ví dụ: "từ khoảng trắng" → căn phòng tự dựng từ hạt sáng; "đứng giữa phim trường" → bước qua vòm cửa sang phim trường; "chỉ một dòng lệnh" → chạm thẻ kính, căn phòng đổi; "đổi bộ vest" → áo đổi màu giữa khung. Căn hành động chính của clip phủ vào đúng từ khóa bằng mốc từ (thời điểm trên video = t + (giây nguồn − giây bắt đầu)/tốc độ phát).
- Nối: hòa mờ ngắn (~0,3 s) khớp hình/màu/ánh sáng, hoặc cắt thẳng khi cùng nền. Clip phủ bắt đầu đúng t=0 thì không fade-in (khỏi lộ hình nền bên dưới).
- Khoảng hở giữa hai clip nói 0,3–0,6 s: lâu hơn thì khựng, ít hơn thì dính chữ.
- Lập MỘT bảng nguồn duy nhất (lời + bối cảnh + hành động) cho cả clip nói lẫn clip phủ để chúng khớp nhau, rồi sinh prompt từ bảng đó.
- Một lô công cụ chạy ≤ ~6 cảnh; lô lớn dễ làm công cụ sập.

### Biến thể: nhiều cảnh ~50 giây, nhiều người, đi xuyên các phòng
Nhân vật dẫn đi từ phòng này sang phòng khác (ví dụ trên một con tàu, trong một tòa nhà), có đội/nhân vật phụ và một nhân vật phụ xuyên suốt (ví dụ robot tượng trưng cho "trợ lý"), kết bằng cả đội vẫy tay.
- Khoảng 8 clip × 8 s, ~150 chữ cho ~49 s (ước 3 chữ/giây thô, trừ đuôi và khoảng lặng; clip 8 s ≤ ~21 chữ).
- **Khung đầu tạo từ đầu cho từng clip** từ ảnh tham chiếu mặt, kèm câu nhận dạng đầy đủ nhắc lại ở cuối prompt (ví dụ "do not make the face rounder"), model ảnh tốt nhất, khung bán thân mặt khoảng 23% chiều cao. Cảnh đông người: **sửa từ ảnh đã đạt** (đính ảnh đạt đầu tiên + tham chiếu mặt), vì mặt nhỏ trong ảnh đông người dễ ra mặt khác.
- **Trước đây** nối khung cuối clip trước thành khung đầu clip sau để liền mạch; **nay bỏ** với nhân vật nói vì mặt trôi dần (tròn, mịn, môi mỏng), áo đổi, màu ra "AI". Che chỗ nối bằng cửa, vật, ánh sáng.
- Ảnh phải đạt chuẩn (thật, nét, mặt sát tham chiếu, dấu nhận dạng đúng chỗ) **rồi mới** làm clip; nước ảnh thật: tả phim trường/phòng thật (vách có đường ghép, ốc, bó dây), cấm cinematic/glow/neon (xem `phong-cach/chan-that-dien-thoai.md`; viết prompt ảnh theo `references/13-anh-nhan-vat-chan-that.md`).
- Prompt clip ghi biểu cảm và cử động tay theo từng cụm lời (nhướn mày, vẫy tay, giơ một ngón).
- Giọng lệch vùng miền ở vài clip: làm lại **đúng clip bị chê**, thêm từ đặc trưng vào lời; lồng giọng ngoài là tùy chọn (`references/12-long-giong-ngoai.md`).
- Đồ họa kiểu giao diện (HUD) bằng Remotion; nhạc tự soạn dưới giọng khoảng 11–14 dB; loudnorm cuối.
- Giao bản xem được qua đường dẫn trang xem; nếu clip được tạo ở tài khoản khác với tài khoản người dùng đang mở, nói rõ để họ khỏi tưởng chưa làm.

## 5. Khả năng cần có ở công cụ
(Thoại khớp môi bằng ngôn ngữ của bạn là điều kiện loại trừ sớm: nhiều công cụ không hỗ trợ. Kiểm `tools/<công cụ>.md` mục 5 và bằng một clip thử. Không hỗ trợ thì làm clip câm + lồng tiếng: bỏ phần lời nói/narrator khỏi prompt video, xem `references/06-ke-hoach-san-xuat.md` mục 3.)
Bắt buộc:
- [ ] Tạo clip từ ảnh khung đầu (ảnh → video)
- [ ] Tiếng nói tiếng Việt tự sinh trong clip, môi khớp, đọc đúng lời đưa vào prompt (kiểm bằng 1 clip thử)
- [ ] Clip ≥ 8 s (10 s càng tốt cho câu dài)
- [ ] Tạo ảnh với ảnh tham chiếu nhân vật (giữ mặt ổn định) ở công cụ ảnh đi kèm
Nên có:
- [ ] Nhiều ảnh tham chiếu mỗi lần (mặt nhiều góc + dáng)
- [ ] Nhân vật lưu sẵn để dùng lại giữa các clip
- [ ] Khung cuối (nối clip, phép biến hóa)
- [ ] Cả hai tỉ lệ dọc và ngang
- [ ] Xuất không dấu chìm của công cụ (nếu gói có)
Không cần: nhiều shot trong một clip; nhạc nền sinh sẵn (tắt nếu có); chuyển chuyển động từ video mẫu.
Kiểm thật bằng 1 clip thử trước khi chọn: giọng vùng miền có đúng không, có tự in chữ lên hình không, tốc độ đọc chữ/giây, có bị cụt đuôi câu không.

## 6. Khung kịch bản
Mạch 8–10 câu (60–75 s): hook → nỗi đau → giải pháp → cách hoạt động → lợi ích 1–2 → bằng chứng → kêu gọi.
Ví dụ trung tính (chủ tiệm bánh bán lớp online):
1. "Bạn đăng ảnh bánh mỗi ngày mà vẫn chẳng ai nhắn hỏi mua đúng không?" (hook)
2. "Vì ảnh đẹp thôi chưa đủ, người ta cần thấy cái bánh được làm ra như thế nào." (vấn đề)
3. "Tôi sẽ chỉ cho bạn quay một đoạn ngắn, từ lúc nhào bột tới lúc bánh ra lò." (giải pháp)
… "Lớp học mở ở link bên dưới, vào xem chương trình nhé." (kêu gọi)
Nguyên tắc:
- Người dùng đã đưa lời thì bám ý, chỉ trau chuốt lời nói và sáng tạo ở phần hình. Người dùng chỉ đưa ý thì viết thành một câu chuyện (concept, hook, leo thang, bất ngờ nhỏ, kết gắn với điều video hứa). Vì sao: xếp đúng từng ý người dùng thành danh sách nghe như đọc bảng.
- Dễ hiểu một lần nghe. Mỗi video một mạch. Một lớp tự tham chiếu (câu gần cuối: "video này cũng làm bằng cách đó") thì ổn; từ hai lớp trở lên (twist "nhân vật cũng là AI", câu lệnh làm ra chính video, nhiều motif lặp) thì người xem không hiểu. Kể lại bằng 5 dòng đời thường để người dùng duyệt trước khi viết bảng chi tiết.
- Lời đời thường, có nhịp, từ đệm, cá tính nhân vật; tránh "Không A, không B, không C" kiểu gạch đầu dòng.
- Viết số thành chữ (công cụ đọc số hay sai). Không bịa ngày, giờ, giá, số suất, cam kết tuyệt đối; chỉ nói điều người dùng cung cấp và chắc chắn.
- Giọng vùng miền: hỏi người dùng. Ghi tên giọng trong prompt gần như vô tác dụng; hãy chèn từ đặc trưng vào lời (ví dụ miền Bắc: "đấy, này, nhé, tôi"; miền Nam: "đó, nè, nha, tui") và không trộn từ hai vùng trong một câu vì công cụ sẽ đọc lai.
- Nhân vật có tự nhận là AI hay không: hỏi người dùng.
- Hook phải thắng trong 3 s đầu: lời hứa/nỗi đau rõ ngay, cảnh "wow" sớm. Tự phản biện ("người lướt có dừng không?") rồi mới chốt; nếu hook phức tạp, làm riêng một đoạn ngắn cho người dùng xem trước.
- Câu kêu gọi đặt ở clip còn thừa chỗ (clip cuối không bị cụt đuôi).
- Trước khi tốn tín dụng, gửi người dùng "bảng thiết kế": phong cách, bối cảnh và ánh sáng THẬT của từng cảnh, hành động, cách nối cuối clip này với đầu clip kế, số clip nói/di chuyển/phụ, dự toán (+20% dự phòng); chờ OK.
- Hỏi người dùng (sở thích riêng, không phải mặc định của skill): khổ/nền tảng và thời lượng; nhân vật (ảnh tham chiếu, dấu nhận dạng, dáng người, trang phục); giọng vùng miền; nhân vật có tự nhận là AI không; kiểu ảnh (đời thường/điện ảnh); nhạc (không / tự soạn / người dùng cấp); điều cấm nói; logo và màu thương hiệu; bối cảnh muốn tránh.

## 7. Khung prompt
Viết tiếng Anh cho công cụ, lời nói để tiếng Việt trong ngoặc kép (chi tiết theo công cụ: `tools/`, nguyên tắc chung: `references/07-viet-prompt.md`).
**7.1 Ảnh khung đầu (cảnh nói)**
```
Phone photo, <tỉ lệ>, framed from the top of her head to mid-thigh, head about 1/5 of frame height, face sharp, camera level at chest height.
Pose relaxed, not stiff: weight on one leg, slight head tilt, one hand resting on <đạo cụ>, friendly smile with smiling eyes, looking into the lens.
The attached reference images are the ONLY source of her face, hair and body; do not copy their clothes, background or layout; make ONE photograph. Copy identifying marks from the reference.
Outfit: <1–2 câu>. Setting: <nơi có thật>, ordinary daylight or ceiling light, neutral-cool white balance.
Look: ordinary clean phone photo, flat lighting, deep focus, no film grain, real skin, no text anywhere.
Avoid: different face, collage, two people, extra fingers, glowing skin, watermark, logo.
```
Ảnh được duyệt bằng mắt (mặt, dáng, trang phục, nền, không ghép nhiều khung, không chữ) rồi mới tạo clip. Dáng người nhân vật là lựa chọn của người dùng: khóa bằng ảnh tham chiếu và đưa vào tiêu chí duyệt, vì công cụ có xu hướng làm nhỏ và "trẻ hóa" so với ảnh gốc.
Quy tắc: dấu nhận dạng đã có trong ảnh thì bảo COPY, đừng tả dài (tả mặt quá một câu làm ra mặt khác); nhắc câu neo mặt ở đầu và cuối; trang điểm ghi "light minimal makeup" (đừng ghi "no makeup"); ép khung bằng tỉ lệ cụ thể, nếu không công cụ cho toàn thân với mặt rất nhỏ; đừng nhắc "tripod", "phone" trong ảnh (công cụ vẽ cả những thứ bị nhắc).
**7.2 Video cảnh nói**
```
Phone video, one continuous take. The video starts exactly from the attached image; camera fixed, framing unchanged. Same face, hair, outfit; natural mouth movement; hands with exactly five fingers.
She talks to the camera with warm lively body language, never frozen, face toward the camera (turn < 30 degrees).
She says in Vietnamese: "<lời, không chữ số>"
Beats by position in the sentence: (1) at the start ... (2) while she explains <ý> ... (3) at the end ...
Voice: clear young female Vietnamese voice, quick natural pace, little breaths only. Room tone, no music. Each sentence said exactly once.
Ordinary phone-video colours, neutral white balance, no yellow cast. NO subtitles, NO captions, NO on-screen text, no watermark, no logo.
```
Vì sao: cụm tiếng Việt trong ngoặc kép ở phần tả hành động sẽ bị in lên hình; câu cấm chữ luôn đặt ở cuối. Clip ngắn hơn lời: ghi "nói đúng cụm trong ngoặc rồi im lặng", đừng ghi "nói tới sát cuối clip" (công cụ sẽ bịa thêm lời).
**7.3 Cảnh di chuyển/biến hóa (câm)** và **7.4 Cảnh phụ tay/vật không mặt**: ảnh khung rộng, có sẵn cửa/vòm/vật mà hành động đi tới; video mở bằng "No one speaks", hành động theo trình tự trong một cú máy, camera tả riêng, "only abstract light, no letters, no numbers", kết bằng câu cấm chữ. Mẫu đầy đủ ở `formats/bien-hoa-mot-cu-may.md`.

## 8. Rủi ro đã gặp và cách tránh
- **Mặt trôi** (trẻ hóa, mềm, mất dấu nhận dạng) ở khung rộng, cảnh phủ, zoom sát, cảnh hai người. Chữa: khung nói trung cận (mặt ≥ ~18% chiều cao khung), cảnh phủ rộng chỉ 3–4 s và không dùng làm cảnh nhận dạng, cảnh hai người camera cố định + ghi "same face/body/outfit", soi từng ảnh duyệt và từng clip tải về cạnh ảnh tham chiếu (cắt khung 100%). Lệch thì làm lại, không ghép chữa cháy.
- **Chữ lạ công cụ tự in** dù đã cấm: xem từng clip (tờ khung hình), làm lại clip nào dính.
- **Tiếng vấp/lặp** mà phiên âm không báo: phiên âm chuẩn giấu tiếng vấp và gán khoảng lặng vào từ kế. Quét nghe chậm 0,5× + đường năng lượng (mục 9).
- **Từ thừa sau câu**: công cụ có thể đọc thêm một cụm sau câu; đuôi giữ lại kéo cụm đó vào chỗ nối. Tìm tiếng lớn nằm sau từ cuối, đặt điểm cắt sát hết tiếng thật.
- **Sàn tốc độ đọc**: mỗi công cụ có tốc độ đọc "tự nhiên" khó ép bằng prompt (đã đo ở một công cụ: ~3,3–4,9 chữ/giây tùy kiểu lời). Lời dài hơn khả năng thì đuôi bị cụt hoặc nuốt chữ. Chữa: ngắn lại, kiểm từng clip, muốn nhanh hơn thì tăng tốc ở hậu kỳ (≤ ~1,1–1,18×, giữ cao độ). Đo lại với từng công cụ.
- **Giọng lai/đổi giọng**: đổi giọng bằng công cụ thứ hai giữ phát âm gốc nên nghe lai; chỉ làm khi người dùng yêu cầu rõ và giữ bản giọng gốc.
- **Bị chặn nội dung**: bối cảnh bản tin/phát thanh viên, nước/ao/cầu, ngọn lửa, trẻ em, ảnh khung đầu giống người nổi tiếng. Đổi bối cảnh/ứng viên ảnh/lời, không tìm cách lách; "hoạt động bất thường" → dừng, báo người dùng, nghỉ (mục `references/08-dieu-khien-cong-cu.md`).
- **Clip bị đặt nhầm tên** khi lấy hàng loạt (một lỗi dịch vụ làm lệch thứ tự): đối chiếu HÌNH từng clip với tên trước khi dựng.
- **Nước ảnh "quảng cáo"** (hoàng hôn rực, đèn phát sáng, da bóng) lộ ngay là AI. Hỏi người dùng muốn kiểu "ảnh điện thoại đời thường" (tin cậy hơn, kém "wow") hay kiểu điện ảnh; mặc định đề xuất kiểu đời thường cho quảng cáo bán hàng.
- **Chữ đồ họa che mặt / đè nhau**: kiểm tự động từng khung (mục 9).

## 9. Hậu kỳ
Chi tiết: `references/09-dung-hau-ky.md`, `remotion-kit/`, `scripts/`.
- **Tiếng (bước hay lỗi nhất)**: chép lời + mốc từ cho từng clip (số từ phải khớp kịch bản sau khi bỏ từ lặp) → căn từ đầu theo năng lượng → cắt lặng thô ≥ ~0,35 s kèm đệm ~0,1 s hai phía (còn ~0,22 s chỗ ngắt hơi) → quét vấp/lặng nghe chậm → đo RMS 50 ms quanh chỗ nối (đoạn im thật: rất thấp; tiếng nổ sau khoảng lặng là tiếng thừa) → chép lời cả video, không có chữ lạ trước câu kế. Kiểm giọng nữ/nam đúng ý (tần số cơ bản ~250 Hz nữ, ~120 Hz nam).
- **Camera ảo**: khung rộng mặc định, cận vừa ở từ khóa, chuyển mượt (ramp ~0,6 s).
- **Chữ**: neo theo chỉ số từ, không theo giây cứng; vùng an toàn cột trái/phải, chừa lề; hiệu ứng phóng chữ vừa phải (chữ quá to che mặt). Kiểm không che mặt ở mọi khung bằng bộ dò mặt; 0 khung vi phạm.
- **Dấu của công cụ ở góc hình**: dùng bản xuất không dấu nếu gói có; không thì cắt/zoom nhẹ ở cảnh phụ, hoặc phủ logo riêng của người dùng.
- **Âm**: SFX tối thiểu (whoosh khi đổi cảnh phụ, pop khi chip hiện). Nhạc là tùy chọn, hỏi người dùng: không nhạc / tự soạn khớp mốc video / nhạc người dùng cấp (đánh đổi: nhạc giúp giữ nhịp nhưng nhạc quá to át lời, quá nhỏ thì như không có; điểm xuất phát một người dùng đã chấp nhận là ~10–12 dB dưới giọng, 13 dB bị chê quá nhỏ, 8 dB hơi to; nhạc "truyền động lực" không hợp video sáng nhẹ). Nghe thử 3–4 mức bằng bản trộn nhanh trước khi render lần cuối, vì render lại tốn nhiều phút. Chuẩn âm ~−16 LUFS.
- **Kiểm cuối**: tờ khung hình toàn video, nhận dạng từng clip, chép lời cả video, nghe nhịp ở chỗ nối. Dòng lạ kiểu "đăng ký kênh" ở cuối bản chép là ảo giác của phiên âm trên đoạn nhạc, không phải lỗi tiếng. Ghi rõ cái gì chưa nghe bằng tai.
- **Sửa theo nhận xét**: ưu tiên việc không tốn clip (chữ, nhịp, âm, cắt). Chỉ đổi lời/giọng mà hình đã đạt thì dùng lại ảnh khung đầu cũ và chỉ tạo lại clip của câu đó; giữ nguyên các clip khác, cập nhật đồ họa theo lời mới, đặt tên composition mới để không đè bản cũ.

## 10. Dự toán thô
- Video 60–75 s: 8–10 clip nói + 3–6 clip phủ (di chuyển 2–3, tay/vật 2–3) ≈ 12–16 clip; mỗi cảnh 2–4 ảnh khung đầu ứng viên.
- Dự phòng làm lại +20% (do lệch nhận dạng, chữ lạ, lỗi dịch vụ).
- Thời gian (tại thời điểm tra, kiểm lại): một lượt 6 clip ≈ 7–12 phút chạy công cụ; render 90 s video ≈ 10–20 phút; cả video ~17 cảnh ≈ 2–3 giờ làm sạch.
- Thử 1 cảnh đạt rồi mới nhân bản.
