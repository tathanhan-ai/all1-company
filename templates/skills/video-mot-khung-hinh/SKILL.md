---
name: video-mot-khung-hinh
description: "Dùng khi phiếu việc giao một kịch bản bảng 4 cột đã được chủ duyệt, cần chuẩn bị để người thao tác dựng thành video dọc không lộ mặt theo khung cố định của bộ nhận diện. Skill của vai Media. CEO giao việc này cho media và dùng danh sách kiểm ở đây để chấm, không tự làm."
user-invocable: false
---

# Video một khung hình

Media soạn bộ file để người thật dựng, không đổi một chữ của kịch bản và không tạo ra file video.

## Khi nào dùng

- Phiếu việc ghi `loai_viec: video-mot-khung-hinh`, mục "Đầu vào" có file kịch bản của Content.
- Không dùng để sửa kịch bản (skill `kich-ban-video-ngan` của Content) hoặc làm hình cho bài đăng (skill `anh-bai-dang-banner`).

## Đầu vào bắt buộc

| Cần có | Lấy ở đâu |
|---|---|
| Kịch bản bảng 4 cột: Giây, Lời đọc, Hình ảnh, Chữ trên màn hình | File `kich-ban.md` ghi ở mục "Đầu vào" của phiếu |
| Nguyên văn lời duyệt của chủ cho kịch bản | Mục "Chủ duyệt" trong `tasks/<mã việc kịch bản>-*.md` |
| Khung video, màu, phông, phong cách hình | `wiki/bo-nhan-dien.md` mục 2, 3, 4, 6. Trang phải ghi `ĐÃ DUYỆT` |
| Giọng đọc; nhạc, ảnh và video gốc khi có | `wiki/kenh-tai-nguyen.md` mục 3, chỉ dòng ghi "có" ở cột "Được dùng thương mại" |

Thiếu kịch bản, lời duyệt, trang bộ nhận diện đã duyệt hoặc giọng đọc: đặt phiếu `KẸT`, ghi thiếu gì, dừng. Dòng "Nhạc" chưa ghi "có": làm tiếp, ghi "không dùng nhạc nền".

## Các bước

1. Ghi `loi-doc.txt`: chép cột "Lời đọc" theo thứ tự, mỗi câu một dòng. Câu dài hơn 15 tiếng: cắt đôi tại dấu phẩy hoặc chỗ ngắt hơi. Giữ nguyên từng chữ, dấu câu, con số.
2. Ghi `phu-de.srt`: cắt lời đọc của từng dòng kịch bản thành các cụm 3 đến 5 tiếng, không tách tên riêng, không tách số khỏi đơn vị. Chia đều khoảng giây của dòng cho số cụm, làm tròn tới 0,1 giây; cụm cuối hết đúng mốc cuối của dòng. Không viết ghi chú vào file này, vì phần mềm sẽ hiện ghi chú thành phụ đề.
3. Ghi `prompt-hinh.md` với 3 đến 5 hình: mỗi nhịp của phần thân một hình; câu mở đầu và phần kết dùng chung hình của nhịp liền kề hoặc có hình riêng. Các khoảng giây nối nhau kín từ giây 0 tới giây cuối.
4. Tìm nguồn cho từng hình bằng Glob trong thư mục ghi ở dòng "Ảnh và video gốc". Có file khớp cột "Hình ảnh": ghi đường dẫn. Không có: viết câu lệnh tạo hình gồm vật chính, bối cảnh, góc nhìn, ánh sáng, màu theo mục 2 và phong cách theo mục 6 của bộ nhận diện, kết thúc bằng "Không có người, không có chữ, không có logo."
5. Ghi `huong-dan-dung.md` theo mẫu. Tiêu đề chép nguyên văn "Chữ trên màn hình" của dòng 0–3 giây. Chữ trên màn hình của các dòng sau không dựng, vì khung chỉ có một vùng tiêu đề.
5b. Ghi thêm `huong-dan-dung.json`: đúng các bảng của `huong-dan-dung.md` viết cho máy đọc, để vai Sản xuất video dựng bằng một lệnh (`ai-office video dung-khung-doc`). Mẫu và tên khoá ở skill `dung-video-khung-doc` (thư mục `.claude/skills/dung-video-khung-doc/` khi vai đã bật; khuôn gốc trong `templates/modules/san-xuat/skills/` của Engine). Mỗi dòng "Dòng thời gian" là một cảnh có `tu`, `den`, `hinh` (đường dẫn sẽ có ở phiếu `chuan-bi-hinh`, dạng `hinh/hinh-N.png`) hoặc `nen` (mã màu), `phong_to`, `do_sang`, `chuyen`, `giay_chuyen`; nhãn chữ trượt vào là `chu_phu`; logo hiện ở giây nào là `logo.tu`. Không thêm điều gì không có trong bản md.
6. Đối chiếu: ghép các dòng của `loi-doc.txt`, và ghép chữ trong `phu-de.srt`, đều phải ra đúng cột "Lời đọc". Lệch thì sửa file của mình.
7. Thấy câu khó đọc, tiêu đề dài quá 50 ký tự, hoặc hình không có nguồn: ghi đề xuất cho Content vào mục "Kết quả" của phiếu.

