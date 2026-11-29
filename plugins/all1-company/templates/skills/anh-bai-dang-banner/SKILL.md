---
name: anh-bai-dang-banner
description: "Dùng khi phiếu việc cần hình cho một bài đăng đã duyệt, ảnh bìa, ảnh nhiều trang hoặc banner, và người thao tác cần một bản mô tả đủ để tạo hình mà không phải hỏi lại. Skill của vai Media. CEO giao việc này cho media và dùng danh sách kiểm ở đây để chấm, không tự làm."
user-invocable: false
---

# Ảnh bài đăng và banner

Một hình một mục đích: chữ chép từ bài đã duyệt, màu và phông chép từ bộ nhận diện, còn hình do người thao tác tạo.

## Khi nào dùng

- Phiếu việc ghi `loai_viec: anh-bai-dang-banner`: hình cho một bài đăng, ảnh bìa, ảnh nhiều trang hoặc banner.
- Không dùng cho hình và khung của video (skill `video-mot-khung-hinh`), viết chữ cho ảnh nhiều trang (skill `tai-che-noi-dung` của Content), đặt màu, phông, khung chung (skill `bo-nhan-dien-thuong-hieu`).

## Đầu vào bắt buộc

| Cần có | Lấy ở đâu |
|---|---|
| Bài đã duyệt mà hình đi kèm | File ghi ở mục "Đầu vào" của phiếu, ví dụ `bai-dang.md` hoặc `tai-che.md` |
| Nguyên văn lời duyệt của chủ cho bài đó | Mục "Chủ duyệt" trong `brain/tasks/<mã việc của bài>-*.md` |
| Nơi dùng: kênh, vị trí, loại hình | Mục "Yêu cầu" của phiếu |
| Logo, màu, phông, khung ảnh, phong cách hình | `brain/wiki/bo-nhan-dien.md` mục 1, 2, 3, 5, 6. Trang phải ghi `ĐÃ DUYỆT` |
| Ảnh gốc được dùng | `brain/wiki/kenh-tai-nguyen.md` mục 3, chỉ dòng ghi "có" ở cột "Được dùng thương mại" |

Thiếu một trong bốn dòng đầu: đặt phiếu `KẸT`, ghi thiếu gì, dừng.

## Các bước

1. Ghi mục đích bằng một câu: sau 3 giây nhìn hình, người xem dừng lại đọc, tin, hoặc bấm.
2. Tra kích thước ở mục 5 của trang bộ nhận diện, rồi ở dòng của kênh đó trong `brain/wiki/kenh-tai-nguyen.md`. Cả hai nơi không có: ghi `chưa có dữ liệu` vào ô kích thước, đặt phiếu `KẸT` kèm câu hỏi kênh nào, vị trí nào, cần bao nhiêu px.
3. Chọn chữ trên hình: chép nguyên văn một câu hoặc một đoạn chữ liền nhau trong bài đã duyệt. Tối đa 3 khối: tiêu đề tối đa 15 chữ, dòng phụ tối đa 20 chữ, lời mời tối đa 8 chữ; một chữ là một tiếng. Ảnh nhiều trang: mỗi trang một dòng trong bảng, chép đúng chữ của trang đó trong `tai-che.md`. Chép dữ kiện thì chép cả điều kiện đi theo; không đủ chỗ thì không đưa dữ kiện đó lên hình.
4. Chép mã hex, tên phông, vị trí logo, lề an toàn từ trang bộ nhận diện. Không thêm màu thứ tư.
5. Viết bố cục: vị trí vùng chữ, vùng hình, logo theo px hoặc theo phần của hình, và thứ tự mắt nhìn 1, 2, 3. Phiếu không chỉ định bố cục: viết 2 phương án khác nhau ở vị trí vùng chữ, đề xuất một.
6. Tìm nguồn hình bằng Glob trong thư mục ghi ở dòng "Ảnh và video gốc". Có file khớp: ghi đường dẫn. Không có: viết câu lệnh tạo hình gồm vật chính, bối cảnh, góc nhìn, ánh sáng, màu theo mục 2, phong cách theo mục 6, chỗ để trống cho vùng chữ, kết thúc bằng "Không có người, không có chữ, không có logo." Chữ và logo do người thao tác đặt lên sau.
7. Phiếu ghi cần bản phác: ghi `brain/thanh-pham/<mã việc>/ban-phac.svg` đúng kích thước, mỗi vùng một hình chữ nhật tô bằng màu của bộ nhận diện, đặt chữ thật vào vùng chữ.

## Mẫu đầu ra

Ghi vào `brain/thanh-pham/<mã việc>/brief-anh.md`:

