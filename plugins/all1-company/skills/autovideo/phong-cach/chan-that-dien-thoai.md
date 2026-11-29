# Phong cách: Chân thật như điện thoại thật chụp
Trạng thái: công thức rút từ nhiều lô ảnh nhân vật đã làm thật bằng Nano Banana (Pro và 2.x) trong Flow, và từ nhiều clip. Công cụ ảnh khác: chưa kiểm, xem mục 7.

Mục lục: 1 Là gì · 2 Nguyên tắc · 3 Ba công thức nước ảnh · 4 Khối cho clip và biến thể · 5 Từ nên dùng / tránh · 6 Dấu hiệu lộ AI và cách chữa · 7 Cách kiểm · 8 Ghi chú theo công cụ
Đi kèm: khung prompt đầy đủ `phong-cach/khung-prompt-anh-chan-that.md`, bộ negative `phong-cach/negative-anh-chan-that.md`, quy trình tạo nhân vật `references/13-anh-nhan-vat-chan-that.md`, script rà prompt `scripts/kiem_prompt_anh.py`.

## 1. Là gì, khi nào dùng
Ảnh và clip trông như người thật cầm điện thoại chụp hoặc quay: ánh sáng đời thường, màu nhạt hơi bẩn, nét sâu cả khung, da có lỗ chân lông, bố cục không quá hoàn hảo.
Hợp: bán hàng, review, giới thiệu sản phẩm, hướng dẫn, nội dung kiểu người thật chia sẻ (UGC), quảng cáo cần tạo niềm tin. Kém: ít "wow" hơn kiểu điện ảnh (xem `phong-cach/dien-anh.md`, `phong-cach/quang-cao-bong-bay.md`).
**Đây là nước ảnh mặc định.** Chỉ chuyển sang kiểu đẹp khi người dùng nói rõ ("làm kiểu lookbook / ảnh bìa / ảnh nghệ thuật") cho đúng bài đó; trang phục đẹp hay bối cảnh sang không phải cái cớ để tự chuyển.

## 2. Nguyên tắc và lý do
**Bốn trụ cột**
1. **Ảnh SẠCH, nét**, không grain, không noise, không artifact. Ảnh điện thoại thật rất sạch; thêm `film grain`, `noise`, `JPEG artifacts` "cho giống thật" làm ảnh vỡ và bẩn (sai lầm đã mắc).
2. **Ánh sáng PHẲNG, tẻ nhạt**: đèn trần, đèn tuýp, ánh ngày u ám. Không rim light, không golden hour, không bóng nghệ thuật. Ánh sáng đẹp là thứ lộ ảnh AI.
3. **Màu NHẠT, tương phản THẤP**, hơi bệt, hơi xỉn; trắng không ra trắng chuẩn. Không rực, không color grading.
4. **Nét SÂU cả khung**: thấy rõ vật hậu cảnh, không xóa phông.
Cộng thêm: khoảnh khắc không diễn, bối cảnh hơi bừa thật, da bóng dầu loang lổ.

**Năm đặc điểm ảnh điện thoại thật** (ảnh phone thì DẸT, ảnh AI thì CÓ KHỐI; AI hay dùng ánh sáng có hướng để "điêu khắc" khuôn mặt nên đẹp nhưng lộ ngay)
1. Mặt dẹt, không khối: ánh sáng chính diện phẳng, không bóng dưới gò má, không bóng cạnh sống mũi.
2. HDR kéo sáng vùng tối, nên tương phản cục bộ thấp.
3. Màu hơi bẩn: ám xanh lá từ cây, ám vàng từ đèn trong nhà.
4. Da bóng loang lổ ở trán, đầu mũi, cằm (không phải "glow" đều mượt).
5. Nét hơi mềm: phone làm da hơi mịt, không sắc từng sợi lông mi.

**Thật không có nghĩa xấu.** Giữ độ thật bằng nước ảnh và ánh sáng, không bằng cách bôi khuyết điểm lên mặt (cấm viết `blemishes`, `asymmetric face`, `plain looking`). Mặt vẫn phải đúng tham chiếu và dễ nhìn.

