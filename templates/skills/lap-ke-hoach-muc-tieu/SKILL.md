---
name: lap-ke-hoach-muc-tieu
description: "Dùng khi chủ giao một mục tiêu hoặc một việc lớn cần từ hai vai trở lên, khi tới bước 7 chạy thử dây chuyền lõi 3 ngày, hoặc khi một mục tiêu đang chạy tới hạn hay đã xong hết việc và cần đóng. Skill của CEO."
---

# Lập kế hoạch mục tiêu

Chưa đủ 6 dòng thì chưa lập kế hoạch. Chủ chưa duyệt kế hoạch thì chưa giao việc nào.

## Khi nào dùng

- Chủ giao một mục tiêu, hoặc một việc cần từ hai vai trở lên.
- Bước 7 trong `ops/tien-do-trien-khai.md`: chạy thử dây chuyền lõi 3 ngày.
- Một mục tiêu tới HẠN, hoặc mọi phiếu trong chuỗi đã `XONG`: làm bước 9.
- Không dùng cho việc một vai làm được: tạo 1 phiếu, giao ngay. Không dùng để viết kế hoạch chiến dịch: đó là skill `ke-hoach-chien-dich` của `leader`.

## Đầu vào bắt buộc

| Cần có | Lấy ở đâu |
|---|---|
| Mục tiêu đủ 6 dòng | Chủ gửi theo `forms/muc-tieu-6-dong.md` |
| Vai đang `BẬT`, người chấm, nấc quyền, skill của từng vai | `ops/bots.md`, `ops/so-ky-nang.md` |
| Việc chủ muốn tự duyệt | Mục 9 của `wiki/ho-so-doanh-nghiep.md`, mục 8 của `CLAUDE.md` |

Thiếu hoặc mơ hồ một dòng: hỏi chủ đúng dòng đó, một câu, kèm một cách viết đề xuất.

## Các bước

1. Đối chiếu 6 dòng với cột "Viết chưa được" của mẫu. Dòng rơi vào cột đó coi là thiếu.
2. Đặt mã `MT-<YYMMDD>-<số>`. Chép nguyên văn 6 dòng vào mục "Chi tiết từng mục tiêu" của `campaigns/muc-tieu-okr.md`. Thêm một dòng vào bảng "Đang chạy", trạng thái "chờ chủ duyệt kế hoạch".
3. Mục tiêu cần từ hai vai: làm bước 1 đến 4 của skill `phoi-hop-doi` (bản chung, bàn tối đa 2 vòng, chốt). Chỉ một vai: bỏ qua, đi tới bước 5.
4. Ghi vào dòng "Rủi ro lớn nhất các vai đã nêu" rủi ro được nhiều vai nêu nhất trong vòng bàn, kèm tên vai.
5. Dựng chuỗi **phiếu phòng**, ghi các mã vào dòng của mục tiêu ở bảng "Đang chạy". Mỗi chặng của một phòng là một phiếu `phong` theo `forms/phieu-viec.md`, trạng thái `MỚI`. Bạn không chia việc trong phòng; trưởng phòng chia bằng skill `truong-phong` sau khi chủ duyệt kế hoạch. Chặng chỉ có một việc của một vai: dùng phiếu `le`.
   - `phong` và `nguoi_lam` (trưởng phòng) lấy từ bảng "Phòng ban" của `bots.md`; `nguoi_cham` là cột "Người chấm trưởng phòng"; `muc_tieu` là mã mục tiêu.
   - "Yêu cầu" ghi các việc phòng phải ra, mỗi việc kèm skill gợi ý, để trưởng phòng chia.
   - `phu_thuoc`: mã các việc phải `XONG` trước.
   - `han` tính lùi từ HẠN: việc cuối có hạn bằng HẠN, việc trước có hạn sớm hơn việc chờ nó, chừa 24 giờ cho mỗi lần chủ duyệt.
   - `can_chu_duyet: có` cho mọi việc thuộc cổng duyệt, thuộc dòng CẦN TÔI DUYỆT, hoặc thuộc mục 9 của hồ sơ doanh nghiệp.
   - "Ràng buộc" chép từ dòng RÀNG BUỘC. Việc tốn tiền ghi rõ số tiền; tổng không vượt NGÂN SÁCH.
   - "Đầu vào": bản chung của mục tiêu ở dòng đầu nếu có, thành phẩm của việc trước, và bài mẫu cùng loại trong `ops/mau/`.
