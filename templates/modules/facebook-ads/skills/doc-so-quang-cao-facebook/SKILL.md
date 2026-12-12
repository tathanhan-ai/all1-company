---
name: doc-so-quang-cao-facebook
description: "Dùng khi người giữ tài khoản đã xuất file số liệu quảng cáo Facebook vào dau-vao/ và phiếu việc cần biết chiến dịch nào giữ nguyên, chiến dịch nào chỉnh, thử thêm hoặc phải soát lại cách đo. Skill của vai Facebook Ads. CEO giao việc này cho facebook-ads và dùng danh sách kiểm ở đây để chấm, không tự làm."
user-invocable: false
---

# Đọc số quảng cáo Facebook

Soát cách đo trước khi tin con số: số đo sai thì mọi kết luận phía sau đều sai.

## Khi nào dùng

- Phiếu việc ghi `loai_viec: doc-so-quang-cao-facebook`.
- Không dùng để đề xuất số tiền mới (skill `de-xuat-ngan-sach-facebook`), đọc số bài đăng không trả tiền (skill `doc-pheu-kpi` của Leader), hay đối soát doanh thu (vai `so-lieu`).

## Đầu vào bắt buộc

| Cần có | Lấy ở đâu |
|---|---|
| File xuất số theo chiến dịch và mẫu quảng cáo | `dau-vao/`, tên có `so-lieu-facebook-ads`; không thấy thì tìm tên có `quang-cao-facebook` |
| Kết quả cần đếm, chi phí mục tiêu cho một kết quả | `ke-hoach-quang-cao-facebook.md` đã duyệt, ghi ở "Đầu vào" của phiếu |
| Bản đọc số kỳ trước, nếu có | File `doc-so-quang-cao-facebook.md` gần nhất trong `thanh-pham/` |

**Có kết nối quảng cáo (đường chính):** thay file bằng công cụ. Gọi `qc_tai_khoan` (vai `facebook-ads`) để lấy tài khoản, loại kết quả, giá mục tiêu; `qc_doi_tuong` để lấy chiến dịch, nhóm; `qc_so_lieu` cho khoảng ngày cần đọc (tối đa 31 ngày) để lấy chi tiêu, lượt hiển thị, lượt bấm, kết quả theo ngày. Ở mọi chỗ dưới đây ghi "file nguồn" thì hiểu là "công cụ `qc_so_lieu`, tài khoản, khoảng ngày". Chưa có kết nối nào thì dùng đường file ở bảng trên.

Thiếu số (không có kết nối và không có file xuất) hoặc kế hoạch: đặt phiếu `KẸT`, ghi cần file của khoảng ngày nào, ai xuất, dừng.

## Các bước

1. Ghi nguồn (tên file, hoặc `qc_so_lieu` kèm tài khoản), khoảng ngày, cột có, cột thiếu. Cột cần: chi tiêu, lượt hiển thị, lượt bấm, kết quả. Cột thêm nếu có: tần suất, số người tiếp cận.
2. Chỉ tính tỷ số từ hai cột có trong file, ghi công thức: tỷ lệ bấm bằng lượt bấm chia lượt hiển thị; chi phí mỗi kết quả bằng chi tiêu chia kết quả. Kết luận cần cột thiếu thì ghi `chưa có dữ liệu`.
3. Soát 4 tầng theo thứ tự. Tầng trước có vấn đề thì ghi vấn đề và không soát tầng sau cho chiến dịch đó:
   - **Đo lường**: cột kết quả có không; loại kết quả trong file có đúng loại ghi trong kế hoạch không; có chiến dịch nào chi tiền mà kết quả bằng 0 hoặc trống suốt kỳ không.
   - **Phân phối**: tiền thực chi so với tiền kế hoạch của cùng số ngày; chi dưới 80% là phân phối bị nghẽn. Tần suất, nếu có.
   - **Mẫu quảng cáo**: so tỷ lệ bấm giữa các mẫu trong cùng một nhóm. Tần suất tăng và tỷ lệ bấm giảm so với file tuần trước: mẫu đã mỏi. Đã nối tài khoản thì lấy danh sách mẫu mỏi từ `qc_hoc` (`dang_moi`).
   - **Sau cú bấm**: nhiều lượt bấm mà ít kết quả thì vấn đề ở trang đích hoặc khâu trả lời tin nhắn. Bạn không xem được hai nơi đó: ghi việc cần người vận hành kiểm.
