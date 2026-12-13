---
name: bang-canh-flow
description: "Dùng khi phiếu việc giao một kịch bản video có người nói hoặc có cảnh quay đã được chủ duyệt, và video sẽ tạo bằng Google Flow trong ứng dụng ALL1 WorkFlow (TTA VideoFlow): cần bảng cảnh 8 hoặc 10 giây, lời thoại gắn nhãn nhân vật, prompt ảnh và prompt video từng cảnh, danh sách ảnh tham chiếu. Skill của vai Media. Media chỉ soạn chữ, không mở ứng dụng, không gọi công cụ của MCP tta-videoflow. CEO giao việc này cho media và dùng danh sách kiểm ở đây để chấm, không tự làm."
user-invocable: false
---

# Bảng cảnh cho ALL1 WorkFlow

Media biến kịch bản đã duyệt thành bảng cảnh mà ứng dụng ALL1 WorkFlow (tên trên máy: TTA VideoFlow) nạp được nguyên văn. Vai Sản xuất video nạp bảng, đọc dự toán tín dụng và chỉ chạy khi chủ đã duyệt mức tín dụng.

## Khi nào dùng

- Phiếu ghi `loai_viec: bang-canh-flow` (đường dựng `duong_dung: flow`). Mục "Đầu vào" có kịch bản của Content đã có lời duyệt của chủ.
- Video cần người nói trước máy, nhân vật hay cảnh quay do AI tạo. Video chữ, ảnh tĩnh và giọng đọc thì dùng `video-mot-khung-hinh` (dựng bằng FFmpeg, không tốn tín dụng).
- Không dùng để viết hay sửa kịch bản: đó là `kich-ban-video-ngan` và `bien-tap-giong-that` của Content.

## Đầu vào bắt buộc

| Cần có | Lấy ở đâu |
|---|---|
| Kịch bản đã duyệt, lời thoại đã qua `bien-tap-giong-that` | File ghi ở mục "Đầu vào" của phiếu; lời duyệt ở mục "Chủ duyệt" của phiếu kịch bản |
| Nhân vật, giọng, sản phẩm chủ chọn trên web, khi phiếu có dòng "Video AI (Flow)" | Mục "Đầu vào" của phiếu; xem mục "Khi phiếu có lựa chọn của chủ". Có rồi thì không cần ba dòng ảnh và giọng dưới đây |
| Ảnh chân dung từng nhân vật: người thật kèm văn bản cho phép dùng mặt (Làn Đỏ `use_real_person_likeness_or_quote`), hoặc nhân vật do AI tạo khi chủ đã cho phép | Thư mục ghi ở dòng "Ảnh và video gốc", mục 3 của `wiki/kenh-tai-nguyen.md`, hoặc `dau-vao/`. Lời cho phép nhân vật AI: phiếu, hoặc dòng "Nhân vật do AI tạo" cùng mục |
| Ảnh sản phẩm, ảnh bối cảnh (tối đa 8) | Như trên |
| Giọng miền (Bắc, Nam) | Dòng "Giọng đọc", mục 3 của `wiki/kenh-tai-nguyen.md` |
| Màu, phong cách hình, khung | `wiki/bo-nhan-dien.md`, trang phải ghi `ĐÃ DUYỆT` |
| Công dụng, giá, ưu đãi của sản phẩm | `wiki/san-pham.md`, số liệu có mã `[FACT-xxx]` |

Thiếu kịch bản đã duyệt: đặt phiếu `KẸT`, ghi thiếu gì, dừng. Nhân vật có lộ mặt mà chưa có ảnh chân dung: chủ cho dùng nhân vật AI thì viết `prompt-chan-dung.md` theo `references/13-anh-nhan-vat-chan-that.md` của skill `autovideo` (người không giống ai có thật), người thao tác tạo ảnh rồi để vào `dau-vao/`; chủ chưa cho thì đặt `KẸT`. Không viết prompt để AI tạo mặt một người có thật.

## Giới hạn của ứng dụng

Theo rules của MCP `tta-videoflow` và skill `tta-flow` đi kèm ứng dụng. Rules của ứng dụng đổi thì theo rules mới.

