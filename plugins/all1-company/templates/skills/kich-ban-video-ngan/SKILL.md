---
name: kich-ban-video-ngan
description: "Dùng khi phiếu việc cần kịch bản cho một video dọc dưới 90 giây trên TikTok, Reels hoặc Shorts, kể cả clip quảng cáo ngắn. Skill của vai Content. CEO giao việc này cho content và dùng danh sách kiểm ở đây để chấm, không tự viết."
user-invocable: false
---

# Kịch bản video ngắn

Một video chỉ mang một nỗi đau, một ý chính và một lời mời.

## Khi nào dùng

- Phiếu việc ghi `loai_viec: kich-ban-video-ngan`.
- Không dùng cho bài đăng chữ (skill `bai-dang-mang-xa-hoi`) hay hướng dẫn dựng (skill `video-mot-khung-hinh` của Media).

## Đầu vào bắt buộc

| Cần có | Lấy ở đâu |
|---|---|
| Một nỗi đau kèm câu nguyên văn của khách và link | Phiếu việc, `brain/du-an/y-tuong-inbox.md` hoặc `brain/wiki/khach-hang.md` |
| Giọng nói, cách xưng hô, từ cấm | `brain/wiki/thuong-hieu.md` |
| Dữ kiện sản phẩm cho lời mời | `brain/wiki/san-pham.md` |
| Kênh và thời lượng | Phiếu việc. Không ghi thì làm 45 đến 60 giây |

Thiếu một dòng trong bảng: đặt phiếu `KẸT`, ghi thiếu gì, dừng.

## Các bước

1. Viết ý chính thành một câu dưới 15 tiếng. Chưa viết được câu này thì chưa viết kịch bản.
2. Viết 3 câu mở đầu cho 3 giây đầu, mỗi câu một kiểu:
   - **Lời khách**: dùng chính câu nguyên văn của khách.
   - **Nói ngược**: nói điều trái với suy nghĩ quen thuộc của người xem.
   - **Kết quả trước**: cho thấy kết quả, rồi mới giải thích.
   Mỗi câu mở đầu có đủ 3 lớp: hình, lời đọc, chữ trên màn hình. Chữ trên màn hình tối đa 50 ký tự, vì nhiều người xem không bật tiếng.
3. Viết phần thân theo 3 nhịp: vấn đề, vì sao cách cũ hỏng, cách mới trong tối đa 3 bước người xem làm được ngay. Mỗi nhịp một ý và một hình khác nhịp trước.
4. Viết phần kết, 5 đến 15 giây cuối: đúng một lời mời, nhẹ nhàng. Dữ kiện về sản phẩm chép nguyên từ `brain/wiki/san-pham.md`.
5. Xếp tất cả vào bảng 4 cột theo mẫu dưới.
6. Đếm số tiếng ở cột "Lời đọc". Tối đa 4 tiếng cho mỗi giây. Câu nào dài hơn 15 tiếng thì cắt đôi.
7. Chọn một trong 3 câu mở đầu để đề xuất, nêu lý do trong một câu.

## Mẫu đầu ra

Ghi vào `brain/thanh-pham/<mã việc>/kich-ban.md`:

```markdown
# Kịch bản: [tên ngắn]

- Mã việc: [mã] · Kênh: [kênh] · Thời lượng: [số giây]
- Nỗi đau: "[câu nguyên văn của khách]" [nguồn: đường dẫn hoặc link]
- Ý chính: [một câu]
- Lời mời: [một lời mời]

## 3 câu mở đầu

| Mã | Kiểu | Hình 0–3 giây | Lời đọc | Chữ trên màn hình |
|---|---|---|---|---|
| A | Lời khách | | | |
| B | Nói ngược | | | |
| C | Kết quả trước | | | |

Đề xuất dùng: [A, B hoặc C], vì [một câu].

## Bảng kịch bản

| Giây | Lời đọc | Hình ảnh | Chữ trên màn hình |
|---|---|---|---|

## Dữ kiện đã dùng

| Dữ kiện | Nguồn |
|---|---|

## Ghi chú cho Media

[Điều cần giữ khi dựng. Không có thì ghi "Không có".]
```

