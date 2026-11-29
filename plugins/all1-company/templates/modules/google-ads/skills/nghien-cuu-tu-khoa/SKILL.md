---
name: nghien-cuu-tu-khoa
description: "Dùng khi phiếu việc cần danh sách từ khoá cho quảng cáo tìm kiếm Google, xếp theo ý định của người tìm, trước khi lập kế hoạch hoặc viết mẫu quảng cáo; hoặc khi có báo cáo cụm từ tìm kiếm mới và cần cập nhật danh sách. Skill của vai Google Ads. CEO giao việc này cho google-ads và dùng danh sách kiểm ở đây để chấm, không tự làm."
user-invocable: false
---

# Nghiên cứu từ khoá

Từ khoá là chữ khách thật sự gõ, lấy từ lời khách và file xuất, không lấy từ cách gọi trong nội bộ.

## Khi nào dùng

- Phiếu việc ghi `loai_viec: nghien-cuu-tu-khoa`.
- Không dùng để tìm nỗi đau của khách (skill `quet-noi-dau` của Nghiên cứu), chia tiền cho từ khoá (skill `ke-hoach-quang-cao-google`), hay viết tiêu đề quảng cáo (skill `mau-quang-cao-tim-kiem`).

## Đầu vào bắt buộc

| Cần có | Lấy ở đâu |
|---|---|
| Câu hỏi, điều e ngại và từ ngữ khách dùng | Mục 3 và 4 của `brain/wiki/khach-hang.md` |
| Tên sản phẩm đang bán | Mục 1 của `brain/wiki/san-pham.md`, dòng "Còn bán" |
| Tên các đối thủ, để nhận ra và tách riêng | `brain/wiki/doi-thu.md` |
| Trang đích | `brain/wiki/kenh-tai-nguyen.md` |
| Lượng tìm kiếm, nếu có | File trong `brain/dau-vao/`, tên kết thúc bằng `-tu-khoa` |
| Báo cáo cụm từ tìm kiếm, nếu có | File trong `brain/dau-vao/`, tên kết thúc bằng `-cum-tu` |

Mục 4 của `khach-hang.md` còn ghi `chưa có dữ liệu`: đặt phiếu `KẸT`, ghi cần `nghien-cuu` bổ sung, dừng. Hai file trong `brain/dau-vao/` chưa có thì vẫn làm, theo bước 3 và bước 7.

## Các bước

1. Gom từ khoá từ 3 nguồn, ghi nguồn cho từng từ:
   - cột "Khách gọi là" ở mục 4 và các câu nguyên văn ở mục 3 của `khach-hang.md`;
   - tên sản phẩm trong `san-pham.md`;
   - từ có trong file lượng tìm kiếm hoặc báo cáo cụm từ tìm kiếm.
2. Bỏ từ chuyên môn khách không dùng. Từ chỉ có ở cột "Thương hiệu đang gọi là" mà không có trong lời khách hay file xuất: không đưa vào.
3. Ghi lượng tìm kiếm mỗi tháng đúng như trong file, kèm tên file. Từ không có trong file, hoặc chưa có file: ghi `chưa có dữ liệu`. Không ghi giá thầu, không ghi mức cạnh tranh nếu file không có.
4. Xếp mỗi từ khoá vào đúng một nhóm ý định. Người tìm trên Google đã có sẵn nhu cầu; chữ họ gõ cho biết họ đang ở bước nào:

   | Nhóm ý định | Dấu hiệu trong chữ khách gõ |
   |---|---|
   | Muốn mua ngay | Có "mua", "giá", "đặt", "giao", hoặc tên một sản phẩm cụ thể |
   | Đang so sánh | Có "loại nào", "nên chọn", "so với", "khác gì" |
   | Đang tìm hiểu | Có "cách", "vì sao", "là gì", hoặc tả một vấn đề |
   | Tìm tên thương hiệu | Có tên thương hiệu của mình |

   Từ không khớp dấu hiệu nào: xếp vào "Đang tìm hiểu" và ghi nhãn `[GIẢ ĐỊNH]` ở cột ghi chú.
5. Từ có tên một đối thủ trong `doi-thu.md`: không đưa vào danh sách. Ghi vào bảng "Chờ chủ quyết".
6. Xếp nhóm quảng cáo: mỗi nhóm một ý định, một sản phẩm, một trang đích. Trang đích chưa có trong `kenh-tai-nguyen.md` thì ghi `chưa có dữ liệu`. Nhóm tên thương hiệu luôn đứng riêng.
7. Từ khoá loại trừ: chỉ đề xuất khi có báo cáo cụm từ tìm kiếm. Mỗi từ loại trừ kèm cụm từ gốc, số tiền đã chi và số kết quả, lấy từ file. Chưa có báo cáo: ghi "chưa có báo cáo cụm từ tìm kiếm" ở mục 4.

## Mẫu đầu ra

Ghi vào `brain/thanh-pham/<mã việc>/tu-khoa.md`:

```markdown
# Từ khoá quảng cáo tìm kiếm Google

- Mã việc: [mã] · File lượng tìm kiếm: [tên file, hoặc "chưa có dữ liệu"] · Báo cáo cụm từ tìm kiếm: [tên file, hoặc "chưa có dữ liệu"]

## 1. Danh sách từ khoá

| Từ khoá | Nhóm ý định | Nguồn | Lượng tìm kiếm mỗi tháng | Nhóm quảng cáo | Ghi chú |
|---|---|---|---|---|---|

## 2. Nhóm quảng cáo

| Nhóm quảng cáo | Ý định | Sản phẩm | Trang đích | Từ khoá chính | Số từ khoá |
|---|---|---|---|---|---|

## 3. Chờ chủ quyết: từ khoá có tên đối thủ

| Từ khoá | Đối thủ | Nguồn |
|---|---|---|

## 4. Từ khoá loại trừ đề xuất

| Từ loại trừ | Cụm từ gốc trong báo cáo | Đã chi | Kết quả | File |
|---|---|---|---|---|

## 5. Chưa có dữ liệu

[Thiếu file gì, ai xuất được, hoặc "Không có".]
```

## Danh sách kiểm

| Kiểm | Trục |
|---|---|
| Mỗi từ khoá có nguồn: mục của `khach-hang.md`, `san-pham.md`, hoặc tên file xuất | Đúng dữ kiện |
| Lượng tìm kiếm chỉ lấy từ file; ô thiếu ghi `chưa có dữ liệu`; không có giá thầu ước lượng | Đúng dữ kiện |
| Mỗi từ khoá thuộc đúng một nhóm ý định; tên thương hiệu ở nhóm riêng | Đúng đề |
| Mỗi nhóm quảng cáo có một ý định, một sản phẩm, một trang đích, một từ khoá chính | Đúng đề |
| Mỗi từ loại trừ kèm cụm từ gốc và số từ báo cáo; chưa có báo cáo thì bảng 4 không có từ nào | Đúng dữ kiện |
| Không có tên đối thủ trong bảng 1; từ có tên đối thủ nằm ở bảng 3 | Đúng quyền hạn |
| Không từ khoá nào chứa từ cấm hoặc từ so sánh nhất của `brain/wiki/thuong-hieu.md` | Đúng thương hiệu |
| Bảng 2 đủ 6 cột để skill kế hoạch và skill mẫu quảng cáo dùng tiếp | Dùng được ngay |

## Ví dụ đạt

Thương hiệu hư cấu Rang Sớm, chưa có file lượng tìm kiếm.

| Từ khoá | Nhóm ý định | Nguồn | Lượng tìm kiếm mỗi tháng | Nhóm quảng cáo |
|---|---|---|---|---|
| mua cà phê rang mới | Muốn mua ngay | khach-hang.md mục 4 | chưa có dữ liệu | Mua ngay, Sớm Mai |
| arabica cầu đất 250g | Muốn mua ngay | san-pham.md mục 1 | chưa có dữ liệu | Mua ngay, Sớm Mai |
| cà phê để lâu mất mùi | Đang tìm hiểu | khach-hang.md mục 3 | chưa có dữ liệu | Tìm hiểu, mất mùi |
| rang sớm | Tìm tên thương hiệu | san-pham.md | chưa có dữ liệu | Tên thương hiệu |

Bảng 3: "mộc rang giá", đối thủ Mộc Rang. Bảng 4: chưa có báo cáo cụm từ tìm kiếm.

Đạt vì: từ nào cũng có nguồn; không bịa lượng tìm kiếm; tên thương hiệu đứng riêng; từ có tên đối thủ chờ chủ quyết.

## Ví dụ không đạt

> specialty coffee single origin: khoảng 5.000 lượt tìm mỗi tháng, giá thầu ước 3.000đ. cà phê phố giá rẻ: nên chạy để lấy khách của đối thủ. Loại trừ: "miễn phí", "tuyển dụng".

Không đạt vì: từ chuyên môn khách không dùng; lượng tìm kiếm và giá thầu không có file; tự đưa tên đối thủ vào; từ loại trừ không từ báo cáo cụm từ tìm kiếm; không có nhóm ý định.

## Luật cứng

- Không bịa lượng tìm kiếm, không ước lượng giá thầu. Chưa có file là `chưa có dữ liệu`.
- Từ khoá loại trừ chỉ đề xuất khi có báo cáo cụm từ tìm kiếm.
- Không đưa tên đối thủ vào danh sách khi chủ chưa duyệt. Chạy quảng cáo theo tên đối thủ là việc chủ quyết.
- Bạn không có công cụ tìm web. Không ghi điều gì như thể đã tra trên Google.

| Lý do nghe hợp lý | Thực tế |
|---|---|
| "Từ này chắc nhiều người tìm" | Chưa có file lượng tìm kiếm là chưa biết. Ghi `chưa có dữ liệu`, ghi cần người giữ tài khoản xuất. |
| "Nội bộ vẫn gọi sản phẩm bằng từ này" | Khách không gõ từ nội bộ. Chỉ lấy từ ở cột "Khách gọi là" hoặc trong file xuất. |

## Sau khi làm xong

Thấy trong file xuất một cách gọi của khách chưa có ở mục 4 `khach-hang.md`: ghi vào "Đề xuất sửa bộ não" của phiếu.

---
Phỏng theo `ads` của coreyhaines31/marketingskills, giấy phép MIT. Xem `THIRD-PARTY-NOTICES.md`.