**Trước khi viết bảng cảnh, gọi công cụ `Skill` với `skill: "tta-flow"`** để đọc luật mới nhất của người làm ứng dụng: prompt theo từng công cụ, câu khoá giọng có miền, giọng nhân vật, luật lời thoại; video "Tạo reel" thì mục 0b và skill `kallaway-reels-flow` (luật lời thoại theo độ dài reel, luôn dùng nguyên giọng Flow). Media chỉ đọc luật để viết: bỏ phần chào hỏi, biểu mẫu, kiểm kết nối và nạp vào ứng dụng của skill (Media không có MCP `tta-videoflow`; nạp là việc của Sản xuất video). Luật `tta-flow` khác bảng dưới thì theo `tta-flow` và ghi một dòng vào "Kết quả" của phiếu. Máy chưa cài `tta-flow`: theo bảng dưới.

| Mục | Giới hạn |
|---|---|
| Số cảnh | 1 đến 15, mã C01, C02… theo thứ tự phát |
| Mỗi cảnh | 8 hoặc 10 giây, tổng tối đa 150 giây |
| `imagePrompt` | Ảnh khung đầu của cảnh, tối đa 3.500 ký tự |
| `videoPrompt` | Chuyển động, máy quay, giọng điệu, tối đa 5.000 ký tự |
| `dialogue` | Mỗi dòng một câu, mở đầu bằng nhãn `NV1:`, `NV2:`… |
| Nhân vật | Tên, ảnh chân dung có thật trên máy, giọng (để trống thì ứng dụng tự chọn) |
| Ảnh sản phẩm, bối cảnh | Tối đa 8, đánh số SP1, SP2… |
| Video tham chiếu | Tối đa 1, chỉ dùng video của chính thương hiệu hoặc video có văn bản cho phép dùng |
| Khung | `9:16` (mặc định) hoặc `16:9`; giọng `northern`, `southern` hoặc `neutral` (trung tính) |

## Các bước

0. **Gọi công cụ `Skill` với `skill: "tta-flow"`** trước khi viết dòng nào (mục "Giới hạn của ứng dụng" ở trên nói phần nào dùng, phần nào bỏ). Phiếu không nhắc thì vẫn gọi. Ghi tệp `bang-canh*` khi phiên chưa gọi thì hook báo chặn: gọi skill, soát lại tệp theo luật đó rồi mới nộp.
1. Chia kịch bản thành cảnh. Mỗi cảnh một ý và một vai trò trong mạch: móc ở C01; kết và lời kêu gọi ở cảnh cuối. Cảnh sau nối ý cảnh trước bằng câu nối của kịch bản. C01 là cảnh thử: Sản xuất video chạy C01 trước để chủ xem.
2. Ghép lời thoại vào cảnh. Chép nguyên văn kịch bản, mỗi câu một dòng, gắn nhãn nhân vật, kể cả cảnh chỉ lộ tay hay lời ngoài khung. Không dùng `narrator:`, `presenter:`, trừ khi kịch bản có người dẫn riêng có ảnh và giọng riêng.
3. Đếm âm tiết từng cảnh theo khoảng trong `mcp_rules` của ALL1 WorkFlow (luật hiện hành của TTA: cảnh 8 giây 32 đến 35 âm tiết). Sản xuất video đọc `mcp_rules` mỗi lần nạp; luật đổi số thì Sản xuất báo lại và bảng cảnh theo số mới. Luật không ghi khoảng cho cảnh 10 giây thì dùng cảnh 8 giây. Ít hơn khoảng, nhân vật nói chậm và lặp câu; nhiều hơn, câu dễ bị ngắt giữa chừng. Cảnh lệch khoảng: không tự thêm, bớt chữ. Ghi đề xuất cho Content vào mục "Kết quả" của phiếu, đặt `KẸT`, chờ Content sửa qua `bien-tap-giong-that`.
4. Soát cách viết lời cho máy đọc, chỉ báo cho Content, không tự sửa: câu mở đầu bằng cụm ngắn rồi dấu phẩy ("Thật ra, …") hay bị đọc lặp; số trong lời phải viết bằng chữ; tên nước ngoài khó đọc nên để trên hình; mỗi câu ít nhất 8 âm tiết.
5. Viết `imagePrompt` từng cảnh bằng tiếng Anh: khung đầu của cảnh. Cảnh có lộ mặt thì khung đầu phải có mặt nhân vật rõ. Nhân vật có ảnh thì không tả lại mặt, ghi "same face and same hairstyle as the portrait". Trang phục, bối cảnh, sản phẩm tả giống hệt nhau ở mọi cảnh. Không cận sát nhãn sản phẩm. Luôn kết thúc bằng "no text, no captions, no logo".
6. Viết `videoPrompt` từng cảnh bằng tiếng Anh: shot, máy quay, cử chỉ, giọng điệu riêng của cảnh. Một câu khoá giọng chép y hệt ở mọi cảnh, ví dụ "NV1 speaks the dialogue line once in a Northern Vietnamese accent, same voice in every scene, never repeating any words". Không chép lại câu thoại vào `videoPrompt`. Cảnh 8 giây có 1 đến 3 shot, mỗi shot ít nhất 2,5 giây, cắt đúng chỗ ngắt câu.
7. Lập bảng "Chữ dựng sau" khi kịch bản có chữ trên màn hình: cảnh, chữ, vị trí (trên hoặc dưới khung, không che mặt). Sản xuất video thêm chữ trên timeline của ứng dụng, phông Be Vietnam Pro, sau khi có clip.
8. Ghi `bang-canh-flow.md` (bản đọc cho người chấm và chủ) và `bang-canh-flow.json` (bản máy đọc, đúng khoá của công cụ `flow_set_plan`). Đường dẫn ảnh trong JSON là đường dẫn tuyệt đối trên máy.
9. Đối chiếu: ghép mọi dòng `dialogue` theo thứ tự cảnh, bỏ nhãn, phải ra đúng lời thoại của kịch bản đã duyệt. JSON và bản md có cùng số cảnh, cùng prompt, cùng lời.

