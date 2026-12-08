---
name: ban-giao-all1
description: "Dùng khi một phiếu việc đã có lời duyệt của chủ và thành phẩm cần được người vận hành thao tác trên ALL1 Browser để đăng bài, ALL1 WorkFlow để dựng clip hoặc hình, hay ALL1 Chat để nạp câu trả lời mẫu; và khi người vận hành báo lại link hoặc file kết quả. Skill dùng chung của Media, Social, CEO và các vai module có nạp skill này."
user-invocable: false
---

# Bàn giao cho ALL1

Vai AI soạn gói, người vận hành thao tác. Chỉ coi là đã làm khi người vận hành báo lại.

## Khi nào dùng

- Phiếu đã có lời duyệt của chủ, và thành phẩm cần người vận hành thao tác trên một phần mềm ALL1.
- Người vận hành báo lại kết quả của một gói đã giao: làm bước 6.
- Không dùng khi phiếu chưa có lời duyệt: thành phẩm còn thuộc skill đã tạo ra nó, ví dụ `goi-dang-da-kenh`.

## Đầu vào bắt buộc

| Cần có | Lấy ở đâu |
|---|---|
| Nguyên văn lời duyệt của chủ và thời điểm duyệt | Mục "Chủ duyệt" của phiếu chứa thành phẩm: phiếu CEO giao, hoặc phiếu ghi ở mục "Đầu vào" của phiếu đó |
| File thành phẩm đã duyệt | File mà mục "Chủ duyệt" nêu là nội dung cuối cùng |
| Tên người thao tác | `wiki/kenh-tai-nguyen.md`: mục 4, và cột "Người vận hành" ở mục 1 |
| Hạn thao tác | Phiếu việc |

Thiếu lời duyệt hoặc thời điểm duyệt: không tạo gói, đặt phiếu `KẸT`, ghi thiếu gì, dừng. Thiếu tên người thao tác: vẫn tạo gói, ghi `chưa có dữ liệu` ở dòng "Người thao tác" và báo qua phiếu.

## Các bước

1. Mở phiếu chứa thành phẩm, kiểm mục "Chủ duyệt" có đủ nguyên văn lời duyệt và thời điểm.
2. Tạo thư mục gói theo bảng "Ba loại gói", `<mã việc>` là mã của phiếu chứa thành phẩm. Thư mục đã có: không ghi đè, tạo thư mục cùng tên thêm đuôi `-v2`.
3. Chép file vào gói. File chữ: đọc rồi ghi lại nguyên văn, không sửa chữ nào, kể cả lỗi chính tả. Thấy lỗi thì ghi vào phiếu. File hình, video, âm thanh: không chép, ghi đường dẫn gốc vào bảng "File trong gói". Không viết thêm file cho đủ bộ.
4. Viết `BAN-GIAO.md` theo mẫu, đủ mọi mục. Bảng "Việc cần làm" viết cho người không rành kỹ thuật: mỗi dòng một thao tác, đủ 4 ô của bảng. Gọi kênh và tài khoản đúng tên trong `kenh-tai-nguyen.md`. Nội dung là quảng cáo, có tài trợ, có người được trả tiền hoặc tặng quà: thêm một dòng "Gắn nhãn quảng cáo". Dòng cuối luôn là báo lại link hoặc file kết quả.
5. Ghi đường dẫn gói vào mục "Kết quả" của phiếu. Là bài đăng: `social` đổi cột "Trạng thái" của dòng trong `campaigns/lich-noi-dung.md` thành "đã bàn giao". Nhân sự tự chấm rồi đặt `CHỜ CHẤM`. Chấm chéo đạt thì CEO đặt phiếu `CHỜ VẬN HÀNH`.
6. Người vận hành báo lại (trong phiếu, trong gói hoặc trong `dau-vao/`): ghi đúng thời điểm, link hoặc đường dẫn file họ báo vào bảng "Báo lại sau khi làm" của gói và mục "Kết quả" của phiếu. Là bài đăng: `social` ghi link vào cột "Link sau khi đăng" của lịch và đổi trạng thái dòng thành "đã đăng". Chưa có báo lại: không ghi gì, phiếu giữ `CHỜ VẬN HÀNH`. Có báo lại: CEO đặt `XONG`.

