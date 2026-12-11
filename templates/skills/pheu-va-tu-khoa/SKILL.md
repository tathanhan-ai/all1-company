---
name: pheu-va-tu-khoa
description: "Dùng khi lịch tự chạy pheu-tu-khoa đánh thức vai Leader chiều thứ Năm, hoặc khi CEO cần căn cứ để chọn bài tuần sau từ số liệu và bình luận thật của Fanpage. Skill của vai Leader: đọc số liệu và bình luận do Social thu, xếp bình luận theo giai đoạn phễu, rút từ khoá khách dùng và bài thắng, đề xuất hướng cho 6 bài tuần sau. CEO dùng bản này khi lập kế hoạch sáng thứ Sáu."
user-invocable: false
---

# Phễu khách và từ khoá

Kết luận chỉ đi xa đến đâu số liệu cho phép. Dữ liệu mỏng thì nói là mỏng.

## Khi nào dùng

- Lời đánh thức "Lịch tự chạy" của bước `pheu-tu-khoa` (thứ Năm 15:00).
- Phiếu việc ghi `loai_viec: pheu-va-tu-khoa`.
- Không dùng để quyết giữ, sửa, dừng cả một tuyến nội dung (skill `doc-pheu-kpi`), hay đổi tỉ lệ tuyến (skill
  `tuyen-noi-dung`). Bản này chỉ chọn hướng cho tuần sau trong khung tuyến đã duyệt.

## Đầu vào

| Cần có | Lấy ở đâu |
|---|---|
| Số liệu từng bài 14 ngày qua | `dau-vao/*-so-lieu-fanpage.md`, tệp mới nhất làm chuẩn |
| Bình luận | `dau-vao/*-binh-luan-fanpage.md` 14 ngày qua |
| Bình luận đã phân loại, báo cáo kênh | Tệp mới nhất của skill `phan-loai-binh-luan` và `bao-cao-kenh` (Social) |
| Tuyến nội dung, tỉ lệ | `wiki/tuyen-noi-dung.md` |
| Nỗi đau có mã ND, nhóm khách | `wiki/khach-hang.md` |
| Từ cấm, xưng hô | `wiki/thuong-hieu.md` |

Không có tệp số liệu nào trong 14 ngày qua: ghi bản với dòng "Chưa có số liệu", nêu tệp nào thiếu, dừng.

## Các bước

1. **Độ dày dữ liệu.** Đếm bài có số và bình luận đọc được. Dưới 5 bài có số hoặc dưới 10 bình luận: ghi "Dữ liệu
   mỏng" ở đầu bản, mọi kết luận ở bước 3 đến 6 gắn `[GIẢ ĐỊNH]`.
2. **Bài thắng, bài thua.** Xếp theo lượt xem, rồi theo tỉ lệ tương tác = (thích + bình luận + chia sẻ) / lượt xem, ghi
   phép tính. 3 bài cao nhất, 3 bài thấp nhất mỗi cách xếp. Mỗi bài ghi dạng (Reel, ảnh, bài chữ), tuyến, câu mở đầu.
   Bài thắng cả hai cách xếp là "bài nên nhân bản".
3. **Bình luận theo giai đoạn phễu.** Xếp mỗi bình luận của khách (không tính câu Trang trả lời) vào một giai đoạn:
   nhận biết, thích thú, phát sinh nhu cầu, tìm hiểu, tin tưởng, mua, mua lại. Hỏi giá, cách đặt là "mua"; hỏi cách dùng,
   so sánh là "tìm hiểu"; kể vấn đề của mình là "phát sinh nhu cầu"; khen, gắn bạn bè là "thích thú". Ghi số lượng mỗi
   giai đoạn và trích một câu nguyên văn làm ví dụ.
4. **Từ khoá.** Liệt kê từ và cụm từ khách tự dùng trong bình luận, nguyên văn, kèm số lần gặp. Thêm cụm từ ở câu mở đầu
   của bài thắng. Bỏ từ cấm trong `thuong-hieu.md`. Từ khớp một nỗi đau có sẵn thì ghi mã ND; nỗi đau chưa có mã thì ghi
   "nỗi đau mới" để CEO giao vai Nghiên cứu.
5. **Giai đoạn đang thiếu.** So số bài và số bình luận mỗi giai đoạn với tỉ lệ ở `tuyen-noi-dung.md`. Giai đoạn có khách
   hỏi mà chưa có bài trả lời là chỗ thiếu.
6. **Đề xuất 6 hướng bài cho tuần sau.** Mỗi dòng: tuyến (có trong `tuyen-noi-dung.md`), dạng, giai đoạn phễu, từ khoá
   dùng, căn cứ (bài thắng nào, bình luận nào). Ít nhất 2 dòng nhân bản có biến tấu bài thắng; ít nhất 1 dòng cho giai
   đoạn đang thiếu. Tổng theo tuyến không lệch quá 1 bài so với tỉ lệ đã duyệt.
7. Ghi tệp theo mẫu, tự chấm.

## Mẫu đầu ra

Ghi vào `campaigns/pheu-tu-khoa/<YYYY-MM-DD>.md`:

```markdown
# Phễu khách và từ khoá, ngày [YYYY-MM-DD]

- Kỳ: [ngày] tới [ngày] · Tệp đã đọc: [tên tệp] · [Dữ liệu mỏng: x bài có số, y bình luận | Đủ dữ liệu]

## 1. Bài thắng, bài thua
| Xếp theo | Hạng | Ngày đăng | Dạng | Tuyến | Câu mở đầu | Lượt xem | Tỉ lệ tương tác |
|---|---|---|---|---|---|---|---|

## 2. Bình luận theo giai đoạn phễu
| Giai đoạn | Số bình luận | Ví dụ nguyên văn |
|---|---|---|

## 3. Từ khoá khách dùng
| Từ, cụm từ | Số lần | Nguồn (bình luận / bài thắng) | Mã ND |
|---|---|---|---|

## 4. Giai đoạn đang thiếu
- [...]

## 5. Đề xuất 6 hướng bài tuần sau
| Số | Tuyến | Dạng | Giai đoạn | Từ khoá | Căn cứ |
|---|---|---|---|---|---|

## 6. Cho CEO
- Nỗi đau mới cần vai Nghiên cứu: [...]
- Câu hỏi khách chưa có câu trả lời duyệt: [...]
```

## Danh sách kiểm

| Kiểm | Trục |
|---|---|
| Mọi số chép từ tệp số liệu, có tên tệp; phép tính tỉ lệ ghi rõ | Đúng dữ kiện |
| Dữ liệu mỏng thì có dòng "Dữ liệu mỏng" và kết luận gắn `[GIẢ ĐỊNH]` | Đúng dữ kiện |
| Từ khoá là chữ khách tự dùng, nguyên văn, có số lần; không có từ cấm | Đúng thương hiệu |
| 6 hướng đề xuất đều thuộc tuyến đã duyệt, có căn cứ, có ít nhất 2 dòng nhân bản bài thắng | Dùng được ngay |
| Không tự sửa `tuyen-noi-dung.md`, `khach-hang.md` hay lô bài tuần sau | Đúng quyền hạn |

## Luật cứng

- Không hứa bài nào chắc chắn viral; không tính số không có trong tệp.
- Không chép tên, số điện thoại của người bình luận (tệp của Social đã che; còn sót thì che tiếp).
- Bản này là căn cứ, không phải kế hoạch: CEO lập 6 bài sáng thứ Sáu và ghi căn cứ vào cột "Vì sao có bài này".
