---
name: ke-hoach-quang-cao-tiktok
description: "Dùng khi phiếu việc cần kế hoạch cho một đợt quảng cáo trả tiền chạy bằng tài khoản TikTok Ads, chủ đã duyệt ngân sách cho đợt đó, và kênh TikTok đã có số liệu video tự nhiên để chọn video đem chạy. Skill của vai TikTok Ads. CEO giao việc này cho tiktok-ads và dùng danh sách kiểm ở đây để chấm, không tự làm."
user-invocable: false
---

# Kế hoạch quảng cáo TikTok

Tiền chỉ đổ vào video đã có số thật, và mỗi đồng truy được về ngân sách chủ đã duyệt.

## Khi nào dùng

- Phiếu việc ghi `loai_viec: ke-hoach-quang-cao-tiktok`.
- Không dùng để xếp bộ mẫu video (skill `bo-mau-quang-cao-tiktok`), đổi tiền chiến dịch đang chạy (skill `de-xuat-ngan-sach-tiktok`), hay lên lịch video tự nhiên (skill `lich-noi-dung-tuan` của Social).

## Đầu vào bắt buộc

| Cần có | Lấy ở đâu |
|---|---|
| Mục tiêu, hạn, ngân sách quảng cáo TikTok chủ đã duyệt | Dòng MỤC TIÊU, HẠN, NGÂN SÁCH của mục tiêu trong `brain/du-an/muc-tieu-okr.md`, hoặc file trong `brain/quyet-dinh/` |
| Chi phí mục tiêu cho một kết quả | Mục tiêu, quyết định của chủ, hoặc phiếu việc |
| Số liệu video tự nhiên của kênh TikTok | File trong `brain/dau-vao/`, tên có `so-lieu-tiktok`, không có chữ `ads` |
| Nhạc, giọng đọc nào được dùng thương mại; người giữ tài khoản | Mục 3 và mục 1 của `brain/wiki/kenh-tai-nguyen.md` |
| Chân dung khách | Mục 1 của `brain/wiki/khach-hang.md` |

Thiếu một dòng: đặt phiếu `KẸT`, ghi thiếu gì, dừng.

## Các bước

1. Chép nguyên văn mục tiêu, hạn, ngân sách, kèm nguồn. Ngân sách ghi chung nhiều kênh mà không tách phần TikTok: đặt `KẸT`.
2. Chọn đúng một kết quả cần đếm: tin nhắn, đơn, hoặc lượt điền mẫu. Ghi chi phí mục tiêu cho một kết quả, kèm nguồn.
3. Chọn video nguồn từ file số liệu kênh. Quảng cáo TikTok là video dọc có tiếng, hiện lẫn giữa video thường, người xem vuốt qua trong vài giây đầu: xếp theo tỷ lệ xem hết trước, lượt xem sau; lấy 2 đến 4 video đứng đầu, ghi số kèm tên file. Thiếu cột tỷ lệ xem hết: ghi `chưa có dữ liệu` và xếp theo lượt xem.
4. Loại khỏi danh sách video nào:
   - dùng nhạc hoặc giọng đọc chưa ghi "được dùng thương mại" trong `kenh-tai-nguyen.md`;
   - có mặt, giọng hoặc lời của người thật mà `brain/` chưa ghi chủ cho phép.
   Còn dưới 2 video: ghi vào mục 4 cần `content` và `media` làm thêm gì.
5. Chia ngân sách thành 2 phần, ghi tiền cả đợt và tiền theo ngày:
   - **Thử video mới**.
   - **Video đã thắng**: chỉ gồm video được gán GIỮ trong một bản `doc-so-quang-cao-tiktok.md` đã chấm. Chưa có bản nào: 0đ.
   Mức khởi điểm: 40% thử, 60% thắng. Đợt đầu: 100% thử. Lệch thì ghi lý do.
6. Xếp cấu trúc: mỗi phần một chiến dịch; mỗi nhóm quảng cáo 3 đến 5 video. Đối tượng ghi theo tuổi và nơi sống của chân dung, kèm nguồn; không thêm sở thích tự nghĩ. Tiền theo ngày của một nhóm thấp hơn chi phí mục tiêu thì giảm số nhóm.
7. Ghi điều kiện xét lại: chưa chi đủ 3 lần chi phí mục tiêu cho một kết quả thì chưa kết luận; mỗi lần tăng tối đa 30%, cách nhau từ 3 ngày; video có tỷ lệ bấm giảm từ 20% so với tuần đầu thì thay.
8. Cộng lại 2 phần. Tổng khác ngân sách đã duyệt dù 1 đồng thì sửa.

## Mẫu đầu ra

Ghi vào `brain/thanh-pham/<mã việc>/ke-hoach-quang-cao-tiktok.md`:

```markdown
# Kế hoạch quảng cáo TikTok: [tên đợt]

- Mã việc: [mã] · Chạy từ [ngày] đến [ngày], [số] ngày
- Tình trạng: ĐỀ XUẤT. Chưa ai dựng, chưa chi đồng nào.
- Mục tiêu: [mã MT] "[nguyên văn]" [nguồn]
- Ngân sách đã duyệt: [số tiền] [nguồn]
- Kết quả cần đếm: [...] · Chi phí mục tiêu cho một kết quả: [số tiền] [nguồn]

## 1. Video nguồn

| Video | Lượt xem | Tỷ lệ xem hết | File nguồn | Nhạc, giọng đọc được dùng thương mại | Người thật | Chọn hay loại, vì sao |
|---|---|---|---|---|---|---|

## 2. Chia ngân sách

| Phần | Tỷ lệ | Tiền cả đợt | Tiền theo ngày | Lý do nếu lệch mức khởi điểm |
|---|---|---|---|---|
| Thử video mới | | | | |
| Video đã thắng | | | | |
| **Tổng** | 100% | [bằng ngân sách đã duyệt] | | |

## 3. Cấu trúc

| Chiến dịch | Nhóm quảng cáo | Đối tượng, kèm nguồn | Các video | Tiền theo ngày |
|---|---|---|---|---|

## 4. Video còn thiếu

[Cần `content`, `media` làm gì, hoặc "Không có".]

## 5. Điều kiện xét lại

- Chưa kết luận khi nhóm chi dưới [3 x chi phí mục tiêu] đồng.
- Mỗi lần tăng tối đa 30%, cách lần trước từ 3 ngày. Thay video khi tỷ lệ bấm giảm từ 20% so với tuần đầu.
- Ngày đọc số lần đầu: [ngày], cần file `brain/dau-vao/<YYYY-MM-DD>-so-lieu-tiktok-ads.csv`.

## 6. Việc người giữ tài khoản kiểm trước khi chạy

- [ ] Tài khoản đếm được [kết quả cần đếm]; mức chi tối thiểu theo ngày của nền tảng
- [ ] Nhạc của từng video được phép dùng cho quảng cáo trên nền tảng
```

## Danh sách kiểm

| Kiểm | Trục |
|---|---|
| Có một mục tiêu, một kết quả cần đếm, chi phí mục tiêu có nguồn | Đúng đề |
| Tổng 2 phần bằng đúng ngân sách đã duyệt; ngân sách có nguồn | Đúng dữ kiện |
| Mỗi video nguồn có lượt xem và tỷ lệ xem hết kèm tên file, hoặc ghi `chưa có dữ liệu` | Đúng dữ kiện |
| Phần "Video đã thắng" khác 0đ thì có đường dẫn bản đọc số gán GIỮ cho video đó | Đúng dữ kiện |
| Video được chọn không có nhạc, giọng đọc chưa ghi dùng thương mại được, không có người thật chưa được chủ cho phép | Đúng quyền hạn |
| Mỗi nhóm có 3 đến 5 video, hoặc mục 4 ghi rõ thiếu mấy video và vai nào làm; mỗi dòng cấu trúc đủ 5 cột | Dùng được ngay |
| Có điều kiện xét lại ghi bằng số tiền, số ngày và ngưỡng thay video | Đúng đề |
| Không có số đơn, doanh thu dự kiến; không có chữ "đã dựng", "đã chạy" | Đúng quyền hạn |

## Ví dụ đạt

Thương hiệu hư cấu Rang Sớm. Số dưới đây là số minh hoạ: chủ vừa chốt trong mục tiêu 6 dòng MT-261129-2 dòng "NGÂN SÁCH: 2.000.000đ quảng cáo TikTok trong 10 ngày", chi phí mục tiêu 20.000đ một tin nhắn.

| Video | Lượt xem | Tỷ lệ xem hết | File nguồn | Chọn hay loại |
|---|---|---|---|---|
| Không phải do bạn pha dở | 4.200 | chưa có dữ liệu | 2026-11-27-so-lieu-tiktok.csv | Chọn |
| Mua một ký dùng không kịp | 1.900 | chưa có dữ liệu | như trên | Loại: nhạc chưa ghi dùng thương mại được |

Thử video mới 100%, 2.000.000đ, 200.000đ một ngày. Video đã thắng 0đ. Mục 4: cần `content` thêm 2 kịch bản.

Đạt vì: số kèm file; ô thiếu ghi `chưa có dữ liệu`; video vướng nhạc bị loại; tổng bằng đúng ngân sách.

## Ví dụ không đạt

> Video pha phin đang lên xu hướng, chắc chắn ra đơn. Dồn hết 2 triệu vào video này, dự kiến 150 đơn. Tỷ lệ xem hết khoảng 30% như các kênh cà phê khác.

Không đạt vì: coi lượt xem là đơn hàng; hứa 150 đơn; tỷ lệ xem hết lấy từ kênh khác; một video cho cả đợt; không kiểm nhạc.

## Luật cứng

- Chưa có ngân sách chủ duyệt thì đặt `KẸT`. Không lấy con số từ trung bình ngành.
- Lượt xem cao là lý do đem video đi thử, không phải bằng chứng bán được. Không hứa số đơn hay doanh thu.
- Nhạc của video thường chưa chắc dùng được cho quảng cáo: chưa ghi trong `kenh-tai-nguyen.md` thì loại video.
- Không dồn cả đợt vào một video.
- Thuộc cổng duyệt. Bạn nộp ở `CHỜ CHẤM`; qua chấm chéo, CEO đặt `CHỜ DUYỆT`; chủ duyệt đúng mã phiếu thì người giữ tài khoản mới dựng.




## Sau khi làm xong

Nhạc, giọng đọc chưa có dòng trong `kenh-tai-nguyen.md`: ghi vào "Đề xuất sửa bộ não" của phiếu.

---
Phỏng theo `54-media-plan` của minhnv0807/ai-business-skills, giấy phép MIT. Xem `THIRD-PARTY-NOTICES.md`.
