---
name: theo-doi-ket-qua-seeding
description: "Dùng khi một đợt seeding đã chạy xong, người vận hành đã để file số liệu seeding vào brain/dau-vao/, và phiếu việc cần biết từng người tham gia đáng mời lại, thử góc khác hay dừng. Skill của vai Seeding & Cộng đồng. CEO giao việc này cho seeding và dùng danh sách kiểm ở đây để chấm, không tự làm."
user-invocable: false
---

# Theo dõi kết quả seeding

Chỉ kết luận trên số có file nguồn. Người giấu quan hệ thì dừng, bất kể số đẹp.

## Khi nào dùng

- Phiếu việc ghi `loai_viec: theo-doi-ket-qua-seeding`.
- Không dùng cho số liệu kênh của thương hiệu (skill `bao-cao-kenh` của Social), hay để chọn người mới (skill `tuyen-koc-cong-tac-vien`).

## Đầu vào bắt buộc

| Cần có | Lấy ở đâu |
|---|---|
| Kế hoạch seeding đã duyệt: lịch, người tham gia, cách đo | Đường dẫn ghi ở phiếu |
| Số liệu từng bài: link, lượt tương tác, số đơn ghi nguồn, chi phí | `brain/dau-vao/<YYYY-MM-DD>-so-lieu-seeding.md` |
| Ngưỡng chi phí mỗi đơn chủ chấp nhận | Phiếu việc hoặc file chiến dịch. Không có thì ghi `chưa có dữ liệu` |

Thiếu một trong hai dòng đầu: đặt phiếu `KẸT`, ghi cần file số liệu seeding của đợt nào, từ ngày nào tới ngày nào, dừng. Không ước lượng thay.

## Các bước

1. Đối chiếu lịch trong kế hoạch với file số liệu. Lập bảng mỗi bài một dòng. Bài có trong lịch mà không có trong file: vẫn ghi một dòng, các ô số ghi `chưa có dữ liệu`.
2. Mỗi ô số ghi tên file nguồn. Số do người sáng tạo tự gửi, chưa có ảnh chụp hay báo cáo của nền tảng đi kèm: ghi chữ "tự công bố" cạnh số.
3. Điền cột "Đã gắn nhãn": có, không, hoặc `chưa có dữ liệu`. Chỉ áp cho bài của người được trả tiền hoặc tặng quà; bài của nhóm khác ghi "không cần". Thêm cột "Có câu công khai quan hệ".
4. Tính chi phí mỗi đơn của từng người: tổng chi phí chia tổng số đơn ghi nguồn. Thiếu một trong hai số, hoặc số đơn bằng 0: ghi `chưa có dữ liệu` hoặc "0 đơn", không tính.
5. Không cộng lượt xem, lượt thích vào đơn. Không nhân lượt tương tác với giá để ra doanh thu.
6. Kết luận từng người theo bảng dưới, lấy dòng khớp đầu tiên từ trên xuống:

   | Điều kiện | Kết luận |
   |---|---|
   | Có bài chưa gắn nhãn, hoặc thiếu câu công khai quan hệ | dừng |
   | Thiếu số đơn hoặc thiếu chi phí | chưa có dữ liệu, ghi thiếu số nào |
   | Chi phí mỗi đơn không vượt ngưỡng của chủ | mời lại |
   | Vượt ngưỡng, hoặc 0 đơn, nhưng có bình luận hay tin nhắn hỏi mua ghi nguồn | thử góc khác |
   | 0 đơn, không có bình luận hay tin nhắn hỏi mua | dừng |

   Chưa có ngưỡng của chủ: người có đơn nhận kết luận "chưa có dữ liệu, thiếu ngưỡng của chủ". Xếp họ theo chi phí mỗi đơn từ thấp tới cao và ghi một câu hỏi cho chủ về ngưỡng.
7. Mỗi kết luận ghi con số làm căn cứ và tên file chứa số đó.
8. Bài bị xoá hoặc bị nhắc vì sai nội quy: ghi vào mục riêng kèm dòng nội quy liên quan.
9. Ghi file theo mẫu, tự chấm, đặt `CHỜ CHẤM`.

## Mẫu đầu ra

Ghi vào `brain/thanh-pham/<mã việc>/ket-qua-seeding.md`:

```markdown
# Kết quả seeding: [đợt], [từ ngày] đến [ngày]

- Mã việc: [mã] · Kế hoạch: [đường dẫn] · File số liệu: [tên file]
- Ngưỡng chi phí mỗi đơn của chủ: [số, nguồn | chưa có dữ liệu]

## 1. Từng bài

| Số | Link | Người đăng | Nhóm | Có câu công khai quan hệ | Đã gắn nhãn | Lượt tương tác | Số đơn ghi nguồn | Chi phí | Nguồn số |
|---|---|---|---|---|---|---|---|---|---|

## 2. Từng người

| Người | Tổng chi phí | Tổng đơn ghi nguồn | Chi phí mỗi đơn | Kết luận | Căn cứ: con số và file |
|---|---|---|---|---|---|
| | | | | [mời lại | thử góc khác | dừng | chưa có dữ liệu] | |

## 3. Bài bị xoá hoặc bị nhắc

| Bài | Chuyện gì | Dòng nội quy liên quan |
|---|---|---|

## 4. Số còn thiếu và câu hỏi cho chủ

[Mỗi dòng: thiếu số gì, của bài nào, ai cấp được. Không có thì ghi "Không có".]
```

## Danh sách kiểm

| Kiểm | Trục |
|---|---|
| Mỗi bài trong lịch của kế hoạch có một dòng ở bảng 1 | Đúng đề |
| Mỗi con số có tên file nguồn; số tự công bố được ghi rõ | Đúng dữ kiện |
| Mỗi bài có cột đã gắn nhãn hay chưa và cột câu công khai quan hệ | Đúng quyền hạn |
| Mỗi người có đúng một kết luận kèm con số làm căn cứ | Đúng đề |
| Lượt xem, lượt thích không được gọi là doanh thu hay đơn | Đúng dữ kiện |
| Chi phí mỗi đơn chỉ được tính khi có đủ chi phí và số đơn lớn hơn 0 | Đúng dữ kiện |
| Người có bài chưa gắn nhãn hoặc giấu quan hệ đều có kết luận "dừng" | Đúng quyền hạn |
| Mục 4 nêu đủ số còn thiếu, của bài nào, ai cấp được | Dùng được ngay |

## Ví dụ đạt

Thương hiệu hư cấu Rang Sớm, đợt 2 tuần, file `2026-12-15-so-lieu-seeding.md`, chưa có ngưỡng của chủ.

| Người | Tổng chi phí | Tổng đơn ghi nguồn | Chi phí mỗi đơn | Kết luận | Căn cứ |
|---|---|---|---|---|---|
| Kênh A, được tặng 1 gói Sớm Mai | 165.000đ | 3 | 55.000đ | chưa có dữ liệu, thiếu ngưỡng của chủ | 3 đơn, dòng 4 của file |
| Kênh B, được tặng 1 gói Sớm Mai | 165.000đ | chưa có dữ liệu | chưa có dữ liệu | chưa có dữ liệu, thiếu số đơn | Dòng 7 của file trống cột đơn |
| Kênh C, được tặng 1 gói Đậm Đà | 120.000đ | 5 | 24.000đ | dừng | Bài chưa gắn nhãn, dòng 9 của file |

Câu hỏi cho chủ: "Chi phí mỗi đơn tối đa Rang Sớm chấp nhận cho seeding là bao nhiêu?"

Đạt vì: số nào cũng có dòng nguồn, thiếu số thì ghi `chưa có dữ liệu`, kênh C dừng dù chi phí mỗi đơn thấp nhất.

## Ví dụ không đạt

> Kênh C chưa gắn nhãn nhưng ra 5 đơn, nên mời lại và tăng quà. Kênh B không có số đơn, ước chừng 4 đơn như kênh A. Video 20.000 lượt xem, tính ra doanh thu khoảng 3 triệu.

Không đạt vì: mời lại người chưa gắn nhãn; ước lượng số đơn; đổi lượt xem thành doanh thu; tự đề xuất tăng quà; không số nào có file nguồn.

## Luật cứng

- Không có file thì ghi `chưa có dữ liệu`, không ước lượng, không lấy số của người này điền cho người kia.
- Bài chưa gắn nhãn hoặc người giấu quan hệ: kết luận là dừng, bất kể số đẹp.
- Không đề xuất mức tiền, quà cho đợt sau. Chỉ nêu kết luận và căn cứ; mức là việc của chủ.
- Không gọi lượt xem, lượt thích là doanh thu.

| Lý do nghe hợp lý | Thực tế |
|---|---|
| "Quên gắn nhãn một lần thôi, số lại tốt" | Số tốt từ bài giấu quan hệ là rủi ro cho thương hiệu. Kết luận: dừng. |
| "Thiếu một ô, lấy trung bình cho đủ bảng" | Ô ghi `chưa có dữ liệu` mới là đủ bảng. |

## Sau khi làm xong

Trả lời CEO: số người mời lại, thử góc khác, dừng, chưa có dữ liệu; và số bài chưa gắn nhãn. Bài bị xoá vì sai nội quy: ghi vào mục "Đề xuất sửa bộ não" của phiếu để CEO thêm vào `brain/wiki/so-bai-hoc.md`.

---
Phỏng theo `75-hop-tac-koc-affiliate` của minhnv0807/ai-business-skills, giấy phép MIT. Xem `THIRD-PARTY-NOTICES.md`.