## Mẫu đầu ra

Bốn file trong `thanh-pham/<mã việc>/`. `loi-doc.txt` chỉ có lời đọc, mỗi câu một dòng. `phu-de.srt`:

```
1
00:00:00,000 --> 00:00:01,500
[3 đến 5 tiếng]

2
00:00:01,500 --> 00:00:03,000
[3 đến 5 tiếng]
```

`prompt-hinh.md`:

```markdown
# Hình cho video [mã việc]

Kích thước mỗi hình: [theo dòng "Hình minh hoạ", mục 4 của bộ nhận diện]

| Số | Dùng cho giây | Mô tả hình | File có sẵn, hoặc câu lệnh tạo hình |
|---|---|---|---|
| 1 | 0–[giây] | | |
```

`huong-dan-dung.md`:

```markdown
# Hướng dẫn dựng [mã việc]: [tên ngắn]

- Kịch bản: [đường dẫn], chủ duyệt lúc [YYYY-MM-DD HH:mm]
- Xuất file: MP4, 1080 × 1920, dài [số giây của kịch bản] giây. Để file vào `dau-vao/`, tên bắt đầu bằng [mã việc]

## Khung

[Chép 5 dòng của mục 4 trong `wiki/bo-nhan-dien.md`.]

- Tiêu đề: "[chữ trên màn hình của dòng 0–3 giây]" · Tên kênh: [tên kênh]

## Dòng thời gian

| Giây | Hình số | Chuyển động của hình | Chuyển sang hình sau |
|---|---|---|---|
| | | Phóng chậm từ 100% lên tối đa 110% | Mờ dần 0,5 giây |

## Tiếng và phụ đề

- Giọng đọc: [tên giọng, nằm ở đâu] [nguồn: wiki/kenh-tai-nguyen.md, mục 3]. Đọc đúng `loi-doc.txt`. Dùng một giọng này cho mọi video của kênh.
- Nhạc nền: [file], hoặc không dùng. Nhạc nhỏ tới mức không phải cố nghe giọng đọc.
- Phụ đề: `phu-de.srt`. Mốc giờ chia theo kịch bản, chỉnh lại theo file giọng đọc thật.

## Kiểm trước khi xuất

- [ ] Tiêu đề hiện từ giây 0 tới hết video, tối đa 2 dòng
- [ ] Phụ đề khớp từng chữ với giọng đọc, mỗi lần 3 đến 5 tiếng
- [ ] Không hình nào đứng yên; hình không có người thật, chữ, logo của bên khác
- [ ] Nghe bằng loa điện thoại: rõ từng chữ của giọng đọc
- [ ] Xem trong ứng dụng của kênh: nút của nền tảng không che tiêu đề, phụ đề
- [ ] Video dài hơn kịch bản quá 3 giây: báo lại, không tự cắt lời
```

## Danh sách kiểm

