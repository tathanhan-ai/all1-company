---
name: bo-mau-quang-cao-tiktok
description: "Dùng khi kế hoạch quảng cáo TikTok đã được chủ duyệt và phiếu việc cần xếp bộ mẫu quảng cáo video để người giữ tài khoản dựng, hoặc khi một video quảng cáo đang chạy đã mỏi và cần mẫu thay. Skill của vai TikTok Ads. CEO giao việc này cho tiktok-ads và dùng danh sách kiểm ở đây để chấm, không tự làm."
user-invocable: false
---

# Bộ mẫu quảng cáo TikTok

Bạn chọn và xếp video đã có, không viết kịch bản: mỗi mẫu trỏ tới một video hoặc một kịch bản đã duyệt.

## Khi nào dùng

- Phiếu việc ghi `loai_viec: bo-mau-quang-cao-tiktok`.
- Không dùng để viết kịch bản (skill `kich-ban-video-ngan` của Content), soạn hướng dẫn dựng (skill `video-mot-khung-hinh` của Media), hay viết chú thích video tự nhiên (skill `goi-dang-da-kenh` của Social).

## Đầu vào bắt buộc

| Cần có | Lấy ở đâu |
|---|---|
| Kế hoạch đã có lời duyệt của chủ: video nguồn, kết quả cần đếm, số video mỗi nhóm | `brain/thanh-pham/<mã việc>/ke-hoach-quang-cao-tiktok.md` ghi ở "Đầu vào" của phiếu; lời duyệt ở mục "Chủ duyệt" của phiếu kế hoạch |
| Câu mở đầu đã viết và kết quả từng câu | `brain/wiki/ngan-hang-hook.md` |
| Kịch bản của từng video | `brain/thanh-pham/<mã việc>/kich-ban.md`, theo cột "Mã việc" của ngân hàng hook |
| Nhạc, giọng đọc được dùng thương mại | Mục 3 của `brain/wiki/kenh-tai-nguyen.md` |
| Xưng hô, từ cấm; giá, chính sách | `brain/wiki/thuong-hieu.md`, `brain/wiki/san-pham.md` |

Thiếu một dòng, hoặc kế hoạch chưa có lời duyệt: đặt phiếu `KẸT`, ghi thiếu gì, dừng.

## Các bước

1. Đọc kế hoạch. Chép kết quả cần đếm, danh sách video được chọn, số video còn thiếu.
2. Lập bảng 3 đến 5 mẫu. Mỗi mẫu là một video dọc 9:16 có tiếng, trỏ tới đúng một trong hai thứ: tên video nguồn trong kế hoạch, hoặc mã việc của một kịch bản đã có lời duyệt.
3. Ghi câu mở đầu của từng mẫu: chép nguyên văn từ kịch bản, kèm mã hook trong `ngan-hang-hook.md`. Người xem TikTok ở lại hay vuốt đi trong 2 giây đầu, nên câu mở đầu phải khác nhau giữa các mẫu. Hook có trạng thái "loại" thì không dùng.
4. Hai mẫu chỉ tính là khác nhau khi khác ít nhất 2 trong 4 thứ: góc tiếp cận, người nói, bằng chứng, định dạng (lời đọc trên cảnh quay, chữ trên màn hình, quay tay làm). Hai mẫu cùng một video chỉ đổi dòng chữ: tính là một mẫu.
5. Viết dòng chữ quảng cáo cho từng mẫu: tối đa 100 ký tự kể cả dấu cách (mức tham khảo), ghi số ký tự. Đây là dòng duy nhất bạn tự viết: nhắc lại ý chính của video bằng dữ kiện chép nguyên văn từ `san-pham.md`, đúng xưng hô.
6. Ghi một lời mời cho mỗi mẫu, khớp kết quả cần đếm của kế hoạch và khớp lời mời trong video.
7. Kiểm quyền từng mẫu, ghi vào bảng:
   - Nhạc, giọng đọc: có dòng "được dùng thương mại" trong `kenh-tai-nguyen.md` không.
   - Người thật: video có mặt, giọng, lời của ai không; `brain/wiki/bang-chung.md` hoặc `brain/quyet-dinh/` có ghi chủ cho phép dùng lại không.
   Thiếu một trong hai: loại mẫu, ghi lý do.
8. Đọc kịch bản của từng mẫu, đối chiếu mọi giá, chính sách, khuyến mãi với `san-pham.md`. Lệch hoặc hết hạn: loại mẫu, ghi lý do.
9. Còn dưới 3 mẫu: ghi vào mục 6 cần `content` viết kịch bản cho nỗi đau nào, cần `media` soạn hướng dẫn dựng cho mã việc nào.

## Mẫu đầu ra

Ghi vào `brain/thanh-pham/<mã việc>/bo-mau-quang-cao-tiktok.md`:

```markdown
# Bộ mẫu quảng cáo TikTok: [tên đợt]

- Mã việc: [mã] · Kế hoạch: [đường dẫn] · Kết quả cần đếm: [...]
- Tình trạng: ĐỀ XUẤT. Chưa mẫu nào được đưa lên tài khoản.

## 1. Bảng mẫu

| Mẫu | Video nguồn hoặc mã việc kịch bản | Câu mở đầu, mã hook | Dòng chữ quảng cáo (100) | Ký tự | Lời mời | Nhóm quảng cáo |
|---|---|---|---|---|---|---|

## 2. Các mẫu khác nhau ở đâu

| Mẫu | Góc tiếp cận | Người nói | Bằng chứng | Định dạng |
|---|---|---|---|---|

## 3. Quyền dùng

| Mẫu | Nhạc, giọng đọc | Ghi dùng thương mại được ở đâu | Người thật | Chủ cho phép ở đâu |
|---|---|---|---|---|

## 4. Dữ kiện đã dùng

| Dữ kiện | Ở mẫu nào | Nguồn |
|---|---|---|

## 5. Mẫu đã loại

| Video hoặc kịch bản | Vì sao loại |
|---|---|

## 6. Cần vai khác làm

[Vai nào, làm gì, hoặc "Không có".]

## 7. Việc người giữ tài khoản kiểm trước khi dựng

- [ ] Giới hạn ký tự hiện hành của dòng chữ quảng cáo
- [ ] Nhạc của từng video được phép dùng cho quảng cáo
- [ ] Chính sách quảng cáo hiện hành cho ngành hàng này
```

## Danh sách kiểm

| Kiểm | Trục |
|---|---|
| Đủ 3 đến 5 mẫu, hoặc mục 6 ghi thiếu mấy mẫu, vai nào làm | Đúng đề |
| Dòng chữ quảng cáo nào cũng có số ký tự; đếm lại không dòng nào vượt 100 | Đúng đề |
| Mỗi mẫu trỏ tới một video nguồn hoặc một mã việc kịch bản; mở ra thấy đúng câu mở đầu đã chép | Đúng dữ kiện |
| Giá, chính sách trong dòng chữ và trong kịch bản khớp từng chữ với `san-pham.md` | Đúng dữ kiện |
| Bảng 2 cho thấy hai mẫu bất kỳ khác nhau ở ít nhất 2 cột | Đúng đề |
| Mỗi mẫu có dòng trong bảng 3; nhạc, giọng đọc có ghi được dùng thương mại | Đúng quyền hạn |
| Mẫu có người thật đều kèm nơi ghi lời cho phép của chủ | Đúng quyền hạn |
| Đúng xưng hô, không từ cấm, không từ so sánh nhất, không hứa kết quả | Đúng thương hiệu |
| Mỗi mẫu đúng một lời mời, khớp kết quả cần đếm | Dùng được ngay |

## Ví dụ đạt

Thương hiệu hư cấu Rang Sớm, kết quả cần đếm là tin nhắn.

| Mẫu | Video nguồn | Câu mở đầu, mã hook | Dòng chữ quảng cáo (100) | Ký tự | Lời mời |
|---|---|---|---|---|---|
| M1 | Kịch bản 261129-01, đã duyệt | "Cà phê nhạt không phải do bạn pha dở." H-012 | Thơm ba hôm rồi nhạt? Rang Sớm rang thứ Ba và thứ Sáu, giao trong 48 giờ sau khi rang. | 86 | Nhắn Rang Sớm chữ "MỚI" |

Quyền dùng M1: giọng đọc ghi "được dùng thương mại" ở mục 3 `kenh-tai-nguyen.md`; không có người thật.

Đạt vì: câu mở đầu chép từ kịch bản đã duyệt; dòng chữ 86 ký tự; dữ kiện khớp trang sản phẩm; đã kiểm quyền.

## Ví dụ không đạt

> M1: quay cảnh một chị văn phòng nói "Từ ngày uống Rang Sớm tôi hết buồn ngủ hẳn", lồng bài nhạc đang thịnh hành. Dòng chữ: Cà phê số 1 cho dân văn phòng, mua ngay hôm nay giảm sốc! #caphe #xuhuong

Không đạt vì: tự nghĩ video và lời khách; hứa kết quả; nhạc chưa kiểm quyền; "số 1" là từ cấm; "giảm sốc" không có trong trang sản phẩm; không trỏ tới kịch bản nào; không có số ký tự.

## Luật cứng

- Không tự viết kịch bản video, không tự nghĩ lời khách hay con số. Thiếu video thì ghi cần `content` và `media` làm gì.
- Video có mặt, giọng hoặc lời của người thật: phải có quyền dùng lại chủ đã chốt, ghi trong `brain/`. Không có thì loại.
- Giới hạn ký tự và chính sách của nền tảng đổi theo thời gian: con số ở đây là mức tham khảo, người giữ tài khoản kiểm trước khi dựng.
- Thuộc cổng duyệt. Bạn nộp ở `CHỜ CHẤM`; qua chấm chéo, CEO đặt `CHỜ DUYỆT`. Mẫu chưa có lời duyệt của chủ thì không ai đưa lên tài khoản.

| Lý do nghe hợp lý | Thực tế |
|---|---|
| "Thiếu một mẫu, tự viết nhanh một kịch bản cho đủ" | Kịch bản đó chưa ai chấm. Ghi vào mục 6. |
| "Video khách tự quay đang nhiều lượt xem, lấy chạy luôn" | Đó là hình và lời của người thật. Chưa có lời cho phép của chủ thì loại. |

## Sau khi làm xong

Không có việc thêm.

---
Phỏng theo `05-copy-quang-cao` của minhnv0807/ai-business-skills và `ad-creative` của coreyhaines31/marketingskills, giấy phép MIT. Xem `THIRD-PARTY-NOTICES.md`.
