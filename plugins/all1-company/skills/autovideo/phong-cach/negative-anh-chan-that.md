# Bộ negative cho ảnh nhân vật chân thật

Cách dùng: **nhóm LÕI luôn có**, cộng nhóm NƯỚC ẢNH (cho mọi ảnh, kể cả bài sang), rồi thêm các nhóm hợp tình huống. Ghép thành **một chuỗi** trong khối `13_NEGATIVE` của `phong-cach/khung-prompt-anh-chan-that.md`. Công cụ có ô negative riêng thì dán vào đó (xem `tools/<công cụ>.md` mục 8).

⚠️ **Negative là lớp phòng thủ yếu.** Điều gì thật sự quan trọng phải được viết thành **câu khẳng định** ở các khối trên ("the background is as sharp as her face"), negative chỉ chặn thêm.
Từ ngữ phụ thuộc nhân vật (sắc tộc, màu tóc, mái, dấu nhận dạng) ghi theo hồ sơ nhân vật của bạn; các nhóm dưới đây chỉ có từ chung.

## LÕI (luôn dán)
```
different face, identity drift, changed ethnicity, changed hair colour, changed hairline, missing fringe, overfilled lips,
small face in frame, wide shot, distant subject, profile view, head turned away, back of head,
closed eyes, squeezed shut eyes, squinting, half closed eyes, heavy-lidded eyes, sleepy eyes, blank stare, vacant expression, pouting, duck lips, sulky, tired face, sad expression,
two people, duplicate person, second figure, reflection of the subject,
extra moles, random beauty marks, freckles, blemishes, garbled letters,
bad anatomy, deformed hands, fused fingers, extra fingers, six fingers, elongated arm, rubbery arm, melted shoulder,
glossy skin on body, shiny arms, body highlighter, shimmer on skin, poreless body skin, skin texture mismatch, airbrushed body,
camera app interface, camera viewfinder, shutter button, phone screen UI, app icons, mode selector, screenshot, screen recording, phone frame, UI overlay, buttons, icons,
plastic skin, anime, cartoon, cgi, 3d render, nudity, see-through fabric, underage appearance, childlike features, watermark, text, logo
```

## NƯỚC ẢNH (dán cho mọi ảnh)
```
film grain, noise, grainy, jpeg artifacts, compression artifacts, pixelated, glitch, low quality, blurry image, motion blur, soft focus,
heavy bokeh, background blur, blurred background, subject separation, cutout look, portrait mode, shallow depth of field, f/1.4, f/1.8,
professional photography, studio lighting, dramatic lighting, sculpted lighting, contoured face, dimensional lighting, three-dimensional look, shadow under cheekbones, jawline shading, rim light, backlight, backlit hair, hair halo,
golden hour, warm golden light, sunbeam, shaft of light, sun patch on wall, sunrise glow,
cinematic look, editorial, color graded, teal and orange, high contrast, high local contrast, vivid saturated colors, deep blacks, pure white, clean pure colors, moody, magazine quality, glamour, stock photo,
retouched skin, airbrushed, beauty filter, glowing skin, dewy skin, glass skin, luminous skin, flawless skin, radiant, poreless skin, micro-luminosity, skincare ad look, beauty campaign lighting, flattering light, softbox glow,
vignette, darkened corners, razor sharp detail, crisp eyelashes
```

## TRANG PHỤC (dán mặc định cho đồ đời thường)
```
wardrobe malfunction, top pulled down, gaping neckline, straps falling, see-through fabric, lingerie, underwear, topless, nudity, posed model, sexy pose, arched back
```
Muốn kín hẳn: viết câu khẳng định "a high closed round collar that COVERS the chest completely" và thêm `cleavage, deep neckline, low cut top, open collar`. Đừng vừa nhắc từ chỉ bộ phận cơ thể vừa kèm từ giảm nhẹ (`modest`, `shallow`): công cụ chỉ nghe từ chính. Bỏ hẳn từ tả bộ phận, chỉ tả áo.

## DẤU NHẬN DẠNG (dán khi nhân vật có dấu)
```
misspelled tattoo, wrong tattoo wording, blocky tattoo font, printed text look, marks in the wrong place, marks on bone edges, mirrored tattoo, duplicated tattoo, tattoo on wrong side, reversed order of marks, large painted dot
```
Dấu có vùng **ngoài khung**: xóa dấu khỏi prompt, đẩy vào negative thành `tattoo on arm, tattoo on shoulder, tattoo on neck, tattoo on hand` (đừng viết "not visible" trong prompt chính).

## CHỮ TRONG ẢNH (dán khi có giấy, biển, màn hình)
```
readable writing, legible text, garbled text, misspelled words, sticky note, handwritten note, open notebook, calendar, wall art with text, poster, banner, signage, shop sign, digital clock, alarm clock display, numbers, logo, brand name,
text on screen, visible screen content, glowing phone screen, phone interface, notification, chat bubbles
```

## BỐI CẢNH QUÁ SANG (dán khi cảnh trong nhà)
```
styled interior, minimal interior, luxury interior, white linen aesthetic, tidy bed, made bed, magazine interior, showroom, studio, hotel room, high-key white room, mattress advertisement, boudoir, lifestyle brand shoot
```

## TÓC VÀ MAKEUP (dán khi ảnh ở nhà, vừa ngủ dậy, đi tập)
```
styled hair, salon hair, blow-dried hair, tousled beach waves, shampoo commercial hair, full makeup, red lipstick, heavy eyeliner, false lashes
```

## TỈ LỆ (dán khi cần ép ảnh dọc)
```
square image, landscape orientation, horizontal image, wide crop
```

## ĂN UỐNG (dán khi ảnh có đồ ăn)
```
biting food, food in mouth, chewing, open mouth with food, distorted lips, malformed teeth, showing all teeth, gaping mouth
```

## GƯƠNG VÀ ĐIỆN THOẠI (dán khi selfie gương hoặc có điện thoại trong khung)
```
two women, two men, duplicate person, view from behind, glowing phone screen, readable phone screen, camera app interface
```

## Gu thân hình, tóc, trang phục riêng của bạn
Mỗi người một gu. Nhóm riêng (ví dụ nhân vật luôn để tóc dài, dáng người cố định) ghi vào `~/.autovideo/phong-cach/` theo `references/11-tuy-chinh.md`; skill sẽ nối vào cuối chuỗi negative. Đừng viết từ phủ định trái với ý của chính mình (ví dụ cấm "oversized" khi bạn muốn dáng đầy đặn).
