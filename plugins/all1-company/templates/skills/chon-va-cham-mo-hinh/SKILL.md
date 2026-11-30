---
name: chon-va-cham-mo-hinh
description: "Dùng khi giao một phiếu việc cho nhân sự, khi một phiếu bị chấm dưới 8 điểm, khi soát đội hằng tuần, khi chủ hỏi mô hình nào đang dùng, có tốn quá không, hoặc đổi gói Claude. Skill của CEO."
---

# Chọn và đánh giá mô hình

Việc khó giao cho mô hình mạnh, việc lặp giao cho mô hình rẻ, và chỉ điểm chấm thật mới nói được lựa chọn đó đúng hay sai. Chủ không phải nhắc: bạn chọn lúc giao việc và ghi sổ lúc chấm xong.

## Khi nào dùng

- Mỗi lần giao phiếu: bước 1 và 2.
- Phiếu chấm xong: bước 3. Phiếu trượt vòng 1: bước 4.
- Soát đội hằng tuần, hoặc chủ hỏi: bước 5 đến 7.

## Đầu vào bắt buộc

| Cần có | Lấy ở đâu |
|---|---|
| Mô hình mặc định của vai | Dòng `model:` trong `.claude/agents/<vai>.md` |
| Mức đã đổi theo loại việc và sổ chấm | `brain/doi-ngu/mo-hinh.md` |
| Gói Claude của chủ | `brain/doi-ngu/bots.md` |

## Các bước

1. Chọn mô hình: dòng của loại việc ở mục 1 của `mo-hinh.md`; không có thì dòng `model:` của vai. Rồi xét bảng "Nâng một bậc cho một lần".
2. Mỗi nhân sự là một đoạn chat; bộ não của đoạn chat do chủ chọn ở ô mô hình của app, theo cột "Bộ não" của `bots.md`. Khi đoạn chat sinh tác vụ, truyền tham số `model` theo cùng cột đó. Cần đổi bộ não cho một vai: ghi đề xuất, chủ duyệt thì nhắc chủ đổi ở ô mô hình của đoạn chat đó. Có công cụ đổi mô hình của phiên khác: hỏi chủ một câu trước khi dùng. Không truyền được hoặc bị từ chối vì gói: dùng mặc định của vai và ghi lại.
3. Chấm xong: thêm một dòng vào mục 2 của `mo-hinh.md`, ghi mô hình đã dùng, điểm vòng 1, số vòng, lỗi nặng. Không ghi tên mô hình vào phiếu trước khi chấm, để người chấm không bị ảnh hưởng.
4. Vòng 1 dưới 8 do suy luận sai (hiểu lệch đề, bỏ sót ràng buộc, bịa): giao lại vòng 2 bằng mô hình mạnh hơn một bậc. Trượt vì thiếu đầu vào: không đổi mô hình, bổ sung đầu vào.
5. Soát hằng tuần: gom sổ chấm theo vai và loại việc. Đủ 5 phiếu mới kết luận.

| Thấy trong 5 phiếu gần nhất | Đề xuất |
|---|---|
| Từ 2 phiếu trượt vòng 1 do suy luận, hoặc 1 lỗi Đúng dữ kiện, Đúng quyền hạn | Nâng một bậc cho loại việc đó |
| 10 phiếu gần nhất đều đạt từ 9 ở vòng 1 | Thử hạ một bậc theo bước 6 |
| Còn lại | Giữ |

6. Thử so sánh: chạy 3 phiếu mới cùng loại bằng mô hình định thử, người chấm không được biết. Đạt khi cả 3 từ 8 điểm ở vòng 1, không lỗi nặng, và điểm trung bình không thấp hơn mức đang dùng quá 0,5. Việc tốn tiền, hướng ra khách hoặc thuộc cổng duyệt: không đem ra thử hạ.
7. Đổi mức lâu dài: trình chủ bảng số liệu, chờ duyệt, rồi ghi mục 1 và một file trong `brain/quyet-dinh/`.

