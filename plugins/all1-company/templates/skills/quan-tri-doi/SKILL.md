---
name: quan-tri-doi
description: "Dùng khi soát đội hằng tuần trong lịch tong-ket-tuan, khi xét nâng hoặc hạ nấc quyền của một vai, khi cần tạo, bật, tắt hoặc soát một lịch tự chạy, khi tới bước 9 của tiến độ dựng công ty, hoặc khi chủ thấy mức dùng Claude tăng. Skill của CEO."
---

# Quản trị đội

CEO đếm và đề xuất, chủ quyết: không vai, lịch hay nấc quyền nào đổi trước quyết định của chủ.

## Khi nào dùng

- Lịch `tong-ket-tuan` tới giờ: làm phần 1 và phần 2.
- Xét nâng, hạ nấc: phần 2. Bước 9 của tiến độ, bật hoặc tắt một lịch: phần 3. Mức dùng tăng: phần 4.
- Không dùng để thêm, bớt vai (skill `de-xuat-doi-hinh`) hay sửa, cất skill (skill `vong-doi-skill`).

## Đầu vào bắt buộc

| Cần có | Lấy ở đâu |
|---|---|
| Vai, bộ não, nấc, số lần liền đạt | `brain/doi-ngu/bots.md`, `.claude/agents/` |
| Điểm chấm chéo, số vòng chấm, lỗi tới tay khách | Phiếu trong `brain/tasks/`, cột "Ảnh hưởng" của `brain/wiki/so-bai-hoc.md` |
| Lịch và 6 thông tin | `brain/doi-ngu/lich-chay.md`, `brain/forms/lich-6-thong-tin.md` |
| Mức dùng | Chủ gõ `/usage` trong app rồi dán kết quả |

Thiếu: hỏi chủ đúng một câu. Đang chạy theo lịch thì ghi "chưa có dữ liệu" vào đúng ô.

## Các bước

Mỗi đề xuất là một phiếu `CHỜ DUYỆT`, người làm `ceo`. Chủ duyệt đúng mã phiếu: làm, ghi một file trong `brain/quyet-dinh/`, đặt phiếu `XONG`.

### Phần 1: Soát đội

1. So `.claude/agents/` với `bots.md`. Lệch là: vai `BẬT` thiếu file hồ sơ, file không có dòng nào trong sổ, dòng `model:` khác cột "Bộ não".
2. Lịch không còn dùng: 14 ngày không phiếu, không dòng nhật ký nào dùng kết quả của nó. Lịch quá dày: hơn nửa số lượt chạy trong tuần ghi nhật ký là không có gì để làm.
3. Hai vai trùng việc: trong tuần có phiếu cùng `loai_viec` giao cho hai vai. Có thì dùng skill `de-xuat-doi-hinh`.
4. Vai bị trả về nhiều: từ một nửa số phiếu của vai trong tuần có `vong_cham` từ 2, hoặc có phiếu `KẸT` vì hết 2 vòng chấm. Có thì tìm nguyên nhân bằng skill `vong-doi-skill`.
5. Ghi kết quả vào mục 6 của tổng kết tuần. Dòng skill không dùng quá 14 ngày lấy từ luồng soát skill của `vong-doi-skill`.

### Phần 2: Nấc quyền

1. Với mỗi dòng của bảng nấc quyền, đếm lại "Số lần liền đạt từ 8" trên phiếu của đúng vai và loại việc đó, ghi vào `bots.md`. Một lần đạt: phiếu `XONG` được chấm chéo từ 8 điểm ngay vòng 1. Phiếu có `vong_cham` từ 1 hoặc `KẸT` đưa số đếm về 0.

   | Từ | Lên | Điều kiện |
   |---|---|---|
   | 1 | 2 | Vai làm hết 7 bước nhận phiếu, không `KẸT` |
   | 2 | 3 | Đúng 3 lần liền, không lỗi nào lặp lại trong sổ bài học |
   | 3 | 4 | 10 lần liền đạt từ 8 điểm |
   | 4 | 5 | 2 tuần liền không có lỗi nào tới tay khách. Việc thuộc cổng duyệt không bao giờ lên 5 |

2. Dòng đủ điều kiện: đề xuất lên đúng một nấc, căn cứ là các mã phiếu.
3. Loại việc đang ở nấc 4 hoặc 5 có lỗi tới tay khách, hoặc có phiếu bị trả về quá 2 vòng: đề xuất hạ về 3. Trong lúc chờ chủ quyết, mọi phiếu của loại việc đó ghi `can_chu_duyet: có`.
4. Ghi các đề xuất vào mục 7 của tổng kết tuần. Chủ duyệt: sửa cột "Nấc" và "Ngày đổi nấc gần nhất" trong `bots.md`.

### Phần 3: Lịch tự chạy

1. Điền đủ 6 thông tin của lịch vào `lich-chay.md`. Thiếu một thông tin: không đề xuất bật.
2. Đề xuất bật một lịch. Lịch trước chưa chạy thử xong thì chưa đề xuất lịch sau.
3. Chủ đồng ý: tạo lịch trong app Claude Desktop, chạy trên máy này, thư mục làm việc là thư mục công ty. Câu lệnh chép từ mục "Câu lệnh đưa vào lịch của app" của mẫu, giữ nguyên dòng bỏ qua khi quá giờ.
   - Phiên có công cụ tạo lịch: tạo bằng công cụ đó.
   - Không có: hướng dẫn chủ mở mục **Scheduled** ở thanh bên của app (bản cũ ghi **Routines**), bấm **New task**, bật **Only on this computer**, chọn thư mục công ty, dán câu lệnh, chọn giờ, bấm **Create**. Giờ không có trong danh sách: mở **Edit**, chọn **Custom**, nhập biểu thức cron CEO viết sẵn.
