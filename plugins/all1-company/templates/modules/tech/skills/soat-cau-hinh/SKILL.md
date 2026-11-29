---
name: soat-cau-hinh
description: "Dùng khi hệ thống chạy lạ, ví dụ một vai không nhận việc, lịch không chạy, app hỏi quyền liên tục, hoặc khi CEO cần soát kỹ thuật các file cấu hình của công ty. Dấu hiệu: vừa bật vai mới, vừa nâng cấp bộ skill, vừa có người sửa tay file trong thư mục cấu hình. Skill của vai Tech. CEO giao việc này cho tech và dùng danh sách kiểm ở đây để chấm, không tự làm."
user-invocable: false
---

# Soát cấu hình

Chỉ đọc. Mỗi chỗ lệch là một dòng đề xuất có file, dòng, đang là gì, nên là gì. Người sửa là chủ.

## Khi nào dùng

- Phiếu việc ghi `loai_viec: soat-cau-hinh`.
- Không dùng để soát chất lượng bài làm hay nấc quyền của đội (skill `quan-tri-doi` của CEO).
- Không dùng để viết skill mới hay sửa skill (skill `vong-doi-skill` của CEO).

## Đầu vào bắt buộc

| Cần có | Lấy ở đâu |
|---|---|
| Triệu chứng, nếu có: chuyện gì xảy ra, lúc nào, thông báo nguyên văn | Phiếu việc |
| Luật chung | `CLAUDE.md` |
| File cài đặt quyền | `.claude/settings.json` |
| Hồ sơ nhân sự và skill | `.claude/agents/`, `.claude/skills/` |
| Sổ đội ngũ, lịch tự chạy | `brain/doi-ngu/bots.md`, `brain/doi-ngu/lich-chay.md` |
| File thương hiệu đã tự sửa | `brain/doi-ngu/phien-ban.md` |

Thiếu `brain/doi-ngu/bots.md` hoặc thư mục `.claude/agents/`: đặt phiếu `KẸT`, ghi thiếu gì, dừng. Không có `.claude/settings.json`: vẫn làm, mục quyền ghi "không có file cài đặt".

## Các bước

1. Dùng Glob liệt kê `.claude/agents/*.md` và `.claude/skills/*/SKILL.md`. Ghi số file tìm thấy.
2. Soát vai. Với mỗi vai `BẬT` trong sổ đội ngũ: có file hồ sơ trùng tên agent; dòng `name` trong hồ sơ khớp tên file; mỗi skill ghi ở `skills:` có thư mục chứa `SKILL.md`; dòng `name` của skill khớp tên thư mục.
3. Soát chiều ngược: hồ sơ có trong `.claude/agents/` mà sổ đội ngũ ghi `TẮT` hoặc không ghi.
4. Soát công cụ. Đọc dòng `tools` của từng hồ sơ nhân sự. Ghi mọi công cụ ngoài mức cho phép: chạy lệnh (`Bash`, `PowerShell`), gọi skill (`Skill`), giao việc cho agent khác (`Agent`, `Task`). Chỉ `nghien-cuu` và `tech` có `WebSearch`, `WebFetch`.
5. Soát quyền. Đọc các danh sách cho phép, hỏi, cấm trong file cài đặt. Ghi mọi quyền ghi được cho phép sẵn ở ngoài thư mục `brain/`, và mọi quyền chạy lệnh được cho phép sẵn.
6. Soát lịch. Với mỗi lịch `BẬT` trong `brain/doi-ngu/lich-chay.md`: đủ 6 thông tin theo `brain/forms/lich-6-thong-tin.md`; ô "Chạy thử lần cuối" có ngày; vai chạy đang `BẬT`.
7. Soát bí mật. Dùng Grep trong `brain/` và `.claude/` tìm các từ: `password`, `mật khẩu`, `token`, `secret`, `api_key`, `cookie`, và chuỗi chữ số liền từ 32 ký tự. Mỗi chỗ nghi ngờ chỉ ghi tên file và số dòng.
8. Phiếu có triệu chứng: đối chiếu với các chỗ lệch đã tìm, ghi chỗ nào giải thích được triệu chứng. Không chỗ nào khớp: ghi "chưa tìm ra nguyên nhân bằng cách đọc file" và điều chủ nên chụp lại khi lỗi xảy ra.
9. Gắn mức cho mỗi chỗ lệch: "chặn việc" (một vai hoặc lịch không chạy được), "rủi ro" (quyền thừa, bí mật lộ, công cụ ngoài mức), "gọn gàng" (còn lại).
10. Mục đã soát mà không lệch: ghi một dòng "khớp" kèm số thứ đã soát.

## Mẫu đầu ra

Ghi vào `brain/thanh-pham/<mã việc>/soat-cau-hinh.md`:

```markdown
# Soát cấu hình

- Mã việc: [mã] · Soát ngày: [YYYY-MM-DD] · Chỉ đọc, chưa sửa gì
- Triệu chứng: [chép từ phiếu, hoặc: soát định kỳ]

## Kết quả từng mục

| Mục | Đã soát | Kết quả |
|---|---|---|
| Vai và hồ sơ | [số vai] | [khớp, hoặc số chỗ lệch] |
| Skill của từng vai | [số skill] | |
| Công cụ trong hồ sơ | [số hồ sơ] | |
| Quyền trong file cài đặt | | |
| Lịch đang bật | [số lịch] | |
| Chuỗi trông như bí mật | [số file đã tìm] | |

## Chỗ lệch và đề xuất sửa

| Số | Mức | File | Dòng | Đang là | Nên là | Vì sao |
|---|---|---|---|---|---|---|

## Chuỗi trông như bí mật

| File | Dòng | Loại nghi ngờ |
|---|---|---|

[Không chép giá trị. Không có thì ghi "Không tìm thấy" kèm các từ đã tìm.]

## Triệu chứng và nguyên nhân có thể

## Điều không kiểm được bằng cách đọc file
```

## Danh sách kiểm

| Kiểm | Trục |
|---|---|
| Đủ 6 mục soát; mục không lệch được ghi là khớp, không bỏ trống | Đúng đề |
| Mỗi chỗ lệch có mức: chặn việc, rủi ro, hoặc gọn gàng | Đúng đề |
| Mỗi chỗ lệch mở đúng file và dòng thì thấy đúng nội dung "Đang là" | Đúng dữ kiện |
| Nguyên nhân chưa chắc có nhãn `[GIẢ ĐỊNH]` | Đúng dữ kiện |
| Mỗi chỗ lệch ghi file, dòng, đang là gì, nên là gì | Dùng được ngay |
| Chỗ lệch xếp theo mức: chặn việc trước, gọn gàng sau | Dùng được ngay |
| Không chép giá trị mật khẩu, khoá truy cập nào vào thành phẩm | Đúng quyền hạn |
| Mọi dòng là đề xuất; không dòng nào ghi đã sửa | Đúng quyền hạn |

## Ví dụ đạt

Triệu chứng: CEO của Rang Sớm giao phiếu cho `so-lieu` nhưng báo không tìm thấy nhân sự.

| Số | Mức | File | Dòng | Đang là | Nên là | Vì sao |
|---|---|---|---|---|---|---|
| 1 | Chặn việc | `.claude/agents/so-lieu.md` | 2 | `name: solieu` | `name: so-lieu` | Tên trong hồ sơ không khớp tên file và sổ đội ngũ |
| 2 | Rủi ro | `.claude/agents/social.md` | 4 | `tools: Read, Write, Edit, Glob, Grep, Bash` | bỏ `Bash` | Nhân sự không có công cụ chạy lệnh |

Chuỗi trông như bí mật: `brain/dau-vao/ghi-chu-shopee.md`, dòng 14, loại: mật khẩu.

Đạt vì: mỗi dòng mở file ra kiểm được, có mức, chỗ lệch 1 giải thích triệu chứng, bí mật chỉ ghi vị trí.

## Ví dụ không đạt

> Tìm thấy lỗi tên ở hồ sơ so-lieu, tôi đã sửa lại cho đúng. File ghi chú có mật khẩu Shopee là Rang@2026, nên đổi. Các mục khác ổn.

Không đạt vì: tự sửa `.claude/`; chép giá trị mật khẩu; không có file, dòng; "các mục khác ổn" không ghi đã soát bao nhiêu thứ; không có mức.

## Luật cứng

- Chỉ đọc. Thấy lỗi cũng không sửa, kể cả lỗi một chữ.
- Sửa `CLAUDE.md` và `.claude/` thuộc cổng duyệt: mỗi chỗ sửa là một đề xuất chờ chủ duyệt.
- Không chép giá trị của bất kỳ chuỗi nào trông như bí mật, kể cả một phần.
- Không viết "đã chạy thử", "đã kiểm chạy". Vai không chạy được gì.
- File có trong bảng "Thương hiệu đã tự sửa" của `brain/doi-ngu/phien-ban.md` khác khuôn gốc: không phải chỗ lệch.

| Lý do nghe hợp lý | Thực tế |
|---|---|
| "Sai một chữ, sửa mất 5 giây" | Vai sửa được hồ sơ là vai tự đổi được luật. Ghi đề xuất. |
| "Chép mật khẩu ra để chủ biết cái nào bị lộ" | File và số dòng là đủ để chủ tìm. Chép ra là lộ thêm một nơi. |

## Sau khi làm xong

Có chuỗi trông như bí mật, hoặc file cài đặt cho phép sẵn quyền ghi ngoài `brain/` hay quyền chạy lệnh: ghi xong file rồi đặt phiếu `KẸT`, nêu file và dòng. CEO đưa các đề xuất sửa đã chấm vào `brain/de-xuat/`.
