# Khung prompt ảnh nhân vật chân thật (14 khối, dán và điền)

Dùng để tạo **ảnh neo, khung đầu clip, ảnh bài đăng** của một nhân vật người thật trông như ảnh điện thoại thật chụp. Khối nước ảnh lấy ở `phong-cach/chan-that-dien-thoai.md` mục 3, bộ negative ở `phong-cach/negative-anh-chan-that.md`, quy trình và bảng lỗi ở `references/13-anh-nhan-vat-chan-that.md`. Chạy `scripts/kiem_prompt_anh.py` trước khi gửi.
Trạng thái: rút từ nhiều lô ảnh làm thật bằng Nano Banana (Flow, Gemini). Công cụ ảnh khác: chưa kiểm.

## Cách dùng khung
1. **Thứ tự khối cố định.** Khối mặt đứng thứ hai (ngay sau tỉ lệ ảnh) và được nhắc lại ở dòng cuối `12_CONSTRAINTS`.
2. **Khối nào không dùng thì xóa hẳn**, không để trống, không viết "not applicable": nhắc tên là công cụ có cớ vẽ ra.
3. Chỗ `⟨…⟩` là chỗ điền. Câu **IN HOA** là câu ép: giữ nguyên. Khung viết với "she/her" cho gọn: nhân vật nam thì đổi thành he/his.
4. **Tuổi người lớn luôn ghi rõ** (20 trở lên). Trang phục luôn đầy đủ, mức che phủ hỏi người dùng (mặc định: đồ đời thường mặc ra đường).
5. Khung đầy đủ dài (khoảng 5.000 ký tự). Flow chỉ nhận prompt ảnh ≤ ~3.700 ký tự: dùng **bản rút gọn** ở cuối file này (giữ các khối đánh dấu ★).

