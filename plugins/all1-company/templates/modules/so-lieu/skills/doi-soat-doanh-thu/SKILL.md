---
name: doi-soat-doanh-thu
description: "Dùng khi cần con số doanh thu thật của một kỳ từ file đơn hàng, hoặc cần kiểm một con số doanh thu do vai khác hay nền tảng đưa ra. Dấu hiệu: chủ hỏi tuần này thu được bao nhiêu, số nền tảng báo khác số tiền nhận được. Skill của vai Số liệu & Ngân sách. CEO giao việc này cho so-lieu và dùng danh sách kiểm ở đây để chấm, không tự làm."
user-invocable: false
---

# Đối soát doanh thu

Doanh thu là tổng các đơn đã có tiền về. Mọi thứ khác được đếm riêng, không cộng vào.

## Khi nào dùng

- Phiếu việc ghi `loai_viec: doi-soat-doanh-thu`.
- Không dùng để tính chi phí, hiệu quả từng kênh (skill `bang-chi-phi-va-hieu-qua`).
- Không dùng cho báo cáo lượt xem, tương tác (skill `bao-cao-kenh` của Social).

## Đầu vào bắt buộc

| Cần có | Lấy ở đâu |
|---|---|
| Kỳ cần đối soát: từ ngày, đến ngày | Phiếu việc |
| File đơn hàng của từng nơi bán trong kỳ, có mã đơn, ngày, số tiền, trạng thái thanh toán | `brain/dau-vao/<YYYY-MM-DD>-don-hang-<kênh>.csv`. Tìm bằng Glob `brain/dau-vao/*don-hang*` |
| Thế nào là tiền đã về với từng nơi bán | Phiếu việc hoặc file trong `brain/quyet-dinh/` |
| File trên 300 dòng: bản đã cộng theo ngày do người vận hành xuất | `brain/dau-vao/`, ghi ở phiếu |
| Số doanh thu nền tảng tự báo, nếu phiếu cần so | File số liệu trong `brain/dau-vao/` |

Đặt phiếu `KẸT`, ghi thiếu gì, dừng khi: không có file của kỳ; file thiếu cột trạng thái thanh toán; chưa biết thế nào là tiền đã về; file trên 300 dòng chưa có bản cộng theo ngày. Một nơi bán thiếu file mà nơi khác có: vẫn làm, nơi thiếu ghi `chưa có dữ liệu`.

## Các bước

1. Ghi bảng "File đã đọc": tên file, nơi bán, khoảng ngày trong file, số dòng, cột có, cột thiếu.
2. Ghi định nghĩa tiền đã về của từng nơi bán, kèm nguồn. Ghi giá trị nào của cột trạng thái ứng với nhóm nào.
3. Xếp mỗi đơn trong kỳ vào đúng một nhóm: đã có tiền về, chờ thanh toán, đã huỷ, đã hoàn. Đơn có trạng thái không khớp định nghĩa: nhóm "không rõ trạng thái", không tính.
4. Mã đơn xuất hiện hai lần: chỉ tính một lần, ghi mã đơn trùng vào ghi chú.
5. File dưới 300 dòng: liệt kê các đơn đã có tiền về của từng nơi bán thành bảng mã đơn và số tiền, rồi cộng. Ghi phép cộng thành dòng, ví dụ `165.000 + 120.000 + 590.000 = 875.000`.
6. File trên 300 dòng: lấy tổng từng ngày từ bản đã cộng, ghi bảng ngày và tổng ngày, rồi cộng các ngày. Ghi rõ tổng ngày do người vận hành cộng.
7. Cạnh mỗi tổng ghi số đơn đã cộng. Đếm số đơn và tổng tiền của từng nhóm còn lại.
8. Có số nền tảng tự báo: ghi ở cột riêng cạnh số đơn thật, kèm mức lệch bằng tiền. Không cộng, không lấy trung bình hai số.
9. Cộng lại lần hai từng tổng theo thứ tự ngược. Hai lần khác nhau thì dò lại, không nộp.

## Mẫu đầu ra

Ghi vào `brain/thanh-pham/<mã việc>/doi-soat-doanh-thu.md`:

