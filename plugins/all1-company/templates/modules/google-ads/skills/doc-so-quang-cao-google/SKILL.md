---
name: doc-so-quang-cao-google
description: "Dùng khi đã có file xuất số liệu Google Ads trong brain/dau-vao/ và phiếu việc cần biết chiến dịch tìm kiếm nào giữ, chỉnh, thử hay phải soát cách đo; hoặc khi cần đề xuất đổi ngân sách Google. Skill của vai Google Ads. CEO giao việc này cho google-ads và dùng danh sách kiểm ở đây để chấm, không tự làm."
user-invocable: false
---

# Đọc số quảng cáo Google

Số của người gõ tên thương hiệu và số của người chưa biết thương hiệu không bao giờ cộng chung.

## Khi nào dùng

- Phiếu việc ghi `loai_viec: doc-so-quang-cao-google`. Khối đổi tiền của Google nằm trong skill này.
- Không dùng để lập ngân sách đợt mới (skill `ke-hoach-quang-cao-google`), hay đối soát doanh thu (vai `so-lieu`).

## Đầu vào bắt buộc

| Cần có | Lấy ở đâu |
|---|---|
| File xuất số theo chiến dịch | `brain/dau-vao/`, tên có `so-lieu-google-ads`; không thấy thì tìm `quang-cao-google` |
| Kết quả cần đếm, chi phí mục tiêu, tiền theo ngày, chiến dịch tên thương hiệu | `ke-hoach-quang-cao-google.md` đã duyệt, ghi ở "Đầu vào" của phiếu |
| Ngân sách quảng cáo Google chủ đã duyệt | `brain/du-an/muc-tieu-okr.md` hoặc `brain/quyet-dinh/` |
| Báo cáo cụm từ tìm kiếm, nếu có | `brain/dau-vao/`, tên kết thúc bằng `-cum-tu` |

Thiếu file xuất số hoặc kế hoạch: đặt phiếu `KẸT`, ghi cần file của khoảng ngày nào, ai xuất, dừng. Chưa có báo cáo cụm từ tìm kiếm: vẫn làm, mục 3 ghi `chưa có dữ liệu`.

## Các bước

1. Ghi tên file, khoảng ngày, cột có, cột thiếu. Cột cần: chi tiêu, lượt hiển thị, lượt bấm, kết quả. Chỉ tính tỷ số từ hai cột có trong file. Kết luận cần cột thiếu thì ghi `chưa có dữ liệu`.
2. Tách chiến dịch thành hai bảng: tên thương hiệu và từ khoá chung. Nhận xét về hiệu quả dựa trên bảng từ khoá chung. Không tính chi phí mỗi kết quả gộp hai bảng.
3. Soát từng chiến dịch theo thứ tự: cách đo (có cột kết quả không, đúng loại trong kế hoạch không), phân phối (tiền thực chi so với kế hoạch), tỷ lệ bấm, sau cú bấm (nhiều lượt bấm mà ít kết quả: ghi việc cần người giữ tài khoản kiểm trang đích).
4. Gán mỗi chiến dịch đúng một kết luận:

   | Kết luận | Khi |
   |---|---|
   | SOÁT SỐ | Nghi đo lường sai, hoặc không đo được kết quả |
   | GIỮ | Chi phí mỗi kết quả không vượt mục tiêu. Hoặc chưa chi đủ 3 lần chi phí mục tiêu: ghi "chưa đủ chi để kết luận" |
   | CHỈNH | Đã chi đủ, chi phí mỗi kết quả vượt mục tiêu. Nêu đúng một thứ cần đổi và ngày xem lại sau 3 đến 7 ngày |
   | THỬ | Đạt mục tiêu và kế hoạch còn nhóm chưa chạy, hoặc đã CHỈNH một lần mà không đổi chiều. Nêu thứ sẽ thử, số sẽ xem |

5. Có báo cáo cụm từ tìm kiếm: liệt kê cụm từ có chi tiêu mà kết quả bằng 0, số tiền lớn trước, mỗi cụm đề xuất một từ loại trừ. Cụm đã chi dưới chi phí mục tiêu cho một kết quả thì chưa đề xuất loại.
6. Mỗi đề xuất đổi tiền là một khối 6 dòng, một khối một thay đổi. Chênh mỗi tháng bằng (đề xuất theo ngày trừ đang chi theo ngày) nhân 30. Mỗi lần tăng tối đa 30%. Không viết khối tăng tiền cho chiến dịch SOÁT SỐ, chưa đủ chi, hay tên thương hiệu.
7. Cộng tiền sau mọi khối, so với ngân sách đã duyệt.
8. Chỉ viết "tăng", "giảm" khi 3 file tuần liền cùng chiều.

## Mẫu đầu ra

Ghi vào `brain/thanh-pham/<mã việc>/doc-so-quang-cao-google.md`:

