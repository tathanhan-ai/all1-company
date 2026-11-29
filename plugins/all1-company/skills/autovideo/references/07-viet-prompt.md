# Bước 7: Viết prompt ảnh và video

Mục tiêu: mỗi cảnh có **một prompt ảnh và một prompt video** viết đúng "phương ngữ" của công cụ đã chọn. Prompt tốt = mô tả đủ để kết quả đúng ngay lần đầu, vì mỗi lần làm lại tốn chi phí.

Mục lục: 1 Nguyên tắc · 2 Prompt ảnh · 3 Prompt video · 4 Nhiều shot trong một clip · 5 Thoại · 6 Chữ và câu cấm · 7 Nhất quán · 8 Chuyển động và biến hóa · 9 Tránh bị chặn · 10 Phương ngữ công cụ · 11 Kiểm trước khi gửi · 12 Định dạng giao

## 1. Nguyên tắc
1. **Một cảnh = một prompt ảnh + một prompt video**; không gộp nhiều cảnh vào một prompt (trừ nhiều shot có chủ đích, mục 4).
2. **Đọc `tools/<công cụ>.md` mục 8 trước khi viết**: ngôn ngữ prompt, độ dài, cách tả camera/thoại, từ nên/không nên dùng khác nhau giữa các công cụ.
3. **Cụ thể và đời thường hơn là hoa mỹ**: ai (khối nhận dạng), ở đâu, ánh sáng gì, đang làm gì theo thứ tự, camera ra sao, âm thanh gì. Từ "đẹp", "ấn tượng" không giúp công cụ.
4. **Mô tả điều muốn thấy** bằng câu khẳng định; phủ định nặng ("không có…") nhiều model hiểu kém, có thể ngược lại gây xuất hiện thứ bị cấm. Ngoại lệ là câu cấm chữ/logo ở mục 6: nên có, và nếu công cụ có ô negative prompt riêng thì đặt ở đó (không thì để cuối prompt). Hiệu lực của câu cấm khác nhau giữa các công cụ: xem hồ sơ và kiểm bằng clip thử.
5. Không bịa chi tiết sản phẩm ngoài thông tin người dùng đưa.

## 2. Prompt ảnh (khung đầu, ảnh neo, ảnh cảnh)
**Phong cách hình ảnh** (bước 4) quyết định phần "Look": lấy khối ảnh trong `phong-cach/<kiểu>.md` mục 3 đặt ở **cuối prompt ảnh** (sau nhân vật, trang phục, bối cảnh, hành động) và khối video ở cuối prompt video; chép nguyên văn, chỉ điền các chỗ `<…>`, đừng tự nghĩ lại. Công thức dạng video thường kèm sẵn dòng "Look"/ngôn ngữ hình viết cho kiểu chân thật: khi phong cách đã chọn khác, thay các dòng đó bằng khối của phong cách, giữ phần cấu trúc và hành động. Người dùng có phong cách riêng thì dùng của họ. Công cụ nào đã có ghi chú ở mục 7 của phong cách đó thì áp dụng ghi chú.
Thứ tự gợi ý: **khối nhận dạng nhân vật** → trang phục → bối cảnh và ánh sáng thật → tư thế/hành động đóng băng → cỡ cảnh và góc → tỉ lệ khung → kiểu ảnh ("ảnh chụp bằng điện thoại, ánh sáng tự nhiên" nếu muốn real).
**Ảnh có người, kiểu chân thật (mặc định):** dùng khung 14 khối `phong-cach/khung-prompt-anh-chan-that.md` thay cho thứ tự gợi ý trên (khối mặt đứng đầu và nhắc lại ở cuối, da thân đồng bộ với da mặt, hậu cảnh nét có tên vật, ≥ 4 vật có màu, cấm chữ), ba luật viết và bảng lỗi ở `references/13-anh-nhan-vat-chan-that.md`. Rà bằng `python "<thư mục skill>/scripts/kiem_prompt_anh.py" prompts/Cxx.txt --toi-da 3700` (Flow). **Ảnh hỏng: viết lại prompt ĐẦY ĐỦ thành bản -v2, -v3; không đưa patch lẻ vào cuối** (patch làm khối mặt trôi xuống giữa prompt, công cụ nghe kém đi).
- Ảnh khung đầu của clip: cỡ cảnh đúng với clip, nhân vật ở tư thế *bắt đầu* hành động, có chỗ trống cho chuyển động.
- Ảnh có tham chiếu: nói rõ ảnh nào dùng cho gì ("giữ nguyên khuôn mặt từ ảnh 1, sản phẩm từ ảnh 2").
- Tỉ lệ khung ảnh trùng tỉ lệ video; ảnh gần trắng/trong suốt hay bị công cụ xử lý khác.
- Không chữ trong ảnh (chữ do công cụ vẽ thường sai).
- Ảnh gần như không tốn chi phí thì tạo nhiều ứng viên (ví dụ 4), chọn ảnh tốt nhất.

