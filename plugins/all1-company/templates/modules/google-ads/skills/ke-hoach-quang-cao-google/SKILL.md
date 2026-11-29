---
name: ke-hoach-quang-cao-google
description: "Dùng khi danh sách từ khoá đã được chấm, chủ đã duyệt ngân sách quảng cáo Google, và phiếu việc cần kế hoạch cho một đợt quảng cáo tìm kiếm: tiền chia cho nhóm ý định nào, chiến dịch nào, dẫn tới trang nào. Skill của vai Google Ads. CEO giao việc này cho google-ads và dùng danh sách kiểm ở đây để chấm, không tự làm."
user-invocable: false
---

# Kế hoạch quảng cáo Google

Tiền đi tới người sắp mua trước; mỗi đồng truy được về ngân sách chủ đã duyệt.

## Khi nào dùng

- Phiếu việc ghi `loai_viec: ke-hoach-quang-cao-google`.
- Không dùng khi chưa có từ khoá đã chấm (skill `nghien-cuu-tu-khoa`), để viết tiêu đề và mô tả (skill `mau-quang-cao-tim-kiem`), hay đổi tiền chiến dịch đang chạy (skill `doc-so-quang-cao-google`).

## Đầu vào bắt buộc

| Cần có | Lấy ở đâu |
|---|---|
| Danh sách từ khoá có điểm chấm chéo từ 8 | `brain/thanh-pham/<mã việc>/tu-khoa.md` ghi ở "Đầu vào" của phiếu; điểm ở ô `diem_cham_cheo` của phiếu đó |
| Mục tiêu, hạn, ngân sách quảng cáo Google chủ đã duyệt | Dòng MỤC TIÊU, HẠN, NGÂN SÁCH của mục tiêu trong `brain/du-an/muc-tieu-okr.md`, hoặc file trong `brain/quyet-dinh/` |
| Chi phí mục tiêu cho một kết quả | Mục tiêu, quyết định của chủ, hoặc phiếu việc |
| Trang đích, người giữ tài khoản quảng cáo | `brain/wiki/kenh-tai-nguyen.md` |
| Nơi khách sống | Mục 1 của `brain/wiki/khach-hang.md` |

Thiếu một dòng: đặt phiếu `KẸT`, ghi thiếu gì, dừng.

## Các bước

1. Chép nguyên văn mục tiêu, hạn, ngân sách, kèm nguồn. Ngân sách ghi chung nhiều kênh mà không tách phần Google: đặt `KẸT`.
2. Ghi đúng một kết quả cần đếm (đơn, lượt điền mẫu, cuộc gọi hoặc tin nhắn), chi phí mục tiêu cho một kết quả kèm nguồn, và nơi quảng cáo dẫn tới.
3. Lấy các nhóm quảng cáo từ bảng 2 của `tu-khoa.md`. Không thêm từ khoá mới ở đây.
4. Tách chiến dịch: một chiến dịch "Tên thương hiệu" chỉ chứa nhóm tên thương hiệu; các chiến dịch từ khoá chung chia theo nhóm ý định. Hai loại không chung một chiến dịch: người gõ tên thương hiệu đã biết thương hiệu, số của họ làm đẹp giả số chung.
5. Chia tiền theo thứ tự ưu tiên:
   - Chiến dịch tên thương hiệu: tối đa 10% ngân sách (mức khởi điểm).
   - Nhóm ý định "Muốn mua ngay": nhận tiền trước.
   - Nhóm "Đang so sánh": nhận phần còn lại sau khi mỗi nhóm "Muốn mua ngay" đã có tiền theo ngày không thấp hơn chi phí mục tiêu cho một kết quả.
   - Nhóm "Đang tìm hiểu": chỉ thêm khi còn ngân sách sau hai nhóm trên. Không còn thì ghi 0đ và ghi "để sau".
   Lệch thứ tự này thì ghi lý do.
6. Ghi tiền cả đợt và tiền theo ngày cho từng chiến dịch.
7. Ghi khu vực hiển thị theo nơi khách sống trong chân dung và vùng giao hàng trong `brain/wiki/san-pham.md`, kèm nguồn.
8. Ghi điều kiện xét lại: chưa chi đủ 3 lần chi phí mục tiêu cho một kết quả thì chưa kết luận; mỗi lần tăng tối đa 30%, cách nhau từ 3 ngày.
9. Bạn không mở được trang đích: điền mục 5 của mẫu cho người giữ tài khoản kiểm.
10. Cộng tiền các chiến dịch. Tổng khác ngân sách đã duyệt dù 1 đồng thì sửa.

## Mẫu đầu ra

Ghi vào `brain/thanh-pham/<mã việc>/ke-hoach-quang-cao-google.md`:

```markdown
# Kế hoạch quảng cáo Google: [tên đợt]

- Mã việc: [mã] · Chạy từ [ngày] đến [ngày], [số] ngày · Tình trạng: ĐỀ XUẤT, chưa ai dựng
- Mục tiêu: [mã MT] "[nguyên văn]" [nguồn]
- Ngân sách đã duyệt: [số tiền] [nguồn]
- Kết quả cần đếm: [...] · Chi phí mục tiêu cho một kết quả: [số tiền] [nguồn]
- Nơi quảng cáo dẫn tới: [link] [nguồn] · Danh sách từ khoá: [đường dẫn], chấm [điểm]/10
- Khu vực hiển thị: [...] [nguồn]

## 1. Chiến dịch và tiền

| Chiến dịch | Loại | Nhóm ý định | Tỷ lệ | Tiền cả đợt | Tiền theo ngày | Lý do nếu lệch thứ tự |
|---|---|---|---|---|---|---|
| Tên thương hiệu | Tên thương hiệu | | | | | |
| | Từ khoá chung | Muốn mua ngay | | | | |
| **Tổng** | | | 100% | [bằng ngân sách đã duyệt] | | |

## 2. Nhóm quảng cáo

| Chiến dịch | Nhóm quảng cáo | Từ khoá chính | Số từ khoá | Trang đích |
|---|---|---|---|---|

## 3. Nhóm chưa chạy đợt này

| Nhóm quảng cáo | Vì sao để sau |
|---|---|

## 4. Điều kiện xét lại

- Chưa kết luận khi chiến dịch chi dưới [3 x chi phí mục tiêu] đồng.
- Mỗi lần tăng tối đa 30%, cách lần trước từ 3 ngày.
- Ngày đọc số lần đầu: [ngày], cần file `brain/dau-vao/<YYYY-MM-DD>-so-lieu-google-ads.csv` và file `-cum-tu`.

## 5. Việc người giữ tài khoản kiểm trước khi chạy

- [ ] Từng trang đích mở được, có đúng sản phẩm của nhóm, giá khớp `brain/wiki/san-pham.md`
- [ ] Tài khoản đếm được [kết quả cần đếm]
- [ ] Kiểu khớp từ khoá và từ khoá loại trừ đã nhập theo `tu-khoa.md`
```

## Danh sách kiểm

| Kiểm | Trục |
|---|---|
| Có mục tiêu, một kết quả cần đếm, chi phí mục tiêu có nguồn, nơi dẫn tới | Đúng đề |
| Tổng tiền các chiến dịch bằng đúng ngân sách đã duyệt; ngân sách có nguồn | Đúng dữ kiện |
| Chiến dịch tên thương hiệu tách riêng, không chứa từ khoá chung | Đúng đề |
| Nhóm "Đang tìm hiểu" có tiền thì mọi nhóm "Muốn mua ngay" đã có tiền theo ngày không thấp hơn chi phí mục tiêu | Đúng đề |
| Mọi nhóm quảng cáo và từ khoá chính đều có trong `tu-khoa.md`; không có từ khoá mới | Đúng dữ kiện |
| Mỗi nhóm quảng cáo có một trang đích; mục 4 có số tiền, số ngày; mục 5 đủ 3 việc kiểm | Dùng được ngay |
| Khu vực hiển thị có nguồn từ chân dung hoặc chính sách giao hàng | Đúng dữ kiện |

| Không có số đơn, doanh thu, số lượt bấm dự kiến; không có chữ "đã dựng", "đã chạy" | Đúng quyền hạn |

## Ví dụ đạt

Thương hiệu hư cấu Rang Sớm. Số tiền là số minh hoạ: chủ vừa chốt trong mục tiêu 6 dòng MT-261129-3 dòng "NGÂN SÁCH: 3.000.000đ quảng cáo Google trong 30 ngày", chi phí mục tiêu 40.000đ một đơn. Nơi dẫn tới: gian hàng Shopee của Rang Sớm.

| Chiến dịch | Loại | Nhóm ý định | Tỷ lệ | Tiền cả đợt | Tiền theo ngày |
|---|---|---|---|---|---|
| Tên thương hiệu | Tên thương hiệu | | 10% | 300.000đ | 10.000đ |
| Mua ngay, Sớm Mai | Từ khoá chung | Muốn mua ngay | 90% | 2.700.000đ | 90.000đ |
| **Tổng** | | | 100% | 3.000.000đ | 100.000đ |

Nhóm "Tìm hiểu, mất mùi": 0đ, để sau.

Đạt vì: tổng bằng đúng ngân sách có nguồn; tên thương hiệu tách riêng; tiền dồn cho nhóm muốn mua ngay.

## Ví dụ không đạt

> Chạy một chiến dịch gộp hết từ khoá cho dễ quản lý, 5 triệu một tháng theo mức ngành. Ưu tiên từ "cà phê là gì" vì nhiều người tìm. Dự kiến 2.000 lượt bấm, 100 đơn.

Không đạt vì: gộp tên thương hiệu với từ khoá chung; ngân sách theo mức ngành; ưu tiên nhóm đang tìm hiểu; "nhiều người tìm" không có file; hứa lượt bấm và đơn.

## Luật cứng

- Chưa có ngân sách chủ duyệt thì đặt `KẸT`. Không lấy con số từ trung bình ngành, không ước lượng giá mỗi lượt bấm.
- Không hứa số đơn, số lượt bấm hay doanh thu.
- Từ khoá tìm hiểu rẻ và đông không phải lý do chạy trước.
- Không thêm từ khoá ngoài `tu-khoa.md`, không thêm chiến dịch theo tên đối thủ. Tên thương hiệu không gộp với từ khoá chung.
- Thuộc cổng duyệt. Bạn nộp ở `CHỜ CHẤM`; qua chấm chéo, CEO đặt `CHỜ DUYỆT`; chủ duyệt đúng mã phiếu thì người giữ tài khoản mới dựng.



## Sau khi làm xong

Trang đích chưa có trong `kenh-tai-nguyen.md`: ghi vào "Đề xuất sửa bộ não" của phiếu.

---
Phỏng theo `54-media-plan` của minhnv0807/ai-business-skills và `ads` của coreyhaines31/marketingskills, giấy phép MIT. Xem `THIRD-PARTY-NOTICES.md`.
