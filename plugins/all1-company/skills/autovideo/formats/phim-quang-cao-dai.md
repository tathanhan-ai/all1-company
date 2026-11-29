# Phim quảng cáo dài 2–6 phút: nhiều nhân vật, kịch bản chỉ lời thoại

Mục lục: 1 Là gì · 2 Nhận biết · 3 Cấu trúc, nhịp · 4 Chia clip · 5 Khả năng cần có · 6 Kịch bản · 7 Prompt · 8 Rủi ro · 9 Hậu kỳ · 10 Dự toán

## 1. Dạng này là gì, khi nào dùng
Phim ngắn dài 1,5–3 phút (bản ~5 phút 16:9: xem mục biến thể ở mục 4), dựng như phim kịch đời thường (văn phòng, gia đình, quán cà phê), 5–6 nhân vật AI nói chuyện với nhau, dẫn người xem từ một nỗi đau quen thuộc đến một lời mời (đăng ký chương trình, thử thách, khóa học, sản phẩm số). Mục tiêu là kêu gọi hành động, nên khác teaser giải trí (`formats/phim-ngan-nhieu-shot.md`).

Dùng khi người dùng có một chương trình/sản phẩm cần quảng cáo bằng câu chuyện thay vì giới thiệu khô. Cần biết trước: chương trình là gì, ai là khách, ý nào bắt buộc phải có trong lời, nền tảng đăng quảng cáo (quyết định luật nội dung ở mục 6).

## 2. Nhận biết khi xem video mẫu
- Dọc 9:16 (hoặc ngang), dài 1,5–3 phút; thoại là chính, nhiều nhân vật, một vài bối cảnh.
- Phim kịch kiểu "công sở": cú cắt trung bình 2–3 s, 60–70% cận/trung cận mặt, ~70% cú tĩnh; thoại dựng theo shot–reverse qua vai; có cảnh phụ không mặt (màn hình app, tay gõ, điện thoại).
- Kết: nhân vật chính nhìn thẳng camera nói lời mời, rồi chữ + đường dẫn.
- Phân biệt hai chất hình: bản "phẳng, sạch, sáng đều" (dễ làm, dễ hiểu) và bản "điện ảnh" (một nguồn sáng có lý do, tiền cảnh mờ, bảng màu có chủ ý, cú giữ dài ở cảnh xúc động). Hỏi người dùng thích hướng nào.

## 3. Cấu trúc và nhịp
Khuôn kể chuyện (mốc giây là tỉ lệ của một phim ~170 s đã làm; đo thời lượng thật theo lời, không đoán):
| Phần | Việc | Ghi chú |
|---|---|---|
| Hook (0–15 s) | Nhân vật chính ở trạng thái đau, có vật làm "móc" (ví dụ cuộc gọi cho mẹ, ngọn đèn bàn) | Nỗi đau phải hiểu ngay trong 2–3 s |
| Áp lực (15–55 s) | Hai phe đối lập; cùng một việc, một người mất cả ba ngày, người kia một buổi sáng; hệ quả (bị nhắc, sắp bị đánh giá) | Cắt nhanh khi nói |
| Người dẫn đường (55–70 s) | Một người bạn gợi ý hỏi người đã vượt qua; người đó "từng như bạn" | Cú giữ lâu hơn ở khoảnh khắc đồng cảm |
| Lời giải (70–108 s) | Hỏi–đáp: khái niệm là gì, học ở đâu, vướng thì sao, điều kiện hoàn thành, hỗ trợ ra sao | Mỗi khái niệm lạ giải thích bằng ví dụ đời thường; có thể chen cảnh phụ minh họa |
| Montage (108–121 s) | Dải cảnh im lặng cho thấy thời gian trôi, nhân vật làm quen việc | Không thoại |
| Payoff (121–158 s) | Quay lại ĐÚNG chỗ ở phần áp lực, đảo thế cờ: người từng hơn nay xin chỉ | Vật "móc" ở hook xuất hiện lại |
| Lời mời (158–170 s) | Nhân vật nhìn camera, một câu chốt + nút/đường dẫn | Màn chữ cuối giữ lại |
Móc lặp: một vật hoặc câu lặp lại ở đầu và cuối để hook và payoff "nói chuyện" với nhau. Màu theo hồi: đêm = tối, hổ phách + xanh mòng két; ngày = sáng sạch be/trắng/xanh lá (R/B ≈ 1,05–1,15, không ngả vàng); cuối = ánh chiều sau mưa như phần thưởng. Hook mạnh trong 3 s; nếu đổi mở đầu thì làm 2 bản (hai hook, cùng thân phim) để người dùng chọn hoặc chạy thử.