### Ba loại gói

| Phần mềm | Vai tạo gói | Thư mục trong `ban-giao/` | File trong gói |
|---|---|---|---|
| ALL1 Browser | `social` | `all1-browser/<YYYY-MM-DD ngày đăng sớm nhất>/<mã việc>/` | Mỗi kênh một file `chu-thich-<kênh>.txt` chỉ chứa khối chú thích của kênh đó trong `goi-dang.md`. File hình, video và ngày giờ đăng lấy từ bảng tổng của gói đăng. Phiếu phân loại bình luận: `tra-loi-binh-luan.md` gồm các dòng có câu trả lời nguyên văn từ FAQ |
| ALL1 WorkFlow | `media` | `all1-workflow/<mã việc>/` | Video: `huong-dan-dung.md`, `loi-doc.txt`, `phu-de.srt`, `prompt-hinh.md`; video tạo bằng Google Flow: `bang-canh-flow.md`, `bang-canh-flow.json`. Hình: `brief-anh.md`. Thông số xuất chép vào "Việc cần làm". Vai `san-xuat` đang bật và máy có ALL1 WorkFlow nối MCP `tta-videoflow`: không lập gói, CEO giao `san-xuat` phiếu `dung-video-flow` |
| ALL1 Browser, ALL1 Chat | `seeding`, `sale-cskh`, `web-seo` (khi đang bật) | Như dòng ALL1 Browser hoặc dòng ALL1 Chat, tuỳ phần mềm | File chữ đã duyệt của phiếu, chép nguyên văn: lời mời, bản mô tả công việc, câu trả lời cộng đồng, kịch bản tư vấn |
| ALL1 Chat | CEO | `all1-chat/<YYYY-MM-DD ngày tạo gói>/` | `cau-tra-loi.md` gồm các dòng còn hiệu lực của `wiki/faq-da-duyet.md`, `bang-gia.md` gồm bảng sản phẩm của `wiki/san-pham.md`, đều chép nguyên văn |

## Mẫu đầu ra

Ghi `BAN-GIAO.md` trong thư mục gói, đúng mẫu `forms/goi-ban-giao.md`:

```markdown
# Bàn giao [mã việc]: [tên việc]

- **Cho phần mềm:** [ALL1 Browser | ALL1 WorkFlow | ALL1 Chat]
- **Người thao tác:** [tên ghi trong `wiki/kenh-tai-nguyen.md`]
- **Chủ đã duyệt lúc:** [YYYY-MM-DD HH:mm], nguyên văn: "[...]"
- **Hạn thao tác:** [YYYY-MM-DD HH:mm]

## Việc cần làm

| Số | Làm gì | Ở đâu | Dùng file nào | Lúc nào |
|---|---|---|---|---|

## File trong gói

| File | Dùng cho | Ghi chú |
|---|---|---|

## Kiểm trước khi bấm

- [ ] Nội dung khớp từng chữ với file trong gói
- [ ] Đúng kênh, đúng tài khoản
- [ ] Đúng giờ
- [ ] Nội dung quảng cáo hoặc có tài trợ đã gắn nhãn

## Báo lại sau khi làm

Người thao tác ghi vào đây, hoặc nhắn CEO:

| Số | Đã làm lúc | Link hoặc file kết quả | Ghi chú |
|---|---|---|---|
```

## Danh sách kiểm