## 3. Ba công thức nước ảnh (chọn MỘT, dán nguyên văn, đủ mọi mục con)
**Công thức 1: ban ngày, trong nhà hoặc ngoài trời**
```json
"PHOTO_LOOK": {
  "device": "an ordinary photograph taken with an iPhone, handheld, unedited and unfiltered, no beauty mode",
  "exposure_rule": "The picture is NORMALLY EXPOSED and CLEARLY BRIGHT, an ordinary well-lit everyday snapshot. It is NOT a dim moody photo, NOT underexposed, and NOT blown-out white either.",
  "light_source": "PLAIN AMBIENT DAYLIGHT ONLY: bright but overcast daylight fills the room evenly and gently from the front. There is NO warm golden sunbeam, NO shaft of light across the face, NO patch of sun on the wall, a plain bright day with no drama at all.",
  "flatness_rule": "FLAT PHONE-HDR LOOK: the frontal ambient light gives the face NO sculpted dimension, no contouring shadow under the cheekbones, no shadow beside the nose bridge, no jawline shading. Phone HDR lifts every shadow so local contrast is LOW and the whole image looks flat and dimensionless.",
  "dirty_color_rule": "Slightly DIRTY colour cast picked up from the surroundings (green bounce from plants, yellow from indoor lamps): whites are never pure white, colours are never clean or pure, everything mildly desaturated, LOW CONTRAST, no cinematic grading, no teal-orange, no deep blacks.",
  "uneven_shine": "Patchy uneven specular shine on the forehead, nose tip and chin: bright hot spots in some places and matte in others, NOT an even glow across the skin.",
  "phone_softness": "Typical phone image processing: skin looks slightly soft, fine details like individual eyelashes and hair strands are NOT razor sharp.",
  "background_sharpness_PROVE_IT": "THE BACKGROUND IS IN FOCUS AND THE PROOF MUST BE VISIBLE: ⟨name 3 background objects⟩ are ALL AS SHARP AND AS READABLE AS THE FACE. A real phone camera at this distance cannot blur a background. If anything behind the subject looks softer than the face, the image is WRONG.",
  "quality": "CLEAN and sharp phone image, absolutely no film grain, no visible noise, no JPEG artifacts, no texture overlay",
  "no_vignette": "evenly bright across the whole frame, no vignette, no darkened corners",
  "overall": "the image should look completely unremarkable, like a random photo in a normal person's camera roll that nobody thought twice about"
}
```
**Công thức 2: flash ban đêm.** Bí quyết: tả HỆ QUẢ NHÌN THẤY ĐƯỢC, ghi "flash đánh thẳng" suông thì công cụ bỏ qua.
```json
"PHOTO_LOOK": {
  "device": "an ordinary night photograph taken with an iPhone using the built-in flash, handheld, unedited and unfiltered",
  "flash_PROVE_IT": "THE FLASH FIRED AND THE PROOF MUST BE VISIBLE: a hard direct burst of white light hits the subject from the front, so the forehead, nose and chest are BLOWN OUT slightly white and lose detail, and a HARD DARK SHADOW is thrown sharply onto the wall right behind. Everything more than two metres behind falls off into near BLACK. If there is no hard shadow behind and no blown-out highlight on the skin, the flash did not fire and the image is WRONG.",
  "flatness_rule": "The direct frontal flash flattens the face completely: NO contouring shadow under the cheekbones, no shadow beside the nose bridge, no sculpted dimension at all.",
  "dirty_color_rule": "cheap flat colour: harsh white flash mixed with dirty yellow street light, whites are never pure, no cinematic grading, no teal-orange",
  "uneven_shine": "patchy specular shine on the forehead, nose tip and chin from the flash, NOT an even glow",
  "phone_softness": "typical phone night processing: skin looks slightly soft, fine details are NOT razor sharp",
  "background_sharpness": "everything within flash range stays IN FOCUS and readable, no portrait-mode blur, no bokeh balls",
  "quality": "CLEAN phone image, no film grain, no visible noise, no JPEG artifacts",
  "no_vignette": "no artistic vignette, no darkened corners added for effect",
  "overall": "the image should look like a snapshot someone fired off at night without thinking"
}
```
**Công thức 3: đèn ngủ / đèn vàng trong nhà ban đêm**
```json
"PHOTO_LOOK": {
  "device": "an ordinary night photograph taken with an iPhone indoors, handheld, unedited and unfiltered, no beauty mode, NO flash",
  "light_source": "the only light is a cheap warm yellow bedside lamp or ceiling light already in the room: dim, plain and directionless. NO rim light, NO backlight, NO artistic shadow, NO candle glow.",
  "exposure_rule": "the room is slightly UNDER-LIT the way a real room at night is, but the face is still clearly visible and normally exposed: not a dark moody portrait, not a black silhouette",
  "flatness_rule": "FLAT PHONE-HDR LOOK: phone HDR lifts the shadows so local contrast is LOW and the face has NO sculpted dimension.",
  "dirty_color_rule": "cheap warm yellow-orange cast over everything, whites read as dull yellow-grey and never as pure white, colours are dirty and mildly desaturated, no cinematic grading, no deep blacks",
  "uneven_shine": "patchy uneven shine on the forehead, nose tip and chin, NOT an even glow",
  "phone_softness": "typical phone low-light processing: skin looks slightly soft, fine details are NOT razor sharp",
  "background_sharpness": "the room behind stays visible and reasonably in focus, no portrait-mode blur, no bokeh",
  "no_hair_halo_rule": "There is NO light source behind the subject: hair edges are DARK against the room with NO bright outline, no glowing rim on hair, arms or shoulders.",
  "quality": "CLEAN phone image, no film grain, no visible noise, no JPEG artifacts",
  "no_vignette": "no vignette, no darkened corners",
  "overall": "the image should look completely unremarkable, a photo taken at night and never edited"
}
```
**Chọn công thức nào:** ngày → 1; đi tiệc/quán tối/xe cộ ban đêm → 2; trong nhà tối → 3.