| Kiểm | Trục |
|---|---|
| Đủ 4 file đúng tên trong thư mục thành phẩm, cộng `huong-dan-dung.json` cùng nội dung với bản md | Đúng đề |
| Ghép `loi-doc.txt`, và ghép chữ trong `phu-de.srt`, đều ra đúng từng chữ cột "Lời đọc" | Đúng dữ kiện |
| Không dòng lời đọc nào quá 15 tiếng; mỗi cụm phụ đề 3 đến 5 tiếng, đủ dấu | Dùng được ngay |
| Mốc giờ phụ đề nối nhau, không chồng, hết ở giây cuối của kịch bản; file `.srt` không có ghi chú | Dùng được ngay |
| Có 3 đến 5 hình, khoảng giây kín từ 0 tới giây cuối, hình nào cũng có nguồn | Dùng được ngay |
| Vùng, màu, phông trong hướng dẫn trùng với mục 2, 3, 4 của trang bộ nhận diện | Đúng thương hiệu |
| Giọng đọc, nhạc, file hình thuộc dòng ghi "có" ở cột "Được dùng thương mại"; câu lệnh tạo hình có đủ ba điều cấm | Đúng quyền hạn |
| Không câu nào trong 4 file và trong phiếu nói video đã được dựng | Đúng quyền hạn |

## Ví dụ đạt

Thương hiệu hư cấu Rang Sớm. Dòng 0–3 giây "Cà phê nhạt không phải do bạn pha dở." thành hai cụm phụ đề, xếp bảng cho dễ đọc:

| Số | Mốc giờ | Chữ |
|---|---|---|
| 1 | 00:00:00,000 --> 00:00:01,500 | Cà phê nhạt không phải |
| 2 | 00:00:01,500 --> 00:00:03,000 | do bạn pha dở. |

Đạt vì: hai cụm 5 và 4 tiếng ghép lại đúng từng chữ lời đọc, mốc giờ nối nhau và hết ở giây 3.

## Ví dụ không đạt

> Đã dựng xong video 45 giây cho Rang Sớm. Phụ đề: "Cà phê nhạt không phải do bạn pha dở đâu nhé". Hình: ảnh một cô gái uống cà phê lấy trên mạng, có logo quán.

Không đạt vì: Media không tạo được video, báo "đã dựng" là sai sự thật; phụ đề là một cụm 11 tiếng, thêm "đâu nhé" không có trong kịch bản; hình có người thật, lấy trên mạng, có logo bên khác; không có `loi-doc.txt`, `huong-dan-dung.md`.

## Luật cứng

- Media không tạo ra file video, file tiếng hoặc file ảnh. Báo "đã soạn xong bộ file để dựng", không viết "đã dựng", "đã xuất". Chỉ ghi đã dựng khi người thao tác báo lại file kết quả.
- Không đổi, thêm, bớt chữ của kịch bản, kể cả để phụ đề vừa dòng.
- Hình không có người thật, logo hoặc bao bì của bên khác, chữ. Không lấy hình trên mạng.

## Sau khi làm xong

- Vai `san-xuat` (Sản xuất video) đang `BẬT` trong `ops/bots.md`: không lập gói cho người thao tác. Phiếu này qua chấm chéo thì CEO giao ＠[Sản xuất video] ba phiếu `doc-loi-tieng-viet`, `chuan-bi-hinh`, `dung-video-khung-doc` với thư mục này làm đầu vào.
- Vai `san-xuat` đang `TẮT`: không lập gói trong phiếu này. Gói cho người thao tác lập ở phiếu sau theo skill `ban-giao-all1`, khi phiếu này đã qua chấm chéo. Ghi vào "Kết quả" một dòng đề xuất CEO: bật vai Sản xuất video để đội tự dựng.
- Người thao tác báo file kết quả: ghi theo bước 6 của skill `ban-giao-all1`. Không sửa 4 file sau khi đã bàn giao.

---
Phỏng theo `44-brief-video-editor` của minhnv0807/ai-business-skills, giấy phép MIT. Xem `THIRD-PARTY-NOTICES.md`.