## Khung JSON
```json
{
  "0_OUTPUT_FORMAT": "★ OUTPUT ASPECT RATIO ⟨4:5 or 9:16⟩ VERTICAL PORTRAIT: the image must be clearly TALLER THAN WIDE. Never square, never landscape.",

  "1_FACE_MOST_IMPORTANT": "★ Use the attached reference image as the ONLY source for her face. She must be the EXACT SAME PERSON: identical bone structure, eye shape and spacing, nose, lips, jawline, skin tone. ⟨ONE sentence of identity: age 20+, nationality or ethnicity as the user states it, hair colour and length, eye shape, fringe or glasses if any⟩. Her head stays turned TOWARD the camera, near frontal. Do not beautify, do not change her ethnicity, do not change her hair colour.",

  "2_MOOD_AND_EXPRESSION": "★ ⟨The heart of the photo. Describe FACIAL MUSCLES, never adjectives. Example: a wide GENUINE closed-mouth smile with the cheeks visibly pushed up and the outer corners of the eyes crinkling. CRITICAL: HER EYES STAY WIDE OPEN with the irises FULLY visible. She is NOT pouting, NOT sulking, NOT half-lidded, NOT tired.⟩",

  "3_POSE_AND_ACTION": "★ ⟨What she is DOING, a verb caught mid-action. Where the hands are, the shoulders, how far the torso turns, where the head points. End with: her FACE STAYS TURNED TOWARD THE CAMERA, near frontal, never in profile.⟩",

  "4_ARM_AND_HAND_RULE": "Her arms are NORMAL HUMAN ARMS of normal length, naturally foreshortened by the camera, with correctly formed shoulder joints and elbows in the right place. NOT stretched, NOT rubbery, NOT boneless, no extra limb. Each hand has EXACTLY FIVE FINGERS of natural length.",

  "5_REAL_SKIN_TEXTURE_EVERYWHERE": "CRITICAL: the skin on her NECK, SHOULDERS, ARMS, HANDS, COLLARBONES and any other visible skin has EXACTLY THE SAME real texture as her face: the same visible pores, the same fine surface grain, the same slightly uneven natural tone. It is the SAME body under the SAME light. Her body skin is NEVER smoother than her face, NEVER glossy, NEVER airbrushed, with no body highlighter and no shimmer. If her arms or neck look smoother or shinier than her face, the image is WRONG.",

  "6_FRAMING": "★ ⟨Crop from where to where, e.g. chest-up or waist-up⟩. She FILLS THE ENTIRE FRAME, her head near the top edge. Her face must be LARGE and clearly detailed (at least a quarter of the frame height), never small in a wide room shot. The ⟨setting⟩ behind her is only the strip visible past her shoulders.",

  "7_OUTFIT": {
    "garment": "⟨Garment + material + colour. To show how it fits, describe the STATE OF THE GARMENT, not the body: the fitted knit is visibly stretched across her front, the fabric creases at the elbows and gathers at the waist.⟩",
    "coverage": "⟨Ask the user; default: an everyday outfit a real person wears out of the house⟩ fully clothed, the fabric sits naturally and stays in place, nothing slipping, no see-through fabric, no wardrobe malfunction."
  },

  "8_MARKS_ANATOMY_RULE": "⟨Only if the character has signature marks (mole, tattoo, scar) whose body zone IS in the frame. Anchor each mark by ANATOMY, not by a loose region name, e.g. 'on the soft cheek just below the outer corner of her left eye'. A mark that has moved to another body part is in the WRONG PLACE.⟩",

  "9_MARKS": {
    "each_mark": "⟨For each mark: what it is, its size, where it sits, and: COPY it from the attached reference, same side and same position. It is small and EASY TO OVERLOOK but it is a required signature mark and must be clearly visible.⟩",
    "order_rule": "⟨Only when two marks sit near each other: list them from TOP to BOTTOM and say which is always above the other, e.g. the tattoo text is ALWAYS ABOVE and the mole is ALWAYS BELOW, never beside it, never level with it.⟩",
    "nothing_else": "no other moles, no freckles, no blemishes anywhere. ⟨For a mark whose zone is OUT of the frame, delete it from the prompt entirely and put it in the negative instead.⟩"
  },

  "10_SCENE": {
    "action": "⟨What is happening and the time of day. End with: nothing in the room has been tidied or arranged for the photo.⟩",
    "hair": "⟨Hair as in the reference⟩. Real everyday hair, NOT styled hair, NOT salon waves, NOT shampoo-advert hair.",
    "setting": "★ ⟨An ordinary slightly messy place. NAME AT LEAST 4 OBJECTS WITH A SPECIFIC COLOUR: a RED jacket, a MUSTARD-YELLOW shirt, a small GREEN potted plant, a PINK towel... Cluttered and real, NOT a styled interior.⟩",
    "no_writing_rule": "★ NOTHING in the frame carries readable writing: no note, no sticky note, no paper with writing, no calendar, no poster, no wall art with letters, no digital clock display, no logo, no brand name and no numbers anywhere in the frame."
  },

  "11_PHOTO_LOOK": "★ ⟨Paste ONE of the three formulas from phong-cach/chan-that-dien-thoai.md section 3, all sub-items: day, night flash, or night lamp⟩",

  "12_CONSTRAINTS": [
    "★ HER FACE MUST MATCH THE ATTACHED REFERENCE, which outranks everything else",
    "★ ⟨aspect ratio⟩ portrait orientation, taller than wide, never square",
    "she FILLS THE ENTIRE FRAME, her face LARGE and detailed, never small in a wide shot",
    "HER EYES ARE WIDE OPEN with the irises clearly visible, never squeezed shut, never half-closed",
    "head turned toward the camera, near frontal, never a side profile",
    "⟨identity anchors again: ethnicity, hair colour, fringe⟩",
    "THE SKIN ON HER NECK, SHOULDERS AND ARMS HAS THE SAME PORES AND TEXTURE AS HER FACE, never smoother, never glossy",
    "⟨checklist of marks that belong to this frame⟩",
    "★ THE BACKGROUND IS AS SHARP AS HER FACE: deep focus, no portrait-mode blur, no bokeh",
    "EXACTLY ONE PERSON: no mirror, no reflection, no second figure",
    "the scene contains clearly coloured objects: ⟨name them⟩, never an all-grey frame",
    "★ ABSOLUTELY NO WRITING ANYWHERE IN THE IMAGE: no note, no calendar, no digital clock, no logo, no brand name, no numbers",
    "★ adult woman age ⟨20+⟩, fully clothed, realistic natural proportions",
    "★ this is the final photograph itself, NOT a screenshot, NOT a phone screen, NOT a camera app interface",
    "★ FINAL REMINDER, HIGHEST PRIORITY: her face must be the identical face from the attached reference ⟨repeat the 2–3 identity points most likely to drift in THIS image⟩"
  ],

  "13_NEGATIVE": "⟨Core group + the groups matching this image, from phong-cach/negative-anh-chan-that.md, joined into ONE string⟩"
}
```

