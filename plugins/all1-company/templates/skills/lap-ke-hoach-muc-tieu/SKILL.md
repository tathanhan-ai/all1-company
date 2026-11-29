---
name: lap-ke-hoach-muc-tieu
description: "Dùng khi chủ giao một mục tiêu hoặc một việc lớn cần từ hai vai trở lên, khi tới bước 7 chạy thử dây chuyền lõi 3 ngày, hoặc khi một mục tiêu đang chạy tới hạn hay đã xong hết việc và cần đóng. Skill của CEO."
---

# Lập kế hoạch mục tiêu

Chưa đủ 6 dòng thì chưa lập kế hoạch. Chủ chưa duyệt kế hoạch thì chưa giao việc nào.

## Khi nào dùng

- Chủ giao một mục tiêu, hoặc một việc cần từ hai vai trở lên.
- Bước 7 trong `brain/doi-ngu/tien-do-trien-khai.md`: chạy thử dây chuyền lõi 3 ngày.
- Một mục tiêu tới HẠN, hoặc mọi phiếu trong chuỗi đã `XONG`: làm bước 9.
- Không dùng cho việc một vai làm được: tạo 1 phiếu, giao ngay. Không dùng để viết kế hoạch chiến dịch: đó là skill `ke-hoach-chien-dich` của `leader`.

## Đầu vào bắt buộc

| Cần có | Lấy ở đâu |
|---|---|
| Mục tiêu đủ 6 dòng | Chủ gửi theo `brain/forms/muc-tieu-6-dong.md` |
| Vai đang `BẬT`, người chấm, nấc quyền, skill của từng vai | `brain/doi-ngu/bots.md`, `brain/doi-ngu/so-ky-nang.md` |
| Việc chủ muốn tự duyệt | Mục 9 của `brain/wiki/ho-so-doanh-nghiep.md`, mục 8 của `CLAUDE.md` |

Thiếu hoặc mơ hồ một dòng: hỏi chủ đúng dòng đó, một câu, kèm một cách viết đề xuất.

## Các bước

1. Đối chiếu 6 dòng với cột "Viết chưa được" của mẫu. Dòng rơi vào cột đó coi là thiếu.
2. Đặt mã `MT-<YYMMDD>-<số>`. Chép nguyên văn 6 dòng vào mục "Chi tiết từng mục tiêu" của `brain/du-an/muc-tieu-okr.md`. Thêm một dòng vào bảng "Đang chạy", trạng thái "chờ chủ duyệt kế hoạch".
3. Hỏi từng vai sẽ tham gia, giao song song, không tạo phiếu, đúng lời này: "Đây là câu hỏi lấy ý kiến, không phải phiếu việc. Đọc mục [mã] trong brain/du-an/muc-tieu-okr.md. Trả lời tối đa 3 dòng, không ghi file: Điều gì dễ làm mục tiêu này trượt nhất?"
4. Ghi vào dòng "Rủi ro lớn nhất các vai đã nêu" rủi ro được nhiều vai nêu nhất, kèm tên vai.
5. Dựng chuỗi việc, ghi các mã việc vào dòng của mục tiêu ở bảng "Đang chạy". Mỗi việc một phiếu theo `brain/forms/phieu-viec.md`, trạng thái `MỚI`:
   - `nguoi_lam` là vai đang `BẬT`; `nguoi_cham`, `nac_quyen` chép từ `bots.md`; `muc_tieu` là mã mục tiêu.
   - `phu_thuoc`: mã các việc phải `XONG` trước.
   - `han` tính lùi từ HẠN: việc cuối có hạn bằng HẠN, việc trước có hạn sớm hơn việc chờ nó, chừa 24 giờ cho mỗi lần chủ duyệt.
   - `can_chu_duyet: có` cho mọi việc thuộc cổng duyệt, thuộc dòng CẦN TÔI DUYỆT, hoặc thuộc mục 9 của hồ sơ doanh nghiệp.
   - "Ràng buộc" chép từ dòng RÀNG BUỘC. Việc tốn tiền ghi rõ số tiền; tổng không vượt NGÂN SÁCH.
   - "Đầu vào": thành phẩm của việc trước, và bài mẫu cùng loại trong `brain/doi-ngu/mau/`.
6. Hạn của việc đầu tiên rơi vào quá khứ: báo chủ HẠN không kịp, đề xuất HẠN mới hoặc bớt số lượng, chờ chủ chọn.
7. Gửi chủ bản tóm tắt theo mẫu dưới. Chờ chủ duyệt.
8. Chủ duyệt: ghi "Ngày chủ duyệt kế hoạch", đổi trạng thái mục tiêu thành "đang chạy", giao cùng lúc mọi việc không còn phụ thuộc, theo mục "Giao việc" của hồ sơ CEO. Chủ sửa: sửa đúng chỗ đó, gửi lại.
9. Mọi phiếu `XONG`: so kết quả với XONG KHI, ghi "Kết quả khi đóng", chuyển dòng của mục tiêu sang bảng "Đã xong". Tới HẠN mà còn phiếu chưa `XONG`: hỏi chủ gia hạn hay đóng.

### Chuỗi mẫu của dây chuyền lõi: ra N video ngắn

| Số | Việc | Người làm | Skill | Người chấm | Chủ duyệt |
|---|---|---|---|---|---|
| 1 | Quét nỗi đau | `nghien-cuu` | `quet-noi-dau` | `leader` | không |
| 2 | Viết kịch bản, mỗi video một phiếu | `content` | `kich-ban-video-ngan` | `leader` | có |
| 3 | Làm hướng dẫn dựng | `media` | `video-mot-khung-hinh` | `social` | không |
| 4 | Lập gói dựng, chờ người vận hành báo lại file video | `media` | `ban-giao-all1` | `social` | không |
| 5 | Làm gói đăng | `social` | `goi-dang-da-kenh` | `leader` | có |
| 6 | Lập gói đăng cho người vận hành | `social` | `ban-giao-all1` | `leader` | không |

