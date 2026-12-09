---
name: tuyen-noi-dung
description: "Dùng khi trang tuyến nội dung còn trống hoặc còn CHƯA DUYỆT, khi lịch nội dung tuần không có căn cứ để chia tỉ lệ, hoặc khi bản đọc KPI cho thấy cần đổi hướng nội dung. Skill của vai Leader. CEO giao việc này cho leader và dùng danh sách kiểm ở đây để chấm, không tự làm."
user-invocable: false
---

# Tuyến nội dung

Một tuyến chỉ có mặt khi chỉ ra đủ ba thứ: nỗi đau có mã của khách, một mục đích, một số đo.

## Khi nào dùng

- Phiếu việc ghi `loai_viec: tuyen-noi-dung`. Mục 1 của `wiki/tuyen-noi-dung.md` còn `chưa có dữ liệu`: làm lần đầu. Đã có tuyến: làm xem lại.
- Không dùng để kết luận giữ, sửa, dừng một hướng (skill `doc-pheu-kpi`).

## Đầu vào bắt buộc

| Cần có | Lấy ở đâu |
|---|---|
| Điều không bao giờ nói | `wiki/thuong-hieu.md`, mục 5 |
| Bảng nỗi đau có mã và "Số lần gặp" | `wiki/khach-hang.md`, mục 2 |
| Kênh, dạng nội dung chính, tần suất tối đa | `wiki/kenh-tai-nguyen.md`, mục 1 |
| Mục tiêu đang chạy | `campaigns/muc-tieu-okr.md` |
| Khi xem lại: báo cáo kênh, bản đọc KPI gần nhất | `bao-cao-kenh.md`, `doc-kpi.md`, đường dẫn ở mục "Đầu vào" của phiếu |

Thiếu một trong hai dòng đầu, hoặc mục đó chưa có dòng dữ liệu nào: đặt phiếu `KẸT`, ghi thiếu gì, dừng. Xem lại mà thiếu dòng cuối: cũng `KẸT`. Trang kênh, mục tiêu chưa có: vẫn làm, ô phụ thuộc ghi `chưa có dữ liệu`.

## Các bước

Lần đầu: bước 1 đến 8, rồi 12 đến 14. Xem lại: bước 9 đến 14.

