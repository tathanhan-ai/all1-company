# Người mẫu AI thử đồ / review quần áo

Mục lục: 1 Là gì · 2 Nhận biết · 3 Cấu trúc, nhịp · 4 Chia clip · 5 Khả năng công cụ · 6 Kịch bản · 7 Prompt · 8 Rủi ro · 9 Hậu kỳ · 10 Dự toán

Dạng này có HAI biến thể dùng chung phần "đồ vào bằng ảnh". Chọn một ở bước tiếp nhận (hỏi người dùng):
- **A. Lookbook câm + nhạc theo beat**: 20–25 s, 4–7 clip ngắn, không lời, không chữ, nhạc.
- **B. Người mẫu nói review**: 24–32 s, một take liền, nhân vật nói như người bán hàng đang tư vấn.

## 1. Dạng này là gì, khi nào dùng
Một người mẫu AI cố định mặc thử một bộ đồ (hoặc nhiều bộ) để khoe đồ, kéo tương tác và bán hàng (cửa hàng, affiliate, bán dịch vụ làm video). Đồ là ảnh thật của người bán; người mẫu là nhân vật AI nhất quán.
- Ngoài hai biến thể trên còn **biến thể thay đồ trên nền đen với bàn tay đeo găng (POV)**: xem mục 4.
- A hợp khi cần giải trí, bắt mắt, lan nhanh, không cần nói chi tiết đồ; có thể giao nhiều biến thể từ cùng một bộ đồ.
- B hợp khi người mua cần nghe về form, chất liệu, cách phối, lời chốt đơn.
Không dùng khi sản phẩm là đồ cứng cần giữ đúng từng chi tiết cơ khí (xem `formats/gioi-thieu-san-pham.md`).

## 2. Nhận biết khi xem video mẫu
- **A**: mỗi video là chuỗi clip AI 3,5–5 s nối bằng chuyển cảnh mờ chuyển động (bàn tay che ống kính, zoom-blur, whip, chớp trắng); người có mặt ~95% thời lượng; không chữ, không lời (nếu có là âm thanh trend chèn vào); nhạc to, nhịp nhanh (khoảng 128–144 BPM). Mở đầu hay là đồ ngủ + ngáp/vươn vai hoặc cầm sẵn bộ đồ mới. Có biến thể "selfie gương, điện thoại che mặt".
- **B**: một take 20–30 s, 0 cú cắt thấy được, camera cố định như điện thoại dựng sẵn, một nền trong nhà, người nói rất nhanh và liền, tay luôn có việc (chạm đồ), phóng cận 0–1 lần, không chữ, không nhạc rõ.

## 3. Cấu trúc và nhịp
**A (9:16, 20–25 s)**: hook 3 s → biến hình 0,5–1 s → toàn thân 4 s → đặc tả vải/chi tiết 4 s → toàn thân/quay lưng 4 s → cận mặt hoặc đặc tả 4 s → vẫy tay chào. Cỡ cảnh tham khảo: toàn thân ~45%, nửa người ~30%, đặc tả ~25%. Xen mặt trước ↔ quay lưng; clip cuối vẫy tay hoặc cận mặt nhí nhảnh. Camera gần như cố định, "động" nhờ zoom trong clip và chuyển cảnh.
Tám kiểu (đặt khóa kiểu khi lập kế hoạch): biến hình đồ ngủ → outfit · cầm sẵn bộ đồ mới → outfit · bàn tay che ống kính rồi rút ra đã mặc đồ · khoe outfit thẳng · selfie gương che mặt · ra cửa (soi gương → mở cửa bước ra phố → ngồi quán, đổi 2–3 bối cảnh) · lookbook 3 góc (trước – nghiêng – sau) · cắt nhanh hai bộ đồ xen kẽ (mỗi clip 4 nhịp). Thêm "dịp" (hàng ngày, đi chơi, công sở, thể thao, tiệc) để chọn bối cảnh; đổi hạt giống thì tư thế/chi tiết đặc tả/bối cảnh đổi, nên mỗi video một khác dù cùng kiểu.
**B (9:16, ~24–32 s, bốn khối ~7 s)**: (1) hook + khoe form + một tình huống mặc; (2) chi tiết + chất liệu (tay chạm vải, người bước lại gần camera); (3) phần còn lại của bộ + cách phối; (4) cảm nhận + một điểm trừ trung thực + chốt. Nói 300+ âm tiết/phút, ngừng dài nhất ≲ 0,5 s; đổi động tác mỗi ~0,6–1 s; mặt chiếm 14–16% chiều cao khung (đầu tới đùi).