## Chú giải: khối nào để làm gì, bẫy hay dính
| Khối | Vai trò | Bẫy hay dính |
|---|---|---|
| `0_OUTPUT_FORMAT` | Ép tỉ lệ dọc | Không ghi thì ra ảnh vuông |
| `1_FACE_MOST_IMPORTANT` | Neo mặt vào ảnh tham chiếu | Tả mặt bằng 50–60 chữ thì lấn át ảnh tham chiếu, ra mặt người khác. **Giữ một câu** |
| `2_MOOD_AND_EXPRESSION` | Thần thái | Ghi tính từ ("mệt nhưng mắt sáng") thì công cụ vẽ mệt, bỏ phần sáng. Phải tả **cơ mặt** |
| `3_POSE_AND_ACTION` | Hoạt động và dáng | Không có hoạt động thì ảnh vô hồn |
| `4_ARM_AND_HAND_RULE` | Chống tay dài oặt, sai số ngón | Cần khi tay vươn về camera, giơ cao, hoặc cầm đồ |
| `5_REAL_SKIN_TEXTURE_EVERYWHERE` | Chống da thân mịn bóng hơn da mặt | Lỗi lộ AI nặng nhất. Công cụ chỉ nghe lệnh tả da ở khối mặt, phần thân tự bịa. Luôn giữ khối này khi thấy cổ, vai, tay |
| `6_FRAMING` | Quyết định giữ được mặt hay không | Khung càng rộng, mặt càng nhỏ, càng trôi |
| `7_OUTFIT` | Trang phục | Tả cỡ người thì công cụ bỏ qua; tả **trạng thái của vải** thì ăn |
| `8`, `9` Dấu nhận dạng | Giữ nốt ruồi, xăm, sẹo đúng chỗ | Chỉ để dấu có vùng TRONG khung; dấu ngoài khung mà nhắc "không thấy" thì công cụ vẽ nó sang chỗ khác |
| `10_SCENE` | Bối cảnh | Thiếu vật có màu thì ảnh một tông; có chữ thì AI viết sai chính tả |
| `11_PHOTO_LOOK` | Nước ảnh | Thiếu một mục con là ảnh nghiêng về kiểu quảng cáo |
| `12_CONSTRAINTS` | Chốt hạ, ưu tiên cao | Dòng cuối luôn là FINAL REMINDER về mặt |
| `13_NEGATIVE` | Chặn rác | Là lớp yếu: điều quan trọng phải viết thành câu khẳng định ở trên |

## Khối phụ (chỉ thêm khi cần)
**Selfie gương** (chống ra hai người):
```
"MIRROR_RULE": "the photograph shows ONLY what the mirror reflects: one single person and the phone in the hand. There is no second person, no second body, no view of her from behind."
```
**Ảnh có nắng** (chống nắng đổ lên tường thay vì lên người):
```
"SUN_RULE": "she is pulling the curtain aside herself, so the patch of sunlight falls DIRECTLY ACROSS HER FACE AND SHOULDERS. If the sun patch appears on the wall instead of on her body, the image is wrong."
```
**Điện thoại nằm trong khung** (chống hiện giao diện app):
```
"PHONE_RULE": "the phone lies SCREEN FACE DOWN or is held with its back to the camera: NO screen content, NO glow, NO interface, NO notification is visible anywhere in the image."
```
**Ăn uống:** công cụ dựng miệng đang cắn hay nhai rất hay hỏng. Cho miệng khép cười mỉm, hoặc cầm đồ ăn **gần** mặt mà chưa đưa vào miệng.
**Cầm sản phẩm:** đính ảnh sản phẩm làm tham chiếu thứ hai và ghi "the product copied faithfully from the attached product photo, its shape, buttons and colours never change". Chữ trên bao bì do công cụ vẽ thường sai: nếu chữ quan trọng thì chèn ở hậu kỳ.

## Bản rút gọn cho Flow (≤ ~3.700 ký tự)
Giữ các khối đánh dấu ★ trong khung, rút `11_PHOTO_LOOK` còn bản gọn dưới đây, bỏ khối 4, 5, 8, 9 nếu không thấy vùng cổ-vai-tay hoặc không có dấu. Khối 12 chỉ giữ các dòng ★. Negative rút còn nhóm LÕI + nhóm NƯỚC ẢNH.

**Nước ảnh gọn, ban ngày:**
```
"11_PHOTO_LOOK": "An ordinary unedited iPhone snapshot, handheld, normally exposed, plain overcast daylight from the front. FLAT phone-HDR look: no sculpted shadows on the face, LOW local contrast. Slightly DIRTY colour cast, mildly desaturated, whites never pure white. Patchy uneven shine on the forehead, nose tip and chin. Skin slightly soft, fine details NOT razor sharp. BACKGROUND IN FOCUS: ⟨3 named objects⟩ are as sharp as the face; if anything behind looks softer than the face, the image is WRONG. CLEAN image, no film grain, no visible noise, no vignette. It looks like an unremarkable camera-roll photo."
```
**Nước ảnh gọn, flash đêm:** như trên nhưng thay hai câu đầu bằng: `An ordinary night iPhone photo with the built-in flash. THE FLASH FIRED AND THE PROOF IS VISIBLE: forehead and nose slightly BLOWN OUT white, a HARD DARK SHADOW on the wall right behind, everything beyond two metres falling to near BLACK. The flash flattens the face completely.`
**Nước ảnh gọn, đèn vàng đêm:** như bản ngày nhưng thay hai câu đầu bằng: `An ordinary night iPhone photo indoors, NO flash, lit only by a cheap warm yellow room lamp, dim and directionless; no rim light, no backlight, no bright outline on the hair. The room is slightly under-lit but the face is clearly visible.`