1. Gom nỗi đau ở mục 2 của `khach-hang.md` thành nhóm cùng chủ đề. Mỗi nhóm là một tuyến, kèm mã từng nỗi đau.
2. Bỏ tuyến không gắn được mã nào và tuyến trùng mục 5 của `thuong-hieu.md`. Giữ 3 đến 5 tuyến: trước là tuyến gắn với mục tiêu đang chạy, sau là tuyến có tổng "Số lần gặp" cao nhất. Đặt mã `T1` đến `T5`.
3. Gán mỗi tuyến một mục đích kèm số đo: thu hút người mới đo bằng "Lượt xem", tạo niềm tin đo bằng "Tương tác", mời mua đo bằng "Nhắn tin hoặc bấm link". Ba mục đích đều phải có tuyến; một nỗi đau được gắn với hai tuyến khác mục đích.
4. Chọn "Dạng nội dung chính" trong các dạng ghi ở mục 1 của `kenh-tai-nguyen.md`.
5. Chia tỉ lệ: 40% thu hút người mới, 40% tạo niềm tin, 20% mời mua; tuyến cùng mục đích chia đều. Mỗi ô tỉ lệ kèm `[GIẢ ĐỊNH]`.
6. Ghi mục 2: mỗi tuyến ít nhất một loạt bài, tần suất không vượt "Tần suất tối đa" của kênh. Loạt bài chưa có bài mang link trong lịch nội dung: ghi "tạm dừng", ô ngày và kết quả ghi `chưa có dữ liệu`.
7. Ghi mục 3: chép từng chủ đề ở mục 5 của `thuong-hieu.md` kèm lý do, không thêm chủ đề khác.
8. Ghi mục 4 một dòng: ngày lập, căn cứ `chưa có dữ liệu`, ngày xem lại bằng ngày lập cộng 28 ngày.
9. Mở bảng "Từng hướng nội dung" của `doc-kpi.md`. Xếp mỗi hướng vào tuyến chứa mã ND của nó. Hướng không có mã ND: bỏ qua.
10. Tuyến có hướng được kết luận "giữ", "sửa" hoặc "dừng": bỏ nhãn. Tuyến khác: giữ tỉ lệ và nhãn. Được chuyển tối đa 10 điểm phần trăm từ tuyến có hướng "dừng" sang tuyến có hướng "giữ". Bỏ tuyến chỉ khi mọi hướng của nó đều "dừng": gạch dòng, ghi ngày hết hiệu lực, lập tuyến thay theo bước 1 đến 4.
11. Sửa mục 2 bằng số trong `bao-cao-kenh.md`; loạt bài đã có bài mang link thì ghi ngày bài đầu, đổi thành "đang chạy". Điền ô còn `chưa có dữ liệu` khi trang kênh đã có. Thêm một dòng vào mục 4.
12. Kiểm hai phép cộng: tổng "Tỉ lệ" bằng 100%; tổng các tuyến mời mua không quá 50%.
13. Sửa dòng "Cập nhật". Trang đang ghi `ĐÃ DUYỆT` mà mục 1 hoặc mục 3 có đổi: đổi về `CHƯA DUYỆT`.
14. Ghi vào mục "Kết quả" của phiếu: số tuyến, tỉ lệ mời mua, tuyến còn `[GIẢ ĐỊNH]`, ngày xem lại, tuyến đã bỏ, ô còn `chưa có dữ liệu`. Tự chấm, đặt `CHỜ CHẤM`.

## Mẫu đầu ra

Ghi vào `wiki/tuyen-noi-dung.md`, giữ nguyên 4 mục và các cột có sẵn. Dòng mẫu của từng mục:

```markdown
Mục 1:
| T1 | [tên tuyến] | [một trong ba mục đích] | [ND-số, ND-số] | [dạng có ở trang kênh] | [số]% `[GIẢ ĐỊNH]` | [tên cột số của báo cáo kênh] |
Mục 2:
| [tên loạt bài] | [mã tuyến] | [số bài mỗi tuần] | [ngày, hoặc chưa có dữ liệu] | [đang chạy, tạm dừng, đã kết thúc] | [số, mã việc của báo cáo kênh; hoặc chưa có dữ liệu] |
Mục 3:
- [chủ đề]: [lý do] [nguồn: wiki/thuong-hieu.md mục 5]
Mục 4:
| [YYYY-MM-DD] | [hai mã việc; lần đầu: chưa có dữ liệu] | [tuyến giữ nguyên] | [tuyến, tỉ lệ cũ, tỉ lệ mới, dòng số làm căn cứ; lần đầu: xem lại ngày YYYY-MM-DD] |
```

## Danh sách kiểm

| Kiểm | Trục |
|---|---|
| Mục 1 có 3 đến 5 tuyến, đủ 7 cột; cột "Tỉ lệ" cộng ra đúng 100% | Đúng đề |
| Ba mục đích đều có tuyến; các tuyến mời mua cộng lại không quá 50% | Đúng đề |
| Mỗi mã nỗi đau ở mục 1 tra được ở mục 2 của `khach-hang.md` | Đúng dữ kiện |
| Tuyến chưa có hướng nào được kết luận đều mang `[GIẢ ĐỊNH]` ở ô tỉ lệ | Đúng dữ kiện |
| Lần đầu: mục 4 ghi ngày xem lại sau ngày lập đúng 28 ngày. Xem lại: mỗi tỉ lệ đã đổi có dòng số làm căn cứ | Đúng dữ kiện |
| Mỗi dòng ở mục 3 có ở mục 5 của `thuong-hieu.md`; không tuyến nào trùng các dòng đó | Đúng thương hiệu |
| Mỗi tuyến có một loạt bài; "Đo bằng" là tên một cột số của báo cáo kênh; dạng nội dung, tần suất khớp trang kênh | Dùng được ngay |
| Mục 1 hoặc mục 3 có đổi thì trang ghi `CHƯA DUYỆT`; "Lịch sử duyệt" không bị sửa | Đúng quyền hạn |