```markdown
# Đối soát doanh thu: [từ ngày] đến [đến ngày]

- Mã việc: [mã] · Lập ngày: [YYYY-MM-DD]

## File đã đọc

| File | Nơi bán | Khoảng ngày | Số dòng | Cột có | Cột thiếu |
|---|---|---|---|---|---|

## Tiền đã về nghĩa là

| Nơi bán | Định nghĩa | Giá trị cột trạng thái được tính | Nguồn |
|---|---|---|---|

## Doanh thu: chỉ đơn đã có tiền về

| Nơi bán | Số đơn đã cộng | Doanh thu | Phép cộng | Số nền tảng tự báo | Lệch |
|---|---|---|---|---|---|
| **Tổng** | | | | | |

## Không tính vào doanh thu

| Nhóm | Số đơn | Tổng tiền | Ghi chú |
|---|---|---|---|
| Chờ thanh toán | | | |
| Đã huỷ | | | |
| Đã hoàn | | | |
| Không rõ trạng thái | | | |

## Bảng đơn đã cộng

| Nơi bán | Mã đơn | Ngày | Số tiền |
|---|---|---|---|

## Chưa có dữ liệu

[Nơi bán hoặc ngày nào thiếu, cần file nào, từ ngày nào tới ngày nào. Không có thì ghi "Không có".]
```

## Danh sách kiểm

| Kiểm | Trục |
|---|---|
| Đúng kỳ ghi trong phiếu; mọi nơi bán có một dòng, kể cả dòng `chưa có dữ liệu` | Đúng đề |
| Đơn chờ thanh toán, huỷ, hoàn, không rõ trạng thái có số đếm riêng | Đúng đề |
| Mỗi tổng có tên file, khoảng ngày, số đơn đã cộng | Đúng dữ kiện |
| Doanh thu chỉ gồm đơn đã có tiền về, theo định nghĩa có nguồn | Đúng dữ kiện |
| Số nền tảng tự báo nằm ở cột riêng, có mức lệch, không bị cộng hay lấy trung bình | Đúng dữ kiện |
| Người chấm cộng lại một nơi bán bất kỳ ra đúng tổng | Dùng được ngay |
| Mỗi phép cộng được ghi thành dòng số | Dùng được ngay |
| Không có tên thật, số điện thoại, địa chỉ của khách | Đúng quyền hạn |

## Ví dụ đạt

Rang Sớm, kỳ 2026-11-23 đến 2026-11-29, file `2026-11-29-don-hang-shopee.csv`, 6 dòng (số đơn trong ví dụ là số minh hoạ).

| Nơi bán | Số đơn đã cộng | Doanh thu | Phép cộng | Số nền tảng tự báo | Lệch |
|---|---|---|---|---|---|
| Shopee | 3 | 450.000đ | 165.000 + 165.000 + 120.000 | 735.000đ | 285.000đ |
| Fanpage | | chưa có dữ liệu | | | |

Không tính: chờ thanh toán 2 đơn, 285.000đ; đã huỷ 1 đơn, 120.000đ.

Đạt vì: tổng cộng lại được, số nền tảng đứng riêng kèm mức lệch, nơi thiếu file ghi `chưa có dữ liệu`.

## Ví dụ không đạt

> Tuần này Rang Sớm thu khoảng 1,2 triệu: Shopee báo 735.000đ, Fanpage chắc cũng tầm 500.000đ vì có 40 tin nhắn hỏi mua. Video TikTok 20.000 lượt xem, quy ra thêm vài đơn.

Không đạt vì: lấy số nền tảng làm doanh thu; ước lượng Fanpage từ tin nhắn; quy lượt xem thành đơn; không có file, số đơn, phép cộng.

## Luật cứng

- Đơn chờ thanh toán không phải doanh thu, kể cả khi khách hứa trả. Đơn thu hộ chưa nhận tiền cũng vậy.
- Lượt xem, lượt thích, số tin nhắn không quy đổi thành tiền.
- Thiếu cột trạng thái thanh toán, hoặc file trên 300 dòng chưa có bản cộng theo ngày: đặt `KẸT`, không đoán, không cộng nhẩm.
- Không nội suy ngày thiếu. Không sửa file trong `brain/dau-vao/`.

| Lý do nghe hợp lý | Thực tế |
|---|---|
| "File 800 dòng, cộng dần cũng ra" | Không có công cụ tính, cộng dài là sai. Xin bản cộng theo ngày. |
| "Lệch ít, lấy số ở giữa" | Số ở giữa không có ở file nào. Ghi cả hai và mức lệch. |

## Sau khi làm xong

Không có việc thêm.

---
Phỏng theo `ad-manager` của anthropics/knowledge-work-plugins, giấy phép Apache-2.0. Xem `THIRD-PARTY-NOTICES.md`.