## 4. Cách chia cảnh/clip
- 1 clip = 6–10 s, 4–5 shot, 1–3 người nói. Phim 2,5 phút ≈ 18–20 clip. Một clip tối đa 3 người nói, khung mỗi shot ≤ 2 người.
- Tốc độ lời: thiết kế 3,5–4 chữ/s (đo được tới ~4,5 chữ/s ở một số clip nhưng đừng dựa vào). Clip 10 s ≤ ~38 chữ; 42–46 chữ phải tách clip.
- Làm **bảng chia clip**: dòng lời nào ở clip nào (không đổi chữ), cảnh, nhân vật trong khung, trang phục. Ghi vào một tệp dữ liệu (manifest) để sinh prompt và phụ đề từ cùng một nguồn.
- Cảnh phụ không mặt (màn hình sản phẩm, tay gõ, lịch, sơ đồ): quay màn hình/đồ họa ở hậu kỳ, không bắt công cụ video vẽ chữ hay giao diện.
- Trang phục: chỉ nhân vật chính đổi theo mốc thời gian của truyện; người khác giữ nguyên để dễ nhận.
- Nối clip: cắt thẳng tại RANH GIỚI SHOT, không cắt giữa shot (mục 8).
- Thứ tự làm: (1) lời thoại duyệt xong → (2) bảng thiết kế nhân vật/bối cảnh/trang phục/chia clip → (3) ảnh tĩnh chốt mặt và trang phục (miễn phí/rẻ) → (4) thử MỘT clip hook → (5) chạy lô, kiểm từng clip → (6) dựng.

### Biến thể: phim quảng cáo / affiliate dài ~5 phút, 16:9
- **Hook = nỗi đau thật của khán giả** (từ khảo sát hoặc câu hỏi họ hay gặp), chưa nhắc chương trình. Thân phim: mỗi nỗi đau nhân vật nêu, người kia đáp bằng đúng một phần của chương trình, bằng đối thoại có phản ứng (không hỏi–đáp từng câu ngắn).
- Quy mô: ~45 clip thoại 4–10 s + vài cảnh phụ. Dữ liệu clip lưu **một nơi duy nhất** (file sinh prompt). Hàng đợi gửi: gửi, chờ, lấy clip MỚI NHẤT theo độ dài + vân tay hình, tự gửi lại tối đa 3 lần (công cụ đôi khi bỏ lượt tạo).
- Lời ≥ ~40 chữ một lượt hay bị bỏ chữ: tách đôi khi làm clip.
- Lồng giọng cả phim bằng dịch vụ giọng (đổi giọng hoặc TTS; `references/12-long-giong-ngoai.md`); khi làm lại vài clip thì chỉ dựng lại giọng của những clip đó.
- Dấu nhận dạng trên da bị vẽ hai lần ở vài clip: thêm "exactly ONE tattoo", soi từng clip.
- Phụ đề: bước chia dòng chậm (khoảng 15–20 phút/phim), chạy sớm và song song.
- Bao bì thương hiệu thật có thể lọt vào kệ hàng, biển hiệu đọc được: kiểm và chấp nhận hoặc đổi.
- Bản gửi xem nhanh: 540p (~18 MB) nếu giới hạn gửi tệp ~30 MB.
- Quảng cáo trên nền tảng có chính sách: viết "đơn về đều" thay cho con số thu nhập; không nêu giá/ngày khi chưa chốt.

