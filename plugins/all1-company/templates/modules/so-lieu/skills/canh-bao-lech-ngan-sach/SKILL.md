---
name: canh-bao-lech-ngan-sach
description: "Dùng khi đang giữa kỳ và cần biết chi tiêu có đi lệch ngân sách chủ đã duyệt không, hoặc có khoản chi nào nằm ngoài ngân sách. Dấu hiệu: vừa có file chi tiêu mới trong đầu vào, chủ hỏi tháng này đã tiêu hết bao nhiêu. Skill của vai Số liệu & Ngân sách. CEO giao việc này cho so-lieu và dùng danh sách kiểm ở đây để chấm, không tự làm."
user-invocable: false
---

# Cảnh báo lệch ngân sách

So số đã chi với mức nên chi tới hôm nay, bằng tiền. Vai cảnh báo, chủ quyết.

## Khi nào dùng

- Phiếu việc ghi `loai_viec: canh-bao-lech-ngan-sach`.
- Không dùng để đánh giá kênh nào hiệu quả (skill `bang-chi-phi-va-hieu-qua`).
- Không dùng để lập hay chia ngân sách mới. Việc đó của chủ.

## Đầu vào bắt buộc

| Cần có | Lấy ở đâu |
|---|---|
| Ngân sách chủ đã duyệt: khoản nào, bao nhiêu, từ ngày, đến ngày | Dòng "NGÂN SÁCH" của mục tiêu trong `brain/du-an/muc-tieu-okr.md`, hoặc file trong `brain/quyet-dinh/` |
| File chi tiêu tới ngày gần nhất | `brain/dau-vao/`: file số liệu, file quảng cáo, file chi phí khác do chủ đưa vào |
| Ngày tính cảnh báo | Phiếu việc, ô `tao_luc` |

Không có file chi tiêu nào của kỳ: đặt phiếu `KẸT`, ghi cần file nào, dừng. File trên 300 dòng chưa có bản cộng theo ngày: đặt `KẸT`. Chưa có ngân sách đã duyệt: vẫn làm, ô ngân sách ghi `chưa có dữ liệu` và mọi khoản chi vào bảng "ngoài ngân sách".

## Các bước

1. Ghi bảng "File đã đọc": tên file, khoảng ngày, số dòng. Ghi ngày của file mới nhất.
2. Ngày tính cảnh báo trừ ngày của file mới nhất lớn hơn 7: ghi lên đầu thành phẩm "File mới nhất đã cũ [số] ngày, cảnh báo có thể đã cũ".
3. Chép từng khoản ngân sách đã duyệt thành một dòng: tên khoản, số tiền, từ ngày, đến ngày, nguồn. Chép nguyên văn số.
4. Cộng số đã chi của từng khoản từ file. Ghi phép cộng thành dòng số, kèm tên file.
5. Khoản chi không khớp khoản ngân sách nào đã duyệt: đưa vào bảng "Chi ngoài ngân sách đã duyệt", đặt ở đầu thành phẩm.
6. Tính mức nên chi tới hôm nay: ngân sách chia tổng số ngày của kỳ, nhân số ngày đã qua tính tới ngày của file mới nhất. Ghi phép tính.
7. Tính chênh lệch bằng tiền: đã chi trừ mức nên chi. Số dương là chi nhiều hơn.
8. Tính hai ngưỡng bằng tiền: 110% và 80% của mức nên chi. Gắn mức: đã chi lớn hơn ngưỡng 110% là "vượt"; nhỏ hơn ngưỡng 80% là "chậm"; còn lại là "đúng nhịp".
9. Ghi thêm cột còn lại: ngân sách trừ đã chi. Đã chi lớn hơn cả ngân sách: ghi "đã vượt cả ngân sách", kèm số tiền vượt.
10. Có khoản "vượt" hoặc có dòng chi ngoài ngân sách: ghi xong file rồi đặt phiếu `KẸT`, ghi khoản nào, bao nhiêu tiền.

## Mẫu đầu ra

Ghi vào `brain/thanh-pham/<mã việc>/canh-bao-ngan-sach.md`:

