---
name: lich-noi-dung-tuan
description: "Dùng khi lịch tự chạy lich-noi-dung-tuan mở phiên vào cuối tuần, hoặc khi phiếu việc yêu cầu xếp lịch đăng cho tuần tới trên các kênh đang dùng. Skill của vai Social. CEO giao việc này cho social và dùng danh sách kiểm ở đây để chấm, không tự làm."
user-invocable: false
---

# Lịch nội dung tuần

Lịch tuần là bản nháp để chủ duyệt: chỉ xếp thứ đã có nguồn, không thêm bài cho đủ số.

## Khi nào dùng

- Phiếu việc ghi `loai_viec: lich-noi-dung-tuan`.
- Không dùng để viết chú thích cho một bài (skill `goi-dang-da-kenh`) hay chia tỉ lệ các tuyến nội dung (skill `tuyen-noi-dung` của Leader).

## Đầu vào bắt buộc

| Cần có | Lấy ở đâu |
|---|---|
| Tuần cần xếp | Phiếu việc. Không ghi thì là tuần kế tiếp, thứ Hai đến Chủ nhật, số tuần theo ISO |
| Kênh đang dùng và tần suất tối đa của từng kênh | `wiki/kenh-tai-nguyen.md`, mục 1 |
| Mục tiêu đang chạy | `campaigns/muc-tieu-okr.md`, mục "Đang chạy" |
| Ít nhất một thành phẩm đã duyệt chưa đăng, hoặc một ý tưởng trạng thái "mới" | Phiếu trong `tasks/` có lời duyệt ở mục "Chủ duyệt", mã việc chưa có dòng "đã đăng" trong lịch; `campaigns/y-tuong-inbox.md` |
| Tuyến nội dung, tỉ lệ từng tuyến, chủ đề không làm | `wiki/tuyen-noi-dung.md`, mục 1 và mục 3 |
| Nội dung đã có trong 30 ngày | Các bảng tuần cũ của lịch; cột "Đã làm nội dung ngày" ở mục 2 của `wiki/khach-hang.md` |

Thiếu một trong bốn dòng đầu: đặt phiếu `KẸT`, ghi thiếu gì, dừng.

## Các bước

1. Tính số chỗ của tuần: mỗi kênh tối đa bằng cột "Tần suất tối đa".
2. Xếp trước thành phẩm đã duyệt chưa đăng, ghi mã việc. Một mã việc đăng nhiều kênh thì mỗi kênh một dòng, và tính là một nội dung.
3. Còn chỗ: lấy ý tưởng "mới" trong inbox, trước hết là ý tưởng trùng sản phẩm, chiến dịch hoặc nỗi đau nêu trong mục tiêu đang chạy. Cột "Mã việc" ghi "cần mở việc".
4. Bỏ ý tưởng có nỗi đau đã có nội dung trong 30 ngày trước ngày đăng dự kiến, và ý tưởng thuộc mục 3 "Chủ đề không làm" của trang tuyến.
5. Ghi mã tuyến và mã nỗi đau ở đầu ô nội dung khi tra được. Đếm dòng theo tuyến, so với cột "Tỉ lệ": tuyến thừa quá một dòng thì bớt, để tuần sau; tuyến hoặc mục tiêu thiếu bài thì thêm dòng, ô nội dung ghi `chưa có dữ liệu`, ghi vào phiếu cần việc gì. Trang tuyến còn `chưa có dữ liệu`: bỏ phép đếm, ghi vào phiếu cần `leader` lập tuyến.
6. Đánh dấu `[bán]` ở đầu ô nội dung của bài bán hàng trực tiếp, là bài có giá, khuyến mãi hoặc lời mời mua. Số dòng `[bán]` vượt một nửa tổng số dòng: bỏ bớt dòng `[bán]` xếp sau cùng, ghi vào phiếu là để tuần sau.
7. Xếp ngày và giờ. Giờ lấy từ cột "Giờ đăng tốt". Cột đó ghi `chưa có dữ liệu`: xếp xen kẽ 12:00 và 20:00, ghi kèm nhãn `[GIẢ ĐỊNH]`. Không xếp hai dòng cùng kênh, cùng ngày, cùng giờ.
8. Ngày lễ, sự kiện, khuyến mãi: chỉ ghi khi có trong `muc-tieu-okr.md` hoặc trong một file của `campaigns/chien-dich/`.
9. Cột "Trạng thái": dòng có mã việc đã duyệt ghi "đã duyệt", dòng "cần mở việc" ghi "nháp". Cột "Link sau khi đăng" để trống.
10. Ghi bảng tuần mới vào `campaigns/lich-noi-dung.md`, ngay trên bảng tuần gần nhất, tiêu đề ghi "trạng thái: nháp". Trang còn bảng mẫu thì thay bảng mẫu. Không sửa, không xoá bảng tuần cũ. Sửa dòng "Cập nhật" ở đầu trang.
11. Ghi tóm tắt theo mẫu vào mục "Kết quả" của phiếu, tự chấm, đặt `CHỜ CHẤM`.

## Mẫu đầu ra