**Lỗi hiện giao diện app camera.** Ghi `"default camera app"` thì công cụ vẽ luôn giao diện (nút chụp, thanh PHOTO/VIDEO). Tả KẾT QUẢ là một bức ảnh, không nhắc chữ "app": `"device": "an ordinary photograph taken with an iPhone front camera, handheld at arm's length, unedited and unfiltered, no beauty mode"`. Thêm ràng buộc: `This is the final photograph itself, NOT a screenshot, NOT a phone screen, NOT a camera app interface. No UI of any kind appears in the image.`

## 4. Khối cho clip và biến thể theo đối tượng
**Khối video** (đặt cuối prompt clip):
```
Look: real phone video, one continuous take, camera still or very slight handheld movement, natural lighting, neutral colours with no yellow cast, deep focus, natural body motion with small breaths, hands with exactly five fingers, room tone only. NO subtitles, NO captions, NO on-screen text, no watermark, no logo.
```
**Biến thể theo đối tượng**
- Người nói thẳng camera: thêm "framed from the top of the head to mid-thigh, head about 1/5 of the frame height, relaxed pose with weight on one leg, light minimal makeup".
- Sản phẩm: "the product copied faithfully from the attached photos, shape, buttons, lights and labels never change"; không đoán chi tiết ngoài ảnh.
- Phong cảnh / drone: "clear sunny afternoon, pale blue sky, natural muted colours, low contrast, deep focus, looks like real drone footage"; tiền cảnh lớn + người nhỏ rải lộn xộn.
- Tay / thao tác (nấu ăn, hướng dẫn): "real smartphone photo, high angle about 50–60°, fixed set, white objects stay neutral white, hands only, exactly five fingers, no face".
- Cảnh từ ảnh tham chiếu: "make ONE photograph; the references are the ONLY source of the face, do not copy their layout, background or clothes".

## 5. Từ nên dùng · Từ nên tránh
| Nên dùng | Vì sao |
|---|---|
| ordinary, plain, everyday, unretouched | kéo ảnh về đời thường |
| iPhone / phone photo, handheld | định khung và nét như điện thoại |
| flat lighting, ambient daylight, ceiling light | ánh sáng có nguồn thật, không đổ bóng kịch tính |
| neutral white balance, dirty colour cast, mildly desaturated | tránh ngả vàng sạch sẽ kiểu quảng cáo |
| deep focus, background as sharp as the face | không xóa phông |
| visible pores, patchy shine, slightly soft skin | chống da nhựa |
| light minimal makeup | khuôn mặt tự nhiên |

| Nên tránh (lọt một từ là ảnh nghiêng về quảng cáo) | Vì sao |
|---|---|
| glass skin, dewy, radiant, glowing, luminous, flawless, poreless, micro-luminosity, porcelain | ra da nhựa, da phát sáng |
| cinematic, editorial, magazine quality, glamour, professional photography, stock photo | ra ảnh quảng cáo |
| 85mm, f/1.4, f/1.8, 8K, ultra-detailed, portrait mode | ra ảnh studio hoặc render |
| golden hour, rim light, backlight, softbox, studio lighting, dramatic lighting | ánh sáng nghệ thuật, lộ AI |
| bokeh, background blur, shallow depth of field | xóa phông |
| film grain, noise, JPEG artifacts (khẳng định) | ảnh phone rất sạch, thêm vào làm ảnh vỡ |
| "no makeup" | kinh nghiệm cho thấy kết quả tệ hơn; dùng "light minimal makeup" |
| tả điện thoại hay chân máy như một vật trong khung ("phone photo" làm kiểu ảnh thì ổn) | công cụ có xu hướng vẽ luôn vật được nhắc vào ảnh |
Công cụ ưu tiên mô tả **da** hơn mô tả **máy ảnh**: còn `glass skin` trong khối nhân vật là nó tự dựng ánh sáng đẹp để da phát sáng, nên rà cả khối nhân vật. Chạy `scripts/kiem_prompt_anh.py` để rà tự động.