4. Gán mỗi chiến dịch đúng một kết luận:

   | Kết luận | Khi |
   |---|---|
   | SOÁT SỐ | Nghi đo lường sai, hoặc không đo được kết quả. Luôn ưu tiên kết luận này |
   | GIỮ | Chi phí mỗi kết quả không vượt mục tiêu. Hoặc chưa chi đủ 3 lần chi phí mục tiêu: ghi "chưa đủ chi để kết luận" |
   | CHỈNH | Đã chi đủ, chi phí mỗi kết quả vượt mục tiêu. Nêu đúng một thứ cần đổi và ngày xem lại sau 3 đến 7 ngày |
   | THỬ | Đạt mục tiêu nhưng mẫu đã mỏi, hoặc đã CHỈNH một lần mà không đổi chiều. Nêu một mẫu hoặc một đối tượng mới chạy song song, và số sẽ xem |

5. Căn cứ viết bằng số: số nào, bao nhiêu, so với gì, từ file nào.
6. Xu hướng: chỉ viết "tăng" hoặc "giảm" khi 3 file tuần liền cùng chiều. Ít hơn thì ghi "chưa đủ 3 tuần".
7. Ghi mục thiếu số: thiếu cột gì, ai xuất được.
8. Chiến dịch nào cần đổi tiền, dừng hoặc bật: ghi "có" ở cột "Cần đề xuất ngân sách". Không ghi số tiền mới ở đây.

## Mẫu đầu ra

Ghi vào `thanh-pham/<mã việc>/doc-so-quang-cao-facebook.md`:

```markdown
# Đọc số quảng cáo Facebook: từ [ngày] đến [ngày]

- Mã việc: [mã] · Kế hoạch: [đường dẫn] · Kỳ trước: [đường dẫn, hoặc "kỳ đầu"]
- File nguồn: [tên file trong dau-vao/] · Cột có: [...] · Cột thiếu: [...]
- Kết quả cần đếm: [...] · Chi phí mục tiêu: [số tiền] · Ngưỡng đủ chi: [3 x chi phí mục tiêu]

## 1. Soát 4 tầng

| Chiến dịch | Đo lường | Phân phối | Mẫu quảng cáo | Sau cú bấm |
|---|---|---|---|---|
| | [ổn, hoặc vấn đề kèm số] | | | |

## 2. Kết luận từng chiến dịch

| Chiến dịch | Chi tiêu | Kết quả | Chi phí mỗi kết quả | Kết luận | Căn cứ là số | Đổi đúng một thứ gì | Ngày xem lại | Cần đề xuất ngân sách |
|---|---|---|---|---|---|---|---|---|

## 3. Từng mẫu quảng cáo

| Mẫu | Chiến dịch, nhóm | Lượt hiển thị | Tỷ lệ bấm | Kết quả | Ghi chú: mỏi chưa |
|---|---|---|---|---|---|

## 4. Xu hướng

[Số nào, 3 tuần là bao nhiêu, từ 3 file nào. Hoặc "chưa đủ 3 tuần".]

## 5. Thiếu số và việc cần người vận hành kiểm

| Thiếu gì hoặc cần kiểm gì | Ai làm được |
|---|---|
```

## Danh sách kiểm

