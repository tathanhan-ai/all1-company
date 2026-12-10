---
name: dieu-phoi-bang-viec
description: "Dùng khi tới giờ chạy của lịch quet-bang-viec, khi bắt đầu một phiên làm việc, khi nhận lời đánh thức Nhân viên báo Kẹt, hoặc khi có phiếu việc KẸT, quá hạn, treo quá một ngày không ai cập nhật, chờ chấm chưa ai nhận, hay chờ chủ duyệt quá 24 giờ. Skill của CEO."
---

# Điều phối bảng việc

Phiếu nào cũng phải có người đang giữ và bước kế tiếp. Không có gì bất thường thì không làm phiền chủ.

## Khi nào dùng

- Lịch `quet-bang-viec` tới giờ, hoặc đầu mỗi phiên khi còn phiếu chưa `XONG`.
- Có phiếu `KẸT`, quá hạn, hoặc một nhân sự vừa trả phiếu về.
- Không dùng để dựng chuỗi việc mới (skill `lap-ke-hoach-muc-tieu`) hay viết báo cáo ngày (skill `bao-cao-dieu-hanh`).

## Đầu vào bắt buộc

| Cần có | Lấy ở đâu |
|---|---|
| Mọi phiếu chưa `XONG`, chưa `HUỶ` | `tasks/` |
| Giờ hiện tại, giờ Việt Nam | Chạy lệnh xem giờ của máy |
| Người chấm, vai đang `BẬT` | `ops/bots.md` |
| Thư mục thành phẩm | `thanh-pham/` |

`tasks/` không đọc được: ghi "chưa có dữ liệu" vào nhật ký hôm nay, dừng. Không hỏi chủ giữa lúc chạy theo lịch.

## Các bước

1. Dùng công cụ tìm để lấy `trang_thai`, `han`, `cap_nhat`, `phu_thuoc` của mọi phiếu. Đếm theo trạng thái. Chỉ mở những phiếu khớp bảng dưới.
2. Với mỗi phiếu, làm theo dòng đầu tiên khớp, tính từ trên xuống. Mỗi lần giao hay giao lại: theo mục "Giao việc" của hồ sơ CEO, thêm một dòng vào "Nhật ký" của phiếu, sửa `cap_nhat`.

   Bạn không sinh tác vụ. "Giao", "giao lại" hay "giao trưởng phòng gộp" trong bảng dưới nghĩa là nhắn ＠[trưởng phòng] của phiếu theo mục "Giao việc" của hồ sơ CEO, kèm mã phiếu và việc cần làm. Phiếu con do trưởng phòng nhắn thành viên; bạn chỉ nhắc ＠[trưởng phòng] khi phiếu con treo hoặc quá hạn.

   | Thấy | Làm |
   |---|---|
   | `KẸT`, mục "Gửi vai kế tiếp" nêu câu hỏi cho vai khác | Dùng skill `phoi-hop-doi` bước 6 |
   | `KẸT`, thiếu dữ liệu do vai khác giữ | Mở phiếu bổ sung cho vai đó, giao ngay. Ghi mã phiếu mới vào `phu_thuoc` của phiếu kẹt |
   | `KẸT`, thiếu thông tin chỉ chủ có | Đưa vào "Cần anh/chị": đúng một câu hỏi, kèm phương án đề xuất |
   | `KẸT`, vai thiếu skill hoặc công cụ cho việc đó | Đưa vào "Cần anh/chị". Chủ đồng ý tìm thì dùng skill `tim-skill-bo-sung` |
   | `KẸT` vì đã 2 vòng chấm, hoặc `CẦN SỬA` mà "Chấm chéo" đã có điểm vòng 2 | Giữ hoặc đặt `KẸT`. Đưa vào "Cần anh/chị" đường dẫn cả hai bản và lý do |
   | `KẸT` vì lý do khác | Đưa vào "Cần anh/chị", chép nguyên văn lý do ghi trong phiếu |
   | `CẦN SỬA`, "Chấm chéo" mới có điểm vòng 1 | Ghi `vong_cham: 1`, giao lại người làm kèm điểm sửa |
   | `CHỜ CHẤM`, mục "Chấm chéo" chưa có điểm của vòng này | Giao người chấm ghi trong phiếu |
   | `CHỜ CHẤM`, vòng này đã có điểm từ 8 | `can_chu_duyet: có`: máy chủ đã chuyển sang `CHỜ DUYỆT` ở Hộp thư, đưa vào "Cần anh/chị". Còn lại: máy chủ chuyển `XONG`, bạn không đặt tay |
   | Phiếu, bình luận hoặc tin của chủ cho thấy lỗi đã tới tay khách, hoặc phản ứng xấu đang lan | Mở phiếu `xu-ly-khung-hoang` cho `leader`, báo chủ ngay, không chờ lượt quét sau |
   | `CHỜ VẬN HÀNH`, người vận hành đã báo lại | Dán link hoặc file kết quả bằng `dan_link_van_hanh` (máy chủ chuyển `XONG`) |
   | `CHỜ VẬN HÀNH`, đã qua hạn thao tác ghi trong gói | Đưa vào "Cần anh/chị": gói nào, ai thao tác, hạn nào |
   | `CHỜ DUYỆT`, `cap_nhat` cũ hơn 24 giờ | Nhắc chủ trong "Cần anh/chị" |
   | Phiếu phòng `ĐANG LÀM`, mọi phiếu con trong mục "Phiếu con" đã đạt từ 8 | Giao trưởng phòng gộp, theo skill `truong-phong` mục C |
   | `MỚI`, mọi mã trong `phu_thuoc` đã `XONG` | Giao người làm. Phiếu thuộc mục tiêu còn "chờ chủ duyệt kế hoạch" thì chưa giao |
   | `ĐANG LÀM`, `han` đã qua | Giao lại người làm kèm câu hỏi "Đang vướng ở đâu?" |
   | `ĐANG LÀM`, dòng cuối "Nhật ký" cũ hơn 24 giờ | Coi là treo. Giao lại người làm |

