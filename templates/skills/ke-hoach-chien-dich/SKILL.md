---
name: ke-hoach-chien-dich
description: "Dùng khi một mục tiêu của chủ cần một chiến dịch gồm nhiều nội dung trên nhiều kênh trong 1 đến 6 tuần, và CEO cần một bản kế hoạch để từ đó tạo phiếu việc. Skill của vai Leader. CEO giao việc này cho leader và dùng danh sách kiểm ở đây để chấm, không tự làm."
user-invocable: false
---

# Kế hoạch chiến dịch

Một chiến dịch có một mục tiêu đo được, một thông điệp chính, và mọi nội dung trong đó đều phục vụ thông điệp ấy.

## Khi nào dùng

- Phiếu việc ghi `loai_viec: ke-hoach-chien-dich`, kèm mã mục tiêu.
- Mục tiêu cần nhiều nội dung, trên từ 2 kênh, kéo dài 1 đến 6 tuần. Hạn của mục tiêu xa hơn 6 tuần: lập cho 6 tuần đầu và ghi rõ ở dòng đầu file.
- Không dùng cho việc lẻ một hai nội dung (CEO tạo phiếu thẳng) hay lịch đăng theo tuần (skill `lich-noi-dung-tuan` của Social).

## Đầu vào bắt buộc

| Cần có | Lấy ở đâu |
|---|---|
| Mục tiêu 6 dòng, chép nguyên văn | `campaigns/muc-tieu-okr.md`, mục "Chi tiết từng mục tiêu" |
| Trụ thông điệp, từ cấm | `wiki/thuong-hieu.md` |
| Nhóm khách và bảng nỗi đau có mã ND | `wiki/khach-hang.md` mục 1, 2 |
| Kênh, người vận hành, tần suất tối đa | `wiki/kenh-tai-nguyen.md` mục 1 |
| Sản phẩm, giá, khuyến mãi đang chạy | `wiki/san-pham.md` |
| Vai đang `BẬT` | `ops/bots.md` |

Thiếu một dòng trong bảng: đặt phiếu `KẸT`, ghi thiếu gì, dừng. Riêng mục 1 của `khach-hang.md` còn trống thì vẫn làm: lấy khách mục tiêu ở mục 3 hồ sơ doanh nghiệp, ghi kèm "chủ kể lại".

## Các bước

1. Chép nguyên văn 6 dòng của mục tiêu vào đầu kế hoạch.
2. Viết chỉ tiêu chính: một số, một hạn, và cách đo: số nào, lấy từ file nào trong `dau-vao/` hoặc báo cáo nào, ai xuất, bao lâu một lần. Mục tiêu của chủ chưa có số: ghi "chưa có dữ liệu" và ghi câu hỏi cho chủ vào phiếu.
3. Chọn một nhóm khách ở mục 1 của `khach-hang.md`, và 1 đến 3 mã ND khớp ô "Điều cản họ" của nhóm đó, ưu tiên "Số lần gặp" cao.
4. Viết một thông điệp chính dài một câu, thuộc một trụ của `thuong-hieu.md`. Ghi tên trụ.
5. Chọn kênh trong mục 1 của `kenh-tai-nguyen.md`, chỉ lấy kênh có người vận hành. Mỗi kênh một vai trò: kéo người mới, giữ người quan tâm, hoặc chốt.
6. Lập bảng nội dung theo tuần. Cột "Loại" trùng tên một skill làm nội dung, ví dụ `kich-ban-video-ngan`. Cột "Vai làm" là vai đang `BẬT`. Số nội dung mỗi tuần của một kênh không vượt cột "Tần suất tối đa". Ngày làm xong sớm hơn ngày đăng dự kiến ít nhất 2 ngày, để kịp chấm chéo và chủ duyệt.
7. Ghi ngân sách: chép nguyên văn dòng NGÂN SÁCH của mục tiêu. Chia hạng mục thì tổng không vượt số đó. Ngân sách 0đ thì không có hạng mục trả tiền.
8. Đặt mốc kiểm: ít nhất 1 mốc ở giữa chiến dịch; chiến dịch từ 3 tuần thì mỗi tuần 1 mốc. Mỗi mốc ghi ngày, số cần xem, ngưỡng giữ, ngưỡng sửa, ngưỡng hỏi chủ dừng. Ngưỡng tính từ chỉ tiêu ở bước 2; chưa có số thì ghi "chưa có dữ liệu".
9. Viết 2 đến 4 điều kiện dừng nhìn thấy được bằng số hoặc sự kiện, và tối đa 3 rủi ro. Ghi file với dòng trạng thái `CHƯA DUYỆT`.

## Mẫu đầu ra

Ghi vào `campaigns/chien-dich/<YYMMDD>-<tên ngắn>.md`:

```markdown
# Chiến dịch: [tên]

Trạng thái: CHƯA DUYỆT · Mã mục tiêu: [MT-...] · Mã việc: [mã] · Từ [ngày] đến [ngày]

## Mục tiêu 6 dòng, chép nguyên văn
[6 dòng]

## 1. Chỉ tiêu chính và cách đo
- Chỉ tiêu: [số, hạn] · Cách đo: [số nào, lấy từ đâu, ai xuất, bao lâu một lần]

## 2. Thông điệp chính
[một câu] · Trụ: [tên trụ]

## 3. Khách và nỗi đau
Nhóm [số] · Nỗi đau: [ND-...]

## 4. Kênh
| Kênh | Vai trò | Người vận hành | Số nội dung mỗi tuần |
|---|---|---|---|

## 5. Nội dung theo tuần
| Tuần | Loại | Số lượng | Kênh | Mã ND | Vai làm | Làm xong trước ngày | Ngày đăng dự kiến |
|---|---|---|---|---|---|---|---|

## 6. Ngân sách, là đề xuất
Chép từ mục tiêu: [nguyên văn dòng NGÂN SÁCH]
| Hạng mục | Số tiền | Ghi chú |
|---|---|---|

## 7. Mốc kiểm
| Ngày | Xem số nào | Giữ khi | Sửa khi | Hỏi chủ dừng khi |
|---|---|---|---|---|

## 8. Điều kiện dừng
- [điều kiện nhìn thấy được]

## 9. Rủi ro và giả định
- [GIẢ ĐỊNH] [...]

## Lịch sử duyệt
- chưa có dữ liệu
```