```markdown
# Mô tả hình: [tên ngắn]

- Mã việc: [mã] · Bài đi kèm: [đường dẫn], chủ duyệt lúc [YYYY-MM-DD HH:mm]
- Mục đích: [một câu] · Nơi dùng: [kênh, vị trí]
- Kích thước: [rộng × cao px, tỉ lệ] [nguồn: trang, mục]

## Chữ trên hình

| Khối | Chữ, chép nguyên văn | Số chữ | Lấy từ dòng nào của bài |
|---|---|---|---|
| Tiêu đề | | | |
| Dòng phụ | | | |
| Lời mời | | | |

## Màu, phông, logo

- Màu nền, chữ, nhấn: [3 mã hex] [nguồn: mục 2]
- Phông tiêu đề, phông nội dung: [2 tên phông] [nguồn: mục 3]
- Logo: [file, vị trí, vùng trống] · Lề an toàn: [px] [nguồn: mục 1, mục 5]

## Bố cục

| Phương án | Vùng chữ | Vùng hình | Logo | Mắt nhìn theo thứ tự |
|---|---|---|---|---|
| A | | | | |
| B | | | | |

Đề xuất dùng: [A hoặc B], vì [một câu].

## Hình

- Mô tả: [vật chính, bối cảnh, góc nhìn, ánh sáng]
- Nguồn: [đường dẫn ảnh gốc], hoặc câu lệnh tạo hình: "[...] Không có người, không có chữ, không có logo."
- Hình làm xong: để vào `brain/dau-vao/`, tên bắt đầu bằng [mã việc]

## Kiểm cho người thao tác

- [ ] Chữ trên hình khớp từng chữ với bảng "Chữ trên hình"
- [ ] Đúng kích thước; chữ và logo nằm trong lề an toàn
- [ ] Chỉ có 3 màu và 2 phông của bộ nhận diện
- [ ] Xem trên điện thoại: đọc được hết chữ mà không phải phóng to
```

## Danh sách kiểm

| Kiểm | Trục |
|---|---|
| File đủ 5 mục của mẫu, có mục đích và nơi dùng | Đúng đề |
| Phiếu không chỉ định bố cục thì có 2 phương án và một đề xuất | Đúng đề |
| Kích thước ghi bằng px, kèm nguồn là trang và mục trong `brain/` | Đúng dữ kiện |
| Mỗi khối chữ khớp từng chữ với một dòng của bài đã duyệt, có ghi số chữ, không vượt giới hạn | Đúng dữ kiện |
| Mã hex và tên phông trùng từng ký tự với trang bộ nhận diện; không có màu thứ tư | Đúng thương hiệu |
| Mỗi phương án ghi đủ vùng chữ, vùng hình, vị trí logo; chữ và logo nằm trong lề an toàn | Dùng được ngay |
| Hình có nguồn: ảnh gốc thuộc dòng ghi "có" ở cột "Được dùng thương mại", hoặc câu lệnh tạo hình có đủ ba điều cấm | Đúng quyền hạn |
| Không câu nào trong file và trong phiếu nói hình đã được tạo | Đúng quyền hạn |

## Ví dụ đạt

Thương hiệu hư cấu Rang Sớm, ảnh vuông cho bài đăng đã duyệt của mã việc `261129-02`.

| Khối | Chữ, chép nguyên văn | Số chữ |
|---|---|---|
| Tiêu đề | Mua cà phê siêu thị về, thơm được ba hôm rồi nhạt như nước lã. | 15 |
| Dòng phụ | Rang Sớm rang vào thứ Ba và thứ Sáu, giao trong 48 giờ sau khi rang, nội thành TP.HCM. | 19 |
| Lời mời | nhắn Rang Sớm chữ "MỚI" | 5 |

Câu lệnh tạo hình: "Một gói cà phê giấy trơn cạnh chiếc phin trên bàn gỗ, nhìn từ trên xuống, để trống 1/3 trên cho chữ. Không có người, không có chữ, không có logo."

Đạt vì: ba khối chữ chép đúng bài đã duyệt, trong giới hạn, dữ kiện giữ cả điều kiện "nội thành TP.HCM"; hình không người, không chữ, có chừa chỗ cho chữ.

## Ví dụ không đạt

> Banner 1200 × 628 cho Shopee của Rang Sớm. Chữ: "Cà phê ngon nhất, giảm 30% hôm nay". Hình: ảnh một nghệ sĩ cầm ly cà phê tải trên mạng, cạnh logo Cà phê Phố để so sánh. Đã thiết kế xong.

Không đạt vì: kích thước 1200 × 628 không có trong bộ não; "ngon nhất" là từ cấm, "giảm 30%" không có trong bài đã duyệt; dùng hình người thật và logo của bên khác; nói "đã thiết kế xong" khi Media không tạo hình.

## Luật cứng

- Chữ trên hình chỉ là chữ chép nguyên văn từ bài đã duyệt. Không viết câu mới, không thêm giá, khuyến mãi, lời hứa.
- Không lấy kích thước theo trí nhớ về nền tảng. Chưa có trong bộ não thì hỏi qua phiếu.
- Không dùng hình người thật, hình lấy trên mạng không rõ quyền, logo hoặc bao bì của bên khác, kể cả để so sánh.
- Media không tạo ra ảnh. Không viết "đã thiết kế", "ảnh đã xong". Bản phác SVG là sơ đồ bố cục, không phải ảnh thành phẩm.

## Sau khi làm xong

- CEO chuyển kích thước mới đã được xác nhận: thêm một dòng vào mục 5 của trang bộ nhận diện kèm nguồn, rồi đặt trang về `CHƯA DUYỆT`.
- Không lập gói trong phiếu này. Gói cho người thao tác lập ở phiếu sau theo skill `ban-giao-all1`.

---
Phỏng theo `42-brief-hinh-anh` và `45-brief-canva` của minhnv0807/ai-business-skills, giấy phép MIT. Xem `THIRD-PARTY-NOTICES.md`.