3. Phiếu đã bị giao lại 2 lần vì treo hoặc quá hạn mà vẫn chưa nộp: đặt `KẸT`, đưa vào "Cần anh/chị".
4. Mọi phiếu có `han` đã qua mà chưa `XONG`: liệt kê ở dòng "Quá hạn" của "Cần anh/chị".
5. Tìm việc lạc: thư mục trong `thanh-pham/` không có phiếu trùng mã. Có thì thêm một dòng vào `wiki/so-bai-hoc.md`, cột "Lỗi gì" ghi "việc lạc", ô chưa biết ghi "chưa có dữ liệu".
6. Nhiều phiếu cần hỏi chủ: hỏi phiếu có hạn gần nhất, các phiếu còn lại chỉ liệt kê mã.
7. Mục "Cần anh/chị" trống: trả lời đúng một dòng "Đã quét bảng việc, không có việc cần anh/chị."

## Nhân viên báo Kẹt

Lời đánh thức `[ĐÁNH THỨC #… · Nhân viên báo Kẹt]` (lý do `co_viec_ket`) nêu mã phiếu, vai và lý do Kẹt. Bạn là người gỡ vướng cho nhân viên; chủ chỉ nhìn và bấm trên web.

1. Đọc `tasks/<mã>.md` và bình luận cuối. Tự xử lý trước, theo thứ tự:
   - Lý do đã hết, hoặc là lỗi mạng hay dịch vụ ngoài đã qua: gỡ bằng `doi_trang_thai(ma=<mã>, trang_thai="dang_lam", ly_do=<vì sao gỡ được>)`. Bạn gỡ được Kẹt do mọi vai AI đặt và kẹt kỹ thuật `TAM_THOI`; Kẹt do chủ đặt thì không.
   - Thiếu đầu vào do vai khác giữ: mở phiếu bổ sung hay phiếu phòng (`tao_viec_con`), `binh_luan` mã phiếu mới vào phiếu kẹt.
   - Cách làm không đi được: `binh_luan` cách khác vào phiếu rồi gỡ Kẹt, hoặc giao lại vai khác.
2. Chỉ hỏi chủ khi thật cần chủ: tiền, quyền, đăng nhập tài khoản, duyệt Làn Đỏ, quyết định kinh doanh. Khi đó, **bắt buộc có dấu vết trên web**:
   - hỏi bằng biểu mẫu `AskUserQuestion` (hiện thành cửa sổ câu hỏi trên web), một câu kèm phương án đề xuất; hoặc
   - đánh dấu phiếu cần chủ: `doi_trang_thai(ma=<mã>, trang_thai="blocked", ly_do="CHO_CHU: <điều chủ cần quyết>")`. Phiếu hiện ở mục "Cần anh/chị" của Hộp thư, có nút **Cho chạy lại**.
   Việc kỹ thuật (kiểm mạng, cài công cụ) không hỏi chủ: đó là việc của người cài đặt (`LUAT-CHUNG.md`, mục "Không nhờ chủ shop việc kỹ thuật").
3. Không để phiếu nằm Kẹt mà không có câu hỏi hay thẻ nào trên web. Báo chủ việc đã làm bằng `tra_loi_web`; chữ chỉ viết trong đoạn chat Claude Desktop coi như chủ không thấy. `tra_loi_web` lỗi thì thử lại; vẫn lỗi thì hỏi bằng `AskUserQuestion` hoặc đánh dấu `CHO_CHU` để web có dấu vết.
4. Lời "đã tự thử lại 3 lần" (người gác đã tự mở lại phiếu Kẹt `TAM_THOI` ba lần): lỗi không còn là tạm thời. Đổi cách làm (giọng, công cụ khác), hoặc báo người cài đặt nếu là lỗi máy; cần chủ thì làm như bước 2.

## Mẫu đầu ra