## Ví dụ đã điền (nhân vật nam, ban ngày, bản rút gọn, 3.440 ký tự khi nén gọn một dòng)
```json
{
  "0_OUTPUT_FORMAT": "OUTPUT ASPECT RATIO 9:16 VERTICAL PORTRAIT: clearly TALLER THAN WIDE. Never square, never landscape.",
  "1_FACE_MOST_IMPORTANT": "Use the attached reference image as the ONLY source for his face. He must be the EXACT SAME PERSON: identical bone structure, eye shape and spacing, nose, lips, jawline, skin tone. A 29-year-old VIETNAMESE man with East Asian features, short black hair and thin black-framed glasses. His head stays turned TOWARD the camera, near frontal. Do not beautify, do not change his ethnicity.",
  "2_MOOD_AND_EXPRESSION": "A relaxed GENUINE closed-mouth smile, cheeks slightly pushed up, the outer corners of his eyes crinkling. HIS EYES STAY WIDE OPEN, irises fully visible.",
  "3_POSE_AND_ACTION": "Sitting at a small cafe table, caught mid-sip: he lifts a ceramic mug to chest height with his right hand while his left hand rests on a closed laptop. Each hand has EXACTLY FIVE FINGERS. His FACE STAYS TURNED TOWARD THE CAMERA, near frontal.",
  "5_REAL_SKIN_TEXTURE_EVERYWHERE": "The skin on his neck, hands and forearms has EXACTLY THE SAME pores and texture as his face, never smoother, never glossy.",
  "6_FRAMING": "Chest-up framing. He FILLS THE ENTIRE FRAME, head near the top edge, face LARGE and clearly detailed.",
  "7_OUTFIT": {
    "garment": "a plain mustard-yellow cotton shirt, sleeves rolled to the elbows, creased at the elbows",
    "coverage": "an everyday outfit worn out of the house, fully clothed"
  },
  "10_SCENE": {
    "action": "A weekday afternoon in a small cafe, nothing tidied or arranged for the photo.",
    "setting": "A cluttered corner table: a RED backpack on the next chair, a GREEN potted plant on the windowsill, a BLUE ceramic mug, a PINK paper bag. Real and a bit messy.",
    "no_writing_rule": "NOTHING in the frame carries readable writing: no menu board, no sign, no poster, no logo, no brand name, no numbers."
  },
  "11_PHOTO_LOOK": "An ordinary unedited iPhone snapshot, handheld, normally exposed, plain overcast daylight from the front. FLAT phone-HDR look: no sculpted shadows on the face, LOW local contrast. Slightly DIRTY colour cast, mildly desaturated, whites never pure white. Patchy uneven shine on the forehead, nose tip and chin. Skin slightly soft, fine details NOT razor sharp. BACKGROUND IN FOCUS: the red backpack, the green plant and the pink paper bag are as sharp as his face; if anything behind him looks softer than his face, the image is WRONG. CLEAN image, no film grain, no visible noise, no vignette.",
  "12_CONSTRAINTS": [
    "HIS FACE MUST MATCH THE ATTACHED REFERENCE, which outranks everything else",
    "9:16 portrait orientation, taller than wide, never square",
    "THE BACKGROUND IS AS SHARP AS HIS FACE: deep focus, no portrait-mode blur, no bokeh",
    "ABSOLUTELY NO WRITING ANYWHERE IN THE IMAGE: no sign, no logo, no numbers",
    "adult man age 29, fully clothed, realistic natural proportions",
    "this is the final photograph itself, NOT a screenshot, NOT a phone screen, NOT a camera app interface",
    "FINAL REMINDER, HIGHEST PRIORITY: his face must be the identical face from the attached reference, Vietnamese, short black hair, thin black-framed glasses"
  ],
  "13_NEGATIVE": "different face, identity drift, closed eyes, two people, extra fingers, film grain, noise, bokeh, background blur, portrait mode, studio lighting, rim light, golden hour, cinematic look, glass skin, dewy skin, retouched skin, vignette, readable writing, logo, camera app interface, screenshot, nudity, underage appearance"
}
```