## 4. Cách chia cảnh/clip
**Chung**
- Mỗi clip sinh từ MỘT ảnh khung đầu riêng, ảnh duyệt bằng mắt rồi mới làm clip. Chuỗi ảnh: ảnh neo (người mẫu mặc đúng đồ) → sửa ảnh theo từng cảnh (đổi tư thế/bối cảnh, giữ nguyên người và đồ).
- Đồ vào bằng ảnh tham chiếu (prompt không mô tả đồ). Vì sao: mô tả bằng chữ làm công cụ tự bịa chi tiết; ảnh thì giữ được màu, họa tiết, đường cắt.
- "Biến hình" = HAI cảnh khác nhau + chuyển cảnh che, không bắt AI đổi áo giữa chuyển động (khả thi thấp).
**A**
- Mỗi clip tạo ~4 s (hoặc tạo 8 s rồi cắt 4 s đẹp nhất; clip 8 s dễ lỗi/bị chặn hơn clip 4 s).
- Chuyển cảnh: bàn tay che ống kính (khung cuối clip trước = bàn tay áp ống kính, khung đầu clip sau = bàn tay rút ra, hoặc nối bằng khung đầu/khung cuối); chớp trắng 0,15–0,2 s; zoom-blur; whip; cắt thẳng. Quy luật che nối: clip kết bằng zoom vào cận + nhòe, clip kế mở ở toàn thân.
- Mọi cú cắt rơi vào nhịp (kick). Co giãn tốc độ clip ~0,9–1,3× để vừa lưới beat; có thể phát nhanh ~1,2× một clip để đỉnh chuyển động trúng drop.
**B**
- 3–4 clip 8 s nối liền: khung cuối clip n = khung đầu clip n+1 (cắt khung cuối bằng công cụ ngoài nếu công cụ không có sẵn); không cắt đuôi clip. Vì sao: cắt sớm 0,4 s làm chỗ nối giật (nhân vật vẫn đang cử động); dùng khung cuối thì chỗ nối liền như không.
- Mỗi clip ≤ ~34–38 chữ (mục 8, "sàn tốc độ đọc"); câu chốt đặt ở clip cuối còn thừa chỗ.

### Biến thể: thay đồ trên nền đen với bàn tay đeo găng (góc nhìn POV)
Mẫu: hình thay đồ liên tục, bàn tay đeo găng đen đưa/giật đồ từ ngoài khung vào, nhân vật phản ứng (ngạc nhiên che ngực khi bị giật đồ, cười tươi khi mặc đồ mới), catwalk/xoay giữa các lần thay.
- Công cụ cần **khung đầu VÀ khung cuối** (ô Kết thúc bám khung cuối thật). Chu kỳ ba loại clip: M (nền đen → mặc xong), D (mặc xong → catwalk/xoay), T (mặc xong → tháo về nền đen). 3 bộ đồ ≈ 9 clip.
- Đồ vào bằng **ảnh đồ** người dùng gửi (cắt riêng từng bộ); thiếu mặt sau thì công cụ tự bịa.
- Cụm như "whisk off / covers her chest" bị chặn: dùng "magic outfit change, both hands on cheeks". Hộp chọn khung: gõ tên tệp vào ô tìm kiếm, đừng bấm theo tọa độ.
- Clip tắt tiếng, nhạc lồng sau; nhạc **không dùng lại** bài/đoạn đã dùng ở video trước (hỏi người dùng danh sách đã dùng); nhạc thương mại có thể bị gắn bản quyền khi chạy quảng cáo.
- Hỏi người dùng (sở thích riêng): dáng người, mức hở, biểu cảm. Muốn dáng đầy phải ép mạnh trong prompt.

