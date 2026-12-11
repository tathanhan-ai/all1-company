---
name: bao-cao-kenh
description: "Dùng khi tới kỳ báo cáo tuần của các kênh mạng xã hội, khi phiếu việc yêu cầu số liệu của một chiến dịch hoặc một nhóm bài đã đăng, hoặc khi leader cần số liệu kênh để đọc KPI. Skill của vai Social. CEO giao việc này cho social và dùng danh sách kiểm ở đây để chấm, không tự làm."
user-invocable: false
---

# Báo cáo kênh

Chỉ báo số có trong file số liệu (người vận hành xuất hoặc skill `thu-so-lieu-fanpage` ghi), kèm tên file. Số xấu báo đúng như số tốt.

## Khi nào dùng

- Phiếu việc ghi `loai_viec: bao-cao-kenh`: báo cáo tuần, số liệu một chiến dịch, hoặc `leader` cần số để đọc KPI.
- Không dùng để kết luận giữ, sửa, dừng (skill `doc-pheu-kpi` của Leader) hay phân loại bình luận (skill `phan-loai-binh-luan`).

## Đầu vào bắt buộc

| Cần có | Lấy ở đâu |
|---|---|
| Kỳ báo cáo: từ ngày, đến ngày | Phiếu việc. Không ghi thì là 7 ngày liền trước ngày lập |
| Danh sách kênh | `wiki/kenh-tai-nguyen.md`, mục 1 |
| File số liệu của ít nhất một kênh trong kỳ | `dau-vao/<YYYY-MM-DD>-so-lieu-<kênh>.md` hoặc `.csv`, do người vận hành xuất hoặc skill `thu-so-lieu-fanpage` ghi (Fanpage: `-so-lieu-fanpage.md`) |
| Bài đã đăng trong kỳ, link, mã việc | Các dòng "đã đăng" trong `campaigns/lich-noi-dung.md` |
| Mục tiêu liên quan và số đo mục tiêu nêu | `campaigns/muc-tieu-okr.md` |
| Mã hook của từng bài | `wiki/ngan-hang-hook.md`, tra theo cột "Mã việc" |

Thiếu một trong ba dòng đầu: đặt phiếu `KẸT`, ghi thiếu gì, dừng. Thiếu file thì ghi rõ cần file loại nào, của kênh nào, từ ngày nào tới ngày nào.

## Các bước

1. Tìm file số liệu của từng kênh trong `dau-vao/`. Kênh không có file trong kỳ: ghi `chưa có dữ liệu` ở mọi ô số của kênh đó. Không lấy số từ trí nhớ, không ước lượng, không suy từ kênh khác.
2. Chọn một số đo để xếp hạng trước khi đọc số: số đo phiếu yêu cầu; phiếu không ghi thì số đo nêu trong mục tiêu; mục tiêu không nêu thì lượt xem.
3. Điền bảng theo kênh. Chép đúng số trong file, không làm tròn. Số đo file không có: ghi `chưa có dữ liệu`. Số do bạn cộng lại thì ghi phép tính, ví dụ "tương tác = thích + bình luận + chia sẻ".
4. Điền bảng từng bài: mỗi dòng "đã đăng" của lịch trong kỳ là một dòng, kèm link, mã việc, mã hook (không có thì ghi "không có"). Bài có trong lịch mà file không có số: ghi `chưa có dữ liệu`. Bài có số mà lịch không có: vẫn ghi, cột mã việc ghi "không có trong lịch".
5. Xếp hạng theo số đo đã chọn: 3 bài tốt nhất, 3 bài kém nhất. Kỳ có dưới 6 bài: liệt kê tất cả từ cao xuống thấp.
6. So với kỳ trước: chỉ làm khi có số kỳ trước trong `dau-vao/` hoặc trong báo cáo kênh của kỳ trước. Không có: ghi `chưa có dữ liệu`.
7. Viết "Điều thấy được": tối đa 5 câu, mỗi câu đặt hai con số có trong bảng cạnh nhau. Không nêu nguyên nhân, không đề xuất việc.
8. Viết "Điều chưa biết": kênh thiếu file, số đo file không có, bài lệch giữa lịch và file.
9. Ghi file theo mẫu, tự chấm, đặt `CHỜ CHẤM`.

## Mẫu đầu ra

Ghi vào `thanh-pham/<mã việc>/bao-cao-kenh.md`:

```markdown
# Báo cáo kênh: [YYYY-MM-DD] đến [YYYY-MM-DD]

- Mã việc: [mã] · Mục tiêu liên quan: [mã mục tiêu, tên chiến dịch hoặc "việc lẻ"]
- Số đo xếp hạng: [tên số đo], chọn vì [phiếu yêu cầu | mục tiêu nêu | mặc định]

## 1. Theo kênh

| Kênh | Số bài đã đăng | Lượt xem | Tương tác | Nhắn tin hoặc bấm link | Nguồn: tên file trong `dau-vao/` |
|---|---|---|---|---|---|

Phép tính của người lập: [từng phép tính, hoặc "Không có"].

## 2. Từng bài

| Ngày đăng | Kênh | Link | Mã việc | Mã hook | Lượt xem | Tương tác | Nhắn tin hoặc bấm link | Nguồn |
|---|---|---|---|---|---|---|---|---|

## 3. Tốt nhất và kém nhất theo [số đo]

| Hạng | Link | Kênh | [Số đo] |
|---|---|---|---|
| Tốt nhất 1 | | | |
| Kém nhất 1 | | | |

## 4. So với kỳ trước

| Kênh | Số đo | Kỳ trước | Kỳ này | Chênh lệch | Nguồn kỳ trước |
|---|---|---|---|---|---|

## 5. Điều thấy được

[Tối đa 5 câu, mỗi câu đặt hai con số trong bảng cạnh nhau.]

## 6. Điều chưa biết

| Thiếu gì | Cần file nào, của kênh nào, từ ngày nào tới ngày nào |
|---|---|
```