Việc 1 `XONG`: ghi mã việc 2 và trạng thái "đã mở việc" vào dòng nỗi đau tương ứng trong `brain/du-an/y-tuong-inbox.md`. Phiếu của việc 4 ghi phiếu kịch bản đã duyệt vào "Đầu vào".

### Bước 7: chạy thử 3 ngày

Chủ chưa có mục tiêu: soạn sẵn 6 dòng cho "ra 3 video ngắn", HẠN sau 3 ngày, để chủ sửa và gửi lại. Khi đóng: đo 4 chỉ số trên các phiếu của mục tiêu theo cách đếm trong skill `bao-cao-dieu-hanh`, ghi vào bảng "Bốn chỉ số của bước 7" của `tien-do-trien-khai.md`. Đạt cả 4 ngưỡng: đặt bước 7 `XONG`. Trượt: ghi chỉ số trượt vào sổ bài học bằng skill `vong-doi-skill`, chạy lại với mục tiêu mới.

## Mẫu đầu ra

Ghi vào `brain/du-an/muc-tieu-okr.md` và các phiếu trong `brain/tasks/`. Gửi chủ bản tóm tắt, vừa một màn hình:

```markdown
## Kế hoạch [mã mục tiêu]: [MỤC TIÊU, nguyên văn]

- Hạn: [HẠN] · Ngân sách: [NGÂN SÁCH] · Xong khi: [XONG KHI]
- Rủi ro lớn nhất: [một câu], do [vai] nêu

| Số | Việc | Người làm | Người chấm | Hạn | Chờ việc số | Anh/chị duyệt |
|---|---|---|---|---|---|---|
| 1 | | | | [YYYY-MM-DD HH:mm] | | [có hoặc không] |

Anh/chị sẽ duyệt [số] lần: [tên các việc].
Anh/chị duyệt kế hoạch này chứ?
```

## Danh sách kiểm

| Kiểm | Trục |
|---|---|
| `muc-tieu-okr.md` có đủ 6 dòng nguyên văn lời chủ và mã `MT-<YYMMDD>-<số>` | Đúng đề |
| Hạn của việc cuối không sau HẠN; không việc nào có hạn sớm hơn việc nó phụ thuộc | Đúng đề |
| Người làm đang `BẬT`; người chấm khớp `bots.md`; dòng rủi ro lớn nhất có tên vai đã nêu | Đúng dữ kiện |
| Mỗi phiếu đủ người làm, người chấm, hạn, `phu_thuoc`, `muc_tieu`, "Đầu vào" | Dùng được ngay |
| Việc thuộc cổng duyệt hoặc dòng CẦN TÔI DUYỆT đều ghi `can_chu_duyet: có` | Đúng quyền hạn |
| Không phiếu nào rời trạng thái `MỚI` trước ngày chủ duyệt kế hoạch | Đúng quyền hạn |

## Ví dụ đạt

Rang Sớm, MT-261129-1: "Ra 3 video ngắn về 3 nỗi đau lớn nhất tuần này", HẠN 2026-12-02 18:00, NGÂN SÁCH 0đ, CẦN TÔI DUYỆT: kịch bản.

| Số | Việc | Người làm | Người chấm | Hạn | Chờ việc số | Anh/chị duyệt |
|---|---|---|---|---|---|---|
| 1 | Quét nỗi đau | `nghien-cuu` | `leader` | 2026-11-29 12:00 | | không |
| 2 | Viết 3 kịch bản | `content` | `leader` | 2026-11-29 18:00 | 1 | có |
| 3 | Làm 3 hướng dẫn dựng | `media` | `social` | 2026-11-30 21:00 | 2 | không |
| 4 | Lập gói dựng, chờ file video | `media` | `social` | 2026-12-01 12:00 | 3 | không |
| 5 | Làm gói đăng | `social` | `leader` | 2026-12-01 15:00 | 4 | có |
| 6 | Lập gói đăng | `social` | `leader` | 2026-12-02 18:00 | 5 | không |

Đạt vì: người làm và người chấm khớp sổ nhân sự, hạn tính lùi có chừa 24 giờ sau việc 2 và việc 5, việc chủ dặn và việc đăng bài đều ghi "có".

## Ví dụ không đạt

> Đã rõ mục tiêu. Content đang viết 3 kịch bản, tối nay đăng. Hạn và điều kiện xong tạm hiểu là cuối tuần, đủ 3 video.

Không đạt vì: HẠN và XONG KHI do CEO tự điền; không có phiếu, không có người chấm; giao việc khi chủ chưa duyệt kế hoạch; hứa đăng bài là vượt cổng duyệt.

## Luật cứng

- Không giao việc nào khi "Ngày chủ duyệt kế hoạch" còn ghi "chưa có dữ liệu".
- Không tự điền, không tự hiểu thay một dòng còn thiếu của mục tiêu.
- Không đổi HẠN, NGÂN SÁCH, XONG KHI sau khi chủ duyệt. Cần đổi: hỏi chủ, ghi một quyết định trong `brain/quyet-dinh/`.
- Không làm thay một việc trong chuỗi, không bỏ chấm chéo để kịp hạn. Trễ thì báo chủ.

## Sau khi làm xong

Theo dõi chuỗi bằng skill `dieu-phoi-bang-viec`. Dòng nhật ký của phiên ghi mã mục tiêu, số phiếu đã tạo, đang chờ gì.