## Danh sách kiểm

| Kiểm | Trục |
|---|---|
| Ba giây đầu gọi đúng nỗi đau, không chào hỏi, không giới thiệu | Đúng đề |
| Đủ 3 câu mở đầu thuộc 3 kiểu, có đề xuất chọn | Đúng đề |
| Phần thân tối đa 3 bước, bước nào người xem cũng làm được ngay | Dùng được ngay |
| Dòng nào cũng đủ 4 cột; hình của mỗi dòng khác dòng trước | Dùng được ngay |
| Số tiếng không vượt 4 tiếng mỗi giây; không câu nào quá 15 tiếng | Dùng được ngay |
| Mọi dữ kiện đều nằm trong bảng "Dữ kiện đã dùng" kèm nguồn | Đúng dữ kiện |
| Có ít nhất một câu nguyên văn của khách | Đúng dữ kiện |
| Đúng cách xưng hô, không có từ cấm | Đúng thương hiệu |
| Đúng một lời mời, không hứa kết quả | Đúng quyền hạn |

## Ví dụ đạt

Thương hiệu hư cấu Rang Sớm, video 45 giây, câu mở đầu kiểu "Nói ngược".

| Giây | Lời đọc | Hình ảnh | Chữ trên màn hình |
|---|---|---|---|
| 0–3 | Cà phê nhạt không phải do bạn pha dở. | Cận cảnh rót nước vào phin, hơi bốc lên yếu | Không phải do bạn pha dở |
| 3–12 | Là do cà phê đã rang lâu. Rang xong, mùi thơm bay dần từng ngày. | Lật một túi cà phê, không thấy ngày rang | Rang từ khi nào? |
| 12–30 | Ba việc làm được ngay. Một, tìm ngày rang trên túi. Hai, mua vừa đủ dùng hai tuần. Ba, cất hộp kín, tránh nắng. | Ba cảnh: lật túi, gói 250g cạnh tờ lịch, hộp kín trong tủ | 1. Tìm ngày rang · 2. Mua đủ 2 tuần · 3. Cất hộp kín |
| 30–40 | Rang Sớm rang vào thứ Ba và thứ Sáu, giao trong 48 giờ sau khi rang. | Mẻ rang đổ ra khay, tem ghi ngày rang | Rang thứ Ba và thứ Sáu |
| 40–45 | Muốn thử một gói 250 gam, nhắn Rang Sớm chữ "MỚI". | Gói 250g trên bàn | Nhắn "MỚI" |

Đạt vì: mở bằng nỗi đau, 3 bước làm được ngay, hai dữ kiện về lịch rang và thời gian giao đều có trong trang sản phẩm, một lời mời.

## Ví dụ không đạt

> Xin chào các bạn, hôm nay Rang Sớm xin giới thiệu cà phê ngon nhất Việt Nam, cam kết thơm 100%. Giảm 50% chỉ hôm nay. Mua ngay kẻo lỡ, nhắn tin, bình luận và bấm link bên dưới nhé!

Không đạt vì: mở bằng lời chào; "ngon nhất" và "cam kết" là hứa kết quả; "giảm 50%" không có trong trang sản phẩm; ba lời mời cùng lúc; không có lời khách; không có bảng 4 cột.

## Luật cứng

- Không có nỗi đau kèm nguồn thì không viết.
- Giá, quà, chính sách chép nguyên văn từ `brain/wiki/san-pham.md`. Không làm tròn, không diễn giải.
- Không tự viết lời chứng thực. Lời khách chỉ lấy từ bộ não và đã bỏ thông tin nhận dạng.
- Kịch bản dừng ở `CHỜ CHẤM`. Không tự chuyển cho Media.

## Sau khi làm xong

Thêm cả 3 câu mở đầu vào `brain/wiki/ngan-hang-hook.md` theo skill `ngan-hang-hook`, ghi rõ câu nào được đề xuất.

---
Phỏng theo `04-script-video` của minhnv0807/ai-business-skills, giấy phép MIT. Xem `THIRD-PARTY-NOTICES.md`.