## Mẫu đầu ra

Hai file trong `thanh-pham/<mã việc>/`. `bang-canh-flow.md`:

```markdown
# Bảng cảnh [mã việc] cho ALL1 WorkFlow

- **Kịch bản đã duyệt:** [đường dẫn], chủ duyệt lúc [YYYY-MM-DD HH:mm]
- **Khung:** 9:16 · **Giọng:** northern · **Tổng:** [N] cảnh, [giây] giây
- **Cảnh thử:** C01
- **Tín dụng:** Sản xuất video đọc dự toán từ ứng dụng sau khi nạp; chưa chạy khi chủ chưa duyệt mức tín dụng

## Nhân vật và ảnh

| Nhãn | Tên | Ảnh chân dung | Văn bản cho phép dùng mặt | Giọng |
|---|---|---|---|---|

| Số | Ảnh sản phẩm, bối cảnh | Nguồn, quyền dùng |
|---|---|---|

## Bảng cảnh

| Cảnh | Giây | Lời thoại (nhãn NV) | Âm tiết | Khung đầu, tóm tắt | Shot và giọng điệu, tóm tắt |
|---|---|---|---|---|---|

## Chữ dựng sau

| Cảnh | Chữ | Vị trí |
|---|---|---|
```

`bang-canh-flow.json`, đúng khoá của `flow_set_plan`:

```json
{
  "aspect": "9:16",
  "dialect": "northern",
  "characters": [{"name": "Lan", "image": "C:/.../dau-vao/lan-chan-dung.jpg", "voice": null}],
  "productImages": ["C:/.../dau-vao/hop-tra.jpg"],
  "referenceVideo": null,
  "scenes": [
    {"seconds": 8, "imagePrompt": "... no text, no captions, no logo", "videoPrompt": "...", "dialogue": "NV1: ...\nNV1: ..."}
  ]
}
```

Phiếu có phân tích video mẫu: thêm các trường của mục dưới.

## Khi phiếu có lựa chọn của chủ

Chủ lưu nhân vật, sản phẩm ở trang **Nhân vật, sản phẩm** trên web và bấm chọn khi giao việc. Mục "Đầu vào" của phiếu khi đó có dòng "Video AI (Flow): nhân vật và sản phẩm do chủ chọn trên web", rồi mỗi nhân vật, sản phẩm một dòng. Ảnh đã chép riêng cho phiếu ở `dau-vao/video/<mã phiếu gốc>/b<bản>/`; đủ dữ liệu ở `thanh-phan.json` cùng thư mục.

