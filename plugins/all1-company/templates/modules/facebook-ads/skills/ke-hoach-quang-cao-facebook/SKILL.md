---
name: ke-hoach-quang-cao-facebook
description: "Dùng khi phiếu việc cần kế hoạch cho một đợt quảng cáo trả tiền trên Facebook, gồm vị trí Instagram và Messenger chung tài khoản quảng cáo Meta, và chủ đã duyệt ngân sách cho đợt đó. Skill của vai Facebook Ads. CEO giao việc này cho facebook-ads và dùng danh sách kiểm ở đây để chấm, không tự làm."
user-invocable: false
---

# Kế hoạch quảng cáo Facebook

Mỗi đồng trong kế hoạch truy được về ngân sách chủ đã duyệt, và kế hoạch chỉ là đề xuất cho tới khi chủ duyệt.

## Khi nào dùng

- Phiếu việc ghi `loai_viec: ke-hoach-quang-cao-facebook`.
- Không dùng để viết phần chữ quảng cáo (skill `bo-mau-quang-cao-facebook`), đổi tiền chiến dịch đang chạy (skill `de-xuat-ngan-sach-facebook`), hay kế hoạch nội dung không trả tiền (skill `ke-hoach-chien-dich` của Leader).

## Đầu vào bắt buộc

| Cần có | Lấy ở đâu |
|---|---|
| Mục tiêu, hạn, ngân sách quảng cáo Facebook chủ đã duyệt | Dòng MỤC TIÊU, HẠN, NGÂN SÁCH của mục tiêu trong `brain/du-an/muc-tieu-okr.md`, hoặc file trong `brain/quyet-dinh/` |
| Chi phí mục tiêu cho một kết quả | Mục tiêu, quyết định của chủ, hoặc phiếu việc |
| Chân dung khách và nỗi đau | Mục 1 và 2 của `brain/wiki/khach-hang.md` |
| Sản phẩm đem quảng cáo | `brain/wiki/san-pham.md` |
| Người giữ tài khoản quảng cáo, nơi quảng cáo dẫn tới | `brain/wiki/kenh-tai-nguyen.md` |

Thiếu một dòng: đặt phiếu `KẸT`, ghi thiếu gì, dừng.

## Các bước

1. Chép nguyên văn mục tiêu, hạn, ngân sách, kèm nguồn. Ngân sách ghi chung nhiều kênh mà không tách phần Facebook: đặt `KẸT`.
2. Chọn đúng một kết quả cần đếm: tin nhắn, đơn, hoặc lượt điền mẫu. Chọn theo nơi khách chốt mua ghi trong mục tiêu hoặc `kenh-tai-nguyen.md`. Ghi chi phí mục tiêu cho một kết quả, kèm nguồn.
3. Chia ngân sách thành 3 phần, ghi tiền cả đợt và tiền theo ngày (tiền của phần chia cho số ngày chạy):
   - **Thử mẫu mới**.
   - **Mẫu đã thắng**: chỉ gồm mẫu được gán GIỮ trong một bản `doc-so-quang-cao-facebook.md` đã chấm. Chưa có bản nào: ghi 0đ.
   - **Nhắc lại người đã tương tác**: người từng nhắn tin, xem video, vào trang.
   Mức khởi điểm: 30%, 50%, 20%. Đợt đầu chưa có mẫu thắng: 80%, 0%, 20%. Lệch mức này thì ghi lý do trong một câu.
4. Xếp cấu trúc: mỗi phần một chiến dịch; phần thử có tối đa 3 nhóm quảng cáo. Tiền theo ngày của một nhóm thấp hơn chi phí mục tiêu cho một kết quả thì giảm số nhóm.
5. Ghi đối tượng từng nhóm bằng đúng chữ của mục 1 `khach-hang.md` (họ là ai, tuổi, nơi sống), kèm nguồn. Không thêm sở thích tự nghĩ. Người dùng Facebook không đi tìm sản phẩm; quảng cáo chen vào bảng tin, nên mỗi nhóm gắn một mã nỗi đau ở mục 2 để bộ mẫu gọi đúng nỗi đau đó.
6. Ghi vị trí hiển thị (Facebook, Instagram, Messenger) theo dòng "Họ lên mạng ở đâu" của chân dung. Trang chưa ghi thì ghi `chưa có dữ liệu`.
7. Ghi điều kiện xét lại: nhóm chưa chi đủ 3 lần chi phí mục tiêu cho một kết quả thì chưa kết luận; mỗi lần tăng tiền tối đa 30%, hai lần tăng cách nhau từ 3 ngày.
8. Điền mục 4 của mẫu: việc người giữ tài khoản kiểm trước khi chạy.
9. Cộng lại 3 phần. Tổng khác ngân sách đã duyệt dù 1 đồng thì sửa trước khi nộp.

## Mẫu đầu ra

Ghi vào `brain/thanh-pham/<mã việc>/ke-hoach-quang-cao-facebook.md`:

```markdown
# Kế hoạch quảng cáo Facebook: [tên đợt]

- Mã việc: [mã] · Mục tiêu: [mã MT] · Chạy từ [ngày] đến [ngày], [số] ngày
- Tình trạng: ĐỀ XUẤT. Chưa ai dựng, chưa chi đồng nào.
- Mục tiêu: "[nguyên văn]" [nguồn]
- Ngân sách đã duyệt: [số tiền] [nguồn]
- Kết quả cần đếm: [tin nhắn | đơn | lượt điền mẫu] · Chi phí mục tiêu cho một kết quả: [số tiền] [nguồn]
- Nơi quảng cáo dẫn tới: [link hoặc Messenger] [nguồn]

## 1. Chia ngân sách

| Phần | Tỷ lệ | Tiền cả đợt | Tiền theo ngày | Lý do nếu lệch mức khởi điểm |
|---|---|---|---|---|
| Thử mẫu mới | | | | |
| Mẫu đã thắng | | | | |
| Nhắc lại người đã tương tác | | | | |
| **Tổng** | 100% | [bằng ngân sách đã duyệt] | | |

## 2. Cấu trúc

| Chiến dịch | Nhóm quảng cáo | Đối tượng, kèm nguồn | Vị trí | Mã nỗi đau | Số mẫu cần | Tiền theo ngày |
|---|---|---|---|---|---|---|

## 3. Điều kiện xét lại

- Chưa kết luận khi nhóm chi dưới [3 x chi phí mục tiêu] đồng.
- Mỗi lần tăng tối đa 30%, cách lần trước từ 3 ngày.
- Ngày đọc số lần đầu: [ngày], cần file `brain/dau-vao/<YYYY-MM-DD>-so-lieu-facebook-ads.csv`.

## 4. Việc người giữ tài khoản kiểm trước khi chạy

- [ ] Tài khoản đếm được [kết quả cần đếm]
- [ ] Nơi dẫn tới mở được
- [ ] Mức chi tối thiểu theo ngày của nền tảng không cao hơn tiền của nhóm nhỏ nhất

## 5. Chưa có dữ liệu

[Thiếu gì, ai cấp được, hoặc "Không có".]
```

## Danh sách kiểm

| Kiểm | Trục |
|---|---|
| Có một mục tiêu, một kết quả cần đếm, chi phí mục tiêu có nguồn | Đúng đề |
| Tổng 3 phần bằng đúng ngân sách đã duyệt; ngân sách có nguồn là mục tiêu hoặc file quyết định | Đúng dữ kiện |
| Phần "Mẫu đã thắng" khác 0đ thì có đường dẫn bản đọc số gán GIỮ cho mẫu đó | Đúng dữ kiện |
| Đối tượng từng nhóm trích từ mục 1 `khach-hang.md`, có nguồn | Đúng dữ kiện |
| Mỗi nhóm có một mã nỗi đau; không nhóm nào có tiền theo ngày thấp hơn chi phí mục tiêu | Dùng được ngay |
| Mỗi dòng cấu trúc đủ 7 cột | Dùng được ngay |
| Có điều kiện xét lại ghi bằng số tiền và số ngày | Đúng đề |
| Không có số đơn, doanh thu dự kiến; không có chữ "đã dựng", "đã chạy" | Đúng quyền hạn |

## Ví dụ đạt

Thương hiệu hư cấu Rang Sớm. Số tiền dưới đây là số minh hoạ: chủ vừa chốt trong mục tiêu 6 dòng MT-261129-1 dòng "NGÂN SÁCH: 3.000.000đ quảng cáo Facebook trong 15 ngày" và dòng "RÀNG BUỘC: mỗi tin nhắn không quá 25.000đ".

| Phần | Tỷ lệ | Tiền cả đợt | Tiền theo ngày | Lý do |
|---|---|---|---|---|
| Thử mẫu mới | 80% | 2.400.000đ | 160.000đ | Đợt đầu |
| Mẫu đã thắng | 0% | 0đ | 0đ | Chưa có mẫu được gán GIỮ |
| Nhắc lại người đã tương tác | 20% | 600.000đ | 40.000đ | |
| **Tổng** | 100% | 3.000.000đ | 200.000đ | |

Phần thử: 2 nhóm, mỗi nhóm 80.000đ một ngày, đối tượng "dân văn phòng 25 đến 38 tuổi ở TP.HCM" [nguồn: khach-hang.md mục 1].

Đạt vì: tổng bằng đúng ngân sách có nguồn; mẫu thắng ghi 0đ vì chưa có số; đối tượng trích chân dung; không hứa số tin nhắn.

## Ví dụ không đạt

> Ngân sách khoảng 5 triệu theo mức các quán cà phê hay chi. Chia đều 5 nhóm sở thích: cà phê, du lịch, văn phòng, ăn uống, mua sắm. Dự kiến về 200 đơn. Đã dựng xong chiến dịch, mai chạy.

Không đạt vì: ngân sách lấy từ mức ngành; sở thích tự nghĩ; hứa 200 đơn; thiếu kết quả cần đếm và chi phí mục tiêu; ghi "đã dựng" khi chưa qua chủ.

## Luật cứng

- Chưa có ngân sách chủ duyệt thì đặt `KẸT`. Không lấy con số từ trung bình ngành, không điền tạm một mức cho kế hoạch đủ dòng.
- Đối tượng chỉ lấy từ chân dung. Sở thích bạn nghĩ thêm là suy đoán: ghi đề xuất cho Nghiên cứu vào phiếu.
- Không hứa số đơn, số tin nhắn hay doanh thu. Kế hoạch chỉ ghi chi phí mục tiêu.
- Thuộc cổng duyệt. Bạn nộp ở `CHỜ CHẤM`; qua chấm chéo, CEO đặt `CHỜ DUYỆT`; chủ duyệt đúng mã phiếu thì người giữ tài khoản mới dựng.

## Sau khi làm xong

Chân dung thiếu tuổi, nơi sống hoặc nơi khách lên mạng: ghi vào "Đề xuất sửa bộ não" của phiếu.

---
Phỏng theo `54-media-plan` của minhnv0807/ai-business-skills, giấy phép MIT. Xem `THIRD-PARTY-NOTICES.md`.