## 3. Prompt video
Khung gợi ý (dùng được cho hầu hết công cụ; chỉnh theo phương ngữ):
```
[Khối nhận dạng nhân vật / chủ thể — nguyên văn như mọi cảnh]
[Bối cảnh + ánh sáng + trang phục của cảnh này]
[Hành động theo TRÌNH TỰ thời gian: đầu clip → giữa → cuối]
[Camera: cỡ cảnh, góc, chuyển động (cố định / đẩy vào / lia…), MỘT cú máy liên tục]
[Thoại: ai nói gì, nguyên văn, giọng, cảm xúc]
[Âm thanh: tiếng nền, hoặc "chỉ có giọng, mọi thứ khác im lặng"]
[Câu cấm: không chữ/phụ đề/logo trên hình]
```
- Với ảnh→video, prompt mô tả **chuyển động**, không mô tả lại cảnh đã có trong ảnh.
- Cuối clip dễ xảy ra lỗi (đồ biến mất, mặt trôi, cử động lạ): đừng đặt hành động quan trọng ở giây cuối; để chừa đuôi để cắt.

## 4. Nhiều shot trong một clip
Một số công cụ tự cắt nhiều cú máy khi được dặn theo mốc thời gian. Cú pháp mẫu:
```
Shot 1 (0–2 s): [cỡ cảnh] [ai làm gì] [thoại nếu có]
Shot 2 (2–5 s): ...
```
Quy tắc: nêu rõ số người ở mỗi shot, trang phục từng người, nhân vật nào nói câu nào (để mỗi giọng khớp đúng người). Cạnh tranh: lời dài quá khiến shot cuối bị cụt. Kiểm tra bằng clip thử (xem `formats/phim-ngan-nhieu-shot.md` nếu có).

## 5. Thoại trong prompt
- **Công cụ không đọc/khớp môi được ngôn ngữ của người dùng → clip CÂM + lồng tiếng**: không đặt thoại vào prompt video; ghi rõ không ai nói và hành động không cần miệng. Lời đọc nằm trong `prompts/manifest.json` hoặc `am-thanh/loi-doc.txt`, tạo bằng `scripts/tao_giong.py` (hoặc người thật thu). Chọn cảnh không cận miệng.
- Đặt thoại ngay trong prompt video của cảnh, **nguyên văn**, kèm ai nói, giọng và cảm xúc; không tách thành dòng riêng ngoài prompt.
- Đừng ghi "nói tới sát cuối clip": công cụ có xu hướng bịa thêm lời cho đầy thời lượng. Cho thoại ngắn hơn clip, chừa 0,5–1 s đuôi.
- Giữ trong giới hạn chữ/giây của công cụ; vượt thì bị cắt hoặc nói líu.
- Muốn giọng vùng miền: chèn từ đặc trưng vào lời (xem bước 4); ghi tên giọng vào prompt thường vô ích.
- Chỉ-giọng-đọc ngoài hình: ghi rõ "chỉ có giọng đọc, mọi tiếng khác im lặng" để clip sạch tiếng cho dựng.

- **Muốn giọng mặc định của công cụ thì không mô tả giọng** ("warm", "sarcastic", "smile in her voice", giọng trẻ trung…): mô tả giọng và tâm trạng làm giọng đổi giữa các clip hoặc lệch vùng miền. Chỉ để khung hình, cử chỉ, câu thoại trong ngoặc kép, "She says ONLY this", "each phrase said exactly once". Không chỉnh cao độ hậu kỳ. Thêm từ đặc trưng của vùng vào lời. Máy không phân biệt được vùng miền (công cụ phân tích giọng cũng vậy); người dùng nghe tai quyết, và khoảng 1/5 clip có thể lệch dù prompt sạch, nên để dành ngân sách làm lại 1–2 clip.

## 6. Chữ và câu cấm
- Công cụ AI hay tự in chữ/phụ đề vô nghĩa. Kết mọi prompt video bằng câu cấm: *no on-screen text, no subtitles, no captions, no logos, no watermarks* (hoặc tương đương theo hồ sơ công cụ).
- **Đừng đặt cụm chữ trong dấu nháy ở phần mô tả hành động** (công cụ sẽ in cụm đó lên hình). Dấu nháy chỉ dành cho thoại.
- Chữ cần có trên hình (phụ đề, tên, giá, CTA) → vẽ ở hậu kỳ.