## 5. Khả năng cần có ở công cụ
(Thoại khớp môi bằng ngôn ngữ của bạn là điều kiện loại trừ sớm: nhiều công cụ không hỗ trợ. Kiểm `tools/<công cụ>.md` mục 5 và bằng một clip thử. Không hỗ trợ thì làm clip câm + lồng tiếng: bỏ phần lời nói/narrator khỏi prompt video, xem `references/06-ke-hoach-san-xuat.md` mục 3.)
- [ ] Nhân vật lưu sẵn (tên + giọng + ảnh), tối thiểu 5–6 nhân vật trong một dự án
- [ ] Clip dọc ≥ 10 s tự cắt 4–5 shot, 2–3 người nói khớp môi, giọng khác nhau gán đúng người
- [ ] Giữ mặt, trang phục, dấu nhận dạng xuyên ~20 clip
- [ ] Ảnh tĩnh rẻ/miễn phí để chốt mặt và trang phục trước khi tốn clip
- [ ] Đủ hạn mức cho ~20–30 clip (kể cả làm lại); có tài khoản/dự án dự phòng
- [ ] Tải clip về nguyên chất lượng, thứ tự thư viện dễ đối chiếu
Không cần: ảnh khung đầu (nhân vật + prompt là đủ).

## 6. Khung kịch bản
- **Chỉ lời thoại**: tên nhân vật + câu nói, ngăn cảnh bằng `---`. Không lời dẫn, không mô tả hình, không chữ trên màn hình (để ở file thiết kế riêng). Vì sao: người dùng đọc duyệt như người xem; lời dẫn không có trong phim sẽ gây hiểu lầm.
- Thoại liền mạch, hỏi–đáp nối tiếp (một người hỏi, người kia đáp rồi hỏi lại), có LÝ DO cho mỗi bước nhân vật làm; câu quá ngắn, mỗi người một câu rồi chuyển sẽ nghe "cộc". Mỗi lời mở đầu ≥ 8 chữ. Không chữ số. Mỗi khái niệm chuyên môn giải thích bằng lời đời thường.
- Ý chính của chương trình do người dùng yêu cầu phải có trong thoại (tính năng cốt lõi, cách hỗ trợ, điều kiện hoàn thành, câu chốt). Sau khi duyệt, **không đổi chữ nào**; nếu giới hạn công cụ buộc phải cắt thì hỏi lại.
- Ví dụ đoạn lời giải (trung tính): "NGƯỜI MỚI: Nghe hay đấy, mà anh học ở đâu thế? / NGƯỜI DẪN: Có một chương trình làm đúng một việc mỗi ngày, không cần biết lập trình. / NGƯỜI MỚI: Lỡ em vướng thì sao hả anh? / NGƯỜI DẪN: Vướng ở đâu có người gỡ ở đó, em chỉ cần làm đủ số ngày là xong."
- Luật nội dung quảng cáo (mặc định an toàn, hỏi người dùng nền tảng cụ thể): nhân vật hư cấu + nhãn "hình ảnh tạo bằng AI"; không nêu số tiền, không hứa thu nhập, không dùng người/kênh thật làm bằng chứng khi chưa có phép; có câu "kết quả tùy mỗi người" nếu liên quan thu nhập.
- Hỏi người dùng: chương trình/sản phẩm và điều kiện (nói được gì, cấm nói gì) · nhóm khách và nỗi đau chính · độ dài · nhân vật chính (có ảnh tham chiếu không) · giọng vùng miền · chuẩn hình (phẳng/điện ảnh) · có hai hook không.