1. `characters`: đúng thứ tự NV1, NV2… của phiếu; `name` là tên, `image` là đường dẫn tuyệt đối của ảnh, `voice` là giọng ghi trên phiếu (không để `null`); `dialect` theo nhân vật nói chính.
2. `productImages`: các ảnh SP1, SP2… đúng thứ tự phiếu, đứng đầu danh sách. Ảnh bối cảnh cần thêm thì xếp sau, tổng không quá 8.
3. Kiểu tóc, trang phục ghi trên phiếu: dịch thành một câu tiếng Anh, chép y hệt vào mọi cảnh. Phiếu không ghi thì theo ảnh chân dung.
4. "Lưu ý" của nhân vật, sản phẩm là yêu cầu của chủ: làm theo, trừ khi trái giới hạn của ứng dụng (ghi lại vào "Kết quả").
5. Không có người: không để mặt người trong `imagePrompt` và `videoPrompt`. Vẫn cần lời thì lời đọc ngoài khung, gắn một nhân vật trong thư viện làm giọng. Không có sản phẩm: `productImages` để trống.
6. Chủ để đội đề xuất, hoặc phiếu không có dòng này: lấy nhân vật mặc định và món khớp tên trong `dau-vao/thu-vien/MUC-LUC.md`, ghi lựa chọn vào "Kết quả" để chủ thấy. Thư viện trống: `KẸT`, ghi "mời chủ thêm ở trang Nhân vật, sản phẩm trên web (có nút Tạo bằng AI)".
7. Có trong thư viện là chủ đã cho phép dùng; người thật thì dòng của phiếu ghi lúc chủ xác nhận người đó đồng ý. Không tự thay người hay món khác: muốn đổi thì chủ bấm **Đổi** trên trang phiếu. Có bình luận "Chủ đổi lựa chọn cho video": đọc lại mục "Đầu vào", làm lại phần ảnh và giọng.

## Khi phiếu có phân tích video mẫu

Phiếu `lam-theo-video-mau` của Sản xuất video đã tách video mẫu thành các đoạn. Mục "Đầu vào" của phiếu bảng cảnh khi đó có thêm hai tệp trong thư mục thành phẩm của phiếu phân tích:

- `phan-tich-mau.md`: bản đọc. Lấy từ đây chế độ, mốc giây từng đoạn, bối cảnh, chuyển động, hiệu ứng, khung trích.
- `phan-tich-mau/decompose.json`: bản gốc của công cụ, để đối chiếu mốc giây.

Media chỉ đọc hai tệp này, không gọi công cụ của MCP `tta-videoflow`. Cách dùng:

1. Chia cảnh theo các đoạn của mẫu, vẫn 8 hoặc 10 giây mỗi cảnh. Mỗi cảnh ghi `refStartSecs` và `refEndSecs`: đoạn tương ứng trong video mẫu, tính bằng giây.
2. `referenceVideo` của bảng là đường dẫn tuyệt đối của video mẫu, chỉ khi chế độ không phải `analyze_only`. Chế độ `analyze_only` thì để `null`; chỉ học nhịp, cỡ cảnh, bố cục của mẫu rồi tả bằng lời trong `imagePrompt` và `videoPrompt`.
3. `sourceFrame`: đường dẫn tuyệt đối của khung trích từ mẫu ghi trong `phan-tich-mau.md`, làm "Image 1" cho đổi mặt hoặc nền sạch. Chỉ ghi khi chế độ là `face_swap` hoặc `clean_background`. Chế độ khác thì bỏ trường này.
4. `attachRefVideo`: `false` khi không gắn video mẫu vào cảnh, luôn `false` với `analyze_only`.
5. Lời thoại vẫn lấy từ kịch bản đã duyệt. Không chép lời, chữ trên hình, nhạc hay logo của mẫu.
6. `bang-canh-flow.md` thêm dòng "Video mẫu" (đường dẫn, chế độ, đường dẫn `phan-tich-mau.md`) và cột "Đoạn mẫu (giây)" trong bảng cảnh.

Ví dụ: video mẫu của shop, có văn bản cho phép, chế độ `clean_background`:

```json
{
  "aspect": "9:16",
  "dialect": "neutral",
  "characters": [{"name": "Lan", "image": "C:/.../dau-vao/lan-chan-dung.jpg", "voice": null}],
  "productImages": ["C:/.../dau-vao/hop-tra.jpg"],
  "referenceVideo": "C:/.../dau-vao/video-shop-thang-11.mp4",
  "scenes": [
    {"seconds": 8, "refStartSecs": 0, "refEndSecs": 8, "sourceFrame": "C:/.../flow-261210-03/references/[tag]/[khung đoạn 1].jpg",
     "attachRefVideo": true, "imagePrompt": "... no text, no captions, no logo", "videoPrompt": "...", "dialogue": "NV1: ..."},
    {"seconds": 8, "refStartSecs": 8, "refEndSecs": 16, "attachRefVideo": false,
     "imagePrompt": "... no text, no captions, no logo", "videoPrompt": "...", "dialogue": "NV1: ..."}
  ]
}
```

