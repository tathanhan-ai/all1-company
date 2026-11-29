---
name: so-do-cong-cu
description: "Dùng khi cần một bức tranh công ty đang dùng công cụ gì, dữ liệu đi từ đâu tới đâu, ai chuyển, và khâu nào đang làm tay. Dấu hiệu: chủ không nắm được ai đang làm gì trên phần mềm nào, hoặc sắp bàn chuyện nối thêm công cụ hay tự động hoá. Skill của vai Tech. CEO giao việc này cho tech và dùng danh sách kiểm ở đây để chấm, không tự làm."
user-invocable: false
---

# Sơ đồ công cụ

Chỉ vẽ thứ đang có và có ghi trong bộ não. Thứ nên có thuộc về một việc khác.

## Khi nào dùng

- Phiếu việc ghi `loai_viec: so-do-cong-cu`.
- Không dùng để đề xuất công cụ mới hay cách tự động (skill `de-xuat-tu-dong-hoa`).
- Không dùng để tìm lỗi trong file cấu hình (skill `soat-cau-hinh`).

## Đầu vào bắt buộc

| Cần có | Lấy ở đâu |
|---|---|
| Kênh, người vận hành, phần mềm ALL1 đang dùng | Mục 1 và 4 của `brain/wiki/kenh-tai-nguyen.md` |
| Công cụ và nguồn lực khác, gói Claude | Mục 6 và 9 của `brain/wiki/ho-so-doanh-nghiep.md` |
| Loại file đi vào, ai đưa, vai nào dùng | `brain/dau-vao/README.md` |
| Loại gói đi ra, vai tạo, cho phần mềm nào | `brain/ban-giao/README.md` |
| Lịch tự chạy, đang bật hay tắt | `brain/doi-ngu/lich-chay.md` |
| Vai đang bật | `brain/doi-ngu/bots.md` |

Thiếu file `kenh-tai-nguyen.md` hoặc mục 4 của nó còn toàn `chưa có dữ liệu`: đặt phiếu `KẸT`, ghi thiếu gì, dừng. Các file khác thiếu: vẫn làm, ô liên quan ghi `chưa có dữ liệu`.

## Các bước

1. Lập bảng công cụ. Mỗi công cụ có ghi trong bộ não một dòng: tên, dùng để làm gì, ai thao tác, vai nào nhận kết quả, đã nối với gì, nguồn. Ô chưa rõ ghi `chưa có dữ liệu`.
2. Cột "đã nối với gì" chỉ có ba giá trị: "nối bằng file, người chuyển tay", "nối trực tiếp" kèm nguồn chứng minh, hoặc `chưa có dữ liệu`. Các phần mềm ALL1 hiện nối bằng file.
3. Lập bảng dòng dữ liệu vào: mỗi loại file trong `brain/dau-vao/README.md` một dòng. Ghi điểm đi, điểm đến, người chuyển, bao lâu một lần.
4. Dùng Glob liệt kê file thật trong `brain/dau-vao/`. Với mỗi loại, ghi ngày của file mới nhất, hoặc "chưa có file nào".
5. Lập bảng dòng dữ liệu ra: mỗi loại gói trong `brain/ban-giao/README.md` một dòng, cùng các cột. Dùng Glob ghi ngày của gói mới nhất.
6. Tìm khâu làm tay lặp lại từ 3 lần mỗi tuần: đếm theo lịch trong `brain/doi-ngu/lich-chay.md`, theo tần suất ở trang kênh, hoặc theo số phiếu trong `brain/tasks/` của 2 tuần gần nhất. Ghi mã việc hoặc tên lịch làm căn cứ.
7. Tìm khâu hay trễ: dùng Grep tìm phiếu `KẸT` có lý do là thiếu file đầu vào hoặc chờ người vận hành. Ghi mã việc.
8. Không đếm được thì không đánh dấu. Ghi `chưa có dữ liệu` và cần đếm gì.
9. Viết mục "Ba khâu đáng xem trước": xếp theo số lần lặp mỗi tuần, mỗi khâu một dòng kèm căn cứ.

## Mẫu đầu ra

Ghi vào `brain/thanh-pham/<mã việc>/so-do-cong-cu.md`:

```markdown
# Sơ đồ công cụ

- Mã việc: [mã] · Lập ngày: [YYYY-MM-DD]

## 1. Công cụ đang dùng

| Công cụ | Dùng để làm gì | Ai thao tác | Vai nhận kết quả | Đã nối với gì | Nguồn |
|---|---|---|---|---|---|

## 2. Dữ liệu đi vào `brain/dau-vao/`

| Thứ gì | Từ đâu | Ai chuyển | Bao lâu một lần | Vai dùng | File mới nhất |
|---|---|---|---|---|---|

## 3. Dữ liệu đi ra `brain/ban-giao/`

| Thứ gì | Vai tạo | Tới phần mềm nào | Ai thao tác | Bao lâu một lần | Gói mới nhất |
|---|---|---|---|---|---|

## 4. Lịch tự chạy

| Tên lịch | Trạng thái | Chạy thử lần cuối |
|---|---|---|

## 5. Khâu làm tay và khâu hay trễ

| Khâu | Loại (lặp lại, hay trễ) | Số lần mỗi tuần | Căn cứ: mã việc hoặc tên lịch |
|---|---|---|---|

## 6. Ba khâu đáng xem trước

## Chưa có dữ liệu

[Ô nào, cần ai cấp gì.]
```

## Danh sách kiểm

| Kiểm | Trục |
|---|---|
| Đủ 6 mục; mỗi phần mềm ALL1 ở mục 4 trang kênh có một dòng | Đúng đề |
| Mỗi dòng dữ liệu có điểm đi, điểm đến, người chuyển | Đúng đề |
| Mỗi công cụ có nguồn trong bộ não; chưa rõ thì ghi `chưa có dữ liệu` | Đúng dữ kiện |
| Khâu làm tay được đánh dấu kèm mã việc hoặc lịch làm căn cứ | Đúng dữ kiện |
| Không có công cụ nào ngoài những thứ bộ não đã ghi | Đúng dữ kiện |
| Chủ đọc xong chỉ ra được khâu muốn sửa trước: mục 6 có tối đa 3 dòng, mỗi dòng có số lần | Dùng được ngay |
| Không ghi tên đăng nhập, mật khẩu, khoá truy cập | Đúng quyền hạn |
| Không có câu đề xuất công cụ mới hay cách tự động | Đúng quyền hạn |

## Ví dụ đạt

| Công cụ | Dùng để làm gì | Ai thao tác | Vai nhận kết quả | Đã nối với gì | Nguồn |
|---|---|---|---|---|---|
| ALL1 Browser | Đăng bài lên Fanpage, TikTok | chưa có dữ liệu | `social` | Nối bằng file, người chuyển tay | brain/wiki/kenh-tai-nguyen.md, mục 4 |
| Shopee | Bán hàng | chưa có dữ liệu | chưa có dữ liệu | chưa có dữ liệu | brain/wiki/kenh-tai-nguyen.md, mục 1 |

| Khâu | Loại | Số lần mỗi tuần | Căn cứ |
|---|---|---|---|
| Xuất bình luận Fanpage vào `brain/dau-vao/` | Hay trễ | chưa có dữ liệu | Phiếu 261125-02 `KẸT`: thiếu file bình luận |

Đạt vì: mỗi dòng có nguồn, ô chưa rõ ghi `chưa có dữ liệu`, khâu trễ có mã việc làm căn cứ.

## Ví dụ không đạt

> Rang Sớm bán cà phê online nên chắc đang dùng phần mềm quản lý đơn và Google Sheets. Nên nối Shopee thẳng vào bộ não bằng API. Tài khoản Fanpage: admin@rangsom, mật khẩu để ở file ghi chú.

Không đạt vì: suy ra công cụ từ ngành nghề; đề xuất thứ nên có; ghi tên đăng nhập và nơi để mật khẩu; không có nguồn, không có bảng.

## Luật cứng

- Chỉ vẽ thứ đang có. Thứ nên có để sang `de-xuat-tu-dong-hoa`.
- Không suy ra công cụ từ ngành nghề của thương hiệu, cũng không từ tên file.
- Không ghi tên đăng nhập, mật khẩu, khoá truy cập. Thấy chúng trong một file: ghi tên file và số dòng vào phiếu, không chép giá trị.
- Không viết "nối trực tiếp" khi chưa có nguồn. ALL1 hiện chưa có API cho nhân sự AI.

## Sau khi làm xong

Ô `chưa có dữ liệu` ở trang kênh hoặc hồ sơ doanh nghiệp: ghi vào mục "Đề xuất sửa bộ não" của phiếu, nêu trang, mục, cần ai cấp.