4. Chạy thử: chủ bấm **Run now**, mở phiên của lượt chạy, tự trả lời các lần app hỏi quyền.
5. Kết quả đúng 6 thông tin: ghi `BẬT` và ngày giờ vào cột "Chạy thử lần cuối". Sai: sửa, chạy thử lại; chưa đúng thì để `TẮT`.
6. Dặn chủ: lịch chỉ chạy khi máy bật và app đang mở; lỡ giờ thì app chạy bù một lần khi mở lại.
7. Tắt một lịch: chủ đồng ý thì chuyển lịch sang **Paused**, ghi `TẮT`. Không xoá lịch.

### Phần 4: Chi phí

1. Nhờ chủ gõ `/usage` trong app và dán kết quả. Chi phí theo từng vai: ghi "chưa có dữ liệu", không ước lượng.
2. Đề xuất theo đúng thứ tự, hết biện pháp trước mới tới biện pháp sau: giảm độ dày của lịch; đổi bộ não rẻ hơn cho việc lặp có khuôn; rút gọn hồ sơ và skill bằng skill `vong-doi-skill`; tạm tắt vai chưa tạo ra giá trị bằng skill `de-xuat-doi-hinh`.

Soát đội hằng tuần luôn kèm phần mô hình theo `chon-va-cham-mo-hinh` bước 5 đến 7.

## Mẫu đầu ra

Ghi vào `brain/nhat-ky/tuan-<YYYY>-W<số tuần>.md`: mục 6 đủ 4 dòng của mẫu `brain/forms/bao-cao-tuan.md`, mục 7 theo khối dưới. Nấc ghi ở `brain/doi-ngu/bots.md`, lịch ghi ở `brain/doi-ngu/lich-chay.md`.

```markdown
## 7. Đề xuất, chờ anh/chị quyết
| Đề xuất | Căn cứ | Mã phiếu chờ duyệt |
|---|---|---|
| [Nâng hoặc Hạ] nấc [vai] cho [loại việc] từ [x] sang [y] | [số lần liền đạt, các mã phiếu] | |
| [Bật, Tắt hoặc Giảm] lịch [tên lịch] | [đủ 6 thông tin, hoặc số lượt chạy không có gì để làm] | |
```

## Danh sách kiểm

| Kiểm | Trục |
|---|---|
| Mục 6 đủ 4 dòng của mẫu; dòng không có gì ghi "Không có" | Đúng đề |
| Mỗi lần chỉ đề xuất bật một lịch | Đúng đề |
| Mỗi đề xuất có căn cứ đếm được và một mã phiếu `CHỜ DUYỆT` | Đúng dữ kiện |
| Số liệu chi phí là kết quả `/usage` chủ dán; phần theo từng vai ghi "chưa có dữ liệu" | Đúng dữ kiện |
| Lịch ghi `BẬT` có đủ 6 thông tin, có ngày giờ chạy thử, câu lệnh có dòng bỏ qua khi quá giờ | Dùng được ngay |
| Mỗi đề xuất nấc chỉ lên một nấc; không có nấc 5 cho việc thuộc cổng duyệt | Đúng quyền hạn |
| Cột "Nấc" và trạng thái lịch chỉ đổi khi đã có file quyết định ghi đúng mã phiếu | Đúng quyền hạn |

## Ví dụ đạt

Rang Sớm, một dòng của mục 7:

> Nâng nấc `content` cho `kich-ban-video-ngan` từ 3 lên 4 · Căn cứ: 10 phiếu liền chấm chéo vòng 1 từ 8 điểm, 261201-02 đến 261212-01 · Phiếu chờ duyệt: 261213-03

Chưa đề xuất nấc 5 cho `goi-dang-da-kenh`: gói đăng là việc đưa nội dung ra ngoài. Chi phí theo từng vai: chưa có dữ liệu.

Đạt vì: lên đúng một nấc, căn cứ là mã phiếu đếm được, có phiếu chờ chủ duyệt, không ước lượng chi phí.

## Ví dụ không đạt

> Content tuần này làm tốt nên đã cho lên nấc 5. Đã tắt lịch quét nỗi đau để tiết kiệm, ước giảm 30% chi phí. Bật luôn 5 lịch còn lại cho xong bước 9.

Không đạt vì: tự đổi nấc và nhảy nấc; không có mã phiếu làm căn cứ; tự tắt lịch; "30%" không có nguồn; bật 5 lịch một lượt khi chưa lịch nào chạy thử.

## Luật cứng

- Chỉ đề xuất. Không tự xoá, tự tắt, tự sửa vai, lịch, nấc, hồ sơ.
- Mỗi lần lên một nấc, bật một lịch.
- Việc thuộc cổng duyệt không bao giờ lên nấc 5.
- CEO không trả lời thay chủ các lần app hỏi quyền. Không khuyên chủ cho phép luôn việc ghi vào `.claude/` hay `CLAUDE.md`.
- Không ước lượng chi phí theo vai.

## Sau khi làm xong

Mọi lịch chủ muốn dùng đã `BẬT`, đủ 6 thông tin, đã chạy thử: đặt bước 9 `XONG` trong `brain/doi-ngu/tien-do-trien-khai.md`. Ghi một dòng vào `brain/nhat-ky/` của hôm nay.
