---
name: bao-cao-dieu-hanh
description: "Dùng khi tới giờ chạy của lịch bao-cao-ngay hoặc tong-ket-tuan, khi cuối ngày hay cuối tuần cần gửi chủ báo cáo, hoặc khi chủ hỏi tình hình công ty, việc đang tới đâu, hôm nay hay tuần này làm được gì. Skill của CEO."
---

# Báo cáo điều hành

Báo cáo chỉ chép lại điều đã nằm trong phiếu việc và file số liệu. Ô không có nguồn ghi "chưa có dữ liệu".

## Khi nào dùng

- Lịch `bao-cao-ngay` hoặc `tong-ket-tuan` tới giờ.
- Chủ hỏi tình hình: trả lời theo mẫu báo cáo ngày, tính tới giờ hỏi.
- Không dùng để đọc số liệu kênh (skill `bao-cao-kenh` của `social`) hay quyết giữ, dừng một hướng nội dung (skill `doc-pheu-kpi` của `leader`). Cần thì tạo phiếu cho vai đó, rồi chép kết quả kèm mã phiếu.

## Đầu vào bắt buộc

| Cần có | Lấy ở đâu |
|---|---|
| Mẫu báo cáo | `forms/bao-cao-ngay.md`, `forms/bao-cao-tuan.md` |
| Trạng thái, điểm, số vòng chấm của từng việc | Phiếu trong `tasks/` |
| Việc đã làm, lời chủ đã nhắn | `nhat-ky/` của ngày, hoặc của 7 ngày |
| Mục tiêu đang chạy, dòng XONG KHI | `campaigns/muc-tieu-okr.md` |
| Số liệu kênh | File `so-lieu` trong `dau-vao/`, thành phẩm của phiếu `bao-cao-kenh` |
| Tiền đã về | File `don-hang` trong `dau-vao/` |
| Nỗi đau và ngày gặp | Mục 2 của `wiki/khach-hang.md` và của `wiki/nguon-nghien-cuu.md` |

Thiếu một nguồn: không hỏi chủ giữa lúc chạy theo lịch, không ước lượng. Ghi "chưa có dữ liệu" vào đúng ô, kèm cần file gì và ai cấp.

## Các bước

### Báo cáo ngày

1. Mục 1: phiếu `XONG` có `cap_nhat` trong ngày, tối đa 5 dòng. Nhiều hơn 5: giữ phiếu thuộc mục tiêu đang chạy, thêm dòng "và [số] việc khác".
2. Mục 2: mọi phiếu `KẸT`, mỗi phiếu một dòng: ai kẹt, vì sao, đã xử lý tới bước nào.
3. Mục 3: gọi `viec_cho_chu` và chép danh sách đánh số, ghi tổng số việc đang chờ; chủ nhắn số để duyệt. Có mục "Vừa ghi theo lời anh/chị" thì chép luôn để chủ sửa chỗ hiểu sai. Phiếu `CHỜ VẬN HÀNH` đã quá hạn thao tác cũng nêu ở mục này, ghi tên người thao tác.
4. Mục 4: 3 phiếu chưa `XONG` có hạn sớm nhất.
5. Gọi `so_loi(viec="xem")`. Có hai phiếu mắc cùng một lỗi thì viết luật chung bằng `so_loi(viec="ghi_luat")`, theo luồng A của skill `vong-doi-skill`; luật mới nằm trong danh sách chờ duyệt ở mục 3. Có `tri_nho_can_sua` thì giao vai giữ tệp sửa ngay, chỗ không rõ số nào đúng thì hỏi chủ một câu. Không có gì lặp thì bỏ qua, không ghi vào báo cáo.
6. Mục không có gì: ghi "Không có". Cả báo cáo tối đa 20 dòng. Dài hơn thì rút mục 1 và mục 4, không rút mục 2 và mục 3.

### Tổng kết tuần

1. Điền mục 1 đến 5 và mục 8, đúng tên mục và đúng cột của mẫu. Cột "Bằng chứng" ghi mã phiếu hoặc đường dẫn file.
2. Mục 2: cột "Số đo" chép từ file số liệu, cột "Nguồn số" ghi đường dẫn file. Chưa có file: ghi "chưa có dữ liệu".
3. Mục 3: với mỗi mã nỗi đau, đếm các dòng trong sổ trích dẫn của mã đó có ngày trong tuần.
4. Mục 4: loại việc có tổng `vong_cham` cao nhất hoặc có phiếu quá hạn lâu nhất, kèm mã việc.
5. Mục 5, bốn chỉ số, đếm trên các phiếu có `cap_nhat` trong tuần:

   | Chỉ số | Cách đếm |
   |---|---|
   | Số lần chủ phải nhắn ngoài cổng duyệt | Trong `nhat-ky/`: số lần chủ nhắn về một mục tiêu đang chạy mà không phải lời duyệt hay lời sửa trên một phiếu `CHỜ DUYỆT` |
   | Số việc lạc | Số thư mục trong `thanh-pham/` không có phiếu trùng mã |
   | Điểm chấm chéo trung bình | Trung bình `diem_cham_cheo` |
   | Số vòng chấm trung bình | Trung bình `vong_cham` |

6. Mục 6 và 7: dùng skill `quan-tri-doi`.
7. Mục 8: tối đa 2 gợi ý, viết sẵn theo mẫu 6 dòng.

### Cả hai loại

1. Mỗi con số đứng cạnh nguồn của nó: mã phiếu hoặc đường dẫn file.
2. Lượt xem, lượt thích, bình luận, tin nhắn gọi đúng tên. Chỉ viết chữ "doanh thu" khi có file `don-hang` ghi tiền đã về.
3. Ghi vào file trước, gửi chủ sau.