## 6. Dấu hiệu lộ AI và cách chữa
| Triệu chứng | Nguyên nhân thường gặp | Cách chữa |
|---|---|---|
| Da bóng, mịn như nhựa | từ "đẹp/bóng", ánh sáng quá mềm, ảnh tham chiếu đã chỉnh | Thêm "visible pores, unretouched"; bỏ từ làm bóng; dùng ảnh tham chiếu gốc; dán `uneven_shine` |
| Da ngực/vai/tay mịn bóng hơn da mặt (lộ AI nặng nhất) | công cụ chỉ nghe lệnh tả da ở khối mặt, phần thân tự bịa | Khối `5_REAL_SKIN_TEXTURE_EVERYWHERE` trong khung prompt |
| Màu ngả vàng/cam hoặc "filter Hàn" | ánh sáng "ấm"; cảnh trắng toàn tập (áo trắng + ga trắng + cửa sổ sáng) | "neutral white balance", `dirty_color_rule`; tránh cảnh trắng-sáng toàn tập, đồ vật màu bình thường, đóng bớt rèm; đo `scripts/do_mau.py` |
| Nền quá sạch, đẹp, đối xứng, một tông | bối cảnh chỉ vài vật | Thêm ≥4 đồ vật có màu cụ thể (hộp giày cam, khăn xanh, chậu cây) và để hơi bừa |
| Phông mờ kiểu máy ảnh | từ bokeh/depth of field; negative `background blur` là lớp yếu | Câu khẳng định `background_sharpness_PROVE_IT` kể tên vật hậu cảnh |
| Mặt có khối như ảnh studio | thiếu `flatness_rule` | Dán `flatness_rule` + `dirty_color_rule` + `uneven_shine` + `no_vignette` |
| Flash không nổ | ghi "flash đánh thẳng" suông | `flash_PROVE_IT`: bóng đen gắt trên tường, trán và ngực cháy trắng |
| Nắng đổ lên tường chứ không lên người | mô tả suông | Cho nhân vật tự kéo rèm + "if the sun patch appears on the wall instead of on the body, the image is wrong" |
| Ngón tay thừa/thiếu, tay méo, tay selfie dài mềm | tay là chủ thể hoặc vươn về camera | "exactly five fingers"; khối `4_ANATOMY_RULE`; giảm cảnh tay chạm đồ nhỏ; đổi ứng viên |
| Mặt trôi dần, trẻ hóa, mất nhận dạng | toàn thân xa; đổi tóc mạnh (búi cao, vuốt sạch mái) kèm "no makeup" | Khung gần hơn (mặt ≥ khoảng 25% khung); giữ tóc gần tham chiếu; "light minimal makeup"; xem `references/13-anh-nhan-vat-chan-that.md` |
| Hiện giao diện app camera | prompt ghi "camera app" | Mục 3, "Lỗi hiện giao diện app camera" |
| Chữ vô nghĩa hoặc sai chính tả trong ảnh | có biển hiệu, giấy tờ trong khung | **Bỏ hẳn** vật có chữ thay vì làm mờ; `no_writing_rule`; dấu tiếng Việt AI viết sai |
| Chuyển động quá mượt, quay chậm (clip) | mặc định điện ảnh | "ordinary phone video, natural pace", camera tĩnh hoặc rung nhẹ |

## 7. Cách kiểm
- Xem khung mặt ở 100% cạnh ảnh tham chiếu (`scripts/kiem_nhan_dang.py`), soi da, tay, nền, chữ lạ.
- Tờ khung toàn clip (`scripts/to_khung.py`) để thấy nhịp và độ nhất quán.
- Đo màu vùng trung tính (`scripts/do_mau.py`): R/B khoảng ≤ 1,04 là sạch; so cạnh clip gốc trước khi giao.
- So bằng mắt với một ảnh điện thoại thật cùng bối cảnh: nếu nhìn lên thấy "đẹp hơn thật", giảm bớt.

## 8. Ghi chú theo công cụ (điền sau khi thử)
| Công cụ | Dùng được khối nào | Chỉnh gì | Đã thử ngày |
|---|---|---|---|
| Flow (Nano Banana Pro, 2.x; ảnh và clip) | cả ba công thức và khối video | đã dùng thực tế trong nhiều video; prompt ảnh nên giữ dưới khoảng 3.700 ký tự | đã dùng thực tế |
| Gemini, Grok (tạo ảnh) | công thức tương tự | từng dùng cho một số ảnh; chưa ghi kết quả có hệ thống | chưa kiểm hệ thống |
| Kling, Seedance, Higgsfield | chưa kiểm | chưa rõ ô negative prompt riêng (xem `tools/kling.md` mục 8) | chưa thử |
| Công cụ ảnh khác (xem `tools/cong-cu-anh.md`) | chưa kiểm | | chưa thử |
Thử một ảnh (rẻ nhất) rồi điền hàng của công cụ bạn dùng. Người dùng ghi kết quả vào bản riêng ở `~/.autovideo/phong-cach/` thì skill dùng ghi chú đó trước.
