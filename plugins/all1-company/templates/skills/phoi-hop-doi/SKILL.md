---
name: phoi-hop-doi
description: "Dùng khi bất kỳ việc nào cần từ hai vai trở lên, không đợi chủ nhắc, khi một vai gửi câu hỏi cho vai khác, khi thành phẩm của vai trước làm vai sau không dùng được, khi hai vai làm lệch thông điệp, và khi đóng mục tiêu. Skill của CEO."
---

# Phối hợp đội

Giao việc nối đuôi thì mỗi vai làm đúng phần mình mà cả bài vẫn lệch. Các vai phải cùng nhìn một bản chung, nói trước điều mình cần, và hỏi ngược khi không dùng được. CEO là người chuyển lời: nhân sự không gọi nhau, mọi trao đổi đi qua CEO và nằm trong file.

## Khi nào dùng

- Lập kế hoạch cho mục tiêu có từ hai vai: làm bước 1 đến 4, trước khi tạo phiếu.
- Trong lúc chạy: bước 5 và 6.
- Khi đóng mục tiêu: bước 7.
- Việc nhỏ cần hai vai (một bài đăng kèm ảnh): làm bản gọn. Mã là `VL-<YYMMDD>-<số>`, mục tiêu là nguyên văn lời chủ, bản chung chỉ cần mục 1 và 2, bàn 1 vòng. Không bắt chủ điền 6 dòng.
- Không dùng cho việc lẻ một vai làm trọn.

## Đầu vào bắt buộc

| Cần có | Lấy ở đâu |
|---|---|
| Mục tiêu 6 dòng và mã, hoặc lời chủ giao việc nhỏ | `brain/du-an/muc-tieu-okr.md`, tin nhắn của chủ |
| Vai đang `BẬT` và skill của từng vai | `brain/doi-ngu/bots.md`, `brain/doi-ngu/so-ky-nang.md` |
| Mẫu bản chung | `brain/forms/ban-chung-muc-tieu.md` |

## Các bước

1. Chép mẫu thành `brain/du-an/chien-dich/<mã mục tiêu>-ban-chung.md`, điền mục tiêu và ràng buộc.
2. Bàn vòng 1: nhắn cùng lúc ＠[trưởng phòng] của mọi phòng sẽ tham gia (việc chỉ trong một phòng thì chỉ trưởng phòng đó), theo cách nhắn ở mục "Giao việc" của hồ sơ CEO, không tạo phiếu. Trưởng phòng nói thay cho phòng mình. Dùng đúng lời này, mở đầu bằng ＠[tên đoạn chat của trưởng phòng]: "Đây là vòng bàn, không phải phiếu việc. Đọc [đường dẫn bản chung] và mục tiêu [mã]. Trả lời tối đa 6 dòng, không ghi file: (a) bạn đề xuất làm gì, (b) bạn cần nhận gì từ vai nào, (c) điều gì dễ làm mục tiêu trượt nhất."
3. Ghi đề xuất vào mục 2 và 3. Có hai ý trái nhau hoặc một vai cần thứ không ai làm ra: bàn vòng 2, chỉ nhắn các trưởng phòng liên quan, chép nguyên ý của bên kia, hỏi "Bạn chỉnh được gì, giữ gì, vì sao?". Tối đa 2 vòng bàn.
4. Chốt mục 1. Chỗ thuộc quyền chủ (tiền, giá, kênh mới, lời hứa) thì hỏi chủ một câu kèm đề xuất; còn lại bạn chốt và ghi lý do. Rồi mới dựng chuỗi phiếu phòng bằng `lap-ke-hoach-muc-tieu`: mỗi phiếu ghi bản chung ở dòng đầu "Đầu vào"; việc không chờ nhau giao cùng lúc. Việc nhỏ chỉ trong một phòng: một phiếu phòng là đủ, trưởng phòng tự chia.
5. Mỗi khi một phiếu đạt chấm chéo: đọc mục "Gửi vai kế tiếp" của phiếu, chép điều vai sau cần vào "Đầu vào" của phiếu sau.
6. Vai sau không dùng được đầu vào, hoặc ghi câu hỏi cho vai khác: ghi vào mục 4, nhắn ＠[trưởng phòng] của vai được hỏi để vai đó trả lời trong phiếu, rồi nhắn lại ＠[trưởng phòng] của vai hỏi. Tối đa 2 lượt cho một vấn đề; vẫn chưa xong thì đặt `KẸT`, chuyển chủ kèm hai ý. Câu trả lời làm đổi mục 1: ghi mục 5 và báo lại mọi vai đang làm.
7. Đóng mục tiêu: nhắn cùng lúc ＠[trưởng phòng] của các phòng đã tham gia, hỏi "Giữ gì, làm khác gì, cần vai nào giúp gì? Tối đa 3 dòng." Ghi mục 6; điều lặp lại đưa vào sổ bài học bằng `vong-doi-skill`.