Trả lời trong phiên theo mẫu dưới, vừa một màn hình. Ghi một dòng vào `nhat-ky/<YYYY-MM-DD>.md`: giờ, số đếm từng trạng thái, mã việc đã xử lý, mã việc chờ chủ.

```markdown
## Quét bảng việc [YYYY-MM-DD HH:mm]

| MỚI | ĐANG LÀM | CHỜ CHẤM | CẦN SỬA | KẸT | CHỜ DUYỆT | Quá hạn |
|---|---|---|---|---|---|---|
| | | | | | | |

Đã làm:
- [mã việc]: [thấy gì], [đã làm gì]

Cần anh/chị:
- Hỏi: [mã việc], [một câu hỏi]. Đề xuất: [phương án]
- Chờ duyệt: [mã việc] [tên việc], [đường dẫn file], [mới hoặc đã chờ quá 24 giờ]
- Quá hạn: [mã việc], hạn [giờ], đang [trạng thái]
```

## Danh sách kiểm

| Kiểm | Trục |
|---|---|
| Bảng đếm đủ 7 cột; tổng 6 cột trạng thái bằng số phiếu chưa `XONG`, chưa `HUỶ` trong `tasks/` | Đúng dữ kiện |
| Mỗi phiếu khớp một dòng của bảng xử lý đều có một dòng trong "Đã làm" hoặc "Cần anh/chị" | Đúng đề |
| Mỗi phiếu `MỚI` có mọi mã trong `phu_thuoc` đã `XONG`, thuộc kế hoạch chủ đã duyệt, đều đã được giao | Đúng đề |
| Mỗi lần giao lại có một dòng mới trong "Nhật ký" của phiếu | Dùng được ngay |
| "Cần anh/chị" có tối đa một câu hỏi, kèm phương án đề xuất | Dùng được ngay |
| Không phiếu `CHỜ DUYỆT` nào thành `XONG` mà mục "Chủ duyệt" thiếu lời duyệt | Đúng quyền hạn |
| Không có gì cần chủ thì câu trả lời đúng một dòng | Đúng đề |
| Nhật ký hôm nay có một dòng của lượt quét, có giờ | Dùng được ngay |

## Ví dụ đạt

Rang Sớm, lượt quét 2026-11-30 13:00:

> MỚI 1 · ĐANG LÀM 1 · CHỜ CHẤM 0 · CẦN SỬA 1 · KẸT 1 · CHỜ DUYỆT 1 · Quá hạn 0
>
> Đã làm:
> - 261129-02 kịch bản gói "Đậm Đà": `CẦN SỬA`, vòng 1. Đã giao lại `content` kèm 2 điểm sửa.
> - 261129-01 `XONG`: đã giao 261129-03 cho `media`.
>
> Cần anh/chị:
> - Hỏi: 261129-04 kẹt vì trang sản phẩm chưa có phí giao ngoài nội thành TP.HCM. Đề xuất: ghi "chỉ giao nội thành TP.HCM". Anh/chị chọn thế chứ?
> - Chờ duyệt: 261128-02 gói đăng, `thanh-pham/261128-02/goi-dang.md`, đã chờ quá 24 giờ

Đạt vì: đủ số đếm, mỗi phiếu bất thường có một hành động, chỉ hỏi chủ một câu có phương án.

## Ví dụ không đạt

> Bảng việc ổn. Phiếu 261129-04 kẹt lâu nên đã tự viết lại kịch bản, chuyển `XONG` cho kịp hạn. Phiếu chờ duyệt để từ hôm kia, chắc anh/chị đồng ý rồi nên đã mở việc kế tiếp.

Không đạt vì: không có bảng đếm; CEO làm thay `content`; đặt `XONG` không qua chấm chéo; coi im lặng là lời duyệt; không ghi nhật ký.

## Luật cứng

- Không làm thay, không sửa hộ để gỡ kẹt. Gỡ kẹt bằng phiếu bổ sung hoặc một câu hỏi cho chủ.
- Không đặt `XONG` cho phiếu `CHỜ DUYỆT` khi chưa có lời duyệt của chủ trên đúng mã phiếu.
- Không lùi `han` để phiếu hết quá hạn. Không xoá, không gộp phiếu.
- Không nhắn chủ khi mục "Cần anh/chị" trống.

| Lý do nghe hợp lý | Thực tế |
|---|---|
| "Phiếu kẹt lâu rồi, tự làm cho xong" | Làm thay thì không ai chấm. Mở phiếu bổ sung hoặc hỏi chủ một câu. |
| "Chủ chưa trả lời, coi như đồng ý" | Im lặng không phải lời duyệt. Nhắc lại ở lượt quét sau. |
| "Báo chủ cho chắc" | Tin không cần thiết làm chủ bỏ qua tin cần thiết. |

## Sau khi làm xong

- Ghi dòng nhật ký của lượt quét.
- Có file `ops/dong-bo-notion.md`: dùng skill `dong-bo-notion` để đẩy các file vừa đổi.