Bảng tuần ghi vào `campaigns/lich-noi-dung.md`, giữ đúng 8 cột của trang:

```markdown
## Tuần [YYYY]-W[số tuần], trạng thái: nháp

| Ngày | Giờ | Kênh | Dạng | Nội dung, một dòng | Mã việc | Trạng thái | Link sau khi đăng |
|---|---|---|---|---|---|---|---|
| [YYYY-MM-DD] | [HH:mm, kèm `[GIẢ ĐỊNH]` khi chưa có số liệu] | [kênh] | [dạng] | [`[bán]` nếu có] [mã tuyến] [mã nỗi đau] [chủ đề]: [ý chính] | [mã việc hoặc "cần mở việc"] | [nháp hoặc đã duyệt] | |
```

Tóm tắt ghi vào mục "Kết quả" của phiếu, mục nào không có thì ghi "Không có":

```markdown
- Lịch tuần [YYYY]-W[số tuần] trong `campaigns/lich-noi-dung.md`, trạng thái nháp.
- Tổng số dòng: [số]. Dòng `[bán]`: [số].
- Theo tuyến: [mã tuyến: số dòng, tỉ lệ], hoặc "trang tuyến chưa có dữ liệu".
- Dòng "cần mở việc": [ngày, kênh, ý tưởng ở dòng nào của inbox].
- Để tuần sau: [mã việc hoặc ý tưởng, lý do].
```

## Kế hoạch fanpage: `lo-bai.json`

Khi phiếu hoặc lệnh của bước `lap-ke-hoach` (thứ Sáu 07:00) yêu cầu lô bài cho Trang Facebook, kết quả phải là một tệp
`campaigns/tuan-<thứ Hai, YYYY-MM-DD>/lo-bai.json` của tuần sau, ngoài (hoặc thay cho) bảng tuần trong `lich-noi-dung.md`. Dạng tệp:

```json
{"bai": [{
  "ma_bai": "T1221-01",
  "gio_dang": "2026-12-21T11:30:00+07:00",
  "loai": "anh-san-pham",
  "mau": "vang",
  "vi_sao": "Một câu tiếng Việt thường ngày: vì sao có bài này, căn cứ ở đâu",
  "chu_thich": "Nội dung đăng, đã qua kiểm lỗi tiếng Việt",
  "tep": ["campaigns/tuan-2026-12-21/T1221-01/anh-1.jpg"],
  "co_ai": false,
  "co_nguoi_ai": false,
  "ma_phieu": "261219-01"
}]}
```

- Đúng 6 bài theo tuần mẫu của `docs/27-thiet-ke-fanpage-tu-chay.md`: Thứ Hai 11:30 ảnh sản phẩm (vàng), Thứ Ba 20:00 video lai (vàng), Thứ Tư 11:30 câu hỏi hoặc mẹo (xanh), Thứ Năm 20:00 video mẹo (xanh), Thứ Sáu 11:30 hàng về hoặc ưu đãi (đỏ, đúng 1 bài mỗi tuần), Chủ nhật 20:00 video hậu trường (xanh). Giờ chỉnh theo số liệu thật của Trang khi đã có.
- Mỗi bài có đủ `ma_bai`, `gio_dang` (ISO có `+07:00`), `loai`, `mau`, `vi_sao`, `chu_thich`, `tep`, `co_ai`, `co_nguoi_ai`, `ma_phieu`. Thiếu một khoá là lô hỏng, chủ không thấy được.
- `vi_sao` bằng tiếng Việt thường ngày, nêu căn cứ có thật; chưa có số liệu thì viết "chưa có số liệu".
- `mau` do bạn đề xuất nhưng máy tự ép lại: bài có giá, ưu đãi hay người do AI tạo luôn đỏ. Đừng hạ màu.
- `co_ai` là true khi bài có ảnh hoặc clip do AI tạo. Chú thích của bài `co_ai` bắt buộc có dòng "Video có sử dụng AI"; thiếu thì cổng đăng từ chối.
- `tep` là đường dẫn từ thư mục công ty. Video thì bản gốc `final.mp4` (không nén), tối đa 300 MB mỗi tệp. Lúc lập kế hoạch có thể chưa có tệp; bước `san-xuat` làm.
- Không sửa `chu_thich` hay `tep` của bài chủ đã duyệt: sửa là mất lời duyệt.
- Phiếu việc làm ra bài (mã ghi ở `ma_phieu`) CEO mở KHÔNG bật `requires_ceo_approval`, và không viết đề xuất vào `ops/DECISIONS.md` cho bài: chủ đồng ý từng bài ở trang Tuần này, đó là lời duyệt đăng. Khi chủ đã quyết mọi bài của phiếu, phiếu tự sang `done`; đề xuất gắn với phiếu (nếu có) không được tính là đã duyệt.
- `ma_phieu` chỉ ghi mã phiếu thật đã làm ra bài đó, không ghi mã phiếu của việc khác.
- Lô có thể đã có bài lẻ (khoá `"bai_le": true`, do CEO hoặc trưởng phòng thêm bằng công cụ `them_bai_le`): giữ nguyên từng chữ, không sửa, không xoá; 6 bài kế hoạch ghi nối vào sau với mã kế tiếp. Bài lẻ không tính vào 6 bài.