## Mẫu đầu ra

File bản chung theo `brain/forms/ban-chung-muc-tieu.md`. Gửi chủ kèm kế hoạch:

```markdown
**Đội đã bàn:** [số vòng], vai tham gia: [...]
**Chốt chung:** [thông điệp] · [khách] · [lời mời]
**Đã giải quyết:** [chỗ lệch: cách chốt]
**Cần anh/chị chốt:** [một câu, hoặc: không có]
```

## Danh sách kiểm

| Kiểm | Trục |
|---|---|
| Bản chung đủ mục 1 và 2 trước khi tạo phiếu đầu tiên | Đúng đề |
| Mọi phiếu của mục tiêu có bản chung ở dòng đầu "Đầu vào" | Dùng được ngay |
| Mỗi dòng "Cần nhận" ở mục 2 có một vai làm ra đúng thứ đó | Dùng được ngay |
| Dữ kiện ở mục 1 đều ghi trang bộ não làm nguồn | Đúng dữ kiện |
| Thông điệp và khách khớp `brain/wiki/thuong-hieu.md` và `khach-hang.md` | Đúng thương hiệu |
| Không quá 2 vòng bàn, không quá 2 lượt hỏi cho một vấn đề | Đúng đề |
| Chỗ thuộc cổng duyệt do chủ chốt, không do CEO hay các vai tự chốt | Đúng quyền hạn |

## Ví dụ đạt

Thương hiệu hư cấu Rang Sớm, mục tiêu ra 3 video. `content` đề xuất mở bằng cảnh pha phin; `media` nói không có ảnh pha phin trong tài nguyên; `social` cần câu đầu dưới 8 tiếng. Vòng 2: `content` đổi sang cảnh gói cà phê, `media` xác nhận có ảnh. Mục 1 ghi một thông điệp, cả ba phiếu cùng đọc.

## Ví dụ không đạt

> CEO tạo 3 phiếu, giao `content` viết, xong giao `media`. `media` thiếu ảnh nên tự đổi ý cảnh, `social` viết chú thích theo ý cũ.

Không đạt vì: không ai nói trước điều mình cần, không có bản chung, vai sau tự đổi nội dung đã duyệt của vai trước.

## Luật cứng

- CEO chuyển lời và chốt, không viết hộ thành phẩm của vai nào.
- Chỉ CEO sửa bản chung.
- Vai sau không tự đổi nội dung của vai trước; hỏi ngược qua CEO.
- Bàn bạc không thay chấm chéo và không thay lời duyệt của chủ.

| Lý do nghe hợp lý | Thực tế |
|---|---|
| "Việc đơn giản, khỏi bàn" | Đúng khi chỉ một vai. Từ hai vai trở lên thì 1 vòng bàn rẻ hơn 1 vòng làm lại. |
| "Cứ bàn thêm cho ra ý hay" | Quá 2 vòng thì chốt hoặc hỏi chủ. |

## Sau khi làm xong

Ghi một dòng vào `brain/nhat-ky/` của hôm nay: số vòng bàn, số câu hỏi giữa các vai, chỗ đã chốt.