## Danh sách kiểm

| Kiểm | Trục |
|---|---|
| Đủ 6 mục của mẫu; mỗi kênh trong `kenh-tai-nguyen.md` có một dòng ở bảng theo kênh | Đúng đề |
| Mỗi dòng "đã đăng" của lịch trong kỳ có một dòng ở bảng từng bài, kèm link và mã việc | Đúng đề |
| Bảng xếp hạng ghi rõ một số đo và lý do chọn; đủ 3 bài cao nhất, 3 bài thấp nhất, hoặc liệt kê tất cả khi dưới 6 bài | Đúng đề |
| Mỗi con số có tên file nguồn; mở file thấy đúng số đó | Đúng dữ kiện |
| Kênh và số đo không có file đều ghi `chưa có dữ liệu`; không có chữ "khoảng", "ước" | Đúng dữ kiện |
| Số do người lập cộng lại có ghi phép tính | Đúng dữ kiện |
| "Điều chưa biết" nêu đủ loại file, kênh và khoảng ngày cần xin người vận hành | Dùng được ngay |
| Không có câu nêu nguyên nhân hoặc kết luận giữ, sửa, dừng; không gọi lượt xem, tương tác là doanh thu, đơn hàng, khách hàng | Đúng quyền hạn |

## Ví dụ đạt

Thương hiệu hư cấu Rang Sớm, kỳ 2026-11-30 đến 2026-12-06, xếp hạng theo lượt xem. Các con số là số minh hoạ.

| Kênh | Số bài đã đăng | Lượt xem | Tương tác | Nhắn tin hoặc bấm link | Nguồn |
|---|---|---|---|---|---|
| TikTok | 2 | 5.300 | 212 | chưa có dữ liệu | `2026-12-06-so-lieu-tiktok.csv` |
| Fanpage Facebook | 2 | chưa có dữ liệu | chưa có dữ liệu | chưa có dữ liệu | chưa có dữ liệu |
| Shopee | 0 | chưa có dữ liệu | chưa có dữ liệu | chưa có dữ liệu | chưa có dữ liệu |

Điều thấy được: trên TikTok, video "cà phê nhạt" có 4.100 lượt xem, video "hôm chua hôm đắng" có 1.200 lượt xem.

Điều chưa biết: Fanpage Facebook và Shopee, cần file số liệu từ 2026-11-30 đến 2026-12-06.

Đạt vì: mỗi số có tên file; kênh thiếu file ghi `chưa có dữ liệu` và nêu file cần xin; câu nhận xét chỉ đặt hai con số cạnh nhau, không nêu nguyên nhân.

## Ví dụ không đạt

> Fanpage ước khoảng 10.000 lượt xem, tương đương chừng 15 triệu doanh thu. Video "cà phê nhạt" thắng nhờ hook mạnh, nên làm thêm 5 video như vậy và dừng bài chữ.

Không đạt vì: "ước khoảng" là số không có file; đổi lượt xem thành doanh thu; nêu nguyên nhân và kết luận làm thêm, dừng là việc của `leader`; không có tên file nguồn.

## Luật cứng

- Không có file thì không có số. Ghi `chưa có dữ liệu` và nêu cần file nào.
- Không gọi lượt xem, tương tác là doanh thu, đơn hàng hay khách hàng.
- Không nêu nguyên nhân, không kết luận giữ, sửa, dừng. Đó là việc của `leader` trong skill `doc-pheu-kpi`.
- Không bỏ bài kém khỏi bảng. Không đổi số đo xếp hạng sau khi đã đọc số.

| Lý do nghe hợp lý | Thực tế |
|---|---|
| "Thiếu file Fanpage, lấy tạm số tuần trước" | Số tuần trước không phải số tuần này. Ghi `chưa có dữ liệu`. |
| "Bài này kém vì đăng trễ, bỏ ra cho công bằng" | Bài đã đăng thì có trong bảng. Lý do để `leader` đọc. |

## Sau khi làm xong

- Kênh đã có số liệu ít nhất 4 tuần: ghi vào mục "Đề xuất sửa bộ não" của phiếu đề xuất cập nhật cột "Giờ đăng tốt" trong `wiki/kenh-tai-nguyen.md`, kèm số bài và số đo trung bình của từng khung giờ. Chưa đủ 4 tuần: không đề xuất.
- Ghi vào phiếu: Content cần cập nhật cột "Kết quả" trong `wiki/ngan-hang-hook.md` cho các mã hook có trong báo cáo, kèm số đo của từng mã.

---
Phỏng theo `07-bao-cao-marketing` của minhnv0807/ai-business-skills, giấy phép MIT, và `performance-report` của anthropics/knowledge-work-plugins, giấy phép Apache-2.0. Xem `THIRD-PARTY-NOTICES.md`.