## 5. Khả năng cần có ở công cụ
(Thoại khớp môi bằng ngôn ngữ của bạn là điều kiện loại trừ sớm: nhiều công cụ không hỗ trợ. Kiểm `tools/<công cụ>.md` mục 5 và bằng một clip thử. Không hỗ trợ thì làm clip câm + lồng tiếng: bỏ phần lời nói/narrator khỏi prompt video, xem `references/06-ke-hoach-san-xuat.md` mục 3.)
Chung, bắt buộc:
- [ ] Tạo ảnh với nhiều ảnh tham chiếu trong cùng lần (nhân vật + món đồ, ≥ 3–4 ảnh)
- [ ] Ảnh khung đầu → video, tỉ lệ dọc 9:16
- [ ] Giữ được chi tiết đồ (họa tiết, ren, chữ in) ở mức chấp nhận — thử 1 cảnh trước
Biến thể A:
- [ ] Clip 4 s (hoặc cắt được từ clip dài)
- [ ] Khung đầu + khung cuối (cho chuyển cảnh bàn tay) — nếu thiếu thì làm chuyển cảnh ở dựng
- [ ] Tắt tiếng clip khi ghép; không cần tiếng sinh sẵn
Biến thể B:
- [ ] Tiếng nói tiếng Việt tự sinh trong clip, môi khớp, giọng ổn định giữa các clip
- [ ] Clip 8 s
Nên có: nhân vật lưu sẵn; xuất không dấu chìm; chuyển chuyển động từ video mẫu (chỉ khi muốn kiểu nhảy theo nhạc, khả thi thấp-vừa với clip ngắn: xem `formats/chep-chuyen-dong.md`).
Không cần: nhiều shot trong một clip.

## 6. Khung kịch bản
**A (không lời)**: kịch bản là bảng cảnh: kiểu video + dịp + bối cảnh + tư thế từng clip + chuyển cảnh + mốc beat. Ví dụ trung tính (6 clip ~24 s):
1. Đồ ngủ, phòng đời thường: ngáp, vươn vai, giơ lòng bàn tay áp ống kính (3,3 s).
2. Cắt + nhòe-nét: đã mặc đồ, phòng ấm, đứng nghiêng, tay chống hông (4 s).
3. Đặc tả cổ áo/chữ in/viền (4 s).
4. Quay lưng ngoái nhìn qua vai (4 s).
5. Đi chậm về phía camera (4 s).
6. Cận nửa người, vẫy tay chào (4 s).
Trước/sau được phép khác tóc, phòng vì có chuyển cảnh che; sau chuyển cảnh thì giữ nguyên tóc, đồ, phòng cho tới hết cú. Video không có lời kêu gọi trong hình: soạn giúp người dùng chú thích bài đăng và lời kêu gọi ở đó.
Hỏi người dùng (sở thích riêng, không mặc định): kiểu video, dịp, có nhạc của họ không (hoặc cần gợi ý thể loại/BPM), có bản che mặt không, người mẫu có kính/phụ kiện nhận dạng nào, kiểu tóc mỗi video giữ hay đổi, dáng người và mức hở của trang phục, có ảnh mặt sau của đồ không, nước ảnh đời thường hay đẹp lung linh.
**B (nói)**: lời trả lời đúng những gì người xem tự hỏi:
1. Mặc lên trông thế nào (form, độ ôm, độ dài, kiểu cổ). 2. Mặc khi nào, phối với gì. 3. Chất liệu và cảm giác (sờ, kéo, nhón vải). 4. Chi tiết làm nên giá trị (cổ, viền, khóa, logo thêu, đường may). 5. Người mặc là ai (chiều cao, cân nặng, size đang mặc) — chỉ nói thông tin thật. 6. Một điểm trừ trung thực (đồ trắng dễ bẩn, mỏng, dễ nhăn). 7. Chốt: màu, size, combo, một hành động cụ thể.
Văn nói đời thường ("Rồi,", từ đệm, tình huống dùng, cảm giác, chi tiết nhìn thấy), không câu quảng cáo cứng. Số chữ ≤ ~34–38/clip 8 s, không chữ số.
Không nói: cam kết tuyệt đối ("không bao giờ bí"), con số bịa ("còn 3 cái"), thành phần vải khi chưa đọc nhãn, mô tả chép của hãng khác. Giá, chất liệu, size chỉ nói khi người bán cung cấp (hỏi); bản thử không có dữ liệu thì chỉ nói điều nhìn thấy và cảm nhận chung.
Ví dụ 3 clip (đồ: áo ba lỗ trắng):
- c1 "Chị em ơi, ngắm cái form này nhé! Cổ tròn, quai bản vừa, mặc gọn mà thoải mái. Ở nhà, đi tập hay mặc lót đều hợp đấy!"
- c2 "Nhìn kỹ nhé, vải mềm, co giãn nhẹ, ôm dáng mà không bó. Đường may gọn, viền cổ dày dặn."
- c3 "Áo trắng nên dễ phối lắm. Thích thì bấm giỏ hàng bên dưới nhé, chọn đúng size là vừa!"