## 7. Nhất quán
- Lặp **khối nhận dạng nguyên văn** ở mọi prompt; ghi trang phục mỗi cảnh; đặc điểm dễ trôi (nốt ruồi, xăm, phụ kiện) nhắc lại.
- Cảnh nhiều người: ghi rõ số người, áo của từng người.
- Nhân vật là động vật/đồ vật: nhấn "thật" nếu muốn thật ("real cats, fully furry"), nếu không công cụ có thể vẽ thành người mặc đồ.
- Giữ cùng ảnh tham chiếu/nhân vật lưu sẵn cho cả video.
- Khối nhận dạng cho đồ vật/bối cảnh nền: chỉ lặp những đặc điểm cần giữ ở **mọi** cảnh. Đừng đưa vào khối thứ chỉ có ở vài cảnh (công cụ sẽ tự thêm thứ đó vào cả những cảnh khác); tách phần riêng từng cảnh ra ngoài khối.

## 8. Chuyển động và biến hóa
- **Một cú máy liên tục**; mô tả biến hóa theo trình tự ("đi tới cửa → qua cửa → phòng mới hiện ra") thay vì "chuyển cảnh sang…".
- Khung rộng, nhân vật nghiêng/quay lưng khi biến hóa; có vật làm màn che (cửa, vòm, tấm vải quét ngang) giúp công cụ ghép mượt.
- Camera chuyển động nhẹ, thật (đẩy chậm, handheld nhẹ) thường ổn hơn chuyển động mạnh.

## 9. Tránh bị chặn
Nhiều công cụ chặn hoặc lỗi với: người nổi tiếng/giống người nổi tiếng, trẻ em, lửa/ngọn lửa trong khung đầu, nước/ao/cầu/diều, trang phục hở, bản tin/phát thanh viên, thương hiệu thật. Cách đổi hướng hợp lệ: đổi bối cảnh, đổi vật, đổi ảnh ứng viên, đổi cách diễn đạt, thay bằng Remotion. Đừng thử "lách" bằng cách che giấu ý đồ; thông báo lỗi chặn không tính phí thường chỉ cần đổi nội dung.

## 10. Phương ngữ công cụ
Mỗi công cụ đọc prompt hơi khác: một số thích câu văn xuôi tiếng Anh, một số hiểu tốt tiếng Việt, một số có cú pháp riêng (nhắc ảnh tham chiếu, tag nhân vật, chọn camera preset). Luôn lấy từ `tools/<công cụ>.md` mục 8; công cụ chưa có hồ sơ thì thử một prompt ngắn để học phương ngữ rồi ghi lại.

## 11. Kiểm trước khi gửi (checklist)
- [ ] Khối nhận dạng nguyên văn · trang phục đúng cảnh · số người đúng
- [ ] Prompt ảnh có người: đã chạy `scripts/kiem_prompt_anh.py`, không còn LỖI/CẢNH BÁO, không còn chỗ `⟨…⟩`
- [ ] Hành động theo trình tự, một cú máy
- [ ] Thoại đủ ngắn so với clip và giới hạn chữ/giây; không chữ số trong lời
- [ ] Không cụm chữ trong dấu nháy ngoài thoại; có câu cấm chữ/logo
- [ ] Không nội dung dễ bị chặn; không chi tiết sản phẩm bịa
- [ ] Đúng ngôn ngữ/độ dài/cú pháp của công cụ
- [ ] Hành động quan trọng không nằm ở giây cuối

## 12. Định dạng giao
- Cho người dùng duyệt: người không rành kỹ thuật không cần đọc prompt tiếng Anh. Đưa **bảng cảnh bằng lời thường** (hình gì, làm gì, nói gì) ở Cổng 2; prompt đầy đủ (mỗi cảnh hai dòng `Prompt ảnh:` và `Prompt video:`, kèm thoại) lưu ở `prompts/` để ai muốn xem thì xem. Không có cổng riêng cho prompt: chất lượng prompt được kiểm bằng ảnh/clip thử ở Cổng 3.
- Cho máy làm: file `prompts/Cxx.txt` mỗi clip, bên trong chia hai phần `Prompt ảnh:` và `Prompt video:` như bản duyệt, kèm dòng `Công cụ:` và thông số (prompt ảnh + prompt video + công cụ + thông số) và `prompts/manifest.json` (mã cảnh, lời thoại, ảnh khung đầu, tên file đầu ra). Agent điều khiển công cụ dùng nguyên văn từ file này, không tự đổi (xem bước 8).
