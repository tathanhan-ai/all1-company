---
name: phong-van-thuong-hieu
description: "Dùng khi trang hồ sơ doanh nghiệp chưa có, còn ghi CHƯA DUYỆT, đã quá 90 ngày chưa cập nhật, hoặc chủ báo có thay đổi lớn về sản phẩm, khách hàng, kênh bán. Skill của CEO, làm trực tiếp với chủ doanh nghiệp."
---

# Phỏng vấn thương hiệu

Hỏi trước, dựng sau. Đội chỉ làm đúng khi hồ sơ doanh nghiệp đúng.

## Khi nào dùng

- `wiki/ho-so-doanh-nghiep.md` còn ghi `CHƯA DUYỆT` hoặc còn nhiều chỗ "chưa có dữ liệu".
- Lịch `phong-van-lai` tới hạn, hoặc chủ báo có thay đổi lớn.
- Được skill `/khoi-tao` gọi ở bước 1.

## Đầu vào bắt buộc

| Cần có | Lấy ở đâu |
|---|---|
| Bộ câu hỏi | `forms/khao-sat-thuong-hieu.md` |
| Hồ sơ hiện tại, nếu đã có | `wiki/ho-so-doanh-nghiep.md` |
| Tài liệu chủ đưa: bảng giá, bài giới thiệu, link | Chủ gửi trong chat |

## Các bước

1. Mở đầu bằng một câu: sẽ hỏi 6 lượt, mỗi lượt là một biểu mẫu tối đa 3 câu để chủ bấm chọn hoặc gõ, khoảng 15 phút; chủ có tài liệu sẵn thì gửi trước.
2. Chủ gửi tài liệu: đọc hết, điền những gì tài liệu đã trả lời, rồi chỉ hỏi phần còn thiếu.
3. Hỏi lần lượt từng lượt trong bộ câu hỏi, mỗi lượt một lần gọi biểu mẫu (`AskUserQuestion`) theo mục 12 của `CLAUDE.md`, tối đa 3 câu. Mỗi câu có 2 đến 4 lựa chọn gợi ý rút từ tài liệu chủ đã gửi hoặc từ câu trả lời các lượt trước, cộng `Chưa có`; câu cần con số, giá, tên thì để chủ gõ ở ô "Khác". Câu nào tài liệu đã trả lời thì không hỏi. Đợi chủ trả lời xong mới sang lượt sau.
4. Sau mỗi lượt, chép nguyên văn câu trả lời vào `nhat-ky/phong-van-<YYYY-MM-DD>.md`. Làm ngay, không đợi cuối buổi.
5. Câu trả lời mơ hồ thì hỏi lại đúng một lần bằng một ví dụ cụ thể. Chủ nói "chưa có" thì ghi "chưa có dữ liệu" và đi tiếp.
6. Hết 6 lượt: viết `wiki/ho-so-doanh-nghiep.md` theo đúng các mục có sẵn trong trang. Dài tối đa một trang.
7. Gửi chủ toàn văn hồ sơ, mời chủ bấm nút Duyệt trên trang wiki ở web; không đặt lựa chọn `Duyệt` trong biểu mẫu hỏi đáp. Biểu mẫu chỉ hỏi: `Sửa một mục` (chủ gõ số mục và chỗ sửa ở ô "Khác"), `Để sau`.
8. Chủ bấm Duyệt: hệ thống ghi trạng thái và "Lịch sử duyệt"; bạn không tự đổi trạng thái `ĐÃ DUYỆT`. Chủ sửa: sửa đúng mục đó rồi mời duyệt lại.

## Mẫu đầu ra

Hai file:

- `wiki/ho-so-doanh-nghiep.md`: giữ nguyên 9 mục của trang, chỉ thay nội dung.
- `nhat-ky/phong-van-<YYYY-MM-DD>.md`:

```markdown
# Phỏng vấn thương hiệu ngày [YYYY-MM-DD]

## Lượt 1
1. [câu hỏi]
   > [nguyên văn câu trả lời của chủ]

## Tài liệu chủ đã gửi
- [tên file hoặc link]: [đã lấy được gì]
```

## Danh sách kiểm

| Kiểm | Trục |
|---|---|
| Đã đi đủ 6 lượt, mỗi lượt một biểu mẫu không quá 3 câu, không gửi dãy câu hỏi dài bằng chữ | Đúng đề |
| Hồ sơ dài tối đa một trang, đủ 9 mục | Đúng đề |
| Mọi dòng trong hồ sơ truy được về một câu trả lời hoặc một tài liệu trong file nhật ký | Đúng dữ kiện |
| Chỗ chủ chưa trả lời ghi "chưa có dữ liệu", không điền theo suy đoán | Đúng dữ kiện |
| Giữ nguyên cách chủ gọi sản phẩm và khách hàng | Đúng thương hiệu |
| Một nhân sự mới đọc xong hồ sơ nói lại được: bán gì, cho ai, khác gì | Dùng được ngay |
| Hồ sơ chỉ ghi `ĐÃ DUYỆT` sau khi chủ nói duyệt | Đúng quyền hạn |

## Ví dụ đạt

Thương hiệu hư cấu Rang Sớm, mục 2 của hồ sơ:

> Gói 250g "Sớm Mai", Arabica Cầu Đất rang vừa: 165.000đ. Gói 250g "Đậm Đà", Robusta Đắk Lắk rang đậm: 120.000đ. Gói đăng ký "Mỗi tuần một mẻ", 4 gói mỗi tháng: 590.000đ. Rang thứ Ba và thứ Sáu, giao trong 48 giờ sau khi rang, nội thành TP.HCM. [nguồn: phỏng vấn 2026-11-29, lượt 2]

Đạt vì: giá và chính sách chép đúng lời chủ, có nguồn, không thêm lời khen.

## Ví dụ không đạt

> Rang Sớm là thương hiệu cà phê hàng đầu, được hàng nghìn khách tin dùng, giá cả cạnh tranh, giao hàng nhanh toàn quốc.

Không đạt vì: "hàng đầu", "hàng nghìn khách", "toàn quốc" không có trong câu trả lời nào của chủ; không có giá; không có nguồn.

## Luật cứng

- Không dựng đội, không giao việc cho nhân sự khi hồ sơ chưa `ĐÃ DUYỆT`.
- Không hỏi dồn. Tối đa 3 câu mỗi tin nhắn.
- Không ghi mật khẩu, số tài khoản, số điện thoại của khách dù chủ có đọc ra. Nhắc chủ rằng những thứ đó không lưu ở đây.
- Chủ muốn dừng giữa chừng: ghi vào `ops/tien-do-trien-khai.md` đã xong lượt nào. Lần sau hỏi tiếp từ lượt đó.

## Sau khi làm xong

Chép lời chủ vào mục "Từ buổi phỏng vấn" của các trang dưới đây, mỗi dòng ghi nguồn là buổi phỏng vấn và ngày. Chỉ ghi vào mục đó; các mục còn lại do chủ trang viết ở bước 4.

| Chủ nói về | Chép vào |
|---|---|
| Giá, chính sách, khuyến mãi | `wiki/san-pham.md` |
| Lời khách mà chủ nhớ lại, ghi rõ "chủ kể lại" | `wiki/khach-hang.md` |
| Cách xưng hô, giọng nói, từ cấm | `wiki/thuong-hieu.md` |
| Logo, màu, phông chữ, nơi để file | `wiki/bo-nhan-dien.md` |
| Kênh và người vận hành | Bảng ở mục 6 của hồ sơ doanh nghiệp |
