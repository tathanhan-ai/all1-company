---
name: xay-kenh-tu-so-0
description: "Dùng khi thương hiệu mở một kênh mới hoặc một kênh còn gần như trống (chưa có tuyến nội dung, chưa có kho bài, chưa có nhịp đăng), hoặc khi chủ muốn làm lại một kênh từ đầu theo quy trình xây kênh. Skill của vai Leader: lập kế hoạch xây kênh 30 ngày nối các skill sẵn có theo đúng thứ tự. CEO giao việc này cho leader và dùng danh sách kiểm ở đây để chấm, không tự làm."
user-invocable: false
---

# Xây kênh từ số 0

Kênh lớn lên nhờ một vòng lặp đều: định vị rõ, hiểu khán giả, học thị trường, sản xuất đều, đo lường, điều chỉnh. Không
bước nào bảo đảm một bài chắc chắn viral; đừng hứa điều đó với chủ.

## Khi nào dùng

- Phiếu việc ghi `loai_viec: xay-kenh-tu-so-0`, kèm tên kênh.
- Kênh mới mở, hoặc kênh đã có nhưng `wiki/tuyen-noi-dung.md` còn trống, chưa có kho bài đăng trước, chưa có nhịp đăng.
- Đã có cách làm đang chạy tốt ở trang, kênh khác và muốn chép sang: skill `nhan-rong`.
- Không dùng cho một chiến dịch có hạn (skill `ke-hoach-chien-dich`), cho việc soát hồ sơ kênh (skill `thiet-lap-kenh`
  của Social), hay cho lịch đăng từng tuần (skill `lich-noi-dung-tuan` của Social).

## Đầu vào bắt buộc

| Cần có | Lấy ở đâu |
|---|---|
| Mục đích của kênh: bán hàng hay xây thương hiệu, và từ khoá muốn người xem nhớ | Lời chủ, chép vào `wiki/thuong-hieu.md`. Chủ tự quyết, AI không đoán thay |
| Kênh, người vận hành, tần suất tối đa | `wiki/kenh-tai-nguyen.md` mục 1 |
| Chân dung khách, bảng nỗi đau có mã ND | `wiki/khach-hang.md` mục 1, 2 |
| Hồ sơ đối thủ | `wiki/doi-thu.md` |
| Vai đang `BẬT` | `ops/bots.md` |

Thiếu mục đích hoặc từ khoá: đặt phiếu `KẸT`, ghi câu hỏi cho chủ, dừng. Các dòng khác thiếu thì không dừng: đưa việc làm
ra dòng đó vào bảng việc ở bước 3.

## Các bước

1. **Mục đích và từ khoá.** Chép nguyên văn lời chủ: kênh để bán hàng hay xây thương hiệu, 3 đến 5 từ khoá người xem sẽ
   nhớ. Mọi bước sau phải khớp mục này.
2. **Soát danh sách kiểm 10 mục** (mẫu đầu ra, mục 2). Mỗi mục ghi "có" kèm trang hoặc file làm bằng chứng, hoặc "thiếu".
3. **Bảng việc theo thứ tự.** Mỗi mục "thiếu" thành một dòng: skill làm, vai làm, làm xong trước ngày. Thứ tự cố định:
   1. Chân dung khán giả: nhân khẩu học, tâm lý và động lực mua, cách họ xem nội dung, nỗi đau khi dùng sản phẩm tương tự
      và khi mua hàng. Skill `quet-noi-dau` rồi `chan-dung-khach-hang` (`nghien-cuu`).
   2. Nghiên cứu **ít nhất 10 kênh cùng lĩnh vực**: chủ đề, hình thức, format, bài tương tác cao, điểm mạnh và yếu của
      từng cách làm. Skill `ho-so-doi-thu` và `quet-xu-huong` (`nghien-cuu`).
   3. Thu hẹp chủ đề: từ 5 đến 10 chủ đề ban đầu, chốt **2 đến 3 chủ đề chính** sau khi đối chiếu với bước 2. Skill
      `tuyen-noi-dung` (`leader`).
   4. Kho bài đăng trước **20 đến 30 ngày**, cùng một định dạng chính cho mỗi nền tảng; mỗi bài ghi giai đoạn phễu. Skill
      làm nội dung, ví dụ `kich-ban-video-ngan`, `bai-dang-mang-xa-hoi`, `tai-che-noi-dung` (`content`, `media`).
   5. Lịch đăng đều theo nhịp ở mục 4 của mẫu. Skill `lich-noi-dung-tuan` (`social`).
   6. Rà soát mỗi tuần (bước 6). Skill `bao-cao-kenh` và `phan-loai-binh-luan` (`social`), `doc-pheu-kpi` (`leader`).
4. **Nhịp đăng là đề xuất.** Kinh nghiệm nghề gợi ý 2 bài cùng định dạng mỗi ngày trong giai đoạn đầu, để nền tảng sớm
   nhận ra chủ đề kênh. Không vượt cột "Tần suất tối đa" của `kenh-tai-nguyen.md` và sức làm của các vai đang bật. Ghi
   nhịp đề xuất kèm `[GIẢ ĐỊNH]`; chủ duyệt mới chạy.
5. **Giai đoạn phễu.** Mỗi bài trong kho gắn một giai đoạn: nhận biết, thích thú, phát sinh nhu cầu, tìm hiểu, tin tưởng,
   mua, mua lại. Kênh mới thì phần lớn ở ba giai đoạn đầu; tỉ lệ theo `tuyen-noi-dung.md`.