| Kiểm | Trục |
|---|---|
| Đầu file có tên file nguồn, khoảng ngày, cột có và cột thiếu | Đúng dữ kiện |
| Mở file nguồn thấy đúng 3 con số bất kỳ lấy từ bảng 2 | Đúng dữ kiện |
| Ô thiếu dữ liệu ghi `chưa có dữ liệu`, không ghi là kém, không ghi số 0 | Đúng dữ kiện |
| Chiến dịch chi dưới 3 lần chi phí mục tiêu không bị gán CHỈNH hay gọi là kém | Đúng dữ kiện |
| Mỗi chiến dịch có đúng một kết luận trong 4 loại, kèm con số làm căn cứ | Đúng đề |
| Chiến dịch không có số kết quả đều mang kết luận SOÁT SỐ | Đúng đề |
| Mỗi dòng CHỈNH đổi đúng một thứ và có ngày xem lại cách 3 đến 7 ngày | Dùng được ngay |
| Không có số tiền đề xuất mới; không có chữ "đã tắt", "đã tăng" | Đúng quyền hạn |

## Ví dụ đạt

Thương hiệu hư cấu Rang Sớm. Mọi con số là số minh hoạ; chi phí mục tiêu 25.000đ một tin nhắn lấy từ kế hoạch đã duyệt, ngưỡng đủ chi 75.000đ.

| Chiến dịch | Chi tiêu | Kết quả | Chi phí mỗi kết quả | Kết luận | Căn cứ là số |
|---|---|---|---|---|---|
| Thử mẫu, nhóm 1 | 560.000đ | 28 tin nhắn | 20.000đ | GIỮ | 20.000đ, mục tiêu 25.000đ [2026-12-07-so-lieu-facebook-ads.csv] |
| Thử mẫu, nhóm 2 | 60.000đ | 1 tin nhắn | 60.000đ | GIỮ | Chưa đủ chi để kết luận: 60.000đ, ngưỡng 75.000đ |
| Nhắc lại | 280.000đ | chưa có dữ liệu | chưa có dữ liệu | SOÁT SỐ | Chi 280.000đ, cột kết quả trống cả 7 ngày |

Đạt vì: số có file nguồn; nhóm chi ít không bị gọi là kém; không đo được kết quả thì SOÁT SỐ.

## Ví dụ không đạt

> Nhóm 2 mới ra 1 tin nhắn, quá kém, tắt đi. Chiến dịch nhắc lại có 900 lượt bấm nên đang rất hiệu quả, tuần này tăng tiền gấp đôi. Xu hướng chung đang lên.

Không đạt vì: nhóm 2 chưa chi đủ 3 lần chi phí mục tiêu mà đã kết luận; coi lượt bấm là kết quả; ra lệnh tắt và tăng tiền; "xu hướng" từ một tuần; không có file nguồn.

## Luật cứng

- Lượt bấm, lượt thích, bình luận không phải kết quả. Chiến dịch không đo được kết quả thì kết luận SOÁT SỐ.
- 3 tuần liền cùng chiều mới gọi là xu hướng.
- Không có file thì ghi `chưa có dữ liệu`. Không ước lượng, không lấy số trung bình ngành làm mốc so.
- File còn tên, số điện thoại của khách: không chép sang, ghi vào phiếu để CEO báo chủ.
- Bản đọc số không đổi tiền. Tắt, bật, tăng, giảm đều đi qua `de-xuat-ngan-sach-facebook` (công cụ `qc_de_nghi`).

| Lý do nghe hợp lý | Thực tế |
|---|---|
| "Chiến dịch này đang đốt tiền, ghi luôn là tắt" | Tắt là đổi tiền. Ghi "có" ở cột "Cần đề xuất ngân sách", ghi rõ gấp. |
| "Cột kết quả trống thì coi như 0" | Trống là không đo được. Ghi `chưa có dữ liệu`, kết luận SOÁT SỐ. |

## Sau khi làm xong

Không có việc thêm.

---
Phỏng theo `21-audit-ads-performance` của minhnv0807/ai-business-skills, giấy phép MIT. Xem `THIRD-PARTY-NOTICES.md`.