```markdown
# Cảnh báo ngân sách: tính tới [YYYY-MM-DD]

- Mã việc: [mã] · File mới nhất: [tên file], ngày [YYYY-MM-DD]
- [Dòng cảnh báo file cũ hơn 7 ngày, nếu có]

## Chi ngoài ngân sách đã duyệt

| Khoản chi | Số tiền | Ngày | File |
|---|---|---|---|

[Không có thì ghi "Không có".]

## Từng khoản ngân sách

| Khoản | Đã duyệt | Kỳ | Đã chi | Nên chi tới hôm nay | Chênh lệch bằng tiền | Mức | Còn lại | Nguồn ngân sách |
|---|---|---|---|---|---|---|---|---|

## Phép tính

| Khoản | Đã chi: phép cộng và file | Nên chi: ngân sách / số ngày kỳ x số ngày đã qua | Ngưỡng 110% | Ngưỡng 80% |
|---|---|---|---|---|

## File đã đọc

| File | Khoảng ngày | Số dòng |
|---|---|---|

## Chưa có dữ liệu
```

## Danh sách kiểm

| Kiểm | Trục |
|---|---|
| Khoản chi ngoài ngân sách đã duyệt nằm ở đầu | Đúng đề |
| Mỗi khoản có đúng một mức: vượt, chậm hoặc đúng nhịp, theo ngưỡng 110% và 80% | Đúng đề |
| Mỗi khoản ngân sách có nguồn là mục tiêu hoặc quyết định của chủ | Đúng dữ kiện |
| Mỗi số đã chi có tên file và ngày | Đúng dữ kiện |
| Có ngày của file mới nhất; file cũ hơn 7 ngày có dòng cảnh báo | Đúng dữ kiện |
| Chênh lệch ghi bằng tiền, không chỉ phần trăm | Dùng được ngay |
| Mỗi mức nên chi có phép tính ghi rõ số ngày kỳ và số ngày đã qua | Dùng được ngay |
| Không có câu nào đổi hay đề xuất con số ngân sách mới | Đúng quyền hạn |

## Ví dụ đạt

Rang Sớm chưa có ngân sách quảng cáo. File `2026-11-28-so-lieu-facebook.csv` có một khoản chi (số minh hoạ).

Chi ngoài ngân sách đã duyệt:

| Khoản chi | Số tiền | Ngày | File |
|---|---|---|---|
| Quảng cáo bài đăng Fanpage | 300.000đ | 2026-11-27 | 2026-11-28-so-lieu-facebook.csv |

Từng khoản ngân sách: chưa có dữ liệu. Chưa có ngân sách nào được chủ duyệt trong `brain/du-an/muc-tieu-okr.md` và `brain/quyet-dinh/`.

Phiếu: `KẸT`, khoản quảng cáo Fanpage 300.000đ không thuộc ngân sách nào đã duyệt.

Đạt vì: khoản chi ngoài ngân sách đứng đầu kèm file và ngày, không tự dựng ngân sách, đặt `KẸT` sau khi ghi file.

## Ví dụ không đạt

> Tháng này chi quảng cáo vượt khoảng 15% so với tháng trước. Nên nâng ngân sách lên 2 triệu cho khớp thực tế. Tuần cuối chưa có file, ước chừng thêm 200.000đ.

Không đạt vì: lấy mức chi tháng trước làm ngân sách; chỉ có phần trăm, không có tiền; đề xuất con số ngân sách mới; ước lượng tuần chưa có file; không có tên file.

## Luật cứng

- Chưa có ngân sách đã duyệt thì ghi `chưa có dữ liệu`. Không lấy mức chi kỳ trước làm ngân sách.
- Có khoản vượt: ghi file xong thì đặt `KẸT`, ghi khoản nào vượt, vượt bao nhiêu tiền.
- Không ước lượng những ngày chưa có file. Mức nên chi tính tới ngày của file mới nhất.
- Không viết nên tăng, nên giảm, nên dừng. Không gộp hai khoản ngân sách để che một khoản vượt.

| Lý do nghe hợp lý | Thực tế |
|---|---|
| "Vượt một ít, cuối kỳ sẽ tự cân" | Cuối kỳ là việc chưa xảy ra. Hôm nay vượt thì ghi vượt, kèm số tiền. |
| "Khoản này nhỏ, chắc chủ biết rồi" | Chưa có trong ngân sách đã duyệt là chi ngoài ngân sách. Đưa lên đầu. |

## Sau khi làm xong

Phiếu `KẸT` vì vượt hoặc chi ngoài ngân sách: phần trả lời CEO mở đầu bằng khoản đó và số tiền, trước mọi thứ khác.

---
Phỏng theo `61-budget-planning` của minhnv0807/ai-business-skills, giấy phép MIT. Xem `THIRD-PARTY-NOTICES.md`.