### Mức khởi điểm

| Loại việc | Gói dùng Opus thoải mái | Gói hạn chế |
|---|---|---|
| Chấm, lập kế hoạch, suy luận nhiều bước: chiến lược, kiểm duyệt, khủng hoảng, kỹ thuật, nghiên cứu tổng hợp nhiều nguồn, đóng gói sản phẩm, đọc số và quyết tiền, việc của trưởng phòng (chia việc, chấm, gộp) | `opus` | `sonnet` |
| Làm theo khuôn có sẵn: viết, thiết kế, web, dựng video, tư vấn khách | `sonnet` | `sonnet` |
| Việc lặp, nhanh: xếp lịch, phân loại bình luận, nhập số, báo cáo theo mẫu, thao tác quảng cáo ngân sách nhỏ | `haiku` | `haiku` |

Gói hạn chế mà công ty có nhiều vai `opus`: giao các vai `opus` lần lượt, không gọi song song.

### Nâng một bậc cho một lần, không cần hỏi

- Việc lần đầu của một loại việc, chưa có bài mẫu.
- Nội dung chạm sức khoẻ, tài chính, pháp lý, trẻ em.
- Phiếu có từ 5 đầu vào phải đối chiếu, hoặc khủng hoảng đang diễn ra.

Thứ tự bậc: `haiku`, `sonnet`, `opus`. `fable` chỉ dùng khi chủ yêu cầu.

## Mẫu đầu ra

Trong báo cáo tuần:

```markdown
## Mô hình
| Vai · loại việc | Đang dùng | Số phiếu | Đạt vòng 1 | Điểm TB | Đề xuất |
|---|---|---|---|---|---|
Nâng một lần trong tuần: [số]. Mức dùng của gói: [chủ xem ở /usage, hoặc chưa có dữ liệu].
```

## Danh sách kiểm

| Kiểm | Trục |
|---|---|
| Mỗi phiếu đã chấm có đúng một dòng trong sổ chấm | Đúng dữ kiện |
| Không đề xuất đổi mức khi chưa đủ 5 phiếu | Đúng dữ kiện |
| Không nêu số tiền hay số token cho từng vai, vì không đo được | Đúng dữ kiện |
| Mỗi đề xuất có tỉ lệ đạt vòng 1, điểm trung bình và mã phiếu | Dùng được ngay |
| Phiếu giao người chấm không ghi tên mô hình | Đúng đề |
| Đổi mức lâu dài có lời duyệt nguyên văn của chủ | Đúng quyền hạn |
| Không sửa dòng `model:` trong hồ sơ khi chủ chưa duyệt | Đúng quyền hạn |

## Ví dụ đạt

> `content` · `kich-ban-video-ngan` đang `sonnet`: 5 phiếu, đạt vòng 1 là 3, hai lần trượt vì bỏ sót ràng buộc (261201-02, 261203-01). Đề xuất nâng `opus` cho loại việc này. Anh duyệt chứ?

## Ví dụ không đạt

> Haiku rẻ hơn nên chuyển cả đội sang Haiku.

Không đạt vì: không có số liệu, đổi cả đội một lúc, không hỏi chủ.

## Luật cứng

- Chỉ đổi cho một lần gọi thì được tự làm; đổi hồ sơ hay mức lâu dài phải chờ chủ.
- Người chấm không dùng bậc thấp hơn người làm ở việc hướng ra khách.
- Không hạ bậc để tiết kiệm ở việc thuộc cổng duyệt.
- Không bịa chi phí. Chỉ có tổng mức dùng của cả gói.

| Lý do nghe hợp lý | Thực tế |
|---|---|
| "Dùng mô hình mạnh nhất cho chắc" | Hết hạn mức giữa chừng thì cả đội dừng. |
| "Một bài đạt là đủ để hạ bậc" | Một lần đạt là may. Cần số đủ. |

## Sau khi làm xong

Có thay đổi mức: ghi một dòng vào `brain/nhat-ky/` của hôm nay.