## 7. Khung prompt
Tiếng Anh; chi tiết theo công cụ: `tools/`; nguyên tắc: `references/07-viet-prompt.md`.
**Khối nhận dạng người mẫu**: "Use the attached character references as the ONLY source of her face, hairstyle and body proportions; they are sheets: do NOT copy layout/grid, make ONE photograph. Identical bone structure, eye shape, nose, lips." + 2–3 dấu nhận dạng riêng của nhân vật (kính, băng đô, nốt ruồi...) nếu có.
**Khối đồ**: "She wears EXACTLY the outfit in the attached garment photo(s): every piece with the same colour, fabric, cut, length, neckline, print, lettering, trims. Do not add, remove or change any piece. Ignore any mannequin, hanger or floor in the garment photo." (+ ghi chú tiếng Anh cho chữ in/họa tiết nếu cần).
**Ảnh neo**: full-body 9:16 phone photo, đầu tới chân, người chiếm ~90% chiều cao khung, mặt rõ, đứng thư giãn mỉm cười; bối cảnh; ánh sáng thường; "no text anywhere except what is printed on the clothes". Avoid: different face, different outfit, extra/missing garments, changed print, collage, grid, two people, watermark, deformed hands.
**Sửa ảnh theo cảnh**: "Edit the attached photo. Keep EVERYTHING the same: the same woman, hair, accessories, outfit (every piece, colour, print, detail), lighting. One photograph, no collage, no text. Change ONLY: <tư thế / bối cảnh>."
**Video A (câm)**: "Phone video, vertical 9:16, one continuous take. Starts exactly from the attached image. <camera>. Same woman, same outfit with every print unchanged; natural body motion, fabric moves naturally, hands with exactly five fingers, nobody speaks. Quiet room tone, no music. No cuts. NO subtitles, NO captions, NO on-screen text, no watermark, no logo." + hành động theo trình tự.
**Cảnh bàn tay che ống kính**: "In the last two seconds she lifts one open palm toward the lens, closer and closer, until the palm COMPLETELY covers the lens: the frame becomes only a blurred extreme close-up of her palm (skin tones only), holding for the last half second." Ảnh bàn tay: "Extreme close-up first-person phone photo: one slim hand, palm open facing the camera, filling the entire frame, no face, no text, exactly five fingers."
**Video B (nói)**: như prompt cảnh nói ở `formats/nhan-vat-noi-truoc-camera.md`, thêm: camera cố định ngang ngực, hướng mặt ≤ 30°, "7–8 động tác nối nhau, mỗi động tác gắn với từ đang nói" (chạm đúng chỗ đang nói: kéo gấu áo, nắn cổ tay áo, sờ vải; mặt: nghiêng đầu, nhắm mắt khi nhấn, liếc xuống đồ rồi nhìn lên), "speaks quickly and continuously like a live-stream seller, only tiny breaths". Khi cần xem chi tiết: "takes one step toward the camera and leans in slightly" thay vì zoom. Chỉ cho xoay (≤ ±60°, mặt vẫn hướng camera) khi khung ảnh đầu rộng tới giữa đùi.
Ảnh khung đầu B: dáng THƯ GIÃN (chống hông, dồn một chân, nghiêng đầu), không đứng thẳng tay buông (clip kế thừa dáng cứng của khung đầu); ghi tỉ lệ khung ("đầu ~1/5 chiều cao, cắt ở giữa đùi"); đừng nhắc "tripod/phone".
Nước ảnh và màu: hỏi người dùng muốn ảnh điện thoại đời thường hay ảnh "đẹp lung linh kiểu app làm đẹp"; mô tả ánh sáng trung tính, cấm các từ khiến ảnh bóng/điện ảnh (glass skin, glowing, cinematic, golden hour, bokeh, 8K).