6. Hạn của việc đầu tiên rơi vào quá khứ: báo chủ HẠN không kịp, đề xuất HẠN mới hoặc bớt số lượng, chờ chủ chọn.
7. Gửi chủ bản tóm tắt theo mẫu dưới. Chờ chủ duyệt.
8. Chủ duyệt: ghi "Ngày chủ duyệt kế hoạch", đổi trạng thái mục tiêu thành "đang chạy", giao cùng lúc mọi việc không còn phụ thuộc, theo mục "Giao việc" của hồ sơ CEO. Chủ sửa: sửa đúng chỗ đó, gửi lại.
9. Mọi phiếu `XONG`: so kết quả với XONG KHI, ghi "Kết quả khi đóng", chuyển dòng của mục tiêu sang bảng "Đã xong". Tới HẠN mà còn phiếu chưa `XONG`: hỏi chủ gia hạn hay đóng.

### Chuỗi mẫu của dây chuyền lõi: ra N video ngắn

Theo bảng "Phòng ban" lúc dựng. Công ty chia phòng khác thì theo bảng của công ty.

| Số | Phiếu phòng | Phòng (trưởng phòng) | Việc trong phòng, skill gợi ý | Người chấm bản gộp | Chủ duyệt |
|---|---|---|---|---|---|
| 1 | Nỗi đau và kịch bản | Chiến lược và Nội dung (`leader`) | `nghien-cuu`: `quet-noi-dau`; `content`: `kich-ban-video-ngan`, mỗi video một phiếu con | `ceo` | có |
| 2 | Hướng dẫn dựng và gói dựng | Hình ảnh và Video (`media`) | `media`: `video-mot-khung-hinh`, rồi `ban-giao-all1`; chờ người vận hành báo lại file video | `leader` | không |
| 3 | Gói đăng | Chiến lược và Nội dung (`leader`) | `social`: `goi-dang-da-kenh`, rồi `ban-giao-all1` | `ceo` | có |

Phiếu phòng 1 `XONG`: ghi mã phiếu phòng 2 và trạng thái "đã mở việc" vào dòng nỗi đau tương ứng trong `campaigns/y-tuong-inbox.md`. Phiếu phòng 2 ghi bản gộp đã duyệt của phiếu 1 vào "Đầu vào".

### Bước 7: chạy thử 3 ngày

Chủ chưa có mục tiêu: soạn sẵn 6 dòng cho "ra 3 video ngắn", HẠN sau 3 ngày, để chủ sửa và gửi lại. Khi đóng: đo 4 chỉ số trên các phiếu của mục tiêu theo cách đếm trong skill `bao-cao-dieu-hanh`, ghi vào bảng "Bốn chỉ số của bước 7" của `tien-do-trien-khai.md`. Đạt cả 4 ngưỡng: đặt bước 7 `XONG`. Trượt: ghi chỉ số trượt vào sổ bài học bằng skill `vong-doi-skill`, chạy lại với mục tiêu mới.

## Mẫu đầu ra

Ghi vào `campaigns/muc-tieu-okr.md` và các phiếu trong `tasks/`. Gửi chủ bản tóm tắt, vừa một màn hình:

```markdown
## Kế hoạch [mã mục tiêu]: [MỤC TIÊU, nguyên văn]

- Hạn: [HẠN] · Ngân sách: [NGÂN SÁCH] · Xong khi: [XONG KHI]
- Rủi ro lớn nhất: [một câu], do [vai] nêu

| Số | Phiếu phòng | Phòng (trưởng phòng) | Người chấm bản gộp | Hạn | Chờ việc số | Anh/chị duyệt |
|---|---|---|---|---|---|---|
| 1 | | | | [YYYY-MM-DD HH:mm] | | [có hoặc không] |

Trưởng phòng chia việc trong phòng sau khi anh/chị duyệt.

Anh/chị sẽ duyệt [số] lần: [tên các việc].
[Hỏi bằng biểu mẫu (`AskUserQuestion`), không đặt lựa chọn `Duyệt` trong biểu mẫu hỏi đáp: `Làm theo kế hoạch` (Đề xuất), `Sửa`, `Chưa làm`. Việc cần anh/chị duyệt thì khi tới lượt anh/chị bấm nút ở Hộp thư hoặc gõ `Duyệt <mã>`. Thiếu dòng nào trong 6 dòng thì hỏi dòng đó trước, cũng bằng biểu mẫu.]
```