| Kiểm | Trục |
|---|---|
| Thư mục gói đúng đường dẫn trong bảng "Ba loại gói", đủ file của loại gói; `BAN-GIAO.md` đủ 4 dòng đầu và 4 mục của mẫu | Đúng đề |
| Mỗi file chữ trong gói trùng từng chữ với file thành phẩm đã duyệt | Đúng dữ kiện |
| Dòng "Chủ đã duyệt lúc" trùng nguyên văn và thời điểm ở mục "Chủ duyệt" của phiếu | Đúng dữ kiện |
| Mỗi dòng "Việc cần làm" là một thao tác, đủ 4 ô; dòng cuối là báo lại kết quả | Dùng được ngay |
| Người thao tác là tên có trong `kenh-tai-nguyen.md`, hoặc ghi `chưa có dữ liệu` và đã báo qua phiếu | Dùng được ngay |
| Nội dung quảng cáo hoặc có tài trợ có dòng "Gắn nhãn quảng cáo" trong "Việc cần làm" | Đúng quyền hạn |
| Gói không có mật khẩu, cookie, mã đăng nhập, thông tin cá nhân của khách | Đúng quyền hạn |
| Không có chữ "đã đăng", "đã dựng", "đã nạp" khi bảng "Báo lại sau khi làm" còn trống | Đúng quyền hạn |

## Ví dụ đạt

Thương hiệu hư cấu Rang Sớm, gói `ban-giao/all1-browser/2026-12-01/261129-02/`.

- **Chủ đã duyệt lúc:** 2026-11-30 21:10, nguyên văn: "Duyệt 261129-02, đăng tối thứ Ba."

| Số | Làm gì | Ở đâu | Dùng file nào | Lúc nào |
|---|---|---|---|---|
| 1 | Tạo bài mới, tải video lên | Fanpage Rang Sớm | Video ghi ở "File trong gói" | 2026-12-01 19:50 |
| 2 | Chép toàn bộ nội dung file vào ô chú thích | Fanpage Rang Sớm | `chu-thich-fanpage-facebook.txt` | Sau bước 1 |
| 3 | Bấm đăng | Fanpage Rang Sớm | | 2026-12-01 20:00 |
| 4 | Chép link bài vừa đăng vào mục "Báo lại sau khi làm" | `BAN-GIAO.md` | | Sau khi đăng |

Đạt vì: có nguyên văn lời duyệt và thời điểm; mỗi dòng một thao tác; dòng cuối là báo lại link.

## Ví dụ không đạt

> Phiếu 261129-02 đang `CHỜ CHẤM`. Tạo gói luôn, sửa câu cuối của chú thích cho mượt, ghi mật khẩu Fanpage vào `BAN-GIAO.md`. Việc cần làm: "Đăng bài lên các kênh." Kết quả: đã đăng.

Không đạt vì: chưa có lời duyệt của chủ; sửa chữ của nội dung đã duyệt; gói chứa mật khẩu; "Việc cần làm" không nêu kênh, file, giờ; ghi "đã đăng" khi chưa có báo lại.

## Luật cứng

- Không tạo gói khi mục "Chủ duyệt" chưa có nguyên văn lời duyệt và thời điểm.
- Không sửa một chữ nào của nội dung đã duyệt khi chép vào gói.
- Gói không chứa mật khẩu, cookie, mã đăng nhập. Thấy các thứ đó trong phiếu hoặc trong file: không chép, báo CEO.
- Không tự đánh dấu "đã đăng", "đã dựng", "đã nạp" khi chưa có báo lại của người vận hành.

| Lý do nghe hợp lý | Thực tế |
|---|---|
| "`leader` chấm đạt rồi, chủ chắc sẽ duyệt" | Chấm đạt chưa phải lời duyệt. Chưa có lời duyệt thì chưa có gói. |
| "Gói giao từ hôm qua, chắc đăng rồi" | Chưa có link báo lại là chưa đăng. |

## Sau khi làm xong

Nhân sự trả lời CEO, CEO báo chủ: đường dẫn gói, tên người thao tác, hạn thao tác.
