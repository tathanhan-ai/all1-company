---
name: tai-che-noi-dung
description: "Dùng khi phiếu việc yêu cầu biến một nội dung đã được chủ duyệt thành dạng khác: kịch bản video thành bài đăng, thành chữ cho ảnh nhiều trang, thành các câu trích ngắn, hoặc bài đăng thành kịch bản ngắn 15 đến 30 giây. Skill của vai Content. CEO giao việc này cho content và dùng danh sách kiểm ở đây để chấm, không tự viết."
user-invocable: false
---

# Tái chế nội dung

Đổi dạng, không đổi nội dung: bản mới không có dữ kiện, lời hứa hoặc lời mời nào mà bản gốc không có.

## Khi nào dùng

- Phiếu việc ghi `loai_viec: tai-che-noi-dung`, mục "Đầu vào" có file bản gốc, và nêu dạng cần làm trong bảng dưới. Một chữ là một tiếng.

| Bản gốc | Dạng mới | Giới hạn |
|---|---|---|
| Kịch bản video | Bài đăng | Bản đầy đủ 120 đến 250 chữ và bản ngắn tối đa 60 chữ |
| Kịch bản video | Chữ cho ảnh nhiều trang | 5 đến 7 trang, mỗi trang một ý, tối đa 25 chữ |
| Kịch bản video hoặc bài đăng | 3 câu trích ngắn | Mỗi câu tối đa 20 chữ, đứng một mình vẫn hiểu |
| Bài đăng | Kịch bản ngắn | 15 đến 30 giây, bảng 4 cột, tối đa 4 chữ lời đọc mỗi giây |

- Không dùng khi bản mới cần thêm ý, dữ kiện hoặc lời mời: đó là bài mới, dùng skill `bai-dang-mang-xa-hoi` hoặc `kich-ban-video-ngan`.

## Đầu vào bắt buộc

| Cần có | Lấy ở đâu |
|---|---|
| File bản gốc và mã việc của bản gốc | Mục "Đầu vào" của phiếu, ví dụ `brain/thanh-pham/<mã việc gốc>/kich-ban.md` |
| Nguyên văn lời duyệt của chủ cho bản gốc | Mục "Chủ duyệt" trong `brain/tasks/<mã việc gốc>-*.md` |
| Giọng nói, cách xưng hô, từ cấm | `brain/wiki/thuong-hieu.md` |
| Giá, chính sách, khuyến mãi đang có hiệu lực | `brain/wiki/san-pham.md` |

Thiếu một dòng trong bảng: đặt phiếu `KẸT`, ghi thiếu gì, dừng. Bản gốc mới qua chấm chéo mà chưa có lời duyệt của chủ vẫn là thiếu.

## Các bước

1. Chép từ phiếu của bản gốc: nguyên văn lời duyệt của chủ và thời điểm duyệt.
2. Chép từ bản gốc: nỗi đau kèm nguồn, ý chính, lời mời, các câu mở đầu, bảng "Dữ kiện đã dùng".
3. Đối chiếu từng dữ kiện đó với trang sản phẩm hôm nay. Giá đã đổi hoặc khuyến mãi đã hết hạn: đặt `KẸT`, ghi dữ kiện nào lệch, không tự sửa số.
4. Viết bản mới đúng dạng phiếu yêu cầu, chỉ bằng ý có trong bản gốc. Được rút gọn, đổi thứ tự, đổi lời nối. Câu nguyên văn của khách và dữ kiện giữ từng chữ, kèm đủ điều kiện đi theo.
   - Bài đăng: theo mẫu hai bản của skill `bai-dang-mang-xa-hoi`.
   - Ảnh nhiều trang: trang 1 là câu mở đầu, các trang giữa mỗi trang một ý theo thứ tự bản gốc, trang cuối là lời mời.
   - 3 câu trích: mỗi câu lấy từ một dòng của bản gốc. Không câu nào chỉ là lời mời.
   - Kịch bản ngắn: câu mở đầu, một ý quan trọng nhất, lời mời. Cột "Hình ảnh" là thứ duy nhất được viết mới, chỉ minh hoạ đúng lời đọc của dòng đó. "Chữ trên màn hình" tối đa 50 ký tự, rút từ lời đọc.
5. Câu mở đầu: dùng một trong các câu mở đầu đã có trong bản gốc, ghi mã HK. Không viết câu mới.
6. Lập bảng đối chiếu: mỗi ý, dữ kiện, lời mời của bản mới một dòng, chỉ tới dòng của bản gốc bằng mốc giây với kịch bản, bằng số thứ tự đoạn với bài đăng. Ý nào không chỉ được về bản gốc: xoá khỏi bản mới.
7. Đếm số chữ, số trang, số giây theo giới hạn của dạng. Ghi phần đã bỏ bớt so với bản gốc.

## Mẫu đầu ra

Ghi vào `brain/thanh-pham/<mã việc>/tai-che.md`:

```markdown
# Tái chế: [tên ngắn]

- Mã việc: [mã] · Bản gốc: [đường dẫn file], mã việc gốc [mã]
- Chủ duyệt bản gốc: "[nguyên văn lời duyệt]", [YYYY-MM-DD HH:mm] [nguồn: đường dẫn phiếu gốc]
- Dữ kiện đã đối chiếu với trang sản phẩm ngày [YYYY-MM-DD]: khớp
- Ý chính, chép từ bản gốc: [một câu]
- Lời mời, chép từ bản gốc: [một lời mời]
- Câu mở đầu dùng lại: [mã HK]

## Bản mới: [bài đăng, ảnh nhiều trang, 3 câu trích hoặc kịch bản ngắn]

[Ảnh nhiều trang: bảng "Trang | Chữ trên trang | Số chữ". Kịch bản ngắn: bảng 4 cột của kịch bản. Bài đăng: bản đầy đủ và bản ngắn, có ghi số chữ.]

## Bảng đối chiếu

| Ý, dữ kiện hoặc lời mời trong bản mới | Dòng trong bản gốc |
|---|---|

## Phần bỏ bớt so với bản gốc

[Ý nào của bản gốc không có trong bản mới. Không bỏ gì thì ghi "Không có".]
```

## Danh sách kiểm

| Kiểm | Trục |
|---|---|
| Bản mới đúng dạng phiếu yêu cầu, nằm trong giới hạn số chữ, số trang, số giây của dạng | Đúng đề |
| Mỗi ý, dữ kiện, lời mời trong bản mới có một dòng trong bảng đối chiếu, chỉ tới đúng dòng bản gốc | Đúng dữ kiện |
| Không có giá, số liệu, lời hứa, lời khách nào ngoài bản gốc | Đúng dữ kiện |
| Câu nguyên văn của khách và dữ kiện giữ từng chữ; có ghi ngày đối chiếu với trang sản phẩm | Đúng dữ kiện |
| Đúng cách xưng hô, không có từ cấm | Đúng thương hiệu |
| Ảnh nhiều trang có chữ cho từng trang; kịch bản ngắn dòng nào cũng đủ 4 cột | Dùng được ngay |
| Có mã việc và file của bản gốc, kèm nguyên văn lời duyệt của chủ và đường dẫn phiếu gốc | Đúng quyền hạn |
| Đúng một lời mời, trùng với lời mời của bản gốc | Đúng quyền hạn |

## Ví dụ đạt

Thương hiệu hư cấu Rang Sớm. Kịch bản 45 giây của mã việc `261129-01`, chủ đã duyệt, thành chữ cho ảnh 5 trang.

| Trang | Chữ trên trang | Dòng trong bản gốc |
|---|---|---|
| 1 | Cà phê nhạt không phải do bạn pha dở. | 0–3 |
| 2 | Rang xong, mùi thơm bay dần từng ngày. | 3–12 |
| 3 | Tìm ngày rang trên túi. Mua vừa đủ dùng hai tuần. Cất hộp kín, tránh nắng. | 12–30 |
| 4 | Rang Sớm rang vào thứ Ba và thứ Sáu, giao trong 48 giờ sau khi rang. | 30–40 |
| 5 | Muốn thử một gói 250 gam, nhắn Rang Sớm chữ "MỚI". | 40–45 |

Đạt vì: 5 trang, mỗi trang một ý, không trang nào quá 25 chữ, trang nào cũng chỉ được về một dòng của bản gốc, dữ kiện và lời mời giữ nguyên.

## Ví dụ không đạt

> Trang 4: Rang Sớm rang mỗi ngày, giao trong 2 giờ. Trang 5: Đăng ký hôm nay giảm 15%, bình luận "MỚI" và bấm link để nhận quà.

Không đạt vì: "rang mỗi ngày", "giao trong 2 giờ", "giảm 15%", "nhận quà" không có trong kịch bản gốc; lời mời đổi từ một việc nhắn tin thành ba việc; không có bảng đối chiếu, mã việc gốc và lời duyệt của chủ.

## Luật cứng

- Không thêm dữ kiện, lời hứa, lời mời, lời khách. Thấy bản mới cần ý mới: ghi đề xuất vào mục "Kết quả" của phiếu để CEO mở việc viết mới.
- Bản gốc không đủ ý cho dạng mới: không thêm ý cho đủ. Ghi vào phiếu rằng bản gốc không hợp dạng này.
- Bản tái chế là nội dung mới đưa ra ngoài: vẫn qua chấm chéo và cổng duyệt. Dừng ở `CHỜ CHẤM`.

| Lý do nghe hợp lý | Thực tế |
|---|---|
| "Bản gốc duyệt rồi, bản này khỏi duyệt" | Chủ duyệt đúng những chữ của bản gốc. Bản mới là chữ mới, cần lời duyệt mới. |
| "Thêm một ưu đãi cho bài đỡ khô" | Ưu đãi không có trong bản gốc là lời hứa mới. Xoá đi. |

## Sau khi làm xong

- Cập nhật `brain/wiki/ngan-hang-hook.md` theo skill `ngan-hang-hook`: ghi thêm mã việc này vào cột "Mã việc" của câu mở đầu đã dùng lại.
- Dạng mới là chữ cho ảnh nhiều trang: ghi vào mục "Kết quả" của phiếu rằng cần một phiếu `anh-bai-dang-banner` cho Media.

---
Phỏng theo `04-script-video` của minhnv0807/ai-business-skills, giấy phép MIT, và `social` của coreyhaines31/marketingskills, giấy phép MIT. Xem `THIRD-PARTY-NOTICES.md`.