## Danh sách kiểm

| Kiểm | Trục |
|---|---|
| `muc-tieu-okr.md` có đủ 6 dòng nguyên văn lời chủ và mã `MT-<YYMMDD>-<số>` | Đúng đề |
| Hạn của việc cuối không sau HẠN; không việc nào có hạn sớm hơn việc nó phụ thuộc | Đúng đề |
| Mỗi phiếu phòng giao đúng trưởng phòng; người chấm khớp cột "Người chấm trưởng phòng" của `bots.md`; dòng rủi ro lớn nhất có tên vai đã nêu | Đúng dữ kiện |
| CEO không tự chia việc trong phòng thành phiếu con | Đúng quyền hạn |
| Mỗi phiếu đủ người làm, người chấm, hạn, `phu_thuoc`, `muc_tieu`, "Đầu vào" | Dùng được ngay |
| Việc thuộc cổng duyệt hoặc dòng CẦN TÔI DUYỆT đều ghi `can_chu_duyet: có` | Đúng quyền hạn |
| Không phiếu nào rời trạng thái `MỚI` trước ngày chủ duyệt kế hoạch | Đúng quyền hạn |

## Ví dụ đạt

Rang Sớm, MT-261129-1: "Ra 3 video ngắn về 3 nỗi đau lớn nhất tuần này", HẠN 2026-12-02 18:00, NGÂN SÁCH 0đ, CẦN TÔI DUYỆT: kịch bản.

| Số | Phiếu phòng | Phòng (trưởng phòng) | Người chấm bản gộp | Hạn | Chờ việc số | Anh/chị duyệt |
|---|---|---|---|---|---|---|
| 1 | Nỗi đau và 3 kịch bản | Chiến lược và Nội dung (`leader`) | `ceo` | 2026-11-29 18:00 | | có |
| 2 | 3 hướng dẫn dựng và gói dựng, chờ file video | Hình ảnh và Video (`media`) | `leader` | 2026-12-01 12:00 | 1 | không |
| 3 | Gói đăng và gói bàn giao | Chiến lược và Nội dung (`leader`) | `ceo` | 2026-12-02 18:00 | 2 | có |

Đạt vì: mỗi phiếu phòng giao đúng trưởng phòng và người chấm khớp sổ nhân sự, hạn tính lùi có chừa 24 giờ sau phiếu 1 và phiếu 3, việc chủ dặn và việc đăng bài đều ghi "có". CEO không tự chia phiếu con.

## Ví dụ không đạt

> Đã rõ mục tiêu. Content đang viết 3 kịch bản, tối nay đăng. Hạn và điều kiện xong tạm hiểu là cuối tuần, đủ 3 video.

Không đạt vì: HẠN và XONG KHI do CEO tự điền; không có phiếu, không có người chấm; giao việc khi chủ chưa duyệt kế hoạch; hứa đăng bài là vượt cổng duyệt.

## Luật cứng

- Không giao việc nào khi "Ngày chủ duyệt kế hoạch" còn ghi "chưa có dữ liệu".
- Không tự điền, không tự hiểu thay một dòng còn thiếu của mục tiêu.
- Không đổi HẠN, NGÂN SÁCH, XONG KHI sau khi chủ duyệt. Cần đổi: hỏi chủ, ghi một quyết định trong `quyet-dinh/`.
- Không làm thay một việc trong chuỗi, không bỏ chấm chéo để kịp hạn. Trễ thì báo chủ.

## Sau khi làm xong

Theo dõi chuỗi bằng skill `dieu-phoi-bang-viec`. Dòng nhật ký của phiên ghi mã mục tiêu, số phiếu đã tạo, đang chờ gì.