## 8. Rủi ro đã gặp và cách tránh
- **Lệch chi tiết đồ** (chữ in, họa tiết, ren, logo thêu thành chữ vô nghĩa, khóa kéo): đồ vào bằng ảnh tham chiếu; soi từng ảnh và từng clip cạnh ảnh đồ gốc; cận chữ/logo bằng ảnh thật nếu công cụ vẽ sai.
- **Màu đồ trôi** giữa ảnh và clip (váy hồng-đỏ ra san hô-cam): so màu đồ trong clip với ảnh gốc; da/sàn cùng dải màu nên không chỉnh chọn lọc được → sửa ở prompt (ánh sáng trung tính hơi mát) hoặc làm lại clip.
- **Mặt sau của đồ**: không có ảnh mặt sau thì công cụ tự bịa. Xin ảnh mặt sau, hoặc viết cố định mô tả mặt sau đơn giản, hoặc bỏ cảnh quay lưng. Xoay nửa vòng khi khung hẹp làm méo cổ áo/thân; khung rộng tới giữa đùi + xoay nghiêng thì áo không méo.
- **Mặt trôi/lệch ở toàn thân xa** (mặt nhỏ, chân gầy, phần thấp cắt khung): ưu tiên nửa người/đặc tả; mặt ≥ ~14% chiều cao khung; bản "điện thoại che mặt" né hẳn lỗi này nhưng bỏ nhận dạng khuôn mặt (tùy chọn, hỏi).
- **Bàn tay**: ngón thừa/cứng, tay đè lên logo ở cuối clip → ghi "exactly five fingers", xem cuối từng clip.
- **Chuyển cảnh hai khung** (bàn tay → ảnh neo), nhảy: thử 1 cảnh; không ra thì thay bằng cắt + chớp ở dựng. Đổi áo giữa chuyển động: không làm.
- **Bị chặn/lỗi**: cảnh catwalk 8 s, quay lưng, đi tới camera hay bị chặn → thử ảnh ứng viên thứ hai, rút còn 4 s; lỗi "dịch vụ không hoạt động" thường chập chờn → thử lại cách vài phút, không đổi nội dung theo hướng lách; ảnh khung đầu giống người nổi tiếng bị từ chối → đổi ứng viên; "hoạt động bất thường" sau nhiều lượt liên tiếp → dừng, nghỉ, báo người dùng (`references/08-dieu-khien-cong-cu.md`). Trang phục khoét sâu trên giường, ngọn lửa, nước dễ bị chặn.
- **Prompt ảnh quá dài** có thể làm công cụ báo lỗi (đã gặp ở ~4.000 ký tự; giữ ≲ 3.700 và đo giới hạn thật). **Thêm nhiều câu cấm** ("no phone / no mirror / copy her face exactly...") từng làm bị chặn: thêm từng câu một. Nhắc đến vật không muốn thấy (chân máy, điện thoại) làm công cụ vẽ chúng vào hình.
- **Cụt cuối câu / sàn tốc độ đọc (B)**: công cụ đọc ~4–5 chữ/giây; 43–48 chữ/8 s bị cụt (mất cả câu chốt). Viết lại ngắn (34–37 chữ), tạo lại clip, kiểm từng từ bằng phiên âm; đoạn cụt dở thì tắt tiếng và tua nhanh đoạn im ở dựng.
- **Tiếng thừa ở đuôi clip**: quét RMS 50 ms ở chỗ nối, tắt đoạn đó trước khi chuẩn âm.
- **Áo khoác mặc phanh** bị nhân vật tự cài khuy che áo trong: ghi "the jacket stays open the whole clip".
- **Nhân vật lệch giữa clip**: cùng ảnh tham chiếu, kiểm từng cặp clip; dáng người, kiểu tóc, phụ kiện nhận dạng là lựa chọn của người dùng (hỏi), một khi chốt thì giữ.
- **Chạy dồn dập** làm công cụ báo bất thường: chạy từng việc một, nghỉ giữa các lô.