## 7. Khung prompt
Sinh prompt từ MỘT tệp dữ liệu (lời, cảnh, nhân vật, trang phục) để sửa một chỗ là sửa được cả phim.
```
Vertical 9:16 Vietnamese drama scene, <N> seconds, photorealistic, <ánh sáng của CẢNH này: một nguồn sáng có lý do>,
<camera: static / slow push-in>. Only the actors' natural voices and faint room tone: no music, no subtitles,
no captions, no text on screen, no logo.
Setting: <bối cảnh, lặp nguyên văn ở mọi clip cùng cảnh; tiền cảnh mờ (cây, cốc, mép vai); khung-trong-khung nếu hợp>.
Characters: <Tên A + khối nhận dạng + áo hôm nay>; <Tên B + áo cố định>. Each keeps the SAME outfit in every shot.
Shot 1 (0–2 s): <cỡ cảnh> ... <A> says in a Vietnamese voice: "<lời>"
Shot 2 ... (shot–reverse qua vai cho hội thoại; chèn cận tay/vật làm nhịp; cú phản ứng 1 s)
```
- **Khối nhận dạng nhân vật chính**: "her face matches her character reference exactly" + đặc điểm riêng (tóc, nốt ruồi…) + phụ kiện cố định. Dấu trên da (xăm, nốt ruồi): ghi "on the bare skin, never printed on any clothing, exactly one…, written once only" và chọn cổ áo đủ rộng để lộ vùng đó; khung cận chỉ nhắc dấu nằm trong khung.
- **Da và nước ảnh**: ghi "ordinary unretouched phone snapshot, visible pores, not airbrushed". Tránh "cinematic, flattering light, smooth skin, mature, tired, dark circles": ra da nhựa hoặc mặt già.
- Ngôn ngữ hình ghi thẳng vào từng shot: "shot through a window with rain droplets, focus pulls from the droplets to the figures"; "over-the-shoulder close-up"; "insert close-up of a hand pressing the switch".
- Ảnh tĩnh chốt mặt và trang phục trước khi làm clip; vùng ngực/dấu nhận dạng chỉ nhắc khi khung có chúng.
- Chi tiết công cụ: `tools/flow.md` mục 6, 8. Nguyên tắc: `references/04-nhan-vat-tai-san.md`, `references/07-viet-prompt.md`.

## 8. Rủi ro đã gặp và cách tránh
| Vấn đề | Nguyên nhân | Cách chữa |
|---|---|---|
| Cảnh chớp nhoáng 0,1–0,5 s "không liên quan kịch bản" | Cắt đầu/đuôi clip theo giây tròn giữa shot, sót mảnh shot khác | Dò ranh giới shot và lập điểm vào/ra theo shot + mốc từ (`scripts/cat_shot.py` kết hợp `scripts/moc_tu.py`); shot còn < 0,9 s thì nhảy tới ranh giới; bỏ shot ~0,5 s cuối clip nếu liền sau là shot ngắn mở clip kế; dò lại trên bản ghép |
| Mặt chính "xấu/già/nhựa" | Nhân vật tạo từ ảnh toàn thân (mặt nhỏ); prompt có từ mature/tired/cinematic | Tạo lại nhân vật từ ảnh mặt cận; sửa prompt như mục 7; chốt mặt bằng ảnh tĩnh |
| Dấu nhận dạng bị vẽ lên vải, nhân đôi, hóa thành hình khác (ví dụ quả cherry) | Cổ áo nông; từ mô tả gây hình | Cổ rộng; "bare skin… written once"; bỏ từ gây hình; soi từng shot bằng cắt vùng ngực |
| Gán nhầm clip khi lấy từ thư viện | Lưới thư viện nhiều cột, bước click lệch | Dùng cách lấy theo lưới đúng; LUÔN đối chiếu thoại whisper với kịch bản sau khi lấy |
| Bị báo hoạt động bất thường sau ~7 lượt gửi liên tiếp | Chống bot | Gửi thưa theo cụm, nghỉ; chuyển sang hồ sơ/tài khoản khác do người dùng tự đăng nhập; dự án mới phải có đủ nhân vật; không lách (`tools/flow.md` mục 7, 11) |
| Tiếng thừa cuối clip ("Wow!", tiếng đập) | Công cụ tự thêm | Cắt theo mốc cuối lời; đo clip gốc |
| Phụ đề lệch ~1 s | Whisper ghi số thành chữ số ("21", "3"), nội suy sai | Ánh xạ cả CỤM chữ của kịch bản vào mốc whisper, không nội suy |
| Phim dài hơn dự kiến (2:49 so với 2:30) | Chưa tính khoảng lặng và cảnh phụ | Tính thời lượng từ tổng chữ ÷ tốc độ + khoảng lặng ngay ở bảng chia clip; báo người dùng nếu lệch |
| Dung lượng trung gian rất lớn (hàng GB) | Nhiều bản dựng | Không tự xóa; hỏi người dùng rồi mới dọn |