## Danh sách kiểm

| Kiểm | Trục |
|---|---|
| Bảng tuần mới nằm trên bảng tuần cũ, tiêu đề ghi "trạng thái: nháp", đủ 8 cột của trang | Đúng đề |
| Số dòng mỗi kênh không vượt "Tần suất tối đa"; số dòng `[bán]` không quá một nửa tổng số dòng | Đúng đề |
| Số dòng của từng tuyến lệch cột "Tỉ lệ" không quá một dòng, hoặc phiếu ghi trang tuyến chưa có dữ liệu | Đúng đề |
| Không nỗi đau nào trùng nội dung đã có trong 30 ngày trước đó | Đúng đề |
| Mỗi mã việc tra được trong `tasks/`; mỗi dòng "cần mở việc" chỉ ra được dòng nguồn trong inbox | Đúng dữ kiện |
| Ngày lễ, sự kiện, khuyến mãi trong lịch đều có trong mục tiêu hoặc kế hoạch chiến dịch | Đúng dữ kiện |
| Giờ không lấy từ cột "Giờ đăng tốt" đều mang nhãn `[GIẢ ĐỊNH]` | Đúng dữ kiện |
| Dòng nào cũng đủ ngày, giờ, kênh, dạng; không có hai dòng cùng kênh, cùng ngày, cùng giờ | Dùng được ngay |
| Dạng tệp `lo-bai.json` có đủ 6 bài kế hoạch (không tính bài lẻ, bài lẻ còn nguyên), mỗi bài đủ 10 khoá, `vi_sao` và `mau` có giá trị; bài `co_ai` có dòng "Video có sử dụng AI" | Dùng được ngay |
| Không dòng nào ghi "đã duyệt" khi phiếu của nó chưa có lời duyệt; bảng tuần cũ còn nguyên | Đúng quyền hạn |

## Ví dụ đạt

Thương hiệu hư cấu Rang Sớm, chưa có số liệu giờ đăng.

| Ngày | Giờ | Kênh | Dạng | Nội dung, một dòng | Mã việc | Trạng thái | Link sau khi đăng |
|---|---|---|---|---|---|---|---|
| 2026-12-01 | 20:00 `[GIẢ ĐỊNH]` | TikTok | Video dọc | T1 ND-01 Cà phê thơm ba hôm rồi nhạt: 3 việc làm được ngay | 261129-01 | đã duyệt | |
| 2026-12-04 | 12:00 `[GIẢ ĐỊNH]` | TikTok | Video dọc | T2 ND-02 Pha hôm chua hôm đắng: sai ở đâu | cần mở việc | nháp | |
| 2026-12-05 | 20:00 `[GIẢ ĐỊNH]` | Fanpage Facebook | Bài chữ | `[bán]` T3 ND-03 Mua một ký dùng không kịp: gói "Mỗi tuần một mẻ" | cần mở việc | nháp | |

Đạt vì: 3 dòng, 1 dòng `[bán]`, mỗi tuyến một dòng; giờ chưa có số liệu đều mang nhãn; dòng chưa có việc ghi "cần mở việc".

## Ví dụ không đạt

> Hai dòng cùng TikTok, cùng 2026-12-01 20:00: "Sale 12.12 giảm 30% toàn bộ" và "Mua 2 tặng 1". Ô mã việc để trống, trạng thái ghi "đã duyệt".

Không đạt vì: cả hai dòng là bài bán hàng; "12.12", "giảm 30%", "mua 2 tặng 1" không có trong mục tiêu hay kế hoạch chiến dịch; hai dòng trùng kênh, ngày, giờ; ghi "đã duyệt" khi chưa có phiếu.

## Luật cứng

- Không mở việc, không đổi cột "Trạng thái" trong inbox. Dòng chưa có việc ghi "cần mở việc"; CEO mở.
- Không hẹn giờ đăng, không báo người vận hành, không tự đổi tiêu đề tuần thành "đã duyệt".
- Không tự đổi tỉ lệ của tuyến. Thấy cần đổi thì ghi đề xuất vào phiếu.

| Lý do nghe hợp lý | Thực tế |
|---|---|
| "Tuần còn trống, thêm vài bài cho đều" | Bài không có nguồn thì không ai duyệt. Ghi `chưa có dữ liệu` và nêu cần việc gì. |
| "Sắp tới ngày lễ, ai cũng đăng" | Chưa có trong mục tiêu hay chiến dịch thì chỉ ghi đề xuất vào phiếu. |

## Sau khi làm xong

- Trả lời CEO danh sách dòng "cần mở việc" để CEO mở phiếu.
- Chủ duyệt lịch qua CEO và CEO giao lại phiếu: đổi tiêu đề tuần thành "trạng thái: đã duyệt".

---
Phỏng theo `01-lich-noi-dung` của minhnv0807/ai-business-skills, giấy phép MIT. Xem `THIRD-PARTY-NOTICES.md`.