## 9. Hậu kỳ
Chi tiết: `references/09-dung-hau-ky.md`, `remotion-kit/`, `scripts/`.
**A**: ghép clip + chuyển cảnh (whip, zoom-blur, chớp, cắt) + nhạc, tắt tiếng clip, logo nhỏ che dấu của công cụ ở góc nếu cần (hoặc bản không dấu / cắt-zoom nhẹ). Đo BPM và vị trí drop của nhạc người dùng, đặt biến hình đúng drop, mọi cú cắt rơi vào kick, nhấp nhẹ (zoom 1–3%) theo nhịp sau drop. Kiểm cú cắt rơi đúng nhịp bằng cách đo mốc; kiểm đồ khớp ảnh gốc từng clip; kiểm nhận dạng. Nhạc: người dùng cấp (mặc định), hoặc nhạc không bản quyền; đừng tự tải nhạc có bản quyền.
**B**: ghép bằng công cụ dòng lệnh (ffmpeg), không dùng bước dựng nào đổi màu. Vì sao: bước dựng bằng đồ họa lập trình từng đổi màu da (xuất dải màu khác) làm hỏng cân màu đã chỉnh. Trình tự: chỉnh màu từng clip về CÙNG một mục tiêu (đo màu da và vùng trắng bằng không gian LAB; mục tiêu lấy từ video mẫu, ví dụ một mẫu đã dùng L≈67 a≈22 b≈10,5) để hết lệch màu giữa clip → phóng 2× (Lanczos) + làm nét nhẹ nếu nguồn 720p → logo → chuẩn âm ~−16 LUFS. Không zoom số: clip nguồn 720p bị mờ khi phóng; muốn nhìn chi tiết thì nhân vật bước lại gần camera. Cuối video giữ khung cuối ~0,3 s và giảm tiếng ~0,12 s để không cụt đột ngột.
Số đo cần báo (B): âm tiết/phút (mẫu 315–346; nên ≥ ~290), khoảng ngừng dài nhất, mức chuyển động, % chiều cao mặt, 0 chữ lạ.

## 10. Dự toán thô
- **A** (~24 s): 6 clip ~4 s + 2 clip dự phòng; ~8 ảnh (2 ảnh neo + 6 ảnh cảnh) cho một bộ đồ. Mỗi bộ đồ thêm: +6 clip. Làm sạch ≈ 20 phút; thực tế có lỗi/thử lại ≈ 60 phút.
- **B** (~24–32 s): 3–4 clip 8 s + 1–2 clip làm lại; 3 ảnh khung đầu ứng viên để chọn. Dự phòng +20–30% (clip cụt cuối câu, lệch đồ).
- Clip ngắn thường rẻ hơn clip dài: lấy giá thật từ `tools/`. Thử 1 cảnh đạt (mặt, đồ, không chữ lạ) rồi mới nhân bản.