## 9. Hậu kỳ
- Dựng master: cắt từng clip theo danh sách vào/ra, 1080×1920, 24 fps, chuẩn âm từng clip (khoảng −17 LUFS) rồi nối; lưu mốc từng clip và mốc từ.
- **Phụ đề**: một dòng ngắn ở đáy (≤ ~24 ký tự, ≤ 4 chữ/khối, không cắt giữa từ ghép); chữ đang nói tô màu nhấn và to nhẹ (~1,1×); font đậm, in hoa. Không tiêu đề chồng, không khung đồ họa rối. Khung minh họa chỉ khi giải thích chương trình. Màn kêu gọi cuối giữ lại. Logo riêng ở góc để che dấu hiệu của công cụ (xem `tools/flow.md` mục 4).
- **Âm thanh**: phim kịch tính nên không nhạc nền liên tục (hỏi người dùng). SFX tự tổng hợp thay vì thư viện sẵn: nền trầm kéo dài, tích tắc, cú đập siêu trầm có vang, hít vào, nhịp tim, ít cue (≈ 11 cue cho 170 s) đặt theo cụm lời. Loa điện thoại không có dưới ~150 Hz nên cú đập cần lớp 55–165 Hz. Âm "ting/sparkle/riser" có sẵn nghe rẻ với phim chính kịch. Nếu người dùng muốn nhạc: tự soạn dâng bậc theo hồi, đỉnh ở cao trào, lặng trước lời mời; nghe thử trước.
- Không tăng tốc phim nếu người dùng nghe bản gốc đã ổn. Chuẩn âm cuối −16 LUFS.
- Giao: bản đầy đủ + bản nhẹ 720p; hai bản nếu có hai hook.
- Kiểm: dò cú cắt trên master bằng `scripts/cat_shot.py` (shot < 0,9 s chỉ nên là phản ứng hợp lý), chép lời cả phim và căn với kịch bản bằng `scripts/moc_tu.py --loi-kich-ban`, tờ khung hình từng clip bằng `scripts/to_khung.py` (mặt, dấu nhận dạng, trang phục), chữ không che mặt, màu R/B, tiếng thừa ở chỗ nối. Nói rõ phần chưa nghe bằng tai.
- Xem `references/09-dung-hau-ky.md`, `references/10-kiem-va-giao.md`, `remotion-kit/`, `scripts/`.

## 10. Dự toán thô
- 18–20 clip chính + ảnh tĩnh nhân vật/trang phục (miễn phí/rẻ) + 6–8 cảnh phụ ở hậu kỳ.
- Lần đầu với nhân vật có dấu nhận dạng phức tạp: ngân sách thực tế khoảng 1,5–1,6 lần kế hoạch không lỗi (đã gặp: làm lại clip vì mặt, dấu nhận dạng, đổi tài khoản). Dự phòng +50% cho lần đầu, +20% khi đã có nhân vật và prompt mẫu.
- Thời gian: nhân vật + ảnh tĩnh 1–2 giờ; chạy lô 3 clip/lượt, mỗi lượt vài phút + giãn cách; kiểm từng clip; dựng và render 1–2 giờ. Cả phim thường 1 ngày làm việc.
- Quy ra đơn vị tính phí: `tools/flow.md` mục 9.