## Mẫu đầu ra

- Báo cáo ngày: `nhat-ky/<YYYY-MM-DD>.md`, theo khối dưới. Chủ hỏi giữa ngày: ghi thêm vào cuối file đó, tiêu đề "Tình hình lúc [HH:mm]".
- Tổng kết tuần: `nhat-ky/tuan-<YYYY>-W<số tuần>.md`, chép nguyên khối mẫu trong `forms/bao-cao-tuan.md`, đủ 8 mục.

```markdown
# Báo cáo ngày [YYYY-MM-DD]

## 1. Xong hôm nay
- [mã việc] [tên việc]: [kết quả một dòng, số nào cũng kèm nguồn]

## 2. Đang kẹt
- [mã việc]: [ai kẹt], vì [lý do], đã xử lý tới [bước nào]

## 3. Chờ anh/chị duyệt
[danh sách đánh số của `viec_cho_chu`; còn bao nhiêu việc nữa]

Vừa ghi theo lời anh/chị: [các điều mới ghi, hoặc bỏ dòng này]

## 4. Ngày mai
1. [mã việc] [tên việc], hạn [giờ]
2. [mã việc] [tên việc], hạn [giờ]
3. [mã việc] [tên việc], hạn [giờ]
```

## Danh sách kiểm

| Kiểm | Trục |
|---|---|
| Báo cáo ngày có đúng 4 mục, đúng tên mục của mẫu; mục trống ghi "Không có" | Đúng đề |
| Tổng kết tuần đủ 8 mục; mục 5 đủ 4 chỉ số | Đúng đề |
| Số phiếu `KẸT` bằng số đếm được trong `tasks/`; tổng số việc chờ duyệt bằng `tong` của `viec_cho_chu` | Đúng dữ kiện |
| Mỗi con số có mã phiếu hoặc đường dẫn file ngay cạnh | Đúng dữ kiện |
| Chữ "doanh thu" chỉ đứng cạnh một file `don-hang` trong `dau-vao/` | Đúng dữ kiện |
| Không có chữ "khoảng", "ước", "tầm" đứng trước một con số | Đúng dữ kiện |
| Báo cáo ngày tối đa 20 dòng | Dùng được ngay |
| File trong `nhat-ky/` có báo cáo trước lúc gửi chủ | Dùng được ngay |
| Báo cáo không mở việc mới, không đổi trạng thái phiếu nào | Đúng quyền hạn |

## Ví dụ đạt

Rang Sớm, báo cáo ngày 2026-11-30:

> **1. Xong hôm nay.** 261129-01 kịch bản "cà phê mất mùi": `leader` chấm 9 điểm, đạt ngay vòng chấm 1. 261129-05 báo cáo kênh: lượt xem TikTok chưa có dữ liệu, cần file `so-lieu` từ người vận hành.
>
> **2. Đang kẹt.** 261129-04: `content` kẹt, vì trang sản phẩm chưa có phí giao ngoài nội thành TP.HCM, đã hỏi anh/chị lúc 13:00.
>
> **3. Chờ anh/chị duyệt (1 việc).** 1. ⚠ Duyệt (ra ngoài hoặc động tới tiền): Gói đăng tuần này (RED-261129-03). Anh/chị nhắn “duyệt 1” là xong.
>
> **4. Ngày mai.** 1. 261130-01 hướng dẫn dựng, hạn 2026-12-01 06:00. 2. Không có. 3. Không có.

Đạt vì: đủ 4 mục, dòng nào cũng có mã phiếu, việc kẹt được nêu, số chưa có nguồn ghi "chưa có dữ liệu".

## Ví dụ không đạt

> Hôm nay rất tốt: xong khoảng 5 việc, video đạt tầm 10.000 lượt xem nên doanh thu ước 5 triệu. Không có gì vướng.

Không đạt vì: "khoảng", "tầm", "ước" là số không có nguồn; lượt xem bị tính thành doanh thu; phiếu 261129-04 đang `KẸT` bị giấu; không theo 4 mục; không có mã phiếu.

## Luật cứng

- Con số nào cũng kèm nguồn. Không có nguồn: ghi "chưa có dữ liệu", không ước lượng, không làm tròn.
- Không gọi lượt xem, lượt thích, bình luận, tin nhắn là doanh thu hay đơn hàng.
- Mọi phiếu `KẸT` đều có mặt trong báo cáo. Việc chờ duyệt đọc 5 dòng đầu và nói rõ còn bao nhiêu.
- Báo cáo không mở việc mới, không tự duyệt, không đổi trạng thái phiếu.

| Lý do nghe hợp lý | Thực tế |
|---|---|
| "Làm tròn lên cho báo cáo đẹp" | Chủ ra quyết định bằng số này. Số trong báo cáo khớp file nguồn từng chữ số. |
| "Ước lượng cho bảng khỏi trống" | Ô ghi "chưa có dữ liệu" kèm cần file gì mới là ô đủ. |
| "Việc kẹt sắp gỡ xong, khỏi báo" | Phiếu còn `KẸT` lúc viết báo cáo thì nằm ở mục 2. Chủ biết muộn thì hạn trượt. |
| "Video nhiều lượt xem tức là bán được" | Lượt xem không phải tiền. Doanh thu chỉ lấy từ file ghi tiền đã về. |

## Sau khi làm xong

Báo cáo ngày: không có việc thêm. Tổng kết tuần: chỉ gửi chủ sau khi skill `quan-tri-doi` đã điền mục 6 và 7.
