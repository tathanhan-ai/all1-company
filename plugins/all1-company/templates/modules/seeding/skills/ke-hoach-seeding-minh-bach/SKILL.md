---
name: ke-hoach-seeding-minh-bach
description: "Dùng khi phiếu việc cần một kế hoạch gieo thảo luận quanh một sản phẩm hoặc một chiến dịch ở các nhóm cộng đồng, bằng người thật có công khai quan hệ với thương hiệu. Dùng trước mọi việc seeding khác. Skill của vai Seeding & Cộng đồng. CEO giao việc này cho seeding và dùng danh sách kiểm ở đây để chấm, không tự làm."
user-invocable: false
---

# Kế hoạch seeding minh bạch

Có ích trước, nhắc sản phẩm sau, và người đọc luôn biết ai đang nói thay thương hiệu.

## Khi nào dùng

- Phiếu việc ghi `loai_viec: ke-hoach-seeding-minh-bach`.
- Không dùng để tìm người nên mời (skill `tuyen-koc-cong-tac-vien`), soạn câu trả lời trong nhóm (skill `cham-soc-cong-dong`), hay lên lịch bài trên kênh của thương hiệu (skill `lich-noi-dung-tuan` của Social).

## Đầu vào bắt buộc

| Cần có | Lấy ở đâu |
|---|---|
| Sản phẩm, mục tiêu, thời gian của đợt | File chiến dịch trong `brain/du-an/chien-dich/` ghi ở phiếu |
| Khách lên mạng ở đâu, nỗi đau | `brain/wiki/khach-hang.md`, mục 1 và mục 2 |
| Ít nhất 3 nhóm cộng đồng công khai | `brain/wiki/nguon-nghien-cuu.md`, mục 1, loại "nhóm cộng đồng" |
| Ai liên hệ và đăng, nhân viên nào dùng tài khoản thật, tiền và quà cho hợp tác | Phiếu việc và `brain/wiki/kenh-tai-nguyen.md` |
| Dữ kiện sản phẩm, từ cấm | `brain/wiki/san-pham.md`, `brain/wiki/thuong-hieu.md` |

Thiếu một dòng trong bảng: đặt phiếu `KẸT`, ghi thiếu gì, dừng.

## Các bước

1. Chọn tối đa 5 nơi trong mục 1 của `nguon-nghien-cuu.md` khớp với dòng "Họ lên mạng ở đâu" của chân dung khách. Không tự thêm nơi ngoài danh sách chủ đã duyệt; thấy nơi mới thì ghi vào mục "Đề xuất sửa bộ não" của phiếu.
2. Mở trang công khai của từng nơi bằng WebFetch, chép NGUYÊN VĂN nội quy đăng bài, kèm link và ngày xem. Trang đòi đăng nhập: không tìm đường vòng, ghi `chưa có dữ liệu` và nêu cần người vận hành chép nội quy vào `brain/dau-vao/`.
3. Loại nơi có nội quy cấm quảng cáo hoặc cấm nhắc thương hiệu, và nơi chưa có nội quy nguyên văn. Ghi lý do loại vào bảng.
4. Lập bảng người tham gia. Mỗi người thuộc đúng một trong 4 nhóm: trang thương hiệu, nhân viên hoặc người sáng lập, người được trả tiền hoặc tặng quà, khách thật được mời. Mỗi dòng ghi câu công khai quan hệ sẽ dùng. Chưa biết tên thì ghi `chưa có dữ liệu`. Không thêm người cho đầy lịch.
5. Xếp lịch theo 3 giới hạn: mỗi người tối đa 2 nơi một ngày; hai bài của cùng một người ở cùng một nơi cách nhau từ 3 ngày; ở mỗi nơi, cứ 5 bài liên tiếp thì tối đa 1 bài nhắc sản phẩm. Nội quy nơi đăng chặt hơn thì theo nội quy.
6. Mỗi bài trong lịch ghi một loại: hỏi thật, chia sẻ kinh nghiệm, trả lời thảo luận có sẵn, nhắc sản phẩm. Ghi ý chính một dòng, không viết nguyên bài. Dòng của khách thật chỉ ghi "mời chia sẻ bằng lời của họ", không ghi ý.
7. Mỗi bài ghi một cách đo đếm được: số bình luận hỏi thêm, số tin nhắn nói biết qua nơi đó, số đơn ghi nguồn. Số liệu sau này do người vận hành ghi vào `brain/dau-vao/<YYYY-MM-DD>-so-lieu-seeding.md`.
8. Mỗi ý chính không được dùng ở 2 nơi. Dữ kiện sản phẩm trong ý chính chép nguyên văn từ `san-pham.md`.
9. Ghi file theo mẫu, tự chấm, đặt `CHỜ CHẤM`.

## Mẫu đầu ra

Ghi vào `brain/thanh-pham/<mã việc>/ke-hoach-seeding.md`:

```markdown
# Kế hoạch seeding: [sản phẩm hoặc chiến dịch], [từ ngày] đến [ngày]

- Mã việc: [mã] · Chiến dịch: [đường dẫn file] · Mục tiêu đợt: [một câu, nguồn]
- Tiền và quà cho hợp tác: [số chủ đã cho, nguồn | 0đ | chưa có dữ liệu]

## 1. Nơi đăng

| Số | Nơi | Link | Nội quy đăng bài, nguyên văn | Ngày xem | Dùng hay loại, lý do |
|---|---|---|---|---|---|

## 2. Người tham gia

| Người hoặc tài khoản | Nhóm | Câu công khai quan hệ | Có nhận tiền hoặc quà | Dòng gắn nhãn |
|---|---|---|---|---|
| | [trang thương hiệu, nhân viên, được trả tiền hoặc tặng quà, khách thật được mời] | | [có, không] | [nhãn quảng cáo hoặc tài trợ, hoặc "không cần"] |

## 3. Lịch

| Ngày | Nơi | Người đăng | Loại bài | Ý chính, một dòng | Cách đo |
|---|---|---|---|---|---|

## 4. Dữ kiện đã dùng

| Dữ kiện | Nguồn |
|---|---|

## 5. Câu hỏi cho chủ

[Mỗi dòng một câu. Không có thì ghi "Không có".]
```

## Danh sách kiểm

| Kiểm | Trục |
|---|---|
| Tối đa 5 nơi, nơi nào cũng có trong mục 1 của `nguon-nghien-cuu.md` | Đúng đề |
| Mỗi nơi có nội quy nguyên văn, link, ngày xem | Đúng dữ kiện |
| Mỗi người thuộc 1 trong 4 nhóm, có câu công khai quan hệ | Đúng quyền hạn |
| Dòng nào có nhận tiền hoặc quà đều có dòng gắn nhãn | Đúng quyền hạn |
| Lịch không vượt 3 giới hạn tần suất, không vượt nội quy nơi đăng | Đúng đề |
| Mỗi bài có người đăng, ngày, nơi, cách đo | Dùng được ngay |
| Không có ý chính nào lặp ở 2 nơi; dòng khách thật không có ý soạn sẵn | Đúng quyền hạn |
| Dữ kiện sản phẩm khớp nguyên văn `san-pham.md`, nằm trong bảng mục 4 | Đúng dữ kiện |
| Ý chính đúng cách xưng hô, không có từ cấm | Đúng thương hiệu |

## Ví dụ đạt

Thương hiệu hư cấu Rang Sớm, một nhóm Facebook về pha cà phê tại nhà.

| Ngày | Nơi | Người đăng | Loại bài | Ý chính, một dòng | Cách đo |
|---|---|---|---|---|---|
| 2026-12-01 | Nhóm số 1 | Nhân viên, câu công khai: "Mình làm ở Rang Sớm" | Chia sẻ kinh nghiệm | Cách tìm ngày rang trên túi cà phê | Số bình luận hỏi thêm |
| 2026-12-05 | Nhóm số 1 | Cùng nhân viên | Trả lời thảo luận có sẵn | Vì sao pha hôm chua hôm đắng | Số bình luận hỏi thêm |
| 2026-12-09 | Nhóm số 1 | Trang Rang Sớm | Nhắc sản phẩm | Rang thứ Ba và thứ Sáu, giao trong 48 giờ sau khi rang | Số tin nhắn nói biết qua nhóm |

Đạt vì: hai bài của cùng một người cách nhau 4 ngày, bài nhắc sản phẩm đứng sau các bài có ích, người đăng nào cũng lộ rõ quan hệ, dữ kiện có trong trang sản phẩm.

## Ví dụ không đạt

> Dùng 5 nick phụ đăng cùng một bài khen gói Sớm Mai vào 8 nhóm trong một ngày. Nick A hỏi "cà phê nào ngon nhất", nick B trả lời Rang Sớm. Nhóm nào cấm quảng cáo thì viết như khách kể chuyện.

Không đạt vì: tài khoản giả đóng vai khách; dàn dựng hỏi đáp; chép một nội dung sang nhiều nơi; vượt cả ba giới hạn tần suất; tìm cách lách nội quy thay vì loại nơi đó; "ngon nhất" là từ cấm.

## Luật cứng

- Không tài khoản giả, không nội dung viết thay khách, không giấu quan hệ với thương hiệu. Phiếu yêu cầu khác: đặt `KẸT`, ghi lý do.
- Nơi cấm quảng cáo thì loại. Không chép một nội dung sang nhiều nơi.
- Không tự đặt mức tiền, hoa hồng hay quà. Ô chưa có ghi `chưa có dữ liệu` kèm câu hỏi cho chủ.
- Kế hoạch thuộc cổng duyệt. Không ai liên hệ, không ai đăng khi phiếu chưa có lời duyệt của chủ.

| Lý do nghe hợp lý | Thực tế |
|---|---|
| "Lịch thưa quá, thêm vài người cho đều" | Người không có thật trong bảng đầu vào thì không có trong kế hoạch. |
| "Nhóm này đông khách nhất, tiếc" | Nội quy cấm là loại. Ghi lý do, chọn nơi khác. |

## Sau khi làm xong

Trả lời CEO: số nơi dùng, số nơi loại, các câu hỏi cho chủ. CEO đặt `CHỜ DUYỆT` sau khi chấm chéo đạt.

---
Phỏng theo `38-seeding-plan` của minhnv0807/ai-business-skills, giấy phép MIT. Xem `THIRD-PARTY-NOTICES.md`.