```markdown
# Đọc số quảng cáo Google: từ [ngày] đến [ngày]

- Mã việc: [mã] · Kế hoạch: [đường dẫn] · Khối đổi tiền: ĐỀ XUẤT, chưa ai làm
- File nguồn: [tên file] · Cột có: [...] · Cột thiếu: [...] · Báo cáo cụm từ tìm kiếm: [tên file, hoặc "chưa có dữ liệu"]
- Kết quả cần đếm: [...] · Chi phí mục tiêu: [số tiền] · Ngưỡng đủ chi: [3 x chi phí mục tiêu]

## 1. Chiến dịch từ khoá chung

| Chiến dịch | Chi tiêu | Tỷ lệ bấm | Kết quả | Chi phí mỗi kết quả | Kết luận | Căn cứ là số | Đổi đúng một thứ gì, ngày xem lại |
|---|---|---|---|---|---|---|---|

## 2. Chiến dịch tên thương hiệu

[Bảng cùng các cột như bảng 1.]

## 3. Cụm từ tìm kiếm tốn tiền mà không ra kết quả

| Cụm từ | Chiến dịch | Đã chi | Kết quả | Từ loại trừ đề xuất |
|---|---|---|---|---|



## 4. Khối đổi tiền [số]

1. Thay đổi gì: [tăng | giảm | dừng | bật lại] [tên chiến dịch]
2. Đang là: [số tiền một ngày]
3. Đề xuất: [số tiền một ngày] ([phần trăm])
4. Chênh mỗi tháng: [cộng hoặc trừ số tiền]
5. Theo dõi trong 7 ngày: [một số, ngưỡng bằng số]
6. Cách quay lại: [mức cũ, điều kiện quay lại]

- Căn cứ: [con số, bảng, dòng] · Chủ duyệt: [để trống cho CEO ghi]

## 5. Tổng sau đề xuất

Ngân sách đã duyệt: [số tiền] [nguồn] · Sẽ chi nếu duyệt mọi khối: [số tiền] · Vượt: [số tiền, hoặc "không vượt"]

## 6. Thiếu số, việc cần người giữ tài khoản kiểm

[Hoặc "Không có".]
```

## Danh sách kiểm

| Kiểm | Trục |
|---|---|
| Mỗi con số có tên file và khoảng ngày; ô thiếu ghi `chưa có dữ liệu` | Đúng dữ kiện |
| Số của chiến dịch tên thương hiệu và từ khoá chung nằm ở hai bảng riêng; không có chi phí mỗi kết quả gộp | Đúng đề |
| Mỗi chiến dịch có đúng một kết luận trong 4 loại, kèm con số làm căn cứ | Đúng đề |
| Chiến dịch chi dưới 3 lần chi phí mục tiêu không bị gọi là kém | Đúng dữ kiện |
| Mỗi từ loại trừ có cụm từ gốc và số tiền từ báo cáo | Đúng dữ kiện |
| Mỗi khối đổi tiền đủ 6 dòng, có số tiền tuyệt đối, có căn cứ | Dùng được ngay |
| Không khối nào tăng quá 30%; mục 5 có ngân sách đã duyệt kèm nguồn | Đúng quyền hạn |
| Mọi khối là đề xuất; không có chữ "đã tắt", "đã tăng", "đã loại trừ" | Đúng quyền hạn |

## Ví dụ đạt

Thương hiệu hư cấu Rang Sớm. Mọi con số là số minh hoạ; chi phí mục tiêu 40.000đ một đơn lấy từ kế hoạch đã duyệt, ngưỡng đủ chi 120.000đ.

| Bảng | Chiến dịch | Chi tiêu | Kết quả | Chi phí mỗi kết quả | Kết luận |
|---|---|---|---|---|---|
| 1 | Mua ngay, Sớm Mai | 630.000đ | 18 đơn | 35.000đ | GIỮ |
| 2 | Tên thương hiệu | 70.000đ | 7 đơn | 10.000đ | GIỮ: chưa đủ chi để kết luận |

Bảng 3: cụm "cà phê rang mới sỉ", đã chi 84.000đ, 0 đơn, đề xuất loại trừ "sỉ" [2026-12-07-so-lieu-google-ads-cum-tu.csv].

Đạt vì: hai bảng riêng; 10.000đ của tên thương hiệu không được báo là thành tích; từ loại trừ có cụm gốc, số tiền.

## Ví dụ không đạt

> Tổng 25 đơn, chi phí trung bình 28.000đ một đơn, vượt xa mục tiêu. Tên thương hiệu chỉ 10.000đ một đơn nên đã chuyển hết tiền sang đó. Loại trừ thêm "miễn phí", "tuyển dụng" cho chắc.

Không đạt vì: gộp tên thương hiệu vào số chung; lấy chi phí thấp của tên thương hiệu làm căn cứ; ghi "đã chuyển", không có khối 6 dòng; từ loại trừ không từ báo cáo; không có file nguồn.

## Luật cứng

- Chi phí thấp của chiến dịch tên thương hiệu không được báo là thành tích, không là căn cứ để dồn tiền: người gõ tên thương hiệu đã biết thương hiệu.
- Lượt bấm không phải kết quả. Chiến dịch không đo được kết quả thì kết luận SOÁT SỐ.
- Từ loại trừ chỉ đề xuất từ báo cáo cụm từ tìm kiếm, kể cả khi cụm từ nghe đã thấy không liên quan.
- Khối đổi tiền thuộc cổng duyệt: bạn nộp ở `CHỜ CHẤM`, CEO đặt `CHỜ DUYỆT`, chủ duyệt từng khối; khối chưa duyệt thì không ai làm. Mỗi lần tăng tối đa 30%.



## Sau khi làm xong

Không có việc thêm.

---
Phỏng theo `21-audit-ads-performance` của minhnv0807/ai-business-skills, giấy phép MIT. Xem `THIRD-PARTY-NOTICES.md`.