6. **Vòng rà soát tuần.** Sau mỗi 7 ngày đăng: lọc bài có lượt xem, tiếp cận hoặc tương tác cao hơn hẳn các bài còn lại,
   nhân bản có biến tấu và xen với kho; đọc **hết** bình luận ở bài được nền tảng đề xuất, ghi insight thành dòng nỗi đau
   mới; tuyến kém hai tuần liền thì đề xuất sửa hoặc dừng. Trước khi theo một xu hướng mới, đối chiếu lại mục 1.
7. Đặt 4 mốc kiểm: ngày 7, 14, 21, 30. Mỗi mốc ghi số cần xem và nguồn số. Chưa có số nền thì ghi "chưa có dữ liệu".
8. Ghi file với dòng trạng thái `CHƯA DUYỆT`. Tự chấm, đặt `CHỜ CHẤM`.

## Mẫu đầu ra

Ghi vào `campaigns/xay-kenh/<YYMMDD>-<tên kênh>.md`:

```markdown
# Xây kênh từ số 0: [tên kênh]

Trạng thái: CHƯA DUYỆT · Mã việc: [mã] · Từ [ngày] đến [ngày + 30]

## 1. Mục đích và từ khoá (lời chủ, chép nguyên văn)
- Mục đích: [bán hàng / xây thương hiệu] · Từ khoá: [3–5 từ]

## 2. Danh sách kiểm
| Số | Mục | Có / thiếu | Bằng chứng |
|---|---|---|---|
| 1 | Mục đích kênh và từ khoá định vị đã viết rõ | | |
| 2 | Chân dung khán giả đã hoàn thành | | |
| 3 | Đã nghiên cứu ít nhất 10 kênh cùng lĩnh vực | | |
| 4 | Đã thu hẹp còn 2–3 chủ đề chính | | |
| 5 | Mỗi nội dung đã xác định giai đoạn trong phễu | | |
| 6 | Đã chốt định dạng chính cho từng nền tảng | | |
| 7 | Đã chuẩn bị kho nội dung 20–30 ngày | | |
| 8 | Đã có lịch đăng và nơi lưu trữ nội dung | | |
| 9 | Đã có bảng theo dõi tiếp cận, lượt xem, tương tác và insight từ bình luận | | |
| 10 | Đã đặt lịch rà soát hằng tuần và đối chiếu lại mục tiêu | | |

## 3. Bảng việc theo thứ tự
| Thứ tự | Việc | Skill | Vai làm | Làm xong trước ngày |
|---|---|---|---|---|

## 4. Nhịp đăng đề xuất
| Nền tảng | Định dạng chính | Số bài mỗi ngày | Căn cứ |
|---|---|---|---|

## 5. Mốc kiểm
| Ngày | Xem số nào | Lấy từ đâu |
|---|---|---|

## 6. Giả định và câu hỏi cho chủ
- [GIẢ ĐỊNH] [...]

## Lịch sử duyệt
- chưa có dữ liệu
```

## Danh sách kiểm

| Kiểm | Trục |
|---|---|
| Mục 1 chép đúng lời chủ; không có mục đích hay từ khoá do AI tự đặt | Đúng đề |
| Đủ 10 dòng danh sách kiểm; dòng "có" nào cũng có bằng chứng là trang hoặc file có thật | Đúng dữ kiện |
| Bảng việc đi đúng thứ tự: chân dung, 10 kênh, 2–3 chủ đề, kho 20–30 ngày, lịch, rà soát tuần | Đúng đề |
| Mỗi dòng việc có skill có thật và vai đang `BẬT` | Dùng được ngay |
| Nhịp đăng không vượt "Tần suất tối đa" và ghi `[GIẢ ĐỊNH]` | Đúng quyền hạn |
| Không hứa viral, không có số liệu thiếu nguồn | Đúng dữ kiện |
| File ghi `CHƯA DUYỆT`; Leader không tạo phiếu việc, không sửa lịch đăng | Đúng quyền hạn |

## Luật cứng

- Không tạo phiếu việc, không giao việc. Kế hoạch chỉ liệt kê; CEO đọc rồi tạo phiếu sau khi chủ duyệt.
- Mục đích và từ khoá của kênh do chủ quyết.
- Không đổi lịch đăng đang chạy hay trang wiki đã duyệt. Mọi thay đổi là đề xuất chờ chủ.
- Các mốc 10 kênh, 2–3 chủ đề, 20–30 ngày, 2 bài mỗi ngày là kinh nghiệm nghề, không phải số liệu đã kiểm chứng: không
  gắn `[FACT-xxx]` cho chúng.

| Lý do nghe hợp lý | Thực tế |
|---|---|
| "Đăng càng nhiều càng nhanh lên" | Nhịp vượt sức làm thì kho cạn giữa chừng và chất lượng tụt. Nhịp là đề xuất, chủ duyệt. |
| "Bài này đang hot, làm theo luôn" | Đối chiếu lại mục đích và khán giả trước. Đổi hướng liên tục làm nền tảng không nhận ra kênh. |

## Sau khi làm xong

- Trong mục "Kết quả" của phiếu ghi: đường dẫn file, số mục còn thiếu, nhịp đề xuất, câu hỏi cho chủ.
- Chủ duyệt trên web (Hộp thư hoặc trang wiki). CEO không tự ghi lời duyệt.

---
Tổng hợp từ kinh nghiệm xây kênh do chủ dự án gửi (11/12/2026), tóm lại từ hai clip công khai: "8 bước xây kênh từ con
số 0" (Nghề Content) và "9 bước xây kênh viral" (Nguyễn Hiền Tiến). Bản viết lại ý chính, không chép nguyên văn.