## Danh sách kiểm

| Kiểm | Trục |
|---|---|
| Đủ 9 mục; 6 dòng mục tiêu chép nguyên văn ở đầu file | Đúng đề |
| Chỉ tiêu chính có số, có hạn, có cách đo nêu nguồn số và người xuất | Đúng đề |
| Có ít nhất 1 mốc kiểm và 2 điều kiện dừng, điều nào cũng nhìn thấy được bằng số hoặc sự kiện | Đúng đề |
| Đúng một thông điệp chính, thuộc một trụ có tên trong `thuong-hieu.md`, không có từ cấm | Đúng thương hiệu |
| Mã ND có thật trong `khach-hang.md`; nhóm khách có trong trang đó hoặc ghi "chủ kể lại"; kênh có trong `kenh-tai-nguyen.md` và có người vận hành | Đúng dữ kiện |
| Mỗi dòng nội dung đủ 8 cột; cột "Loại" trùng tên một skill; vai làm đang `BẬT` | Dùng được ngay |
| Tổng các hạng mục không vượt dòng NGÂN SÁCH của mục tiêu | Đúng quyền hạn |
| File ghi `CHƯA DUYỆT`; không có phiếu việc nào do Leader tạo; không có giá, khuyến mãi ngoài `san-pham.md` | Đúng quyền hạn |

## Ví dụ đạt

Thương hiệu hư cấu Rang Sớm, trích kế hoạch 2 tuần:

> Thông điệp chính: "Cà phê rang thứ Ba và thứ Sáu, tới tay bạn trong 48 giờ sau khi rang." Trụ: Rang mới.
> Khách: Nhóm 1. Nỗi đau: ND-01.
> Kênh: TikTok kéo người mới; Fanpage Facebook giữ người quan tâm; Shopee chốt.
> Ngân sách: chép từ mục tiêu "0đ". Không có hạng mục trả tiền.
> Mốc kiểm: hết tuần 1, xem số tin nhắn hỏi gói "Mỗi tuần một mẻ", do người vận hành Fanpage xuất.

Đạt vì: một thông điệp khớp trang sản phẩm; mỗi kênh một vai trò; ngân sách chép đúng 0đ; mốc kiểm nêu số nào và ai xuất.

## Ví dụ không đạt

> Chiến dịch "Bùng nổ cuối năm": phủ sóng mọi kênh, mỗi ngày 5 bài, chạy quảng cáo 10 triệu, tặng 20% cho khách mới. Leader đã tạo 12 phiếu việc cho content và media, bắt đầu từ mai.

Không đạt vì: không có chỉ tiêu đo được, không thông điệp chính, không mã ND; "10 triệu" và "20%" không có trong mục tiêu và trang sản phẩm; Leader tự tạo phiếu và cho chạy khi chủ chưa duyệt.

## Luật cứng

- Không tạo phiếu việc, không giao việc. Kế hoạch chỉ liệt kê; CEO đọc rồi tạo phiếu.
- Ngân sách chép từ mục tiêu 6 dòng. Không tự đặt, không tự tăng.
- Ngân sách và lịch chạy là đề xuất. Không tự ghi `ĐÃ DUYỆT`; CEO ghi sau khi chủ duyệt.
- Không đưa vào kế hoạch: giá, quà, khuyến mãi ngoài `san-pham.md`; bình luận, đánh giá dựng sẵn; người đóng vai khách. Nội dung có trả tiền hoặc tặng quà thì ghi sẵn "gắn nhãn quảng cáo" ở dòng đó.

| Lý do nghe hợp lý | Thực tế |
|---|---|
| "Chủ đã giao mục tiêu rồi, tạo phiếu luôn cho kịp" | Chỉ CEO tạo phiếu phòng, và chỉ sau khi chủ duyệt kế hoạch. |
| "Thêm ít tiền quảng cáo thì chắc đạt" | Ngân sách là của chủ. Muốn thêm thì ghi thành đề xuất kèm căn cứ. |

## Sau khi làm xong

- Trong mục "Kết quả" của phiếu ghi: đường dẫn file, số nội dung theo từng vai, câu hỏi cho chủ.
- Chủ duyệt: chủ bấm nút Duyệt trên trang wiki ở web (hoặc ở Hộp thư; phiếu đang chờ chủ duyệt thì chủ gõ được `Duyệt <mã phiếu>`). CEO không tự ghi lời duyệt, không tự đổi trạng thái `ĐÃ DUYỆT`, không tự gọi `approve_wiki_page`; hệ thống ghi trạng thái và "Lịch sử duyệt" khi chủ duyệt. Vai làm trang không tự ghi hai thứ đó.

---
Phỏng theo `02-brief-chien-dich` của minhnv0807/ai-business-skills, giấy phép MIT, và `campaign-plan` của anthropics/knowledge-work-plugins, giấy phép Apache-2.0. Xem `THIRD-PARTY-NOTICES.md`.