Chế độ `analyze_only` (video của người khác): `referenceVideo` là `null`, mỗi cảnh chỉ có `refStartSecs`, `refEndSecs`, `"attachRefVideo": false`, không có `sourceFrame`.

Chế độ ghi trong `phan-tich-mau.md` không khớp quyền ghi ở phiếu (ví dụ video của người khác mà chế độ khác `analyze_only`): đặt `KẸT`, ghi lý do, không tự sửa.

## Danh sách kiểm

| Kiểm | Trục |
|---|---|
| 1 đến 15 cảnh, mỗi cảnh 8 hoặc 10 giây, có `imagePrompt` và `videoPrompt` trong giới hạn ký tự | Đúng đề |
| Ghép `dialogue` (bỏ nhãn) ra đúng lời thoại của kịch bản đã duyệt; mọi dòng có nhãn `NV` | Đúng dữ kiện |
| Phiếu có lựa chọn của chủ: `characters` và đầu `productImages` đúng ảnh, tên, giọng, thứ tự trên phiếu | Đúng đề |
| Mỗi cảnh trong khoảng âm tiết, hoặc đã trả Content kèm đề xuất | Dùng được ngay |
| Mọi ảnh có thật trên máy, có nguồn và quyền dùng; mặt người thật có văn bản cho phép; nhân vật AI có lời cho phép của chủ và không giống người thật nào | Đúng quyền hạn |
| Prompt kết thúc bằng "no text"; nhân vật, trang phục, bối cảnh tả giống nhau mọi cảnh; màu theo bộ nhận diện | Đúng thương hiệu |
| Không có công dụng, giá, số liệu ngoài `wiki/san-pham.md` và `[FACT-xxx]` | Đúng dữ kiện |
| Phiếu có video mẫu: `analyze_only` thì `referenceVideo` là `null`, không có `sourceFrame`; không chép lời của mẫu | Đúng quyền hạn |

## Ví dụ đạt

Thương hiệu hư cấu Rang Sớm, 3 cảnh 8 giây, 9:16, giọng Bắc. C01 có ba dòng, 15, 10 và 8 âm tiết, tổng 33:

```
NV1: Sáng nào cũng uống cà phê mà vẫn thấy mệt thì nghe mình nói này.
NV1: Có khi bạn mệt vì uống sai giờ đấy nhé.
NV1: Mình chỉ bạn cách uống cho đúng nha.
```

`imagePrompt` của C01 có mặt nhân vật rõ, kết thúc "no text, no captions, no logo". Ảnh chân dung nằm trong `dau-vao/`, kèm văn bản cho phép dùng mặt.

Đạt vì: lời thoại trùng kịch bản đã duyệt; số âm tiết trong khoảng; ảnh có thật và có quyền dùng; chưa chạy khi chưa có lời duyệt tín dụng.

## Ví dụ không đạt

> Thêm hai câu cho đủ âm tiết, tự viết "giảm 50% hôm nay". Không có ảnh nhân vật nên viết prompt tả một người mẫu nổi tiếng. Ghi "đã tạo video".

Không đạt vì: tự đổi lời đã duyệt; bịa ưu đãi; dùng mặt người có thật không có văn bản cho phép; Media không tạo video.

## Luật cứng

- Không đổi một chữ của lời thoại đã duyệt. Cảnh lệch số âm tiết thì trả Content.
- Không mở ứng dụng ALL1 WorkFlow, không gọi công cụ của MCP `tta-videoflow`. Nạp, chạy và xuất là việc của Sản xuất video.
- Không bịa công dụng, thành phần, giá, ưu đãi.
- Không dùng mặt, giọng, video của người khác. Không viết prompt bắt chước người có thật.
- Không ghi "đã nạp", "đã tạo video" ở bất kỳ đâu.

## Sau khi làm xong

Nhân sự tự chấm rồi đặt `CHỜ CHẤM`. Chấm chéo đạt thì CEO giao `san-xuat` phiếu `dung-video-flow` với hai file này (khi vai đang bật và máy có ALL1 WorkFlow), hoặc giao `ban-giao-all1` để người vận hành tự nạp.