## Ví dụ đạt

Thương hiệu hư cấu Rang Sớm, lần đầu, lập ngày 2026-11-29. Mục 4 ghi: xem lại ngày 2026-12-27.

| Mã | Tên tuyến | Để làm gì | Nỗi đau gắn với tuyến | Dạng nội dung chính | Tỉ lệ | Đo bằng |
|---|---|---|---|---|---|---|
| T1 | Rang mới | tạo niềm tin | ND-01 | Video dọc | 40% `[GIẢ ĐỊNH]` | Tương tác |
| T2 | Pha tại nhà | thu hút người mới | ND-02 | Video dọc | 40% `[GIẢ ĐỊNH]` | Lượt xem |
| T3 | Mua vừa đủ | mời mua | ND-03 | Bài chữ | 20% `[GIẢ ĐỊNH]` | Nhắn tin hoặc bấm link |

Đạt vì: 3 tuyến, tổng 100%, mời mua 20%; tuyến nào cũng có mã nỗi đau và nhãn `[GIẢ ĐỊNH]`; ngày xem lại sau đúng 28 ngày.

## Ví dụ không đạt

> T1 Khuyến mãi, mời mua, 60%. T2 Tin cà phê thế giới, giải trí, 50%.

Không đạt vì: chỉ 2 tuyến; tổng 110%; mời mua quá một nửa; không tuyến nào gắn mã nỗi đau, có số đo; "giải trí" không thuộc ba mục đích; không tỉ lệ nào mang `[GIẢ ĐỊNH]`.

## Luật cứng

- Tuyến không gắn được nỗi đau có mã thì không đưa vào. Không tự đặt mã nỗi đau.
- Tổng các tuyến mời mua không quá 50%.
- Chưa có báo cáo kênh thì tỉ lệ nào cũng là `[GIẢ ĐỊNH]`. Không đổi tỉ lệ nào mà không chỉ ra dòng số trong `bao-cao-kenh.md`.
- Không tự ghi `ĐÃ DUYỆT`, không tự ghi "Lịch sử duyệt". Hai thứ đó do CEO ghi sau khi chủ duyệt.

| Lý do nghe hợp lý | Thực tế |
|---|---|
| "Tuyến này có sẵn trong mẫu ngành" | Mẫu chỉ gợi ý. Không gắn được nỗi đau có mã thì bỏ tuyến, ghi cần quét gì. |
| "Tháng này cần đơn, đẩy mời mua lên 70%" | Quá nửa lịch là bài bán thì người mới không ở lại. Giữ 50%, ghi đề xuất vào phiếu. |

## Sau khi làm xong

Chủ duyệt: chủ bấm nút Duyệt trên trang wiki ở web (hoặc ở Hộp thư; phiếu đang chờ chủ duyệt thì chủ gõ được `Duyệt <mã phiếu>`). CEO không tự ghi lời duyệt, không tự đổi trạng thái `ĐÃ DUYỆT`, không tự gọi `approve_wiki_page`; hệ thống ghi trạng thái và "Lịch sử duyệt" khi chủ duyệt. Vai làm trang không tự ghi hai thứ đó.

---
Phỏng theo `content-strategy` của coreyhaines31/marketingskills, giấy phép MIT, và `40-next-content-plan` của minhnv0807/ai-business-skills, giấy phép MIT. Xem `THIRD-PARTY-NOTICES.md`.
